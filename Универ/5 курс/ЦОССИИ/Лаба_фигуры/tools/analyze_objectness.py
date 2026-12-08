"""Распределение признаков проверки для гипотез, прошедших проверку формой:
настоящие фигуры (по разметке) против всего остального. Нужен для обоснования порогов."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shapes import config as C  # noqa: E402
from shapes import features, hypotheses, preprocessing, verification  # noqa: E402
from shapes.symmetry import analyze  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
DATA = os.path.join(ROOT, "..", "датасет")
with open(os.path.join(ROOT, "labels.json"), encoding="utf-8") as f:
    labels = json.load(f)["figures"]
rows = []
for name, gt in labels.items():
    prep = preprocessing.prepare(preprocessing.load(os.path.join(DATA, name)))
    feats = features.compute(prep.luma, prep.flat)
    regions, _, _ = hypotheses.generate(feats.stack)
    st = verification.frame_stats(feats)
    for r in regions:
        s = analyze(r.mask)
        if s.solidity < C.SOLIDITY_MIN or s.elongation > C.ELONGATION_MAX or s.q < C.TEMPLATE_IOU_MIN or not s.consistent:
            continue
        o = verification.objectness(r, feats, st, overexposed=prep.overexposed)
        cx, cy = r.centroid()
        d = min(np.hypot(cx - g[1], cy - g[2]) for g in gt)
        rows.append(dict(file=name, q=s.q, cls=s.best, area=r.area, d=d / np.sqrt(r.area), **o))
    print(name, "done", file=sys.stderr)
with open(os.environ.get("OUTJSON", "/tmp/obj_rows.json"), "w", encoding="utf-8") as f:
    json.dump(rows, f)
