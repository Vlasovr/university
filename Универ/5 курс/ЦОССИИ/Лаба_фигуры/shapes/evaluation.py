"""Количественная оценка качества по ручной разметке (лекция 13).

Считает метрики обнаружения (precision, recall), точность классификации найденных
объектов, сквозную точность и матрицу ошибок (строки - истина, столбцы - ответ метода).
"""
import json

import numpy as np

from . import config as C

# Заголовки строк (истина) и столбцов (ответ алгоритма) матрицы ошибок
ROW_NAMES = list(C.CLASSES) + ["фон"]                    # строка «фон» собирает ложные срабатывания
COL_NAMES = list(C.CLASSES) + ["не фигура", "пропущена"]


def load_labels(path: str):
    """Читает JSON с ручной разметкой и разворачивает записи для файлов-дубликатов.

    Если рабочий размер C.WORK_SIZE отличается от work_size в файле разметки,
    координаты центров автоматически масштабируются под текущий рабочий кадр.
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    src_size = float(data.get("work_size", C.WORK_SIZE))          # базовый размер кадра в разметке
    ratio = C.WORK_SIZE / src_size                                # 1.0 при стандартном WORK_SIZE = 1600
    figs = {
        name: [[cls, x * ratio, y * ratio] for cls, x, y in items]
        for name, items in data["figures"].items()
    }
    dups = data.get("_duplicates", {})
    for dup, orig in dups.items():
        if orig in figs:
            figs[dup] = figs[orig]                                # дубликаты наследуют разметку оригинала
    return figs, dups


def match(gt: list, detections: list, labels: list):
    """Сопоставляет разметку gt = [(cls, x, y)] с найденными областями (detections, labels).

    Фигура считается найденной, если её размеченный центр (x, y) попадает внутрь
    бинарной маски обнаруженной области (жадное однозначное сопоставление 1-к-1).
    Возвращает (pairs, missed, false_positives).
    """
    used = set()                                                  # индексы уже сопоставленных детекций
    pairs, missed = [], []
    for cls, x, y in gt:
        hit = None
        for k, r in enumerate(detections):
            if k in used:
                continue
            xi, yi = int(round(x)) - r.x, int(round(y)) - r.y     # перевод в локальные координаты маски r
            if 0 <= yi < r.mask.shape[0] and 0 <= xi < r.mask.shape[1] and r.mask[yi, xi]:
                hit = k
                break
        if hit is None:
            missed.append(cls)                                    # пропуск (False Negative)
        else:
            used.add(hit)
            pairs.append((cls, labels[hit]))                      # совпадение (True Positive) + пара классов
    false_pos = [labels[k] for k in range(len(detections)) if k not in used]  # лишние детекции (FP)
    return pairs, missed, false_pos


def confusion(per_image: list) -> np.ndarray:
    """Строит матрицу ошибок по списку результатов match() для каждого кадра."""
    M = np.zeros((len(ROW_NAMES), len(COL_NAMES)), int)
    for pairs, missed, fps in per_image:
        for t, p in pairs:
            col = COL_NAMES.index(p) if p in C.CLASSES else COL_NAMES.index("не фигура")
            M[ROW_NAMES.index(t), col] += 1
        for t in missed:
            M[ROW_NAMES.index(t), COL_NAMES.index("пропущена")] += 1
        for p in fps:
            col = COL_NAMES.index(p) if p in C.CLASSES else COL_NAMES.index("не фигура")
            M[ROW_NAMES.index("фон"), col] += 1
    return M


def summarize(per_image: list) -> dict:
    """Агрегирует TP, FN, FP, precision, recall, accuracy и сквозную точность."""
    tp = sum(len(p) for p, _, _ in per_image)
    fn = sum(len(m) for _, m, _ in per_image)
    fp = sum(len(f) for _, _, f in per_image)
    correct = sum(sum(1 for t, p in pairs if t == p) for pairs, _, _ in per_image)
    total_gt = tp + fn
    return dict(
        figures=total_gt,
        found=tp,
        missed=fn,
        false_positives=fp,
        precision=tp / max(tp + fp, 1),                           # доля истинных среди всех срабатываний
        recall=tp / max(total_gt, 1),                             # доля найденных среди всех реальных фигур
        class_accuracy=correct / max(tp, 1),                      # точность класса среди найденных
        end_to_end=correct / max(total_gt + fp, 1),               # сквозная точность (с учётом FN и FP)
    )


def to_markdown(title: str, summary: dict, M: np.ndarray) -> str:
    """Форматирует сводку метрик и матрицу ошибок в Markdown-раздел."""
    lines = [
        f"### {title}",
        "",
        f"- Фигур в разметке: **{summary['figures']}**, найдено: **{summary['found']}**, "
        f"пропущено: **{summary['missed']}**, ложных срабатываний: **{summary['false_positives']}**",
        f"- Precision обнаружения: **{summary['precision']:.3f}**, recall: **{summary['recall']:.3f}**",
        f"- Точность классификации найденных: **{summary['class_accuracy']:.3f}**",
        f"- Сквозная точность (верно подписанные / (фигуры + ложные)): **{summary['end_to_end']:.3f}**",
        "",
        "Матрица ошибок (строки - истина, столбцы - ответ метода):",
        "",
        "| истина \\ ответ | " + " | ".join(C.CLASS_NAMES_RU.get(c, c) for c in COL_NAMES) + " |",
        "|---" * (len(COL_NAMES) + 1) + "|",
    ]
    for i, rn in enumerate(ROW_NAMES):
        lines.append(f"| {C.CLASS_NAMES_RU.get(rn, rn)} | " + " | ".join(str(v) for v in M[i]) + " |")
    return "\n".join(lines) + "\n"
