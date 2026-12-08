"""Компактное представление области-гипотезы (Region).

Хранить сотни полноразмерных масок 1600x720 дорого по памяти и медленно при побитовых
операциях. Region хранит только вырезку маски по ограничивающему прямоугольнику (bbox)
и смещение (x, y) её верхнего левого угла в рабочем кадре.
"""
from dataclasses import dataclass, field

import cv2
import numpy as np


@dataclass
class Region:
    """Одна связная область-кандидат с метаданными проверки."""
    x: int                    # координата X левого края вырезки в кадре
    y: int                    # координата Y верхнего края вырезки в кадре
    mask: np.ndarray          # бинарная маска uint8 (0/1) размера (h, w)
    source: str = ""          # строка происхождения (признаки, K, кластер, морфология)
    info: dict = field(default_factory=dict)  # сюда записываются форма, объектность, модель, статус

    @property
    def area(self) -> int:
        """Площадь области в пикселях."""
        return int(self.mask.sum())

    @property
    def bbox(self):
        """Ограничивающий прямоугольник (x, y, width, height) в координатах кадра."""
        h, w = self.mask.shape
        return self.x, self.y, w, h

    def padded(self, frame_shape, margin: int):
        """Возвращает маску с отступом margin px (обрезанным по границам кадра).

        Нужно для морфологии и расчёта внешнего кольца фона без выделения всей матрицы кадра.
        Возвращает кортеж (mask_padded, (slice_y, slice_x), (x0, y0)).
        """
        H, W = frame_shape
        x0, y0 = max(self.x - margin, 0), max(self.y - margin, 0)
        h, w = self.mask.shape
        x1, y1 = min(self.x + w + margin, W), min(self.y + h + margin, H)
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        m[self.y - y0:self.y - y0 + h, self.x - x0:self.x - x0 + w] = self.mask
        return m, (slice(y0, y1), slice(x0, x1)), (x0, y0)

    def full(self, frame_shape) -> np.ndarray:
        """Разворачивает вырезку в полноразмерную бинарную маску размера frame_shape."""
        m = np.zeros(frame_shape, np.uint8)
        h, w = self.mask.shape
        m[self.y:self.y + h, self.x:self.x + w] = self.mask
        return m

    def contour(self) -> np.ndarray:
        """Внешний контур наибольшей компоненты в координатах рабочего кадра."""
        cnts, _ = cv2.findContours(self.mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not cnts:
            return np.empty((0, 1, 2), dtype=np.int32)
        c = max(cnts, key=cv2.contourArea)                        # берём главный внешний контур
        return c + np.array([[[self.x, self.y]]])                 # сдвигаем из локальных координат в кадр

    def centroid(self):
        """Центр масс (cx, cy) маски в координатах рабочего кадра."""
        ys, xs = np.nonzero(self.mask)
        return float(xs.mean() + self.x), float(ys.mean() + self.y)

    @staticmethod
    def from_full(mask: np.ndarray, source: str = "") -> "Region":
        """Создаёт компактный Region из полноразмерной (или расширенной) маски."""
        ys, xs = np.nonzero(mask)
        if len(xs) == 0:
            raise ValueError("нельзя создать Region из пустой маски")
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        return Region(int(x0), int(y0), mask[y0:y1, x0:x1].astype(np.uint8).copy(), source)


def overlap(a: Region, b: Region) -> int:
    """Точное число общих пикселей двух областей (считается только на пересечении bbox)."""
    ax, ay, aw, ah = a.bbox
    bx, by, bw, bh = b.bbox
    x0, y0 = max(ax, bx), max(ay, by)                             # левый верх пересечения
    x1, y1 = min(ax + aw, bx + bw), min(ay + ah, by + bh)         # правый низ пересечения
    if x1 <= x0 or y1 <= y0:                                      # прямоугольники не пересекаются
        return 0
    ma = a.mask[y0 - ay:y1 - ay, x0 - ax:x1 - ax]                 # срез маски A на области пересечения
    mb = b.mask[y0 - by:y1 - by, x0 - bx:x1 - bx]                 # срез маски B на области пересечения
    return int((ma & mb).sum())
