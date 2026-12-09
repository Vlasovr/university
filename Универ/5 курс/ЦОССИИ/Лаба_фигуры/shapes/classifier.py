"""Неконтролируемая классификация найденных фигур: k-средних в плоскости (S_4, S_6).

Идеальные фигуры образуют три ортогональных якоря в двумерном пространстве гармоник:
  - круг          -> (0, 0);
  - квадрат       -> (1, 0);
  - шестиугольник -> (0, 1).

Кластеризация k-средних (K = 3) стартует прямо из этих теоретических якорей, поэтому
обучающая выборка и ручная разметка не требуются. В ходе итераций центры сдвигаются
к фактическим средним (сниженным из-за скруглённых углов реальных плиток).

Для устойчивости предусмотрены две защиты:
  1. Резервный запуск k-means++, если при сильном шуме или скруглении углов один из
     якорных кластеров опустел; новое разбиение принимается только после проверки
     канонических секторов _valid_three_clusters() (защищает выборки из 1-2 классов).
  2. Для кластера из одного объекта расстояние отбраковки измеряется до теоретического
     якоря, а не до смещённого на этот же объект центра (иначе одинокий выброс дал бы d = 0).
"""
import itertools
from dataclasses import dataclass

import numpy as np

from . import config as C
from .kmeans import kmeans


@dataclass
class Classification:
    """Результат кластеризации набора обнаруженных фигур.

    Поля:
        labels:    список строковых меток ('circle', 'square', 'hexagon' или 'не фигура').
        centers:   словарь итоговых центров {имя_класса: np.ndarray([S_4, S_6])}.
        distances: вектор (N,) евклидовых расстояний объектов до своих опорных центров.
        X:         матрица признаков (N, 2), столбцы [S_4, S_6], float64.
    """
    labels: list
    centers: dict
    distances: np.ndarray
    X: np.ndarray


def features_of(regions: list) -> np.ndarray:
    """Извлекает матрицу признаков (N, 2) со столбцами [S_4, S_6] из списка Region.

    Параметры:
        regions: список принятых областей с заполненным полем r.info['shape'].

    Возвращает:
        Массив формы (N, 2), float64 (при пустом списке -- формы (0, 2)).
    """
    return np.array(
        [[r.info["shape"].S[3], r.info["shape"].S[5]] for r in regions],
        dtype=np.float64,
    ).reshape(-1, 2)


def _name_clusters(centers: np.ndarray, anchors: np.ndarray) -> tuple:
    """Находит оптимальное взаимно однозначное соответствие кластеров и классов.

    Для 3 классов существует ровно 3! = 6 перестановок; полный перебор находит
    глобальный минимум суммы евклидовых расстояний до теоретических якорей.

    Параметры:
        centers: найденные центры кластеров формы (3, 2).
        anchors: теоретические якоря классов формы (3, 2).

    Возвращает:
        Кортеж perm длины 3: кластер i соответствует классу C.CLASSES[perm[i]].
    """
    best, best_perm = None, None
    for perm in itertools.permutations(range(len(anchors))):
        cost = sum(np.linalg.norm(centers[i] - anchors[p]) for i, p in enumerate(perm))
        if best is None or cost < best:
            best, best_perm = cost, perm
    return best_perm


def _valid_three_clusters(by_class: dict) -> bool:
    """Проверяет, что три центра k-means++ действительно лежат в секторах круга, квадрата и шестиугольника.

    Если на вход подано одиночное фото с 6 квадратами (1 класс), резервный k-means++
    разобьёт единое облако квадратов на 3 подкластера. Данная проверка отклонит такое
    разбиение, сохранив корректный результат якорного старта.

    Параметры:
        by_class: словарь {'circle': c_c, 'square': c_s, 'hexagon': c_h}.

    Возвращает:
        True, если все три центра разделены и находятся в своих канонических секторах.
    """
    cc, cs, ch = by_class["circle"], by_class["square"], by_class["hexagon"]
    return bool(
        max(cc[0], cc[1]) < 0.25                      # круг сосредоточен возле начала координат (0, 0)
        and cs[0] - cs[1] >= 0.08 and cs[0] - cc[0] >= 0.10  # квадрат заметно смещён вдоль оси S_4
        and ch[1] - ch[0] >= 0.08 and ch[1] - cc[1] >= 0.10  # шестиугольник заметно смещён вдоль оси S_6
    )


def classify_features(X: np.ndarray):
    """Выполняет кластеризацию матрицы гармоник X формы (N, 2) на три класса.

    Параметры:
        X: матрица признаков [S_4, S_6] формы (N, 2), float64.

    Возвращает:
        Кортеж (cls_idx, by_class, distances):
            cls_idx   -- вектор индексов классов 0..2 формы (N,), int;
            by_class  -- словарь итоговых центров {класс: np.ndarray([S_4, S_6])};
            distances -- вектор (N,) расстояний до опорного центра (или якоря при одиночке).
    """
    # Шаг 1. Собираем матрицу якорей (3, 2) и запускаем детерминированный k-means от них.
    anchors = np.array([C.ANCHORS[c] for c in C.CLASSES])
    centers, idx, inertia = kmeans(X, len(anchors), init=anchors)
    perm = tuple(range(len(anchors)))                 # исходное соответствие: 0->circle, 1->square, 2->hexagon

    # Шаг 2. Если выборка достаточно велика (>=6), но хотя бы один якорный кластер пуст,
    # пробуем резервный k-means++ (случай сильного скругления/шума, сжавшего гармоники к 0).
    if len(X) >= 6 and len(set(idx)) < len(anchors):
        c2, i2, in2 = kmeans(X, len(anchors), n_init=5, seed=1)
        if in2 < 0.99 * inertia and len(set(i2)) == len(anchors):
            p2 = _name_clusters(c2, anchors)
            bc2 = {C.CLASSES[p2[i]]: c2[i] for i in range(len(anchors))}
            if _valid_three_clusters(bc2):            # принимаем только геометрически осмысленное разбиение
                centers, idx, inertia, perm = c2, i2, in2, p2

    # Шаг 3. Преобразуем номера кластеров в индексы классов и собираем словарь центров.
    cls_idx = np.array([perm[i] for i in idx], dtype=int)
    by_class = {C.CLASSES[perm[i]]: centers[i] for i in range(len(anchors))}

    # Шаг 4. Вычисляем расстояние до опорной точки для отбраковки выбросов.
    # Для кластера из >=2 объектов опорная точка -- его центр; для одиночки -- теоретический якорь.
    counts = np.bincount(idx, minlength=len(anchors))
    ref = np.where((counts[idx] >= 2)[:, None], centers[idx], anchors[cls_idx]) if len(X) else np.zeros((0, 2))
    d = np.linalg.norm(X - ref, axis=1) if len(X) else np.zeros(0)
    return cls_idx, by_class, d


def classify(regions: list) -> Classification:
    """Классифицирует список принятых областей с отбраковкой далёких выбросов (d > REJECT_DISTANCE).

    Параметры:
        regions: список объектов Region (обычно все фигуры со всех уникальных кадров запуска).

    Возвращает:
        Экземпляр Classification с итоговыми метками, центрами, расстояниями и матрицей X.
    """
    X = features_of(regions)
    # Граничный случай: на входном изображении не найдено ни одной фигуры.
    if len(X) == 0:
        return Classification([], {c: np.array(C.ANCHORS[c]) for c in C.CLASSES}, np.zeros(0), X)
    cls_idx, centers, d = classify_features(X)
    # Объект дальше порога 0.55 в плоскости (S_4, S_6) получает метку «не фигура».
    labels = [C.CLASSES[i] if d[k] <= C.REJECT_DISTANCE else "не фигура" for k, i in enumerate(cls_idx)]
    return Classification(labels, centers, d, X)
