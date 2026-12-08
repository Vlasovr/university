"""Точка входа CLI: поиск и распознавание кругов, квадратов и шестиугольников без цвета.

Примеры запуска:
    python main.py                                    # папка ../датасет -> results/
    python main.py --input фото.jpg --output out      # один файл
    python main.py --input папка --no-debug           # без 8-шаговых отладочных панелей
"""
import argparse
import glob
import hashlib
import json
import os
import sys
import time

import cv2

from shapes import baseline, evaluation
from shapes import config as C
from shapes import visualization as V
from shapes.classifier import classify
from shapes.pipeline import detect

ROOT = os.path.dirname(os.path.abspath(__file__))                 # корень проекта Лаба_фигуры/
EXT = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff")          # поддерживаемые расширения


def list_images(inp: str) -> list:
    """Возвращает отсортированный список путей к изображениям (оригиналы без '(1)' идут первыми)."""
    if os.path.isdir(inp):
        paths = [p for p in glob.glob(os.path.join(inp, "*")) if p.lower().endswith(EXT)]
        return sorted(paths, key=lambda p: (" (" in os.path.basename(p), os.path.basename(p)))
    return [inp]


def md5(path: str) -> str:
    """Вычисляет MD5-хеш файла по частям (для пропуска повторной обработки точных копий)."""
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):          # читаем блоками по 1 МБ
            h.update(chunk)
    return h.hexdigest()


def save_jpg(path: str, bgr, quality: int = 92):
    """Сохраняет BGR-изображение в JPEG с поддержкой кириллицы в пути и проверкой ошибки."""
    ok, buf = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise OSError(f"не удалось закодировать JPEG: {path}")
    buf.tofile(path)


def main():
    # Разбор аргументов командной строки
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", default=os.path.join(ROOT, "..", "датасет"), help="файл или папка с фото")
    ap.add_argument("--output", default=os.path.join(ROOT, "results"), help="папка для результатов")
    ap.add_argument("--labels", default=os.path.join(ROOT, "labels.json"), help="ручная разметка для метрик")
    ap.add_argument("--no-debug", action="store_true", help="не строить отладочные панели и спектры")
    args = ap.parse_args()

    files = list_images(args.input)
    if not files:
        sys.exit(f"нет изображений в {args.input}")

    # Создаём выходные папки: подписанные фото, фото без фона, отладка
    out = V.ensure_dir(args.output)
    no_bg_dir = V.ensure_dir(os.path.join(out, "no_bg"))
    dbg = V.ensure_dir(os.path.join(out, "debug")) if not args.no_debug else None

    # Шаг 1. Обнаружение фигур (побайтовые копии кешируются по MD5 и считаются один раз)
    by_hash, dets, first_of = {}, {}, {}
    t0 = time.time()
    for path in files:
        name = os.path.basename(path)
        h = md5(path)
        if h in by_hash:
            dets[name] = by_hash[h]
            print(f"{name}: копия {first_of[h]}")
            continue
        d = detect(path, keep_maps=not args.no_debug)
        by_hash[h], first_of[h], dets[name] = d, name, d
        print(f"{name}: гипотез {d.n_hypotheses}, фигур {len(d.figures)}, {d.seconds:.1f} c")

    # Шаг 2. Неконтролируемая классификация: k-средних (K=3) по всем найденным фигурам сразу
    unique = list(by_hash.values())
    all_regions = [r for d in unique for r in d.figures]
    cls = classify(all_regions)
    label_of = {id(r): lab for r, lab in zip(all_regions, cls.labels)}

    # Шаг 3. Сохранение подписанных фото, версий без фона (I * M) и JSON-отчёта
    results = {}
    for name, d in dets.items():
        labs = [label_of[id(r)] for r in d.figures]
        save_jpg(os.path.join(out, name), V.annotate(d.prepared.bgr, d.figures, labs))
        save_jpg(os.path.join(no_bg_dir, name), V.remove_background(d.prepared.bgr, d.figures, labs))
        results[name] = []
        for r, lab in zip(d.figures, labs):
            cx, cy = r.centroid()
            s = r.info["shape"]
            results[name].append(dict(
                cls=lab,
                cls_ru=C.CLASS_NAMES_RU.get(lab, lab),
                center_original_px=[round(cx / d.prepared.scale, 1), round(cy / d.prepared.scale, 1)],
                S4=round(float(s.S[3]), 3),
                S6=round(float(s.S[5]), 3),
                template_iou=round(float(s.q), 3),
                template=s.best,
                model_support=round(float(r.info["model_support"]), 3),
                found_in_pass=r.info.get("pass"),
                baseline_approxPolyDP=baseline.classify_mask(r.mask),  # только для сравнения
            ))

    # Отладочные 8-шаговые панели и столбчатые спектры для каждого уникального кадра
    for d in unique:
        name = os.path.basename(d.file)
        labs = [label_of[id(r)] for r in d.figures]
        if dbg:
            stem = os.path.splitext(name)[0]
            V.debug_panel(d, labs, os.path.join(dbg, f"{stem}_этапы.png"))
            V.spectra_panel(d, labs, os.path.join(dbg, f"{stem}_спектры.png"))

    # Сводные графики по всему запуску: кластеры (S4, S6), отбор по объектности, пример отбеливания
    V.scatter_classes(cls, os.path.join(out, "scatter.png"))
    V.objectness_plot(unique, os.path.join(out, "objectness.png"))
    sq = [r for r, l in zip(all_regions, cls.labels) if l == "square"]
    if sq:
        V.whitening_demo(sq[0], os.path.join(out, "whitening.png"))
    with open(os.path.join(out, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)

    # Шаг 4. Метрики качества по ручной разметке (если файл разметки существует)
    if os.path.exists(args.labels):
        gt_all, dups = evaluation.load_labels(args.labels)
        md = [
            "# Метрики",
            "",
            f"Время обработки: {time.time() - t0:.0f} c на {len(files)} файлов "
            f"({len(unique)} уникальных).",
            "",
        ]
        groups = (
            ("Уникальные кадры", [n for n in dets if n not in dups]),
            ("Все файлы (включая копии)", list(dets)),
        )
        for title, names in groups:
            ours, base = [], []
            for n in names:
                if n not in gt_all:
                    continue
                d = dets[n]
                gt = gt_all[n]
                labs = [label_of[id(r)] for r in d.figures]
                ours.append(evaluation.match(gt, d.figures, labs))
                base.append(evaluation.match(gt, d.figures, [baseline.classify_mask(r.mask) for r in d.figures]))
            s_o, s_b = evaluation.summarize(ours), evaluation.summarize(base)
            md.append(evaluation.to_markdown(f"{title}: наш метод", s_o, evaluation.confusion(ours)))
            md.append(evaluation.to_markdown(
                f"{title}: approxPolyDP на тех же масках (базовая линия)", s_b, evaluation.confusion(base),
            ))
            print(
                f"{title}: найдено {s_o['found']}/{s_o['figures']}, ложных {s_o['false_positives']}, "
                f"точность класса {s_o['class_accuracy']:.3f} (approxPolyDP: {s_b['class_accuracy']:.3f})"
            )
        with open(os.path.join(out, "metrics.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(md))

    print(f"готово за {time.time() - t0:.0f} c -> {out}")


if __name__ == "__main__":
    main()
