"""Предобработка изображения без использования цвета.

Этапы:
  1. Чтение файла (с поддержкой кириллицы в пути).
  2. Масштабирование длинной стороны до WORK_SIZE пикселей.
  3. Перевод в яркостную компоненту Y по стандарту Rec. 601 (цвет далее не используется).
  4. Поиск насыщенных (пересвеченных) пикселей Y >= OVEREXPOSED_LEVEL и их восстановление (inpaint).
  5. Предварительное гауссово сглаживание шума.
  6. Гомоморфная фильтрация в частотной области (ДПФ) для выравнивания освещения.
"""
from dataclasses import dataclass

import cv2
import numpy as np

from . import config as C


@dataclass
class Prepared:
    """Результат предобработки одного кадра."""
    bgr: np.ndarray          # уменьшенная цветная копия (используется только при отрисовке результата)
    luma: np.ndarray         # яркость Y (float32) после удаления пересветов и сглаживания Гаусса
    flat: np.ndarray         # логарифмическая яркость после гомоморфного ДПФ-фильтра
    overexposed: np.ndarray  # бинарная маска пересветов (uint8: 0 или 1)
    scale: float             # коэффициент масштабирования: рабочий_размер / исходный_размер


def load(path: str) -> np.ndarray:
    """Читает изображение с диска в формате BGR (3 канала).

    Чтение через np.fromfile + cv2.imdecode корректно работает с кириллическими путями
    на всех ОС (в отличие от cv2.imread на Windows). Флаг IMREAD_COLOR всегда возвращает
    3-канальный BGR, даже если на вход подан одноканальный ч/б файл.
    """
    data = np.fromfile(path, dtype=np.uint8)       # сырые байты файла
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)     # декодирование JPEG/PNG/BMP в BGR
    if img is None:
        raise ValueError(f"не удалось прочитать изображение: {path}")
    return img


def to_luma(bgr: np.ndarray) -> np.ndarray:
    """Вычисляет яркость Y = 0.299*R + 0.587*G + 0.114*B (Rec. 601).

    После вызова этой функции цветовая информация в алгоритме больше не участвует.
    """
    b, g, r = [bgr[..., i].astype(np.float32) for i in range(3)]  # OpenCV хранит каналы как B, G, R
    return 0.299 * r + 0.587 * g + 0.114 * b                      # взвешенная сумма в float32


def remove_overexposure(luma: np.ndarray):
    """Находит пересвеченные пиксели и восстанавливает их по окрестности.

    Насыщенные области (Y >= OVEREXPOSED_LEVEL) теряют текстуру и дают резкую ложную
    границу. Мы расширяем их маску ядром 5x5, чтобы захватить ореол блика, и заливаем
    методом Телеа (fast marching inpainting).
    """
    mask = (luma >= C.OVEREXPOSED_LEVEL).astype(np.uint8)         # 1 там, где пиксель насыщен
    if mask.any():                                                # запускаем inpaint только если есть блики
        mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))        # расширяем маску на 2 px вокруг блика
        u8 = np.clip(luma, 0, 255).astype(np.uint8)               # cv2.inpaint требует 8-битный вход
        luma = cv2.inpaint(u8, mask, 5, cv2.INPAINT_TELEA).astype(np.float32)
    return luma, mask                                             # возвращаем и маску (нужна в verification.py)


def homomorphic(luma: np.ndarray) -> np.ndarray:
    """Выравнивает неравномерное освещение гомоморфным фильтром в частотной области.

    Физическая модель формирования изображения: f(x, y) = i(x, y) * r(x, y),
    где i - плавная освещённость (низкие частоты), r - отражательная способность (детали).
    Логарифм переводит произведение в сумму: ln(f) = ln(i) + ln(r).
    В спектре ДПФ низкие частоты ослабляются фильтром H(u, v) до HOMO_GAMMA_LOW.
    """
    h, w = luma.shape
    pad = max(h, w) // 8                                          # зеркальные поля убирают краевой звон ДПФ
    z = np.log1p(cv2.copyMakeBorder(luma, pad, pad, pad, pad, cv2.BORDER_REFLECT))
    Z = np.fft.fft2(z)                                            # прямое 2D ДПФ (лекция 3)
    fy = np.fft.fftfreq(z.shape[0])[:, None]                      # сетка нормированных частот по вертикали
    fx = np.fft.fftfreq(z.shape[1])[None, :]                      # сетка нормированных частот по горизонтали
    D2 = fx ** 2 + fy ** 2                                        # квадрат расстояния от нулевой частоты
    D0 = C.HOMO_D0_FRAC                                           # частота среза гауссова ФВЧ
    H = (C.HOMO_GAMMA_HIGH - C.HOMO_GAMMA_LOW) * (1 - np.exp(-D2 / (2 * D0 ** 2))) + C.HOMO_GAMMA_LOW
    out = np.real(np.fft.ifft2(Z * H))[pad:pad + h, pad:pad + w]  # обратное ДПФ и обрезка полей
    return out.astype(np.float32)                                 # оставляем в log-шкале для k-средних


def prepare(bgr_full: np.ndarray) -> Prepared:
    """Выполняет полную цепочку предобработки исходного кадра."""
    scale = C.WORK_SIZE / max(bgr_full.shape[:2])                 # коэффициент подгона длинной стороны к 1600 px
    # INTER_AREA усредняет пиксели при сжатии и предотвращает муар (алиасинг)
    bgr = cv2.resize(bgr_full, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    luma = to_luma(bgr)                                           # отбрасываем цвет
    luma, over = remove_overexposure(luma)                        # убираем насыщенные блики и сохраняем маску
    luma = cv2.GaussianBlur(luma, (0, 0), C.NOISE_SIGMA)          # гауссово подавление мелкого шума
    flat = homomorphic(luma)                                      # выравниваем неравномерный свет
    return Prepared(bgr=bgr, luma=luma, flat=flat, overexposed=over, scale=scale)
