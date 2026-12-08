"""Неконтролируемая классификация фигур: k-средних в пространстве (S4, S6).

Теоретические координаты идеальных классов (см. symmetry.py):
  * круг         -> (0, 0)
  * квадрат      -> (1, 0)
  * шестиугольник -> (0, 1)

Центры кластеров стартуют прямо из этих якорей, поэтому имена классам даёт геометрия,
а обучающая разметка не нужна. В процессе итераций центры сдвигаются к реальным средним
(уменьшенным из-за скруглённых углов плиток), что показано на scatter.png.
"""
import itertools
from dataclasses import dataclass

import numpy as np

from . import config as C
from .kmeans import kmeans


@dataclass
class Classification:
    """Результат кластеризации набора обнаруженных областей."""
    labels: list            # назначенный класс ("circle"/"square"/"hexagon") или "не фигура"
    centers: dict           # итоговые центры кластеров {класс: np.array([S4, S6])}
    distances: np.ndarray   # евклидово расстояние каждого объекта до опорного центра
    X: np.ndarray           # матрица признаков (N, 2) со столбцами [S4, S6]


def features_of(regions: list) -> np.ndarray:
    """Извлекает матрицу (N, 2) признаков [S4, S6] из списка принятых областей."""
    return np.array(
        [[r.info["shape"].S[3], r.info["shape"].S[5]] for r in regions],
        dtype=np.float64,
    ).reshape(-1, 2)


def _name_clusters(centers: np.ndarray, anchors: np.ndarray) -> tuple:
    """Сопоставляет найденные кластеры классам по минимальной сумме расстояний до якорей.

    Для 3 классов всего 3! = 6 перестановок, поэтому полный перебор точен и мгновенен.
    """
    best, best_perm = None, None
    for perm in itertools.permutations(range(len(anchors))):
        cost = sum(np.linalg.norm(centers[i] - anchors[p]) for i, p in enumerate(perm))
        if best is None or cost < best:
            best, best_perm = cost, perm
    return best_perm                                              # кластер i -> индекс класса best_perm[i]


def _valid_three_clusters(by_class: dict) -> bool:
    """Проверяет, что три найденных центра лежат в канонических секторах (S4, S6).

    Нужно как защита: если подать фото, где есть только 1-2 класса (напр., 6 квадратов),
    резервный k-means++ попытается разбить один кластер на три; эта проверка его отклонит.
    """
    cc, cs, ch = by_class["circle"], by_class["square"], by_class["hexagon"]
    return bool(
        max(cc[0], cc[1]) < 0.25                                  # круг у начала координат
        and cs[0] - cs[1] >= 0.08 and cs[0] - cc[0] >= 0.10       # квадрат смещён вдоль S4
        and ch[1] - ch[0] >= 0.08 and ch[1] - cc[1] >= 0.10       # шестиугольник смещён вдоль S6
    )


def classify_features(X: np.ndarray):
    """Классифицирует матрицу признаков X (N, 2).

    Возвращает (cls_idx, by_class_centers, distances).
    Основной запуск идёт из теоретических якорей. Если один из кластеров оказался пустым
    (напр., при сильном шуме или скруглении все три класса сжались к нулю), выполняется
    резервный запуск k-means++; он принимается только если снижает инерцию и проходит
    проверку канонических секторов _valid_three_clusters().
    """
    anchors = np.array([C.ANCHORS[c] for c in C.CLASSES])         # матрица 3x2 теоретических якорей
    centers, idx, inertia = kmeans(X, len(anchors), init=anchors) # детерминированный старт из якорей
    perm = tuple(range(len(anchors)))                             # тождественное соответствие кластер->класс

    if len(X) >= 6 and len(set(idx)) < len(anchors):
        c2, i2, in2 = kmeans(X, len(anchors), n_init=5, seed=1)   # резервный k-means++
        if in2 < 0.99 * inertia and len(set(i2)) == len(anchors):
            p2 = _name_clusters(c2, anchors)
            bc2 = {C.CLASSES[p2[i]]: c2[i] for i in range(len(anchors))}
            if _valid_three_clusters(bc2):
                centers, idx, inertia, perm = c2, i2, in2, p2

    cls_idx = np.array([perm[i] for i in idx], dtype=int)         # индексы классов (0, 1, 2)
    by_class = {C.CLASSES[perm[i]]: centers[i] for i in range(len(anchors))}
    # Если в кластере >= 2 объектов, меряем расстояние до его центра;
    # если объект один - до теоретического якоря (иначе одинокий выброс перетянет центр на себя и даст d=0)
    counts = np.bincount(idx, minlength=len(anchors))
    ref = np.where((counts[idx] >= 2)[:, None], centers[idx], anchors[cls_idx]) if len(X) else np.zeros((0, 2))
    d = np.linalg.norm(X - ref, axis=1) if len(X) else np.zeros(0)
    return cls_idx, by_class, d


def classify(regions: list) -> Classification:
    """Классифицирует список принятых областей с отбраковкой далёких выбросов."""
    X = features_of(regions)
    if len(X) == 0:
        return Classification([], {c: np.array(C.ANCHORS[c]) for c in C.CLASSES}, np.zeros(0), X)
    cls_idx, centers, d = classify_features(X)
    labels = [C.CLASSES[i] if d[k] <= C.REJECT_DISTANCE else "не фигура" for k, i in enumerate(cls_idx)]
    return Classification(labels, centers, d, X)
