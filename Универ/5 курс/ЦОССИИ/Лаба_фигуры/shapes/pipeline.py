"""Полный двухпроходный конвейер обнаружения фигур на одном изображении."""
import time
from dataclasses import dataclass, field

import cv2
import numpy as np

from . import config as C
from . import features, hypotheses, preprocessing, verification


@dataclass
class Detection:
    """Результат обнаружения для одного кадра (входные карты, фигуры, статистика)."""
    file: str                     # путь к исходному файлу
    prepared: object              # Prepared (bgr, luma, flat, overexposed, scale)
    feats: object                 # PixelFeatures (stack, hp, градиенты яркости и текстуры)
    figures: list                 # список принятых Region (1-й + 2-й проходы)
    checked: list                 # все проверенные гипотезы (для графиков и отладки)
    n_hypotheses: int             # суммарное число сгенерированных гипотез
    maps: dict = field(default_factory=dict)  # карты кластеров k-means (если keep_maps=True)
    seconds: float = 0.0          # время обработки кадра, с


def detect(path: str, keep_maps: bool = False, filter_overexposed: bool = True) -> Detection:
    """Запускает полный цикл поиска фигур (предобработка -> 1-й проход -> 2-й проход).

    Флаг filter_overexposed=False нужен только для абляции в тесте пересветов
    (показывает, что без фильтра круглый блик после inpaint принимается за круг).
    """
    t0 = time.time()
    bgr = preprocessing.load(path)                                # чтение файла в BGR
    prep = preprocessing.prepare(bgr)                             # ресайз, яркость Y, inpaint, Гаусс, ДПФ
    feats = features.compute(prep.luma, prep.flat)                # текстурные признаки и два канала границ
    ov = prep.overexposed if filter_overexposed else None         # маска пересветов (или None в абляции)

    # Проход 1: гипотезы из 12 карт k-средних и разномасштабной морфологии
    regions, maps, piece_masks = hypotheses.generate(feats.stack, keep_maps=keep_maps)
    figures, checked = verification.select(regions, feats, overexposed=ov)
    for r in figures:
        r.info["pass"] = 1

    # Проход 2 («объяснение остатка»): вычитаем уже найденные фигуры и собираем фрагменты
    explained = np.zeros(prep.luma.shape, np.uint8)
    for r in figures:
        explained |= r.full(explained.shape)                      # объединение масок 1-го прохода
    margin = max(2, int(C.EXPLAINED_MARGIN_FRAC * max(explained.shape)))
    explained_d = cv2.dilate(explained, hypotheses.disk(margin))  # небольшой отступ от краёв соседей
    extra = hypotheses.residual(piece_masks, explained_d)         # выпуклые оболочки остаточных групп
    more, checked2 = verification.select(
        extra, feats, accepted_before=figures, exclude=explained_d, overexposed=ov,
    )
    for r in more:
        r.info["pass"] = 2

    return Detection(
        file=path,
        prepared=prep,
        feats=feats,
        figures=figures + more,
        checked=checked + checked2,
        n_hypotheses=len(regions) + len(extra),
        maps=maps,
        seconds=time.time() - t0,
    )
