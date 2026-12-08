"""Ядро метода: аффинное отбеливание формы и спектр вращательной симметрии (АНСС).

1. Отбеливание (whitening): по центральным моментам 2-го порядка (ковариация C координат
   пикселей) строится матрица W = (l1*l2)^(1/4) * V * L^(-1/2) * V^T (det W = 1).
   Правильный n-угольник (n >= 3) и круг имеют изотропные моменты (C ~ I), поэтому W
   возвращает аффинно искажённую фигуру (наклон камеры) к правильной форме.

2. Спектр симметрии (harmonics): на сглаженной отбеленной маске берутся направление
   градиента theta и модуль w:
       Z_m = sum(w * exp(i * m * theta)) / sum(w),   S_m = |Z_m| in [0, 1].
   - Квадрат: нормали через 90 град -> 4*theta совпадают (S4 ~ 1); 6*90 = 540 = 180 (S6 ~ 0).
   - Шестиугольник: через 60 град -> S6 ~ 1; 4*60 = 240 (три вектора через 120, S4 ~ 0).
   - Круг: нормали равномерны -> S4 ~ S6 ~ 0.
   - Фаза arg(Z_m) / m задаёт угол ориентации нормали первой стороны.

3. Шаблоны: по найденному углу ставятся идеальный квадрат и шестиугольник той же площади
   (и круг), считается IoU с отбеленной маской.
"""
from dataclasses import dataclass, field

import cv2
import numpy as np

from . import config as C


@dataclass
class ShapeInfo:
    """Геометрический и спектральный паспорт одной области."""
    S: np.ndarray                     # модули гармоник |Z_1| .. |Z_12|
    Z: np.ndarray                     # комплексные гармоники Z_1 .. Z_12
    iou: dict                         # IoU отбеленной маски с кругом, квадратом и шестиугольником
    best: str                         # класс шаблона с наибольшим IoU
    q: float                          # значение max IoU
    elongation: float                 # исходная вытянутость sqrt(l1 / l2) до отбеливания
    solidity: float                   # выпуклость: площадь / площадь выпуклой оболочки
    radius_cv: float                  # коэффициент вариации радиуса отбеленного контура (std / mean)
    angle: dict = field(default_factory=dict)       # углы поворота шаблонов, рад
    templates: dict = field(default_factory=dict)   # вершины шаблонов в координатах исходной маски
    whitened: np.ndarray | None = None              # отбеленная бинарная маска (для иллюстраций)

    @property
    def consistent(self) -> bool:
        """Проверяет согласованность лучшего шаблона и спектра симметрии.

        Слипшаяся пара фигур иногда случайно даёт высокий IoU с шаблоном,
        но её спектр симметрии размыт и отсекается этой проверкой.
        """
        s4, s6 = self.S[3], self.S[5]                             # индексы 3 и 5 соответствуют m=4 и m=6
        if self.best == "square":
            return s4 >= C.SPECTRUM_MIN and s4 > s6
        if self.best == "hexagon":
            return s6 >= C.SPECTRUM_MIN and s6 > s4
        return max(s4, s6) < C.SPECTRUM_CIRCLE_MAX and self.radius_cv <= C.CIRCLE_RADIUS_CV_MAX


def whitening(mask: np.ndarray):
    """Вычисляет центр масс mu, матрицу отбеливания W (det=1) и вытянутость sqrt(l1/l2)."""
    ys, xs = np.nonzero(mask)                                     # координаты всех пикселей области
    P = np.stack([xs, ys], 1).astype(np.float64)                  # матрица (N, 2)
    mu = P.mean(0)                                                # центр масс (моменты 1-го порядка)
    cov = np.cov((P - mu).T)                                      # матрица ковариации 2x2 (моменты 2-го порядка)
    w, V = np.linalg.eigh(cov)                                    # собственные числа w[0] <= w[1] и векторы V
    w = np.maximum(w, 1e-6)                                       # защита от деления на ноль на тонкой линии
    s = (w[0] * w[1]) ** 0.25                                     # масштаб, сохраняющий det(W) = 1 (площадь)
    W = V @ np.diag(s / np.sqrt(w)) @ V.T                         # симметричное отбеливание C^(-1/2)
    return mu, W, float(np.sqrt(w[1] / w[0]))


def regular_polygon(n: int, area: float, rot: float) -> np.ndarray:
    """Вершины правильного n-угольника заданной площади; rot - угол нормали первой стороны."""
    apothem = np.sqrt(area / (n * np.tan(np.pi / n)))             # радиус вписанной окружности
    r_vertex = apothem / np.cos(np.pi / n)                        # радиус описанной окружности
    # Вершины смещены относительно нормалей сторон на половину центрального угла (pi / n)
    a = rot + np.pi / n + np.arange(n) * 2 * np.pi / n
    return np.stack([np.cos(a), np.sin(a)], 1) * r_vertex


def circle_polygon(area: float, n: int = 180) -> np.ndarray:
    """Аппроксимация круга заданной площади 180-угольником (шаг 2 град)."""
    r = np.sqrt(area / np.pi)
    a = np.arange(n) * 2 * np.pi / n
    return np.stack([np.cos(a), np.sin(a)], 1) * r


def harmonics(mask_f: np.ndarray, sigma: float, m_max: int = C.HARMONICS) -> np.ndarray:
    """Считает комплексные гармоники Фурье Z_1..Z_{m_max} по углам градиента границы.

    Сглаживание Гаусса перед Собелем обязательно: на неразмытой бинарной маске
    пиксельная «лесенка» даёт направления 0 и 90 град, создавая ложную S4 даже у круга.
    """
    sm = cv2.GaussianBlur(mask_f, (0, 0), sigma)                  # убираем дискретную «лесенку»
    gx = cv2.Sobel(sm, cv2.CV_32F, 1, 0, ksize=3)                 # горизонтальная производная
    gy = cv2.Sobel(sm, cv2.CV_32F, 0, 1, ksize=3)                 # вертикальная производная
    w = np.hypot(gx, gy).ravel()                                  # веса - модули градиента
    keep = w > 1e-3 * w.max()                                     # берём только полосу границы (экономим CPU)
    w = w[keep]
    th = np.arctan2(gy, gx).ravel()[keep]                         # углы нормалей к границе, рад
    m = np.arange(1, m_max + 1)[:, None]                          # порядки гармоник (1..12)
    return (w[None, :] * np.exp(1j * m * th[None, :])).sum(1) / (w.sum() + 1e-12)


def analyze(mask: np.ndarray, keep_whitened: bool = False, whiten: bool = True) -> ShapeInfo:
    """Полный анализ формы одной бинарной маски (в её локальных координатах).

    Параметр whiten=False используется только в стресс-тесте для абляции (показать роль C^(-1/2)).
    """
    mask = (mask > 0).astype(np.uint8)
    area = float(mask.sum())
    if area < 3:
        raise ValueError("маска слишком мала для анализа формы (меньше 3 пикселей)")
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnts:
        raise ValueError("у маски не найден внешний контур")
    cnt = max(cnts, key=cv2.contourArea)
    hull_area = cv2.contourArea(cv2.convexHull(cnt))
    solidity = cv2.contourArea(cnt) / max(hull_area, 1.0)         # мера выпуклости (1.0 - строго выпуклая)

    mu, W, elong = whitening(mask)
    if not whiten:                                                # режим сравнения без отбеливания
        W = np.eye(2)

    # Переносим отбеленную фигуру в центр квадратного холста с запасом 8 px по краям
    pts = cnt[:, 0, :].astype(np.float64)
    wp = (pts - mu) @ W.T                                         # преобразованные точки контура
    half = int(np.ceil(np.abs(wp).max())) + 8
    center = np.array([half, half], dtype=np.float64)
    M = np.hstack([W, (center - W @ mu)[:, None]])                # аффинная матрица 2x3 для warpAffine
    size = 2 * half
    warped = cv2.warpAffine(mask.astype(np.float32), M, (size, size), flags=cv2.INTER_LINEAR)
    wb = (warped > 0.5).astype(np.uint8)                          # бинаризация после интерполяции

    scale = np.sqrt(area / np.pi)                                 # эквивалентный радиус фигуры
    Z = harmonics(warped, sigma=max(1.5, scale / 40))             # адаптивное сглаживание под размер
    S = np.abs(Z)

    # Центр масс и разброс радиуса отбеленного контура (для круга radius_cv близок к 0)
    ys, xs = np.nonzero(wb)
    cw = np.array([xs.mean(), ys.mean()])
    wc, _ = cv2.findContours(wb, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    wpts = max(wc, key=cv2.contourArea)[:, 0, :].astype(np.float64)
    r = np.hypot(*(wpts - cw).T)
    radius_cv = float(r.std() / max(r.mean(), 1e-9))

    # Строим три идеальных шаблона той же площади, считаем IoU и возвращаем в исходные координаты
    Minv = np.linalg.inv(W)                                       # обратное аффинное преобразование
    iou, angle, templates = {}, {}, {}
    warea = float(wb.sum())
    for kind in C.CLASSES:
        if kind == "circle":
            poly = circle_polygon(warea)
            angle[kind] = 0.0
        else:
            n = 4 if kind == "square" else 6
            rot = float(np.angle(Z[n - 1]) / n)                   # фаза гармоники -> угол поворота
            poly = regular_polygon(n, warea, rot)
            angle[kind] = rot
        tm = np.zeros_like(wb)
        # shift=4 даёт субпиксельную точность 1/16 px при растеризации шаблона
        cv2.fillPoly(tm, [np.round((poly + cw) * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
        inter = float((tm & wb).sum())                            # площадь пересечения
        union = float((tm | wb).sum())                            # площадь объединения
        iou[kind] = inter / max(union, 1.0)
        # Обратный перенос вершин шаблона в систему координат исходной маски
        templates[kind] = (poly + cw - center) @ Minv.T + mu

    best = max(iou, key=iou.get)
    return ShapeInfo(
        S=S, Z=Z, iou=iou, best=best, q=iou[best],
        elongation=elong, solidity=solidity, radius_cv=radius_cv,
        angle=angle, templates=templates,
        whitened=wb if keep_whitened else None,
    )
