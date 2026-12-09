"""Двухпроходная генерация гипотез областей: k-средних по пикселям и морфология.

Одна фиксированная сегментация не справляется со всеми сценами сразу: рядом с ярким
пультом при K = 2 плитки сливаются со столом, а контрастные цифры или узор разрезают
гладкую плитку на несколько фрагментов. Поэтому строится избыточный набор гипотез
при разных K, наборах признаков и радиусах морфологии, а достоверный отсев выполняет
модуль verification.py.

Реализованы два прохода:
  1. generate() -- первый проход: 12 карт кластеров (4 набора признаков x 3 числа K),
     разномасштабное закрытие/открытие, заливка внутренних дыр, выпуклые оболочки
     и объединение близких пар/троек кусков (union_hulls).
  2. residual() -- второй проход («объяснение остатка»): из гладких карт первого прохода
     вычитаются маски уже найденных фигур, после чего оставшиеся фрагменты группируются
     системой непересекающихся множеств (DSU / union-find) и замыкаются выпуклой оболочкой.
     Это позволяет восстановить плитку «робот» с густым узором и касанием соседей.
"""
import cv2
import numpy as np

from . import config as C
from .kmeans import kmeans, predict
from .region import Region


def disk(r: int) -> np.ndarray:
    """Создаёт круглое (эллиптическое) структурное ядро диаметром (2*r + 1) пкс.

    Параметры:
        r: радиус диска в пикселях (r >= 0).

    Возвращает:
        Бинарный массив uint8 формы (2*r + 1, 2*r + 1).
    """
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def fill_holes(mask: np.ndarray) -> np.ndarray:
    """Заливает замкнутые внутренние дыры в бинарной маске (например, внутри цифр «0» и «8»).

    Алгоритм:
      1. Добавляем внешнюю нулевую рамку шириной 1 пкс, чтобы гарантировать связность фона.
      2. Запускаем заливку cv2.floodFill из заведомо фонового угла (0, 0) значением 1.
      3. Все пиксели, оставшиеся равными 0, недостижимы с края, т. е. являются дырами.
      4. Объединяем исходную маску с найденными дырами побитовым ИЛИ.

    Параметры:
        mask: бинарная маска формы (h, w), dtype uint8 (0 или 1).

    Возвращает:
        Бинарная маска (h, w), uint8 (0 или 1), без внутренних дыр.
    """
    h, w = mask.shape
    pad = np.zeros((h + 2, w + 2), np.uint8)          # внешняя нулевая рамка в 1 пкс
    pad[1:-1, 1:-1] = mask
    ff = pad.copy()
    # По контракту OpenCV служебная маска floodFill должна быть на 2 пкс больше по каждой оси.
    cv2.floodFill(ff, np.zeros((h + 4, w + 4), np.uint8), (0, 0), 1)
    holes = (ff == 0)[1:-1, 1:-1]                     # незалитые нули внутри исходной области
    return (mask.astype(bool) | holes).astype(np.uint8)


def cluster_maps(stack: np.ndarray, seed: int = 0):
    """Генератор карт кластеров k-средних для всех комбинаций признаков и K из config.py.

    Для ускорения в ~25 раз центры обучаются на случайной бесповторной подвыборке
    из KMEANS_SAMPLES (40 000) пикселей, после чего predict() назначает метку
    каждому пикселю всего рабочего кадра.

    Параметры:
        stack: стек Z-нормированных признаков формы (H, W, 4), float32.
        seed:  зерно генератора случайных чисел (обеспечивает полную повторяемость).

    Генерирует:
        Кортежи (feats, k, labels, centers):
            feats   -- кортеж индексов использованных каналов (например, (3,) или (3, 2));
            k       -- число кластеров (2, 3 или 4);
            labels  -- карта меток кластеров формы (H, W), int32;
            centers -- обученные центры кластеров формы (k, len(feats)), float64.
    """
    H, W, _ = stack.shape
    # Шаг 1. Разворачиваем 3D-стек в двумерную таблицу пикселей (H * W, 4).
    flat = stack.reshape(-1, stack.shape[-1])
    # Шаг 2. Фиксируем подвыборку индексов пикселей один раз для всех 12 кластеризаций.
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(flat), min(C.KMEANS_SAMPLES, len(flat)), replace=False)
    # Шаг 3. Перебираем 4 набора признаков и 3 значения K (итого 12 карт сегментации).
    for feats in C.FEATURE_SETS:
        X = flat[:, list(feats)]                      # срез нужных столбцов признаков
        for k in C.KMEANS_K:
            centers, _, _ = kmeans(X[idx], k, n_init=3, seed=seed)
            labels = predict(X, centers).reshape(H, W)
            yield feats, k, labels, centers


def _components(mask: np.ndarray, min_area: int, max_area: int, source: str) -> list:
    """Извлекает из бинарной маски 8-связные компоненты допустимой площади без касания края.

    Параметры:
        mask:     двумерная бинарная маска (H, W), uint8.
        min_area: минимальная допустимая площадь компоненты в пикселях.
        max_area: максимальная допустимая площадь компоненты в пикселях.
        source:   строка происхождения (записывается в Region.source).

    Возвращает:
        Список компактных объектов Region.
    """
    H, W = mask.shape
    # Размечаем 8-связные компоненты и сразу получаем матрицу статистик [x, y, w, h, area].
    n, cc, st, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    out = []
    for i in range(1, n):                             # индекс 0 соответствует фону -- пропускаем
        x, y, w, h, a = st[i]
        # Фильтр по площади отсекает мелкий шум и сплошной фон стола.
        if a < min_area or a > max_area:
            continue
        # Объекты, касающиеся края кадра (в пределах BORDER_MARGIN пкс), исключаем:
        # по обрезанному фрагменту контура нельзя надёжно отличить квадрат от шестиугольника.
        if (x <= C.BORDER_MARGIN or y <= C.BORDER_MARGIN
                or x + w >= W - C.BORDER_MARGIN or y + h >= H - C.BORDER_MARGIN):
            continue
        # Вырезаем строго текущую компоненту (== i), чтобы не захватить соседей в общем bbox.
        crop = (cc[y:y + h, x:x + w] == i).astype(np.uint8)
        out.append(Region(int(x), int(y), crop, source))
    return out


def hull_region(r: Region) -> Region | None:
    """Строит выпуклую оболочку области как дополнительную гипотезу.

    Все три целевые фигуры (круг, квадрат, шестиугольник) строго выпуклы. Если цифра
    или блик у края плитки создали вогнутую выемку в маске, замыкание выпуклой оболочкой
    восстанавливает правильный контур.

    Параметры:
        r: исходная область Region.

    Возвращает:
        Новый Region с маской выпуклой оболочки, либо None, если оболочка почти совпадает
        с исходной маской (рост <= 4 %) или чрезмерно раздувает её (>= HULL_MAX_RATIO).
    """
    cnts, _ = cv2.findContours(r.mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnts:
        return None
    hull = cv2.convexHull(np.vstack(cnts))            # общая выпуклая оболочка всех точек контура
    hm = np.zeros_like(r.mask)
    cv2.fillPoly(hm, [hull], 1)                       # растеризация многоугольника оболочки
    # Добавляем оболочку только при осмысленном заполнении выемки (от 1.04x до 1.6x площади).
    if 1.04 * r.area < hm.sum() < C.HULL_MAX_RATIO * r.area:
        return Region(r.x, r.y, hm, r.source + "+hull")
    return None


def union_hulls(pieces: list, frame_shape, gap: int, min_area: int, max_area: int, source: str) -> list:
    """Объединяет близкие пары и тройки фрагментов (зазор <= gap) в выпуклые оболочки.

    Используется в первом проходе для случаев, когда контрастная цифра разрезает
    гладкую плитку на 2 или 3 отдельных куска.

    Параметры:
        pieces:      список фрагментов Region из одной карты сегментации.
        frame_shape: кортеж (H, W) размеров рабочего кадра.
        gap:         максимальное расстояние между краями объединяемых кусков, пкс.
        min_area:    минимальная площадь итоговой оболочки, пкс.
        max_area:    максимальная площадь итоговой оболочки, пкс.
        source:      строка происхождения базовой карты.

    Возвращает:
        Список новых гипотез Region с суффиксом '+union2' или '+union3'.
    """
    H, W = frame_shape
    n = len(pieces)
    if n < 2:
        return []

    # Шаг 1. Предвычисляем расширенные на gap прямоугольники для быстрого отсева далёких пар.
    boxes = np.array([
        [p.x - gap, p.y - gap, p.x + p.mask.shape[1] + gap, p.y + p.mask.shape[0] + gap]
        for p in pieces
    ])
    # Шаг 2. Строим граф соседства: ребро (i, j) есть, если дилатация куска i на gap касается j.
    nbr = {i: set() for i in range(n)}
    for i in range(n):
        for j in range(i + 1, n):
            bi, bj = boxes[i], boxes[j]
            # Быстрая проверка пересечения расширенных bbox.
            if bi[0] > bj[2] or bj[0] > bi[2] or bi[1] > bj[3] or bj[1] > bi[3]:
                continue
            # Точная попиксельная проверка в локальном окне куска i.
            mi, _, (x0, y0) = pieces[i].padded(frame_shape, gap)
            mj = np.zeros_like(mi)
            pj = pieces[j]
            ys, xs = np.nonzero(pj.mask)
            xs, ys = xs + pj.x - x0, ys + pj.y - y0   # перенос координат куска j в окно i
            ok = (xs >= 0) & (ys >= 0) & (xs < mi.shape[1]) & (ys < mi.shape[0])
            mj[ys[ok], xs[ok]] = 1
            if (cv2.dilate(mi, disk(gap)) & mj).any():
                nbr[i].add(j)
                nbr[j].add(i)

    # Шаг 3. Перечисляем все уникальные связные пары (i, j) и тройки (i, j, k).
    groups = set()
    for i in range(n):
        for j in nbr[i]:
            groups.add(tuple(sorted((i, j))))
            for k in nbr[i] | nbr[j]:
                if k not in (i, j):
                    groups.add(tuple(sorted((i, j, k))))

    # Шаг 4. Для каждой группы строим выпуклую оболочку и фильтруем по краю, площади и плотности.
    out = []
    for g in groups:
        # argwhere возвращает (row=y, col=x), поэтому [:, ::-1] меняет порядок на (x, y).
        pts = np.vstack([np.argwhere(pieces[i].mask)[:, ::-1] + [pieces[i].x, pieces[i].y] for i in g])
        hull = cv2.convexHull(pts.astype(np.int32))
        x, y, w, h = cv2.boundingRect(hull)
        if (x <= C.BORDER_MARGIN or y <= C.BORDER_MARGIN
                or x + w >= W - C.BORDER_MARGIN or y + h >= H - C.BORDER_MARGIN):
            continue
        hm = np.zeros((h, w), np.uint8)
        cv2.fillPoly(hm, [hull - [x, y]], 1)          # растеризуем в локальной системе (x, y)
        a = int(hm.sum())
        covered = sum(pieces[i].area for i in g)      # сумма площадей исходных фрагментов
        # Отсекаем пустые «мосты» между случайными кусками: a < HULL_MAX_RATIO * covered.
        if min_area <= a <= max_area and a < C.HULL_MAX_RATIO * covered:
            out.append(Region(x, y, hm, source + f"+union{len(g)}"))
    return out


def generate(stack: np.ndarray, keep_maps: bool = False):
    """Выполняет первый проход генерации гипотез по 12 картам k-средних.

    Параметры:
        stack:     стек Z-нормированных признаков (H, W, 4), float32.
        keep_maps: если True, сохраняет карты меток кластеров для отладочной панели *_этапы.png.

    Возвращает:
        Кортеж (regions, maps, piece_masks):
            regions     -- список уникальных гипотез Region (обычно 430-785 на кадр);
            maps        -- словарь {(feats, K): labels} (пустой при keep_maps=False);
            piece_masks -- список (src, mask) гладких карт признака (3,) для второго прохода.
    """
    H, W, _ = stack.shape
    L = max(H, W)                                     # длинная сторона кадра для относительных радиусов
    min_area, max_area = int(C.MIN_AREA_FRAC * H * W), int(C.MAX_AREA_FRAC * H * W)
    piece_min = int(C.UNION_MIN_PIECE_FRAC * H * W)   # порог площади мелкого фрагмента (0.06 % кадра)
    gap = max(2, int(C.UNION_GAP_FRAC * L))           # допустимый зазор при склейке (~19 пкс при L=1600)
    regions, maps, seen, piece_masks = [], {}, set(), []

    def add(r: Region):
        """Дедупликатор гипотез по квантованному bbox (шаг 4 пкс) и логарифму площади."""
        key = (r.x // 4, r.y // 4, r.mask.shape[1] // 4, r.mask.shape[0] // 4, int(np.log(r.area) * 50))
        if key in seen:
            return
        seen.add(key)
        regions.append(r)

    # Шаг 1. Перебираем все 12 карт кластеризации (4 набора признаков x K in {2, 3, 4}).
    for feats, k, labels, _ in cluster_maps(stack):
        if keep_maps:
            maps[(feats, k)] = labels
        # Шаг 2. Каждый кластер c проверяем как потенциальную маску гладких фигур.
        for c in range(k):
            # Базовое открытие диском r=2 убирает одиночные шумные пиксели.
            base = cv2.morphologyEx((labels == c).astype(np.uint8), cv2.MORPH_OPEN, disk(2))
            # Шаг 3. Разномасштабное закрытие сшивает узкие разрывы от линий цифр; fill_holes заливает дыры.
            for cr in C.CLOSE_RADII:
                m1 = fill_holes(cv2.morphologyEx(base, cv2.MORPH_CLOSE, disk(cr)))
                # Шаг 4. Разномасштабное открытие разрывает тонкие перемычки с гладким фоном или соседом.
                for of in C.OPEN_RADII_FRAC:
                    orr = int(of * L)
                    m2 = cv2.morphologyEx(m1, cv2.MORPH_OPEN, disk(orr)) if orr else m1
                    src = f"f{''.join(map(str, feats))}K{k}c{c}cl{cr}op{orr}"
                    # Извлекаем связные компоненты и при необходимости их выпуклые оболочки.
                    for r in _components(m2, min_area, max_area, src):
                        add(r)
                        hr = hull_region(r)
                        if hr is not None:
                            add(hr)
                    # Шаг 5. Для базового текстурного канала (3,) с минимальной морфологией (cr=3, orr=0)
                    # сохраняем карту для 2-го прохода и пробуем склеивать пары/тройки фрагментов.
                    if feats == C.FEATURE_SETS[0] and cr == C.CLOSE_RADII[0] and orr == 0:
                        piece_masks.append((src, m2))
                        pieces = _components(m2, piece_min, max_area, src)
                        for r in union_hulls(pieces, (H, W), gap, min_area, max_area, src):
                            add(r)
    return regions, maps, piece_masks


def _groups(pieces: list, frame_shape, gap: int) -> list:
    """Группирует фрагменты в связные компоненты алгоритмом DSU (union-find) по зазору <= gap.

    В отличие от union_hulls() (где перебираются только пары и тройки), DSU объединяет
    произвольное число близких кусков (например, 5-6 фрагментов плитки «робот») за один проход.

    Параметры:
        pieces:      список остаточных фрагментов Region.
        frame_shape: кортеж (H, W) размеров рабочего кадра.
        gap:         максимальный зазор между касающимися фрагментами, пкс.

    Возвращает:
        Список списков индексов (только группы размером >= 2 фрагмента).
    """
    n = len(pieces)
    parent = list(range(n))                           # изначально каждый фрагмент -- отдельное множество

    def find(i: int) -> int:
        """Находит корень множества с половинным сжатием пути."""
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    # Шаг 1. Для каждой пары фрагментов проверяем касание после расширения i диском радиуса gap.
    for i in range(n):
        mi, _, (x0, y0) = pieces[i].padded(frame_shape, gap + 1)
        di = cv2.dilate(mi, disk(gap))                # зона досягаемости фрагмента i
        for j in range(i + 1, n):
            pj = pieces[j]
            ys, xs = np.nonzero(pj.mask)
            xs, ys = xs + pj.x - x0, ys + pj.y - y0
            ok = (xs >= 0) & (ys >= 0) & (xs < di.shape[1]) & (ys < di.shape[0])
            if ok.any() and di[ys[ok], xs[ok]].any():
                parent[find(i)] = find(j)             # объединяем множества i и j

    # Шаг 2. Собираем индексы по корням и оставляем группы из двух и более кусков.
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    return [g for g in groups.values() if len(g) >= 2]


def residual(piece_masks: list, explained: np.ndarray) -> list:
    """Выполняет второй проход генерации гипотез («объяснение остатка»).

    Из гладких карт первого прохода вычитается расширенная маска уже принятых фигур
    (explained). После отделения соседей оставшиеся близкие куски объединяются через
    DSU на двух масштабах зазора (1x и 2x UNION_GAP_FRAC) и замыкаются выпуклой оболочкой.
    Порог плотности RESIDUAL_HULL_MAX_RATIO = 2.2 шире, чем в первом проходе, чтобы
    принять сильно исчерченную узором плитку «робот».

    Параметры:
        piece_masks: список (src, mask) гладких масок из generate().
        explained:   расширенная бинарная маска фигур первого прохода (H, W), uint8.

    Возвращает:
        Список дополнительных гипотез Region с суффиксом '+rest<N>g<gap>'.
    """
    H, W = explained.shape
    L = max(H, W)
    min_area, max_area = int(C.MIN_AREA_FRAC * H * W), int(C.MAX_AREA_FRAC * H * W)
    piece_min = int(C.UNION_MIN_PIECE_FRAC * H * W)
    out, seen = [], set()
    free = explained == 0                             # маска ещё не объяснённых пикселей кадра

    for src, m in piece_masks:
        # Шаг 1. Вычитаем уже найденные фигуры и удаляем тонкую краевую бахрому открытием r=2.
        rest = (m.astype(bool) & free).astype(np.uint8)
        rest = cv2.morphologyEx(rest, cv2.MORPH_OPEN, disk(2))
        # Шаг 2. Извлекаем отдельные гладкие фрагменты остатка.
        pieces = _components(rest, piece_min, max_area, src + "+rest")
        # Шаг 3. Группируем фрагменты на двух радиусах зазора (обычном и удвоенном).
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
                # Дедупликация по квантованному bbox + проверка площади и коэффициента заполнения.
                key = (x // 4, y // 4, w // 4, h // 4)
                if key in seen or not (min_area <= a <= max_area) or a > C.RESIDUAL_HULL_MAX_RATIO * covered:
                    continue
                seen.add(key)
                out.append(Region(x, y, hm, src + f"+rest{len(g)}g{gap}"))
    return out
