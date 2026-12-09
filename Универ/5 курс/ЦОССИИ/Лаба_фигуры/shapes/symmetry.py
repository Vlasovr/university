"""Математическое ядро метода: аффинно-нормированный спектр вращательной симметрии (АНСС).

Содержит три основных этапа анализа бинарной маски фигуры:
  1. Аффинное отбеливание (whitening): по матрице ковариации координат пикселей C = V * L * V^T
     строится симметричное преобразование W = (l1 * l2)^(1/4) * V * L^(-1/2) * V^T (det W = 1).
     У правильного n-угольника (n >= 3) и круга матрица моментов изотропна (C пропорциональна I),
     поэтому W возвращает аффинно сжатую наклоном камеры фигуру к правильной без изменения площади.
  2. Спектр вращательной симметрии (harmonics): на предварительно сглаженной отбеленной маске
     вычисляются комплексные коэффициенты Фурье по углам нормалей границы:
         Z_m = sum(w_k * exp(i * m * theta_k)) / sum(w_k),   S_m = |Z_m| in [0, 1].
     Теоретические значения:
       - квадрат:       нормали через 90 град -> S_4 = 1, S_6 = 0;
       - шестиугольник: нормали через 60 град -> S_4 = 0, S_6 = 1;
       - круг:          нормали равномерны    -> S_4 = 0, S_6 = 0.
     Фаза phi_m = arg(Z_m) / m задаёт ориентацию нормали первой стороны многоугольника.
  3. Сравнение с шаблонами (analyze): по фазам phi_4 и phi_6 строятся идеальные квадрат,
     шестиугольник и круг той же площади, вычисляется IoU, и вершины переносятся обратно
     в исходную систему координат матрицы W^(-1).
"""
from dataclasses import dataclass, field

import cv2
import numpy as np

from . import config as C


@dataclass
class ShapeInfo:
    """Геометрический и спектральный паспорт одной бинарной области.

    Поля:
        S:          массив (12,), float -- модули гармоник S_1..S_12 (S[3] = S_4, S[5] = S_6).
        Z:          массив (12,), complex -- комплексные гармоники Z_1..Z_12.
        iou:        словарь {'circle': float, 'square': float, 'hexagon': float} -- IoU шаблонов.
        best:       имя класса с максимальным значением IoU.
        q:          наибольшее значение IoU = iou[best].
        elongation: исходная вытянутость sqrt(l_max / l_min) до отбеливания.
        solidity:   коэффициент выпуклости: площадь контура / площадь его выпуклой оболочки.
        radius_cv:  коэффициент вариации радиуса отбеленного контура (std / mean).
        angle:      словарь найденных углов поворота шаблонов в радианах.
        templates:  словарь массивов вершин (n, 2) шаблонов в локальных координатах исходной маски.
        whitened:   отбеленная бинарная маска (заполняется только при keep_whitened=True).
    """
    S: np.ndarray
    Z: np.ndarray
    iou: dict
    best: str
    q: float
    elongation: float
    solidity: float
    radius_cv: float
    angle: dict = field(default_factory=dict)
    templates: dict = field(default_factory=dict)
    whitened: np.ndarray | None = None

    @property
    def consistent(self) -> bool:
        """Проверяет согласованность лучшего шаблона (IoU) со спектром симметрии (S_4, S_6).

        Слипшаяся пара фигур или случайное пятно иногда дают IoU >= 0.88 с одним из
        шаблонов, однако их спектр гармоник размыт и отсеивается данным условием:
          - квадрат:       S_4 >= 0.45 и S_4 > S_6;
          - шестиугольник: S_6 >= 0.45 и S_6 > S_4;
          - круг:          max(S_4, S_6) < 0.30 и radius_cv <= 0.06.
        """
        s4, s6 = self.S[3], self.S[5]                 # индексация с 0: m=4 -> [3], m=6 -> [5]
        if self.best == "square":
            return s4 >= C.SPECTRUM_MIN and s4 > s6
        if self.best == "hexagon":
            return s6 >= C.SPECTRUM_MIN and s6 > s4
        return max(s4, s6) < C.SPECTRUM_CIRCLE_MAX and self.radius_cv <= C.CIRCLE_RADIUS_CV_MAX


def whitening(mask: np.ndarray):
    """Вычисляет центр масс, матрицу отбеливания W (det W = 1) и вытянутость области.

    Параметры:
        mask: бинарная маска формы (h, w) с ненулевой площадью (>= 3 пикселей).

    Возвращает:
        Кортеж (mu, W, elongation):
            mu         -- центр масс (2,), float64, координаты [x, y];
            W          -- симметричная матрица отбеливания (2, 2), float64, det(W) = 1;
            elongation -- отношение полуосей эллипса инерции sqrt(l_1 / l_2) >= 1.
    """
    # Шаг 1. Собираем координаты всех единичных пикселей в матрицу P формы (N, 2).
    ys, xs = np.nonzero(mask)
    P = np.stack([xs, ys], 1).astype(np.float64)
    # Шаг 2. Вычисляем центр масс (моменты 1-го порядка) и матрицу ковариации 2x2 (моменты 2-го порядка).
    mu = P.mean(0)
    cov = np.cov((P - mu).T)
    # Шаг 3. Спектральное разложение симметричной матрицы C = V * diag(w) * V^T; w[0] <= w[1].
    w, V = np.linalg.eigh(cov)
    w = np.maximum(w, 1e-6)                           # защита от деления на ноль на вырожденной линии
    # Шаг 4. Нормирующий множитель (l1 * l2)^(1/4) обеспечивает det(W) = 1 (сохранение площади).
    s = (w[0] * w[1]) ** 0.25
    W = V @ np.diag(s / np.sqrt(w)) @ V.T
    return mu, W, float(np.sqrt(w[1] / w[0]))


def regular_polygon(n: int, area: float, rot: float) -> np.ndarray:
    """Строит вершины правильного n-угольника заданной площади с центром в (0, 0).

    Параметры:
        n:    число сторон (4 для квадрата, 6 для шестиугольника).
        area: требуемая площадь многоугольника в квадратных пикселях.
        rot:  угол нормали первой стороны (в радианах), полученный из arg(Z_n) / n.

    Возвращает:
        Массив вершин формы (n, 2), float64, в порядке обхода.
    """
    # Из формулы площади A = n * r_in^2 * tan(pi / n) выражаем апофему (вписанный радиус).
    apothem = np.sqrt(area / (n * np.tan(np.pi / n)))
    # Переходим к радиусу описанной окружности R = r_in / cos(pi / n).
    r_vertex = apothem / np.cos(np.pi / n)
    # Вершины смещены относительно нормалей сторон на половину центрального угла (pi / n).
    a = rot + np.pi / n + np.arange(n) * 2 * np.pi / n
    return np.stack([np.cos(a), np.sin(a)], 1) * r_vertex


def circle_polygon(area: float, n: int = 180) -> np.ndarray:
    """Аппроксимирует круг заданной площади правильным 180-угольником (шаг 2 град).

    Параметры:
        area: требуемая площадь круга, пкс^2.
        n:    число вершин аппроксимации (по умолчанию 180).

    Возвращает:
        Массив вершин формы (n, 2), float64, с центром в (0, 0).
    """
    r = np.sqrt(area / np.pi)
    a = np.arange(n) * 2 * np.pi / n
    return np.stack([np.cos(a), np.sin(a)], 1) * r


def harmonics(mask_f: np.ndarray, sigma: float, m_max: int = C.HARMONICS) -> np.ndarray:
    """Вычисляет комплексные гармоники Фурье Z_1..Z_{m_max} по углам градиента границы.

    Перед дифференцированием маска обязательно сглаживается фильтром Гаусса: на сырой
    бинарной маске дискретная пиксельная «лесенка» концентрирует градиенты у углов 0 и 90 град,
    создавая паразитную четвёртую гармонику S_4 даже у идеального круга.

    Параметры:
        mask_f: маска формы (size, size), float32 (значения в [0, 1]).
        sigma:  СКО предварительного сглаживания Гаусса, пкс.
        m_max:  максимальный порядок вычисляемой гармоники (по умолчанию 12).

    Возвращает:
        Одномерный комплексный массив Z формы (m_max,), |Z[m-1]| in [0, 1].
    """
    # Шаг 1. Сглаживаем границу Гауссом для подавления пиксельной «лесенки».
    sm = cv2.GaussianBlur(mask_f, (0, 0), sigma)
    # Шаг 2. Вычисляем производные Собеля 3x3 и модуль градиента (вес каждой точки).
    gx = cv2.Sobel(sm, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(sm, cv2.CV_32F, 0, 1, ksize=3)
    w = np.hypot(gx, gy).ravel()
    # Шаг 3. Оставляем только полосу границы (> 0.1 % от максимума), исключая нулевую середину и фон.
    keep = w > 1e-3 * w.max()
    w = w[keep]
    # Шаг 4. Вычисляем углы нормалей theta = atan2(gy, gx) и взвешенные суммы exp(i * m * theta).
    th = np.arctan2(gy, gx).ravel()[keep]
    m = np.arange(1, m_max + 1)[:, None]              # столбец порядков (12, 1) для векторизации
    return (w[None, :] * np.exp(1j * m * th[None, :])).sum(1) / (w.sum() + 1e-12)


def analyze(mask: np.ndarray, keep_whitened: bool = False, whiten: bool = True) -> ShapeInfo:
    """Выполняет полный геометрический и спектральный анализ одной бинарной маски.

    Параметры:
        mask:          локальная бинарная маска области формы (h, w).
        keep_whitened: сохранять ли отбеленную маску в ShapeInfo.whitened (для иллюстраций).
        whiten:        применять ли отбеливание W = C^(-1/2) (False -- только для абляции в стресс-тесте).

    Возвращает:
        Заполненный экземпляр ShapeInfo.

    Исключения:
        ValueError: если площадь маски меньше 3 пикселей или не найден внешний контур.
    """
    # Шаг 1. Приводим маску к бинарному виду uint8 и проверяем вырожденные случаи.
    mask = (mask > 0).astype(np.uint8)
    area = float(mask.sum())
    if area < 3:
        raise ValueError("маска слишком мала для анализа формы (меньше 3 пикселей)")
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnts:
        raise ValueError("у маски не найден внешний контур")

    # Шаг 2. Считаем коэффициент выпуклости (solidity = площадь контура / площадь выпуклой оболочки).
    cnt = max(cnts, key=cv2.contourArea)
    hull_area = cv2.contourArea(cv2.convexHull(cnt))
    solidity = cv2.contourArea(cnt) / max(hull_area, 1.0)

    # Шаг 3. Получаем матрицу аффинного отбеливания W и исходную вытянутость.
    mu, W, elong = whitening(mask)
    if not whiten:
        W = np.eye(2)                                 # режим сравнения без компенсации наклона

    # Шаг 4. Применяем аффинное преобразование и помещаем фигуру в центр квадратного холста (+8 пкс поля).
    pts = cnt[:, 0, :].astype(np.float64)
    wp = (pts - mu) @ W.T                             # образ контура после отбеливания
    half = int(np.ceil(np.abs(wp).max())) + 8
    center = np.array([half, half], dtype=np.float64)
    # Матрица 2x3 OpenCV: x' = W * (x - mu) + center = W * x + (center - W * mu).
    M = np.hstack([W, (center - W @ mu)[:, None]])
    size = 2 * half
    warped = cv2.warpAffine(mask.astype(np.float32), M, (size, size), flags=cv2.INTER_LINEAR)
    wb = (warped > 0.5).astype(np.uint8)              # бинарная версия отбеленной маски

    # Шаг 5. Вычисляем спектр вращательной симметрии Z_1..Z_12 с адаптивным сглаживанием.
    scale = np.sqrt(area / np.pi)                     # эквивалентный радиус фигуры R
    Z = harmonics(warped, sigma=max(1.5, scale / 40))
    S = np.abs(Z)

    # Шаг 6. Оцениваем коэффициент вариации радиуса отбеленного контура (для круга близок к 0).
    ys, xs = np.nonzero(wb)
    cw = np.array([xs.mean(), ys.mean()])             # уточнённый центр масс отбеленной маски
    wc, _ = cv2.findContours(wb, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    wpts = max(wc, key=cv2.contourArea)[:, 0, :].astype(np.float64)
    r = np.hypot(*(wpts - cw).T)                      # расстояния точек контура до центра cw
    radius_cv = float(r.std() / max(r.mean(), 1e-9))

    # Шаг 7. Генерируем три идеальных шаблона той же площади, считаем IoU и возвращаем вершины назад.
    Minv = np.linalg.inv(W)                           # обратная матрица для возврата в исходный кадр
    iou, angle, templates = {}, {}, {}
    warea = float(wb.sum())
    for kind in C.CLASSES:
        if kind == "circle":
            poly = circle_polygon(warea)
            angle[kind] = 0.0
        else:
            n = 4 if kind == "square" else 6
            rot = float(np.angle(Z[n - 1]) / n)       # ориентация первой стороны из фазы гармоники
            poly = regular_polygon(n, warea, rot)
            angle[kind] = rot
        tm = np.zeros_like(wb)
        # shift=4 масштабирует координаты в 2^4 = 16 раз (субпиксельная растеризация 1/16 пкс).
        cv2.fillPoly(tm, [np.round((poly + cw) * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
        inter = float((tm & wb).sum())                # площадь пересечения шаблона и маски
        union = float((tm | wb).sum())                # площадь объединения шаблона и маски
        iou[kind] = inter / max(union, 1.0)
        # Обратное преобразование вершин из холста отбеливания в координаты исходной вырезки.
        templates[kind] = (poly + cw - center) @ Minv.T + mu

    best = max(iou, key=iou.get)
    return ShapeInfo(
        S=S, Z=Z, iou=iou, best=best, q=iou[best],
        elongation=elong, solidity=solidity, radius_cv=radius_cv,
        angle=angle, templates=templates,
        whitened=wb if keep_whitened else None,
    )
