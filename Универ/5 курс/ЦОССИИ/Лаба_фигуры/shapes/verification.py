"""Проверка гипотез: геометрия, «объектность» без цвета, NMS и уточнение границ.

Критерии «объектности» (все без цвета):
  1. t_in <= INNER_TEXTURE_MAX - внутри фигуры поверхность глаже медианного фона.
  2. contrast >= TEXTURE_CONTRAST_MIN - окружение не глаже внутренней области.
  3. support >= EDGE_SUPPORT_MIN - контур лежит на направленном перепаде яркости ИЛИ
     медианной текстуры («гладко | зернисто»).
  4. over_frac <= OVEREXPOSED_FRAC_MAX - отбрасывает круглые блики вспышки на фоне,
     которые после cv2.inpaint выглядят гладкими и имитируют «круг».

После отбора: удаление вложенных деталей (петли «8», кольцо «0»), подавление перекрытий
(NMS по IoU), итеративный маркерный watershed в узкой полосе и подгонка деформируемого шаблона.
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
    """Робастные нормировочные статистики по всему кадру (медианы и 80-е процентили)."""
    grad_median: float   # медиана модуля градиента яркости
    grad_thr: float      # 80-й процентиль градиента яркости (порог «сильного» перепада)
    tex_thr: float       # 80-й процентиль градиента медианной текстуры
    hp_median: float     # медиана высокочастотной энергии hp


def frame_stats(feats) -> FrameStats:
    """Вычисляет адаптивные пороги и нормировки для текущего кадра."""
    return FrameStats(
        grad_median=float(np.median(feats.grad)),
        grad_thr=float(np.percentile(feats.grad, 80)),
        tex_thr=float(np.percentile(feats.tex_grad, 80)),
        hp_median=float(np.median(feats.hp)) + 1e-6,              # +1e-6 против деления на ноль
    )


def edge_channels(feats, st: FrameStats, sl=None) -> list:
    """Возвращает два канала границ: (модуль, угол, порог) для яркости и для текстуры."""
    sl = sl if sl is not None else (slice(None), slice(None))
    return [
        (feats.grad[sl], feats.grad_angle[sl], st.grad_thr),
        (feats.tex_grad[sl], feats.tex_angle[sl], st.tex_thr),
    ]


def edge_support(mask: np.ndarray, channels: list, reach: int = 4) -> float:
    """Доля точек внешнего контура маски, поддержанных перепадом в пределах +-reach px по нормали."""
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnts:
        return 0.0
    p = max(cnts, key=cv2.contourArea)[:, 0, :].astype(np.float64)
    if len(p) < 20:
        return 0.0
    # Сглаживаем цепочку точек контура 1D-ядром Гаусса с циклическим замыканием,
    # чтобы производная касательной не дрожала от дискретной сетки
    k = np.exp(-0.5 * (np.arange(-6, 7) / 3.0) ** 2)
    k /= k.sum()
    ps = np.stack([np.convolve(np.r_[p[-6:, i], p[:, i], p[:6, i]], k, "valid") for i in range(2)], 1)
    t = np.roll(ps, -2, 0) - np.roll(ps, 2, 0)                    # центральная разность -> касательная
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    n = np.stack([-t[:, 1], t[:, 0]], 1)                          # поворот касательной на 90 град -> нормаль
    return support_at(ps[::2], n[::2], channels, reach)           # шаг 2 px ускоряет вдвое без потери точности


def support_at(ps: np.ndarray, n: np.ndarray, channels: list, reach: int) -> float:
    """Доля заданных точек ps с нормалями n, где хотя бы в одном канале есть сильный сонаправленный перепад."""
    d = np.arange(-reach, reach + 1)                              # смещения вдоль нормали: -reach..+reach px
    ok = np.zeros(len(ps), bool)                                  # флаг поддержки для каждой точки
    idx = np.arange(len(ps))
    for grad, angle, thr in channels:
        # Координаты отрезков поиска по нормали, обрезанные по границам массива
        xs = np.clip(np.round(ps[:, 0, None] + d[None] * n[:, 0, None]).astype(int), 0, grad.shape[1] - 1)
        ys = np.clip(np.round(ps[:, 1, None] + d[None] * n[:, 1, None]).astype(int), 0, grad.shape[0] - 1)
        g = grad[ys, xs]                                          # значения градиента вдоль нормалей
        j = np.argmax(g, axis=1)                                  # позиция максимума перепада
        a = angle[ys[idx, j], xs[idx, j]]                         # угол градиента в точке максимума
        # |cos(delta)| > 0.7 соответствует отклонению направления не более ~45 град
        aligned = np.abs(np.cos(a - np.arctan2(n[:, 1], n[:, 0]))) > 0.7
        ok |= (g[idx, j] > thr) & aligned                         # логическое ИЛИ по каналам яркости и текстуры
    return float(np.mean(ok))


def objectness(r: Region, feats, st: FrameStats, ring: int = 5,
               exclude: np.ndarray | None = None, overexposed: np.ndarray | None = None) -> dict:
    """Вычисляет признаки «объектности» гипотезы r в её локальной окрестности."""
    H, W = feats.grad.shape
    L = max(H, W)
    out_w = int(0.015 * L)                                        # ширина внешнего кольца фона (~24 px)
    m, sl, _ = r.padded((H, W), ring + out_w + 4)                 # локальное окно с полями
    hp, grad = feats.hp[sl], feats.grad[sl]
    band = cv2.dilate(m, disk(ring)) - cv2.erode(m, disk(ring))   # полоса вдоль границы
    inner = cv2.erode(m, disk(max(2, int(0.01 * L))))             # внутренняя часть без краевого перехода
    outer = cv2.dilate(m, disk(ring + out_w)) - cv2.dilate(m, disk(ring + 2))  # внешнее кольцо фона
    if exclude is not None:
        # Во втором проходе уже найденные соседние фигуры - не фон: исключаем их из outer
        ex = exclude[sl] > 0
        if (outer.astype(bool) & ~ex).sum() > 0.2 * outer.sum():
            outer = (outer.astype(bool) & ~ex).astype(np.uint8)
    # Медиана по области устойчива к тонким линиям цифр внутри плитки
    t_in = float(np.median(hp[inner > 0]) / st.hp_median) if inner.any() else 9.0
    t_out = float(np.median(hp[outer > 0]) / st.hp_median)
    E = float(np.percentile(grad[band > 0], 75) / max(st.grad_median, 1e-6))
    sup = edge_support(m, edge_channels(feats, st, sl), reach=max(4, int(0.005 * L)))
    # Доля исходно пересвеченных пикселей (отсекает гладко залитые inpaint-ом блики на фоне)
    over_frac = float((overexposed[sl][m > 0] > 0).mean()) if overexposed is not None and m.any() else 0.0
    contrast = (t_out + C.TEXTURE_FLOOR) / (t_in + C.TEXTURE_FLOOR)
    return dict(t_in=t_in, t_out=t_out, contrast=contrast, edge=E, support=sup, over_frac=over_frac)


def passes_objectness(o: dict) -> bool:
    """Проверяет, удовлетворяет ли гипотеза всем четырём порогам объектности."""
    return (
        o["contrast"] >= C.TEXTURE_CONTRAST_MIN
        and o["t_in"] <= C.INNER_TEXTURE_MAX
        and o["support"] >= C.EDGE_SUPPORT_MIN
        and o["over_frac"] <= C.OVEREXPOSED_FRAC_MAX
    )


def refine(r: Region, feats) -> Region:
    """Уточняет контур гипотезы маркерным watershed (лекции 5, 7) в узкой полосе градиента.

    Ограничение полосой +-2*rad не даёт водоразделу уйти внутрь по линиям цифр или наружу по фону.
    """
    H, W = feats.grad.shape
    rad = max(3, int(0.004 * max(H, W)))                          # полуширина полосы (~6 px)
    m, sl, (x0, y0) = r.padded((H, W), 4 * rad)
    g = feats.grad[sl]
    mk = np.zeros(m.shape, np.int32)                              # 0 - неизвестная зона (полоса границы)
    mk[cv2.dilate(m, disk(2 * rad)) == 0] = 1                     # маркер 1: гарантированный фон
    mk[cv2.erode(m, disk(rad)) > 0] = 2                           # маркер 2: гарантированный объект
    # cv2.watershed требует 3-канальное 8-битное изображение рельефа
    g8 = np.clip(g / (np.percentile(feats.grad, 99.5) + 1e-9) * 255, 0, 255).astype(np.uint8)
    ws = cv2.watershed(cv2.cvtColor(g8, cv2.COLOR_GRAY2BGR), mk)
    out = fill_holes(cv2.morphologyEx((ws == 2).astype(np.uint8), cv2.MORPH_OPEN, disk(2)))
    if out.sum() < 0.5 * r.area:                                  # защита от схлопывания области
        return r
    rr = Region.from_full(out, r.source + "+ws")
    rr.x += x0                                                    # перевод смещения в координаты кадра
    rr.y += y0
    return rr


def evaluate(r: Region, feats, st: FrameStats, exclude=None, overexposed=None) -> Region:
    """Пересчитывает геометрию и объектность области и сохраняет их в r.info."""
    r.info["shape"] = analyze(r.mask)
    r.info["obj"] = objectness(r, feats, st, exclude=exclude, overexposed=overexposed)
    return r


def select(regions: list, feats, accepted_before=(), exclude=None, overexposed=None):
    """Отбирает достоверные фигуры из списка гипотез.

    Возвращает кортеж (final_figures, all_checked_hypotheses).
    accepted_before - фигуры 1-го прохода (исключают перекрытие во 2-м проходе),
    exclude - их маска (не считается фоном при расчёте текстурного контраста),
    overexposed - маска насыщенных пикселей Y >= OVEREXPOSED_LEVEL.
    """
    st = frame_stats(feats)
    checked = []
    # Этап 0: фильтрация по форме (выпуклость, вытянутость, IoU, согласованность спектра) и объектности
    for r in regions:
        info = analyze(r.mask)
        r.info["shape"] = info
        if (info.solidity < C.SOLIDITY_MIN or info.elongation > C.ELONGATION_MAX
                or info.q < C.TEMPLATE_IOU_MIN or not info.consistent):
            r.info["status"] = "форма"
            checked.append(r)
            continue
        r.info["obj"] = objectness(r, feats, st, exclude=exclude, overexposed=overexposed)
        r.info["status"] = "ok" if passes_objectness(r.info["obj"]) else "объектность"
        checked.append(r)
    valid = [r for r in checked if r.info["status"] == "ok"]

    # Этап 1: удаление вложенных деталей (петли цифры «8», кольцо «0»)
    # Если гипотеза на >=80 % лежит внутри заметно большей валидной гипотезы, это деталь
    strong = list(valid)
    kept = []
    for r in valid:
        inner = any(o.area > r.area / C.INNER_DETAIL_MAX_FRAC and overlap(r, o) >= 0.8 * r.area for o in strong)
        if inner:
            r.info["status"] = "деталь внутри"
        else:
            kept.append(r)

    # Этап 2: жадное подавление перекрытий (NMS) - побеждает гипотеза с наибольшим IoU к шаблону
    kept.sort(key=lambda r: -r.info["shape"].q)
    accepted = []
    for r in kept:
        if any(overlap(r, a) > C.NMS_OVERLAP * min(r.area, a.area) for a in list(accepted) + list(accepted_before)):
            r.info["status"] = "перекрытие"
            continue
        accepted.append(r)

    # Этап 3: уточнение границы (до 3 шагов watershed), подгонка идеальной модели и финальная проверка
    final = []
    for r in accepted:
        rr = r
        for _ in range(3):
            cand = evaluate(refine(rr, feats), feats, st, exclude, overexposed)
            if cand.info["shape"].q <= rr.info["shape"].q + 0.002 and rr is not r:
                break                                             # рост IoU остановился
            if cand.info["shape"].q < r.info["shape"].q - 0.02:
                break                                             # watershed ухудшил форму - откатываемся
            rr = cand
        if rr is r:
            rr = evaluate(r, feats, st, exclude, overexposed)
        sh = rr.info["shape"]
        # Подгоняем идеальный шаблон (деформируемый шаблон) к перепадам яркости
        model = sh.templates[sh.best] + [rr.x, rr.y]
        model = fitting.snap(model, feats.grad, feats.grad_angle)
        mp, mn = fitting.densify(model)
        msup = support_at(mp, mn, edge_channels(feats, st), reach=3)  # поддержка модели в 2 каналах
        rr.info["model"] = model
        rr.info["model_support"] = msup
        if (sh.q < C.TEMPLATE_IOU_MIN or not sh.consistent
                or rr.info["obj"]["t_in"] > C.INNER_TEXTURE_MAX
                or rr.info["obj"]["over_frac"] > C.OVEREXPOSED_FRAC_MAX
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
