"""Компактное представление области-кандидата (Region) в координатах ограничивающего прямоугольника.

На одном кадре генерируется 400-800 гипотез. Хранение полноразмерных масок 1600x720
для каждой гипотезы требовало бы сотни мегабайт и замедляло морфологию и NMS.
Класс Region хранит только вырезку бинарной маски по её bbox и смещение (x, y)
верхнего левого угла в рабочем кадре.
"""
from dataclasses import dataclass, field

import cv2
import numpy as np


@dataclass
class Region:
    """Связная бинарная область-гипотеза и словарь результатов её проверки.

    Поля:
        x:      координата X (столбец) левого края маски в рабочем кадре, пкс.
        y:      координата Y (строка) верхнего края маски в рабочем кадре, пкс.
        mask:   локальная бинарная маска формы (h, w), dtype uint8 (значения 0 или 1).
        source: текстовая метка происхождения (набор признаков, K, кластер, морфология).
        info:   словарь метаданных, заполняемый на этапах отбора:
                'shape' (ShapeInfo), 'obj' (dict), 'status' (str),
                'model' (вершины шаблона), 'model_support' (float), 'pass' (1 или 2).
    """
    x: int
    y: int
    mask: np.ndarray
    source: str = ""
    info: dict = field(default_factory=dict)

    @property
    def area(self) -> int:
        """Возвращает площадь области (число ненулевых пикселей маски), пкс."""
        return int(self.mask.sum())

    @property
    def bbox(self):
        """Возвращает ограничивающий прямоугольник (x, y, width, height) в кадре."""
        h, w = self.mask.shape
        return self.x, self.y, w, h

    def padded(self, frame_shape, margin: int):
        """Вырезает локальную маску, дополненную нулевыми полями шириной margin пкс.

        Поля автоматически обрезаются по границам рабочего кадра frame_shape.
        Используется для морфологии, расчёта внешнего кольца фона и watershed
        без выделения матрицы на весь кадр.

        Параметры:
            frame_shape: кортеж (H, W) размеров рабочего кадра.
            margin:      требуемый отступ вокруг bbox в пикселях.

        Возвращает:
            Кортеж (mask_padded, (slice_y, slice_x), (x0, y0)):
                mask_padded        -- расширенная бинарная маска (y1-y0, x1-x0), uint8;
                (slice_y, slice_x) -- срезы для индексации карт признаков того же окна;
                (x0, y0)           -- глобальные координаты верхнего левого угла окна.
        """
        H, W = frame_shape
        # Ограничиваем расширенный прямоугольник границами кадра [0, W] x [0, H].
        x0, y0 = max(self.x - margin, 0), max(self.y - margin, 0)
        h, w = self.mask.shape
        x1, y1 = min(self.x + w + margin, W), min(self.y + h + margin, H)
        # Создаём нулевое окно и копируем внутрь исходную вырезку со смещением (x - x0, y - y0).
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        m[self.y - y0:self.y - y0 + h, self.x - x0:self.x - x0 + w] = self.mask
        return m, (slice(y0, y1), slice(x0, x1)), (x0, y0)

    def full(self, frame_shape) -> np.ndarray:
        """Разворачивает локальную вырезку в полноразмерную бинарную маску (H, W).

        Параметры:
            frame_shape: кортеж (H, W) размеров рабочего кадра.

        Возвращает:
            Матрица uint8 (0 или 1) формы frame_shape.
        """
        m = np.zeros(frame_shape, np.uint8)
        h, w = self.mask.shape
        m[self.y:self.y + h, self.x:self.x + w] = self.mask
        return m

    def contour(self) -> np.ndarray:
        """Возвращает внешний контур наибольшей компоненты в глобальных координатах кадра.

        Возвращает:
            Массив OpenCV формы (N, 1, 2), dtype int32; для пустой маски -- (0, 1, 2).
        """
        # CHAIN_APPROX_NONE сохраняет каждую граничную точку без упрощения отрезками.
        cnts, _ = cv2.findContours(self.mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not cnts:
            return np.empty((0, 1, 2), dtype=np.int32)
        c = max(cnts, key=cv2.contourArea)            # выбираем главный внешний контур
        return c + np.array([[[self.x, self.y]]])     # переводим из локальных координат в глобальные

    def centroid(self):
        """Вычисляет центр масс (cx, cy) маски в глобальных координатах рабочего кадра."""
        ys, xs = np.nonzero(self.mask)
        return float(xs.mean() + self.x), float(ys.mean() + self.y)

    @staticmethod
    def from_full(mask: np.ndarray, source: str = "") -> "Region":
        """Упаковывает полноразмерную или оконную бинарную маску в компактный Region.

        Параметры:
            mask:   двумерная маска (ненулевые пиксели считаются объектом).
            source: строка происхождения гипотезы.

        Возвращает:
            Экземпляр Region, плотно обрезанный по крайним единичным пикселям.

        Исключения:
            ValueError: если в маске нет ни одного ненулевого пикселя.
        """
        ys, xs = np.nonzero(mask)
        if len(xs) == 0:
            raise ValueError("нельзя создать Region из пустой маски")
        # +1 к верхним границам нужен, так как в Python правый край среза не включается.
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        return Region(int(x0), int(y0), mask[y0:y1, x0:x1].astype(np.uint8).copy(), source)


def overlap(a: Region, b: Region) -> int:
    """Вычисляет точное число общих единичных пикселей двух областей a и b.

    Побитовое И выполняется только на прямоугольнике пересечения их bbox,
    что ускоряет этап NMS и удаление вложенных деталей на порядки.

    Параметры:
        a: первая область Region.
        b: вторая область Region.

    Возвращает:
        Площадь пересечения в пикселях (int >= 0).
    """
    ax, ay, aw, ah = a.bbox
    bx, by, bw, bh = b.bbox
    # Шаг 1. Находим границы прямоугольника пересечения в глобальных координатах.
    x0, y0 = max(ax, bx), max(ay, by)
    x1, y1 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    # Шаг 2. Быстрый выход, если ограничивающие прямоугольники не пересекаются.
    if x1 <= x0 or y1 <= y0:
        return 0
    # Шаг 3. Берём соответствующие локальные срезы обеих масок и считаем побитовое И.
    ma = a.mask[y0 - ay:y1 - ay, x0 - ax:x1 - ax]
    mb = b.mask[y0 - by:y1 - by, x0 - bx:x1 - bx]
    return int((ma & mb).sum())
