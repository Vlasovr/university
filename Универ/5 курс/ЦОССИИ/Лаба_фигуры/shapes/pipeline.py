"""Оркестратор обнаружения фигур на одном изображении (двухпроходный конвейер).

Связывает модули preprocessing, features, hypotheses и verification в единый вызов
detect(), возвращающий объект Detection со всеми найденными областями и отладочными
картами. Классификация по (S_4, S_6) выполняется снаружи (в main.py через classifier.py)
сразу по всей выборке уникальных кадров.
"""
import time
from dataclasses import dataclass, field

import cv2
import numpy as np

from . import config as C
from . import features, hypotheses, preprocessing, verification


@dataclass
class Detection:
    """Контейнер результатов обнаружения фигур для одного входного файла.

    Поля:
        file:         путь к исходному изображению на диске.
        prepared:     объект Prepared (bgr, luma, flat, overexposed, scale).
        feats:        объект PixelFeatures (stack, hp, градиенты яркости и текстуры).
        figures:      список принятых областей Region (1-й проход + 2-й проход).
        checked:      все проверенные гипотезы обоих проходов с полем info['status'].
        n_hypotheses: суммарное число сгенерированных гипотез до отбора.
        maps:         словарь карт кластеров k-means {(feats, K): labels} (при keep_maps=True).
        seconds:      полное время обработки кадра в секундах.
    """
    file: str
    prepared: object
    feats: object
    figures: list
    checked: list
    n_hypotheses: int
    maps: dict = field(default_factory=dict)
    seconds: float = 0.0


def detect(path: str, keep_maps: bool = False, filter_overexposed: bool = True) -> Detection:
    """Выполняет полный двухпроходный поиск фигур на одном изображении.

    Последовательность шагов:
      1. Загрузка файла, масштабирование до WORK_SIZE, перевод в Y (Rec. 601),
         удаление пересветов (inpaint), гауссово сглаживание и гомоморфный ДПФ-фильтр.
      2. Расчёт 4-канального текстурно-яркостного стека и двух каналов границ (Собель).
      3. Проход 1: генерация гипотез из 12 карт k-средних и разномасштабной морфологии,
         верификация по форме и объектности, NMS, watershed, подгонка шаблона.
      4. Проход 2 («объяснение остатка»): объединение масок 1-го прохода с отступом
         EXPLAINED_MARGIN_FRAC, вычитание их из гладких карт, группировка остатков (DSU)
         и повторная верификация с исключением соседей из кольца фона.

    Параметры:
        path:               путь к изображению.
        keep_maps:          сохранять ли 12 карт кластеров (нужно для *_этапы.png).
        filter_overexposed: включать ли порог over_frac <= 0.35 (False -- только для
                            абляции в сквозном тесте пересветов).

    Возвращает:
        Заполненный экземпляр Detection.
    """
    t0 = time.time()

    # Шаг 1. Загрузка и предобработка кадра (цвет отбрасывается внутри prepare()).
    bgr = preprocessing.load(path)
    prep = preprocessing.prepare(bgr)

    # Шаг 2. Расчёт попиксельных текстурных признаков и двух каналов границ.
    feats = features.compute(prep.luma, prep.flat)
    ov = prep.overexposed if filter_overexposed else None

    # Шаг 3. Первый проход: поиск отдельных и слабо фрагментированных фигур.
    regions, maps, piece_masks = hypotheses.generate(feats.stack, keep_maps=keep_maps)
    figures, checked = verification.select(regions, feats, overexposed=ov)
    for r in figures:
        r.info["pass"] = 1                            # фиксируем номер прохода для отчёта

    # Шаг 4. Формирование расширенной маски уже объяснённых (найденных в 1-м проходе) фигур.
    explained = np.zeros(prep.luma.shape, np.uint8)
    for r in figures:
        explained |= r.full(explained.shape)
    margin = max(2, int(C.EXPLAINED_MARGIN_FRAC * max(explained.shape)))
    explained_d = cv2.dilate(explained, hypotheses.disk(margin))

    # Шаг 5. Второй проход («объяснение остатка»): восстановление узорчатых/прилегающих плиток.
    extra = hypotheses.residual(piece_masks, explained_d)
    more, checked2 = verification.select(
        extra, feats, accepted_before=figures, exclude=explained_d, overexposed=ov,
    )
    for r in more:
        r.info["pass"] = 2

    # Шаг 6. Возвращаем объединённый результат обоих проходов и затраченное время.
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
