"""Вычисление попиксельных признаков без использования цвета.

На деревянном фоне яркость плиток и стола почти совпадает (медианы ~114 и ~122),
поэтому разделение строится на текстуре: гладкий пластик против зернистого дерева,
клеток тетради и камуфляжа. Дополнительно вычисляются два канала границ:
градиент яркости и градиент медианной текстуры («гладко | зернисто»).
"""
from dataclasses import dataclass

import cv2
import numpy as np

from . import config as C


@dataclass
class PixelFeatures:
    """Набор карт признаков и градиентов для одного кадра."""
    stack: np.ndarray        # H x W x 4: стандартизованные признаки для k-средних
    hp: np.ndarray           # |Y - Gauss(Y)| - исходная высокочастотная энергия
    grad: np.ndarray         # модуль градиента яркости (канал границ №1)
    grad_angle: np.ndarray   # направление градиента яркости, рад (-pi..pi)
    tex_grad: np.ndarray     # модуль градиента медианной текстуры (канал границ №2)
    tex_angle: np.ndarray    # направление градиента медианной текстуры, рад
    tex_med: np.ndarray      # медианная текстура 15x15 (без тонких линий цифр)
    names: tuple             # человекочитаемые подписи каналов стека


def local_std(img: np.ndarray, win: int) -> np.ndarray:
    """Локальное СКО в окне win x win через быструю формулу sqrt(E[X^2] - E[X]^2)."""
    m = cv2.blur(img, (win, win))                                 # локальное среднее E[X]
    m2 = cv2.blur(img * img, (win, win))                          # локальное среднее квадрата E[X^2]
    return np.sqrt(np.maximum(m2 - m * m, 0))                     # maximum защищает от -1e-6 из-за округления


def compute(luma: np.ndarray, flat: np.ndarray) -> PixelFeatures:
    """Строит стек признаков для k-средних и оба канала границ."""
    # Высокочастотная составляющая (разность с размытой копией): выделяет зерно и контуры
    hp = np.abs(luma - cv2.GaussianBlur(luma, (0, 0), C.HP_SIGMA))
    tex_fine = cv2.GaussianBlur(hp, (0, 0), C.TEX_BLUR_SIGMA)     # канал 0: сглаженная энергия ВЧ
    tex_std = local_std(luma, C.STD_WINDOW)                       # канал 1: локальное СКО яркости

    # Канал 3: медианная текстура в окне 15x15.
    # Тонкая линия (контур цифры или узор) занимает меньше половины окна и гасится медианой,
    # а зернистость дерева покрывает окно целиком и остаётся высокой.
    hp8 = np.clip(hp * 20, 0, 255).astype(np.uint8)               # масштабируем в uint8 с шагом 0.05
    tex_med = cv2.medianBlur(hp8, C.MEDIAN_WINDOW).astype(np.float32) / 20

    # Логарифм сжимает длинный хвост выбросов текстуры; +0.05 исключает log(0)
    raw = [np.log(tex_fine + 0.05), np.log(tex_std + 0.05), flat, np.log(tex_med + 0.05)]
    # Z-нормировка (нулевое среднее, единичное СКО) уравнивает веса признаков в k-means
    stack = np.stack([(x - x.mean()) / (x.std() + 1e-9) for x in raw], -1).astype(np.float32)

    # Канал границ №1: оператор Собеля 3x3 по умеренно сглаженной яркости
    gb = cv2.GaussianBlur(luma, (0, 0), 1.5)
    gx = cv2.Sobel(gb, cv2.CV_32F, 1, 0, ksize=3)                 # производная по X
    gy = cv2.Sobel(gb, cv2.CV_32F, 0, 1, ksize=3)                 # производная по Y

    # Канал границ №2: оператор Собеля по логарифму медианной текстуры.
    # На освещённой стороне плитки тень отсутствует и яркость сливается с деревом,
    # но переход «гладкий пластик | зернистое дерево» виден вдоль всего периметра.
    lt = cv2.GaussianBlur(np.log(tex_med + 0.05), (0, 0), 1.5)
    tx = cv2.Sobel(lt, cv2.CV_32F, 1, 0, ksize=3)
    ty = cv2.Sobel(lt, cv2.CV_32F, 0, 1, ksize=3)

    return PixelFeatures(
        stack=stack,
        hp=hp,
        grad=np.hypot(gx, gy),
        grad_angle=np.arctan2(gy, gx),
        tex_grad=np.hypot(tx, ty),
        tex_angle=np.arctan2(ty, tx),
        tex_med=tex_med,
        names=("тонкая текстура", "локальное СКО", "яркость (гомоморф.)", "медианная текстура"),
    )
