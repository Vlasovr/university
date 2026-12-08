"""Подгонка идеальной модели фигуры к перепадам яркости (деформируемый шаблон).

Маска сегментации может иметь локальные сколы из-за узора, цифр, бликов или перекрытия
с соседней плиткой. Функция snap() берёт вершины идеального шаблона (полученного из
отбеливания и фазы гармоники) и оптимизирует 4 параметра (dx, dy, масштаб, поворот),
чтобы граница модели максимально совпала с направленными перепадами яркости:

    J(dx, dy, s, phi) = mean_k( |grad I(p_k)| * |cos(angle(grad I(p_k)) - angle(n_k))| )

Оптимизация выполняется покоординатным спуском (pattern search) с половинным делением шага.
"""
import cv2
import numpy as np


def densify(poly: np.ndarray, closed_step: float = 2.0):
    """Разбивает стороны замкнутого многоугольника на точки с шагом ~closed_step px.

    Возвращает кортеж (pts, normals) формы (N, 2), где normals - единичные нормали к сторонам.
    """
    pts, nrm = [], []
    n = len(poly)
    # Знак удвоенной ориентированной площади (формула шнурования Гаусса) задаёт направление обхода
    area2 = np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1])
    sign = 1.0 if area2 > 0 else -1.0
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]                         # текущее ребро a -> b
        d = b - a
        L = np.hypot(*d)                                          # длина ребра
        k = max(2, int(L / closed_step))                          # число контрольных точек на ребре
        t = (np.arange(k) + 0.5) / k                              # центры равных отрезков (углы не дублируются)
        pts.append(a + t[:, None] * d)
        nv = sign * np.array([d[1], -d[0]]) / (L + 1e-9)          # единичная нормаль к ребру
        nrm.append(np.repeat(nv[None], k, 0))
    return np.vstack(pts), np.vstack(nrm)


def _transform(poly: np.ndarray, c: np.ndarray, dx: float, dy: float, ls: float, phi: float) -> np.ndarray:
    """Применяет поворот на phi, масштабирование на exp(ls) вокруг центра c и сдвиг (dx, dy)."""
    R = np.array([[np.cos(phi), -np.sin(phi)], [np.sin(phi), np.cos(phi)]])
    return (poly - c) @ R.T * np.exp(ls) + c + [dx, dy]


def _score(poly: np.ndarray, gmag: np.ndarray, gang: np.ndarray) -> float:
    """Целевая функция J: средний направленный градиент вдоль границы многоугольника."""
    p, n = densify(poly)
    xs = np.clip(np.round(p[:, 0]).astype(int), 0, gmag.shape[1] - 1)
    ys = np.clip(np.round(p[:, 1]).astype(int), 0, gmag.shape[0] - 1)
    # |cos| максимален (=1), когда градиент перпендикулярен ребру (не зависит от знака контраста)
    cosv = np.abs(np.cos(gang[ys, xs] - np.arctan2(n[:, 1], n[:, 0])))
    return float(np.mean(gmag[ys, xs] * cosv))


def snap(poly: np.ndarray, grad: np.ndarray, angle: np.ndarray, rounds: int = 40) -> np.ndarray:
    """Подгоняет вершины модели poly (в координатах кадра) к полю градиентов (grad, angle)."""
    # Умеренно размываем модуль градиента, чтобы расширить «бассейн притяжения» ребра
    gs = cv2.GaussianBlur(grad, (0, 0), 2.0)
    c = poly.mean(0)                                              # опорный центр преобразования
    size = np.sqrt(abs(cv2.contourArea(poly.astype(np.float32)))) # характерный линейный размер фигуры
    x = np.zeros(4)                                               # вектор параметров [dx, dy, log_scale, phi]
    steps = np.array([0.03 * size, 0.03 * size, 0.03, 0.03])      # начальные шаги поиска
    best = _score(poly, gs, angle)
    for _ in range(rounds):
        improved = False
        for i in range(4):                                        # пробуем сдвиг по каждой координате
            for sgn in (1, -1):                                   # в плюс и в минус
                y = x.copy()
                y[i] += sgn * steps[i]
                v = _score(_transform(poly, c, *y), gs, angle)
                if v > best:
                    best, x, improved = v, y, True                # принимаем первое улучшение
                    break
        if not improved:                                          # ни один шаг не помог - дробим сетку вдвое
            steps /= 2
            if steps[0] < 0.25:                                   # достигли субпиксельной точности 0.25 px
                break
    return _transform(poly, c, *x)
