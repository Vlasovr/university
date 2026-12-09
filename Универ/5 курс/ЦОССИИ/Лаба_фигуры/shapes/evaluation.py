"""Количественная оценка качества обнаружения и классификации по ручной разметке.

Сопоставляет найденные области с контрольными центрами из labels.json по правилу
«центр внутри маски» (однозначное соответствие 1-к-1), формирует матрицу ошибок
(строки -- истина, столбцы -- ответ метода) и вычисляет precision, recall, точность
классификации найденных фигур и сквозную точность (end-to-end).
"""
import json

import numpy as np

from . import config as C

# Имена строк (истинный класс + «фон» для ложных срабатываний) и столбцов матрицы ошибок.
ROW_NAMES = list(C.CLASSES) + ["фон"]
COL_NAMES = list(C.CLASSES) + ["не фигура", "пропущена"]


def load_labels(path: str):
    """Загружает ручную разметку из JSON и наследует записи для файлов-дубликатов.

    Если параметр C.WORK_SIZE отличается от базового work_size, указанного в JSON,
    координаты центров (x, y) автоматически пересчитываются с коэффициентом ratio.

    Параметры:
        path: путь к файлу labels.json.

    Возвращает:
        Кортеж (figs, dups):
            figs -- словарь {имя_файла: [[cls, x, y], ...]} в текущих рабочих координатах;
            dups -- словарь {имя_дубликата: имя_оригинала} из секции '_duplicates'.
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    src_size = float(data.get("work_size", C.WORK_SIZE))
    ratio = C.WORK_SIZE / src_size                    # равен 1.0 при WORK_SIZE == 1600
    figs = {
        name: [[cls, x * ratio, y * ratio] for cls, x, y in items]
        for name, items in data["figures"].items()
    }
    dups = data.get("_duplicates", {})
    for dup, orig in dups.items():
        if orig in figs:
            figs[dup] = figs[orig]                    # дубликат получает разметку своего оригинала
    return figs, dups


def match(gt: list, detections: list, labels: list):
    """Сопоставляет разметку одного кадра с обнаруженными областями (1-к-1).

    Фигура из gt считается найденной (True Positive), если её размеченный центр (x, y)
    попадает внутрь ненулевого пикселя ещё не использованной бинарной маски r.

    Параметры:
        gt:         список контрольных записей [[cls, x, y], ...].
        detections: список найденных областей Region.
        labels:     список предсказанных меток классов той же длины, что и detections.

    Возвращает:
        Кортеж (pairs, missed, false_pos):
            pairs     -- список пар (истинный_класс, предсказанный_класс) для TP;
            missed    -- список истинных классов пропущенных фигур (FN);
            false_pos -- список предсказанных классов лишних срабатываний (FP).
    """
    used = set()                                      # индексы уже занятых детекций (запрет двойного матча)
    pairs, missed = [], []
    for cls, x, y in gt:
        hit = None
        for k, r in enumerate(detections):
            if k in used:
                continue
            # Переводим глобальные координаты центра (x, y) в локальные координаты вырезки r.
            xi, yi = int(round(x)) - r.x, int(round(y)) - r.y
            if 0 <= yi < r.mask.shape[0] and 0 <= xi < r.mask.shape[1] and r.mask[yi, xi]:
                hit = k
                break
        if hit is None:
            missed.append(cls)                        # центр не попал ни в одну маску -> пропуск (FN)
        else:
            used.add(hit)
            pairs.append((cls, labels[hit]))          # совпадение (TP) + пара классов
    false_pos = [labels[k] for k in range(len(detections)) if k not in used]
    return pairs, missed, false_pos


def confusion(per_image: list) -> np.ndarray:
    """Агрегирует матрицу ошибок (4x5) по списку результатов match() для набора кадров.

    Параметры:
        per_image: список кортежей (pairs, missed, false_pos).

    Возвращает:
        Целочисленная матрица M формы (len(ROW_NAMES), len(COL_NAMES)).
    """
    M = np.zeros((len(ROW_NAMES), len(COL_NAMES)), int)
    for pairs, missed, fps in per_image:
        # Найденные фигуры (TP): ячейка [истина, предсказание].
        for t, p in pairs:
            col = COL_NAMES.index(p) if p in C.CLASSES else COL_NAMES.index("не фигура")
            M[ROW_NAMES.index(t), col] += 1
        # Пропущенные фигуры (FN): столбец «пропущена».
        for t in missed:
            M[ROW_NAMES.index(t), COL_NAMES.index("пропущена")] += 1
        # Ложные срабатывания (FP): строка «фон».
        for p in fps:
            col = COL_NAMES.index(p) if p in C.CLASSES else COL_NAMES.index("не фигура")
            M[ROW_NAMES.index("фон"), col] += 1
    return M


def summarize(per_image: list) -> dict:
    """Вычисляет сводные метрики обнаружения и классификации по набору кадров.

    Параметры:
        per_image: список кортежей (pairs, missed, false_pos) из match().

    Возвращает:
        Словарь с полями figures, found (TP), missed (FN), false_positives (FP),
        precision = TP/(TP+FP), recall = TP/(TP+FN), class_accuracy = correct/TP,
        end_to_end = correct/(TP+FN+FP).
    """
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
        precision=tp / max(tp + fp, 1),
        recall=tp / max(total_gt, 1),
        class_accuracy=correct / max(tp, 1),
        end_to_end=correct / max(total_gt + fp, 1),
    )


def to_markdown(title: str, summary: dict, M: np.ndarray) -> str:
    """Форматирует сводку метрик и матрицу ошибок в блок текста Markdown.

    Параметры:
        title:   заголовок подраздела (например, 'Уникальные кадры: наш метод').
        summary: словарь метрик из summarize().
        M:       матрица ошибок из confusion().

    Возвращает:
        Готовая строка Markdown для записи в results/metrics.md.
    """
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
