"""Верификация гипотез: фильтр формы, объектность без цвета, NMS, watershed и модель.

Каждая сгенерированная гипотеза проходит 4 последовательных этапа в функции select():
  Этап 0. Фильтр геометрии (выпуклость, вытянутость, IoU шаблона, согласованность спектра)
          и проверка четырёх критериев «объектности» без цвета:
            1) t_in <= 0.65       -- внутренняя область глаже медианного фона;
            2) contrast >= 1.2    -- внешнее кольцо фона не глаже внутренней области;
            3) support >= 0.75    -- >= 75 % контура лежит на направленном перепаде
                                     яркости ИЛИ медианной текстуры («гладко | зернисто»);
            4) over_frac <= 0.35  -- <= 35 % площади были исходно пересвечены (Y >= 250),
                                     что отбрасывает круглые блики на фоне после inpaint.
  Этап 1. Удаление вложенных деталей (петли цифры «8», кольцо «0» < 35 % площади фигуры).
  Этап 2. Жадное подавление перекрытий (NMS по убыванию IoU шаблона).
  Этап 3. Уточнение контура маркерным watershed (до 3 итераций в узкой полосе),
          подгонка деформируемого шаблона fitting.snap() и финальный контроль всех порогов.
"""
from dataclasses import dataclass

import cv2
import numpy as np

from . import config as C
from . import fitting
from .hypotheses import disk, fill_holes
from .region import Region, overlap
from .symmetry import analyze


@dataclass
class FrameStats:
    """Робастные нормировочные статистики по всему рабочему кадру.

    Поля:
        grad_median: медиана модуля градиента яркости (нормировка силы края E).
        grad_thr:    80-й процентиль градиента яркости (порог сильного перепада, канал 1).
        tex_thr:     80-й процентиль градиента медианной текстуры (порог перепада, канал 2).
        hp_median:   медиана ВЧ-энергии hp + 1e-6 (нормировка t_in и t_out под контраст сцены).
    """
    grad_median: float
    grad_thr: float
    tex_thr: float
    hp_median: float


def frame_stats(feats) -> FrameStats:
    """Вычисляет адаптивные медианы и 80-е процентили по картам признаков кадра.

    Параметры:
        feats: объект PixelFeatures из features.compute().

    Возвращает:
        Экземпляр FrameStats с порогами, адаптированными к текущему кадру.
    """
    return FrameStats(
        grad_median=float(np.median(feats.grad)),
        grad_thr=float(np.percentile(feats.grad, 80)),
        tex_thr=float(np.percentile(feats.tex_grad, 80)),
        hp_median=max(float(np.median(feats.hp)), 0.05),  # нижний порог гасит 1-ULP шум на идеально гладких PNG
    )


def edge_channels(feats, st: FrameStats, sl=None) -> list:
    """Формирует список из двух каналов границ для локального окна sl или всего кадра.

    Параметры:
        feats: объект PixelFeatures.
        st:    нормировочные статистики FrameStats.
        sl:    опциональный кортеж срезов (slice_y, slice_x) или None для всего кадра.

    Возвращает:
        Список из двух кортежей (grad_mag, grad_angle, threshold): яркость и текстура.
    """
    sl = sl if sl is not None else (slice(None), slice(None))
    return [
        (feats.grad[sl], feats.grad_angle[sl], st.grad_thr),
        (feats.tex_grad[sl], feats.tex_angle[sl], st.tex_thr),
    ]


def edge_support(mask: np.ndarray, channels: list, reach: int = 4) -> float:
    """Вычисляет долю точек внешнего контура маски, поддержанных перепадом по нормали.

    Чтобы касательные и нормали не дрожали от дискретной пиксельной сетки, координаты
    замкнутой цепочки контура сглаживаются 1D-ядром Гаусса (13 точек, sigma = 3.0)
    с циклическим дополнением концов.

    Параметры:
        mask:     локальная бинарная маска (h, w), uint8.
        channels: список каналов границ из edge_channels() в том же локальном окне.
        reach:    полуширина отрезка поиска максимума градиента вдоль нормали, пкс.

    Возвращает:
        Доля поддержанных точек контура в диапазоне [0.0, 1.0].
    """
    # Шаг 1. Извлекаем главный внешний контур; слишком короткие контуры (<20 точек) отвергаем.
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnts:
        return 0.0
    p = max(cnts, key=cv2.contourArea)[:, 0, :].astype(np.float64)
    if len(p) < 20:
        return 0.0
    # Шаг 2. Строим нормированное 1D-ядро Гаусса длиной 13 и циклически сглаживаем x(s) и y(s).
    k = np.exp(-0.5 * (np.arange(-6, 7) / 3.0) ** 2)
    k /= k.sum()
    ps = np.stack([np.convolve(np.r_[p[-6:, i], p[:, i], p[:6, i]], k, "valid") for i in range(2)], 1)
    # Шаг 3. Оцениваем касательную центральной разностью (шаг +-2) и поворачиваем на 90 град -> нормаль.
    t = np.roll(ps, -2, 0) - np.roll(ps, 2, 0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    # Шаг 4. Оцениваем поддержку в каждом втором пикселе (ускорение в 2 раза без потери точности).
    return support_at(ps[::2], n[::2], channels, reach)


def support_at(ps: np.ndarray, n: np.ndarray, channels: list, reach: int) -> float:
    """Вычисляет долю точек ps с нормалями n, где хотя бы в одном канале есть направленный край.

    Точка считается поддержанной, если в отрезке [-reach, +reach] вдоль её нормали
    максимум модуля градиента превышает порог (80-й процентиль кадра), а угол градиента
    в точке максимума согласован с нормалью: |cos(angle_grad - angle_n)| > 0.7 (~45 град).

    Параметры:
        ps:       массив координат точек формы (M, 2), столбцы [x, y].
        n:        массив единичных нормалей формы (M, 2).
        channels: список кортежей (grad, angle, thr).
        reach:    дальность поиска по нормали в обе стороны, пкс.

    Возвращает:
        Среднее значение булева флага поддержки (float в [0.0, 1.0]).
    """
    d = np.arange(-reach, reach + 1)                  # вектор смещений [-reach, ..., +reach]
    ok = np.zeros(len(ps), bool)                      # накопленная маска поддержки (ИЛИ по каналам)
    idx = np.arange(len(ps))
    for grad, angle, thr in channels:
        # Строим матрицу координат (M, 2*reach+1) всех точек отрезков поиска вдоль нормалей.
        xs = np.clip(np.round(ps[:, 0, None] + d[None] * n[:, 0, None]).astype(int), 0, grad.shape[1] - 1)
        ys = np.clip(np.round(ps[:, 1, None] + d[None] * n[:, 1, None]).astype(int), 0, grad.shape[0] - 1)
        g = grad[ys, xs]                              # профили модуля градиента (M, 2*reach+1)
        j = np.argmax(g, axis=1)                      # индекс максимума перепада для каждой точки
        a = angle[ys[idx, j], xs[idx, j]]             # направление градиента в точке максимума
        aligned = np.abs(np.cos(a - np.arctan2(n[:, 1], n[:, 0]))) > 0.7
        ok |= (g[idx, j] > thr) & aligned             # логическое ИЛИ: яркость ИЛИ текстура
    return float(np.mean(ok))


def objectness(r: Region, feats, st: FrameStats, ring: int = 5,
               exclude: np.ndarray | None = None, overexposed: np.ndarray | None = None) -> dict:
    """Вычисляет словарь признаков «объектности» гипотезы r в её локальном окне.

    Параметры:
        r:           проверяемая область Region.
        feats:       объект PixelFeatures.
        st:          нормировочные статистики FrameStats.
        ring:        полуширина граничной полосы в пикселях (по умолчанию 5).
        exclude:     маска уже найденных фигур 1-го прохода (исключается из кольца фона outer).
        overexposed: бинарная маска исходно пересвеченных пикселей Y >= OVEREXPOSED_LEVEL.

    Возвращает:
        Словарь {'t_in', 't_out', 'contrast', 'edge', 'support', 'over_frac'}.
    """
    H, W = feats.grad.shape
    L = max(H, W)
    out_w = int(0.015 * L)                            # ширина внешнего кольца фона (~24 пкс при L=1600)
    # Шаг 1. Вырезаем локальное окно с запасом под внешнее кольцо фона.
    m, sl, _ = r.padded((H, W), ring + out_w + 4)
    hp, grad = feats.hp[sl], feats.grad[sl]
    # Шаг 2. Формируем три морфологические зоны: граница, внутренняя часть, внешнее кольцо.
    band = cv2.dilate(m, disk(ring)) - cv2.erode(m, disk(ring))
    inner = cv2.erode(m, disk(max(2, int(0.01 * L)))) # отступаем внутрь (~16 пкс), исключая сам край
    outer = cv2.dilate(m, disk(ring + out_w)) - cv2.dilate(m, disk(ring + 2))
    # Шаг 3. Во 2-м проходе убираем из кольца фона пиксели уже принятых соседних фигур,
    # чтобы гладкий пластик соседа не занижал оценку текстуры фона t_out.
    if exclude is not None:
        ex = exclude[sl] > 0
        if (outer.astype(bool) & ~ex).sum() > 0.2 * outer.sum():
            outer = (outer.astype(bool) & ~ex).astype(np.uint8)
    # Шаг 4. Считаем нормированные медианы ВЧ-энергии (медиана устойчива к линиям цифр внутри плитки).
    t_in = float(np.median(hp[inner > 0]) / st.hp_median) if inner.any() else 9.0
    t_out = float(np.median(hp[outer > 0]) / st.hp_median)
    E = float(np.percentile(grad[band > 0], 75) / max(st.grad_median, 1e-6))
    # Шаг 5. Двухканальная поддержка контура (яркость ИЛИ медианная текстура).
    sup = edge_support(m, edge_channels(feats, st, sl), reach=max(4, int(0.005 * L)))
    # Шаг 6. Доля исходно пересвеченных пикселей (защита от ложных «кругов» на месте блика).
    over_frac = float((overexposed[sl][m > 0] > 0).mean()) if overexposed is not None and m.any() else 0.0
    # Шаг 7. Регуляризованный текстурный контраст (TEXTURE_FLOOR = 0.1 исключает деление на 0).
    contrast = (t_out + C.TEXTURE_FLOOR) / (t_in + C.TEXTURE_FLOOR)
    return dict(t_in=t_in, t_out=t_out, contrast=contrast, edge=E, support=sup, over_frac=over_frac)


def passes_objectness(o: dict, elongation: float | None = None) -> bool:
    """Возвращает True, если гипотеза проходит текстурную ветку или ветку чёткого плоского контура."""
    if o["over_frac"] > C.OVEREXPOSED_FRAC_MAX:
        return False
    textured = (
        o["contrast"] >= C.TEXTURE_CONTRAST_MIN
        and o["t_in"] <= C.INNER_TEXTURE_MAX
        and o["support"] >= C.EDGE_SUPPORT_MIN
    )
    flat_sharp = (
        o["edge"] >= C.SHARP_EDGE_MIN
        and o["support"] >= C.SHARP_SUPPORT_MIN
        and o["t_in"] <= C.SHARP_INNER_TEXTURE_MAX
        and (elongation is None or elongation <= C.SHARP_ELONGATION_MAX)
    )
    return textured or flat_sharp


def refine(r: Region, feats) -> Region:
    """Уточняет контур области маркерной сегментацией по водоразделам (watershed).

    Водораздел запускается строго в узкой полосе шириной [-rad, +2*rad] вокруг текущей
    границы (~6..12 пкс), поэтому контур притягивается к точному гребню градиента
    и не может «провалиться» внутрь по линиям цифр или расползтись по фону.

    Параметры:
        r:     исходная область Region.
        feats: объект PixelFeatures (используется карта feats.grad).

    Возвращает:
        Уточнённый Region (с суффиксом '+ws') либо исходный r, если область схлопнулась (<50 %).
    """
    H, W = feats.grad.shape
    rad = max(3, int(0.004 * max(H, W)))              # полуширина неизвестной полосы (~6 пкс)
    m, sl, (x0, y0) = r.padded((H, W), 4 * rad)
    g = feats.grad[sl]
    # Шаг 1. Размечаем маркеры: 0 -- полоса поиска, 1 -- гарантированный фон, 2 -- гарантированный объект.
    mk = np.zeros(m.shape, np.int32)
    mk[cv2.dilate(m, disk(2 * rad)) == 0] = 1
    mk[cv2.erode(m, disk(rad)) > 0] = 2
    # Шаг 2. Нормируем рельеф градиента по 99.5-му процентилю в 8-битный 3-канальный BGR (требование OpenCV).
    g8 = np.clip(g / (np.percentile(feats.grad, 99.5) + 1e-9) * 255, 0, 255).astype(np.uint8)
    ws = cv2.watershed(cv2.cvtColor(g8, cv2.COLOR_GRAY2BGR), mk)
    # Шаг 3. Извлекаем уточнённую маску (метка 2), сглаживаем бахрому и заливаем дыры.
    out = fill_holes(cv2.morphologyEx((ws == 2).astype(np.uint8), cv2.MORPH_OPEN, disk(2)))
    if out.sum() < 0.5 * r.area:                      # защита от вырождения/схлопывания маски
        return r
    rr = Region.from_full(out, r.source + "+ws")
    rr.x += x0                                        # переводим смещение окна обратно в координаты кадра
    rr.y += y0
    return rr


def evaluate(r: Region, feats, st: FrameStats, exclude=None, overexposed=None) -> Region:
    """Пересчитывает и записывает в r.info геометрию ('shape') и объектность ('obj')."""
    r.info["shape"] = analyze(r.mask)
    r.info["obj"] = objectness(r, feats, st, exclude=exclude, overexposed=overexposed)
    return r


def select(regions: list, feats, accepted_before=(), exclude=None, overexposed=None):
    """Отбирает достоверные геометрические фигуры из списка кандидатов одного прохода.

    Параметры:
        regions:         список гипотез Region из hypotheses.generate() или hypotheses.residual().
        feats:           объект PixelFeatures текущего кадра.
        accepted_before: кортеж/список фигур 1-го прохода (участвуют в NMS во 2-м проходе).
        exclude:         маска фигур 1-го прохода (исключается из кольца фона outer).
        overexposed:     маска пересветов (Y >= 250) или None (в абляции без фильтра бликов).

    Возвращает:
        Кортеж (final, checked):
            final   -- список принятых и уточнённых областей Region;
            checked -- список всех проверенных гипотез с полем info['status'] (для графиков).
    """
    st = frame_stats(feats)
    checked = []

    # Этап 0. Первичная фильтрация по форме (быстро) и по объектности (только для прошедших форму).
    for r in regions:
        info = analyze(r.mask)
        r.info["shape"] = info
        if (info.solidity < C.SOLIDITY_MIN or info.elongation > C.ELONGATION_MAX
                or info.q < C.TEMPLATE_IOU_MIN or not info.consistent):
            r.info["status"] = "форма"
            checked.append(r)
            continue
        r.info["obj"] = objectness(r, feats, st, exclude=exclude, overexposed=overexposed)
        r.info["status"] = "ok" if passes_objectness(r.info["obj"], elongation=info.elongation) else "объектность"
        checked.append(r)
    valid = [r for r in checked if r.info["status"] == "ok"]

    # Этап 1. Удаление вложенных деталей (например, внутренних петель цифр «8» и «0»).
    # Маленькая гипотеза (<35 % площади охватывающей) с перекрытием >=80 % объявляется деталью.
    strong = list(valid)
    kept = []
    for r in valid:
        inner = any(o.area > r.area / C.INNER_DETAIL_MAX_FRAC and overlap(r, o) >= 0.8 * r.area for o in strong)
        if inner:
            r.info["status"] = "деталь внутри"
        else:
            kept.append(r)

    # Этап 2. Жадное подавление перекрытий (NMS): сортируем по убыванию IoU шаблона.
    # Если новая гипотеза пересекается с уже принятой более чем на 20 % площади меньшей -- отбрасываем.
    kept.sort(key=lambda r: -r.info["shape"].q)
    accepted = []
    for r in kept:
        if any(overlap(r, a) > C.NMS_OVERLAP * min(r.area, a.area) for a in list(accepted) + list(accepted_before)):
            r.info["status"] = "перекрытие"
            continue
        accepted.append(r)

    # Этап 3. Уточнение границ (до 3 шагов watershed), подгонка идеальной модели и финальный контроль.
    final = []
    for r in accepted:
        rr = r
        for _ in range(3):
            cand = evaluate(refine(rr, feats), feats, st, exclude, overexposed)
            if cand.info["shape"].q <= rr.info["shape"].q + 0.002 and rr is not r:
                break                                 # прирост IoU исчерпан -- останавливаемся
            if cand.info["shape"].q < r.info["shape"].q - 0.02:
                break                                 # watershed ухудшил форму >0.02 -- откатываемся
            rr = cand
        if rr is r:
            rr = evaluate(r, feats, st, exclude, overexposed)

        sh = rr.info["shape"]
        # Переводим вершины лучшего шаблона в глобальные координаты кадра и подгоняем к градиентам.
        model = sh.templates[sh.best] + [rr.x, rr.y]
        model = fitting.snap(model, feats.grad, feats.grad_angle)
        mp, mn = fitting.densify(model)
        # Проверяем, какая доля границы подогнанной модели лежит на перепаде (яркость ИЛИ текстура).
        msup = support_at(mp, mn, edge_channels(feats, st), reach=3)
        rr.info["model"] = model
        rr.info["model_support"] = msup

        # Повторно проверяем все критические критерии уже на уточнённой маске и подогнанной модели.
        if (sh.q < C.TEMPLATE_IOU_MIN or not sh.consistent
                or not passes_objectness(rr.info["obj"], elongation=sh.elongation)
                or msup < C.MODEL_SUPPORT_MIN):
            r.info["status"] = "финальная проверка"
            r.info["final_reject"] = dict(
                q=sh.q, consistent=sh.consistent, t_in=rr.info["obj"]["t_in"],
                over_frac=rr.info["obj"]["over_frac"], msup=msup,
            )
            continue
        rr.info["status"] = "принята"
        final.append(rr)
    return final, checked
