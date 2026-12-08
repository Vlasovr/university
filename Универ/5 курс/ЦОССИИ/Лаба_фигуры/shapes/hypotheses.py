"""Генерация гипотез областей: k-средних по пикселям + разномасштабная морфология.

Одна сегментация на разнородных фото нестабильна: гладкий участок дерева может
слиться с плиткой, а цифра или узор - разрезать плитку на части. Поэтому алгоритм
строит набор гипотез при разных K, наборах признаков и радиусах морфологии, а
отсев выполняет модуль verification.py.

Модуль реализует два прохода:
  * generate() - первый проход по 12 картам k-средних (4 набора признаков x 3 значения K);
  * residual() - второй проход («объяснение остатка»): уже найденные фигуры вычитаются
    из гладких масок, а соседние оставшиеся куски объединяются выпуклой оболочкой.
"""
import cv2
import numpy as np

from . import config as C
from .kmeans import kmeans, predict
from .region import Region


def disk(r: int) -> np.ndarray:
    """Создаёт круглое (эллиптическое) структурное ядро диаметром 2*r + 1."""
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def fill_holes(mask: np.ndarray) -> np.ndarray:
    """Заливает внутренние дыры в бинарной маске (напр., замкнутые цифры «0» и «8»).

    Добавляет нулевую рамку в 1 px, запускает заливку фона floodFill из угла (0, 0).
    Любой нулевой пиксель, до которого вода не дошла, находится внутри замкнутой области.
    """
    h, w = mask.shape
    pad = np.zeros((h + 2, w + 2), np.uint8)                      # внешняя рамка гарантирует связность фона
    pad[1:-1, 1:-1] = mask
    ff = pad.copy()
    # cv2.floodFill требует служебную маску на 2 px больше по каждой стороне
    cv2.floodFill(ff, np.zeros((h + 4, w + 4), np.uint8), (0, 0), 1)
    holes = (ff == 0)[1:-1, 1:-1]                                 # незалитые нули - внутренние дыры
    return (mask.astype(bool) | holes).astype(np.uint8)


def cluster_maps(stack: np.ndarray, seed: int = 0):
    """Генератор карт кластеров (feats, K, labels, centers) для всех комбинаций из config."""
    H, W, _ = stack.shape
    flat = stack.reshape(-1, stack.shape[-1])                     # разворачиваем кадр в матрицу (H*W, 4)
    rng = np.random.default_rng(seed)                             # фиксированное зерно для повторяемости
    # Центры обучаем на подвыборке 40 000 пикселей (быстрее в ~25 раз без потери качества)
    idx = rng.choice(len(flat), min(C.KMEANS_SAMPLES, len(flat)), replace=False)
    for feats in C.FEATURE_SETS:
        X = flat[:, list(feats)]                                  # выбираем подмножество каналов
        for k in C.KMEANS_K:
            centers, _, _ = kmeans(X[idx], k, n_init=3, seed=seed)  # собственный k-means
            labels = predict(X, centers).reshape(H, W)            # назначаем кластер каждому пикселю
            yield feats, k, labels, centers


def _components(mask: np.ndarray, min_area: int, max_area: int, source: str) -> list:
    """Извлекает 8-связные компоненты допустимой площади, не касающиеся края кадра."""
    H, W = mask.shape
    n, cc, st, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    out = []
    for i in range(1, n):                                         # индекс 0 - фон, начинаем с 1
        x, y, w, h, a = st[i]                                     # bbox и площадь компоненты i
        if a < min_area or a > max_area:
            continue
        # Объекты, обрезанные краем кадра, исключаем: по куску контура класс ненадёжен
        if (x <= C.BORDER_MARGIN or y <= C.BORDER_MARGIN
                or x + w >= W - C.BORDER_MARGIN or y + h >= H - C.BORDER_MARGIN):
            continue
        crop = (cc[y:y + h, x:x + w] == i).astype(np.uint8)       # компактная вырезка только этой компоненты
        out.append(Region(int(x), int(y), crop, source))
    return out


def hull_region(r: Region) -> Region | None:
    """Строит выпуклую оболочку компоненты как дополнительную гипотезу.

    Все три целевые фигуры выпуклы, поэтому выемка от цифры у края или мелкий
    дефект сегментации исправляются замыканием выпуклой оболочкой.
    """
    cnts, _ = cv2.findContours(r.mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnts:
        return None
    hull = cv2.convexHull(np.vstack(cnts))                        # общая выпуклая оболочка
    hm = np.zeros_like(r.mask)
    cv2.fillPoly(hm, [hull], 1)                                   # растеризация оболочки
    # Отбрасываем почти идентичные оболочки (<1.04) и слишком «дырявые» (>HULL_MAX_RATIO)
    if 1.04 * r.area < hm.sum() < C.HULL_MAX_RATIO * r.area:
        return Region(r.x, r.y, hm, r.source + "+hull")
    return None


def union_hulls(pieces: list, frame_shape, gap: int, min_area: int, max_area: int, source: str) -> list:
    """Объединяет пары и тройки соседних кусков (на расстоянии <= gap) в выпуклые оболочки.

    Помогает, когда контрастная цифра разрезает гладкую плитку на 2-3 близких фрагмента.
    """
    H, W = frame_shape
    n = len(pieces)
    if n < 2:
        return []
    # Расширенные bbox для быстрого отсева заведомо далёких пар
    boxes = np.array([
        [p.x - gap, p.y - gap, p.x + p.mask.shape[1] + gap, p.y + p.mask.shape[0] + gap]
        for p in pieces
    ])
    nbr = {i: set() for i in range(n)}                            # список смежности графа соседних кусков
    for i in range(n):
        for j in range(i + 1, n):
            bi, bj = boxes[i], boxes[j]
            if bi[0] > bj[2] or bj[0] > bi[2] or bi[1] > bj[3] or bj[1] > bi[3]:
                continue                                          # bbox не пересекаются даже с зазором gap
            # Точная проверка: расширяем кусок i на gap и проверяем пересечение с куском j
            mi, _, (x0, y0) = pieces[i].padded(frame_shape, gap)
            mj = np.zeros_like(mi)
            pj = pieces[j]
            ys, xs = np.nonzero(pj.mask)
            xs, ys = xs + pj.x - x0, ys + pj.y - y0               # перевод координат j в окно i
            ok = (xs >= 0) & (ys >= 0) & (xs < mi.shape[1]) & (ys < mi.shape[0])
            mj[ys[ok], xs[ok]] = 1
            if (cv2.dilate(mi, disk(gap)) & mj).any():
                nbr[i].add(j)
                nbr[j].add(i)

    # Собираем уникальные связные пары (i, j) и тройки (i, j, k)
    groups = set()
    for i in range(n):
        for j in nbr[i]:
            groups.add(tuple(sorted((i, j))))
            for k in nbr[i] | nbr[j]:
                if k not in (i, j):
                    groups.add(tuple(sorted((i, j, k))))

    out = []
    for g in groups:
        # Объединяем пиксели всех кусков группы в координатах кадра (x, y)
        pts = np.vstack([np.argwhere(pieces[i].mask)[:, ::-1] + [pieces[i].x, pieces[i].y] for i in g])
        hull = cv2.convexHull(pts.astype(np.int32))
        x, y, w, h = cv2.boundingRect(hull)
        if (x <= C.BORDER_MARGIN or y <= C.BORDER_MARGIN
                or x + w >= W - C.BORDER_MARGIN or y + h >= H - C.BORDER_MARGIN):
            continue
        hm = np.zeros((h, w), np.uint8)
        cv2.fillPoly(hm, [hull - [x, y]], 1)
        a = int(hm.sum())
        covered = sum(pieces[i].area for i in g)                  # суммарная площадь исходных кусков
        if min_area <= a <= max_area and a < C.HULL_MAX_RATIO * covered:
            out.append(Region(x, y, hm, source + f"+union{len(g)}"))
    return out


def generate(stack: np.ndarray, keep_maps: bool = False):
    """Первый проход: возвращает (гипотезы, карты кластеров для отладки, маски для 2-го прохода)."""
    H, W, _ = stack.shape
    L = max(H, W)                                                 # длинная сторона кадра
    min_area, max_area = int(C.MIN_AREA_FRAC * H * W), int(C.MAX_AREA_FRAC * H * W)
    piece_min = int(C.UNION_MIN_PIECE_FRAC * H * W)
    gap = max(2, int(C.UNION_GAP_FRAC * L))
    regions, maps, seen, piece_masks = [], {}, set(), []

    def add(r: Region):
        """Добавляет гипотезу, отбрасывая почти совпадающие дубликаты по квантованному bbox и площади."""
        key = (r.x // 4, r.y // 4, r.mask.shape[1] // 4, r.mask.shape[0] // 4, int(np.log(r.area) * 50))
        if key in seen:
            return
        seen.add(key)
        regions.append(r)

    for feats, k, labels, _ in cluster_maps(stack):
        if keep_maps:
            maps[(feats, k)] = labels                             # сохраняем карту для панели *_этапы.png
        for c in range(k):
            # Базовая очистка кластера от одиночных шумных пикселей (открытие радиуса 2)
            base = cv2.morphologyEx((labels == c).astype(np.uint8), cv2.MORPH_OPEN, disk(2))
            for cr in C.CLOSE_RADII:
                # Закрытие сшивает узкие разрывы от линий цифр, затем заливаем замкнутые дыры
                m1 = fill_holes(cv2.morphologyEx(base, cv2.MORPH_CLOSE, disk(cr)))
                for of in C.OPEN_RADII_FRAC:
                    orr = int(of * L)                             # радиус открытия в пикселях
                    # Открытие обрывает тонкие перемычки с гладкими участками фона
                    m2 = cv2.morphologyEx(m1, cv2.MORPH_OPEN, disk(orr)) if orr else m1
                    src = f"f{''.join(map(str, feats))}K{k}c{c}cl{cr}op{orr}"
                    for r in _components(m2, min_area, max_area, src):
                        add(r)
                        hr = hull_region(r)
                        if hr is not None:
                            add(hr)
                    # Для основного текстурного признака (3,) сохраняем мелкие куски и объединяем пары/тройки
                    if feats == C.FEATURE_SETS[0] and cr == C.CLOSE_RADII[0] and orr == 0:
                        piece_masks.append((src, m2))
                        pieces = _components(m2, piece_min, max_area, src)
                        for r in union_hulls(pieces, (H, W), gap, min_area, max_area, src):
                            add(r)
    return regions, maps, piece_masks


def _groups(pieces: list, frame_shape, gap: int) -> list:
    """Разбивает куски на связные компоненты (DSU / union-find) по расстоянию <= gap."""
    n = len(pieces)
    parent = list(range(n))                                       # каждый кусок изначально в своём множестве

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]                         # сжатие пути
            i = parent[i]
        return i

    for i in range(n):
        mi, _, (x0, y0) = pieces[i].padded(frame_shape, gap + 1)
        di = cv2.dilate(mi, disk(gap))                            # зона досягаемости куска i
        for j in range(i + 1, n):
            pj = pieces[j]
            ys, xs = np.nonzero(pj.mask)
            xs, ys = xs + pj.x - x0, ys + pj.y - y0
            ok = (xs >= 0) & (ys >= 0) & (xs < di.shape[1]) & (ys < di.shape[0])
            if ok.any() and di[ys[ok], xs[ok]].any():
                parent[find(i)] = find(j)                         # объединяем множества i и j

    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    return [g for g in groups.values() if len(g) >= 2]            # нужны только группы из >= 2 кусков


def residual(piece_masks: list, explained: np.ndarray) -> list:
    """Второй проход («объяснение остатка»).

    Вычитает маску уже найденных фигур (explained) из гладких карт первого прохода.
    Оставшиеся соседние куски объединяются целиком (любое число фрагментов) и замыкаются
    выпуклой оболочкой. Так восстанавливается плитка с густым узором («робот»), которая
    распалась на 5-6 частей и в первом проходе соприкасалась с соседними плитками.
    """
    H, W = explained.shape
    L = max(H, W)
    min_area, max_area = int(C.MIN_AREA_FRAC * H * W), int(C.MAX_AREA_FRAC * H * W)
    piece_min = int(C.UNION_MIN_PIECE_FRAC * H * W)
    out, seen = [], set()
    free = explained == 0                                         # свободные (ещё не объяснённые) пиксели

    for src, m in piece_masks:
        rest = (m.astype(bool) & free).astype(np.uint8)           # вычитаем найденных соседей
        rest = cv2.morphologyEx(rest, cv2.MORPH_OPEN, disk(2))    # убираем тонкую бахрому по краю выреза
        pieces = _components(rest, piece_min, max_area, src + "+rest")
        for gap_frac in (C.UNION_GAP_FRAC, 2 * C.UNION_GAP_FRAC):
            gap = max(2, int(gap_frac * L))
            for g in _groups(pieces, (H, W), gap):
                pts = np.vstack([np.argwhere(pieces[i].mask)[:, ::-1] + [pieces[i].x, pieces[i].y] for i in g])
                hull = cv2.convexHull(pts.astype(np.int32))
                x, y, w, h = cv2.boundingRect(hull)
                if (x <= C.BORDER_MARGIN or y <= C.BORDER_MARGIN
                        or x + w >= W - C.BORDER_MARGIN or y + h >= H - C.BORDER_MARGIN):
                    continue
                hm = np.zeros((h, w), np.uint8)
                cv2.fillPoly(hm, [hull - [x, y]], 1)
                a = int(hm.sum())
                covered = sum(pieces[i].area for i in g)
                key = (x // 4, y // 4, w // 4, h // 4)
                if key in seen or not (min_area <= a <= max_area) or a > C.RESIDUAL_HULL_MAX_RATIO * covered:
                    continue
                seen.add(key)
                out.append(Region(x, y, hm, src + f"+rest{len(g)}g{gap}"))
    return out
