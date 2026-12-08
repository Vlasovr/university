"""Собственная реализация алгоритма k-средних (Ллойда + k-means++) на чистом NumPy.

Применяется в конвейере дважды (без scikit-learn):
  1) кластеризация пикселей в пространстве текстуры и яркости (hypotheses.py);
  2) кластеризация фигур в плоскости гармоник (S4, S6) с теоретическим стартом (classifier.py).
"""
import numpy as np


def _sq_dist(X: np.ndarray, centers: np.ndarray) -> np.ndarray:
    """Матрица квадратов евклидовых расстояний размера (N, K).

    Используется разложение ||x - c||^2 = ||x||^2 - 2*(x . c) + ||c||^2,
    что позволяет обойтись быстрым матричным умножением без 3D-тензора (N, K, D).
    """
    return (X * X).sum(1)[:, None] - 2 * X @ centers.T + (centers * centers).sum(1)[None, :]


def init_plus_plus(X: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    """Инициализация k-means++: разносит стартовые центры по всей выборке.

    Первый центр выбирается равновероятно, каждый следующий - с вероятностью,
    пропорциональной квадрату расстояния до ближайшего уже выбранного центра.
    """
    centers = [X[rng.integers(len(X))]]                           # первый случайный центр
    for _ in range(1, k):
        d = np.min(_sq_dist(X, np.array(centers)), axis=1)        # расстояние до ближайшего центра
        p = np.maximum(d, 0)                                      # отсекаем -1e-12 от округления float
        p = p / p.sum() if p.sum() > 0 else None                  # нормировка в вероятности (или uniform)
        centers.append(X[rng.choice(len(X), p=p)])                # выбор следующего центра
    return np.array(centers, dtype=np.float64)


def kmeans(X: np.ndarray, k: int, init: np.ndarray | None = None, n_init: int = 3,
           max_iter: int = 100, tol: float = 1e-5, seed: int = 0):
    """Кластеризация Ллойда: возвращает (centers, labels, inertia).

    Если init задан явно (теоретические центры), выполняется один детерминированный запуск.
    Иначе алгоритм запускается n_init раз с k-means++ и выбирает разбиение с мин. инерцией.
    """
    X = np.asarray(X, dtype=np.float64)                           # float64 для точного усреднения центров
    rng = np.random.default_rng(seed)                             # фиксированное зерно для воспроизводимости
    best = None                                                   # лучший результат: (centers, labels, inertia)
    runs = 1 if init is not None else n_init
    for _ in range(runs):
        centers = np.array(init, dtype=np.float64) if init is not None else init_plus_plus(X, k, rng)
        for _ in range(max_iter):
            # Шаг назначения (E-step): каждая точка уходит к ближайшему центру
            labels = np.argmin(_sq_dist(X, centers), axis=1)
            new = centers.copy()
            # Шаг обновления (M-step): центр переносится в среднее своего кластера
            for j in range(k):
                pts = X[labels == j]
                if len(pts):                                      # пустой кластер оставляем на месте
                    new[j] = pts.mean(0)
            shift = np.abs(new - centers).max()                   # макс. сдвиг координаты центра
            centers = new
            if shift < tol:                                       # условие сходимости
                break
        sq = np.maximum(_sq_dist(X, centers), 0.0)                # неотрицательные квадраты расстояний
        labels = np.argmin(sq, axis=1)
        inertia = float(np.min(sq, axis=1).sum())                 # сумма квадратов расстояний до центров
        if best is None or inertia < best[2]:
            best = (centers, labels, inertia)
    return best


def predict(X: np.ndarray, centers: np.ndarray, chunk: int = 500_000) -> np.ndarray:
    """Присваивает метку ближайшего центра всем строкам X.

    Обработка порциями по chunk строк удерживает расход ОЗУ низким на кадрах >1 Мп.
    """
    X = np.asarray(X, dtype=np.float32)                           # float32 вдвое экономит память и ускоряет GEMM
    c = centers.astype(np.float32)
    out = np.empty(len(X), dtype=np.int32)
    for s in range(0, len(X), chunk):
        out[s:s + chunk] = np.argmin(_sq_dist(X[s:s + chunk], c), axis=1)
    return out
