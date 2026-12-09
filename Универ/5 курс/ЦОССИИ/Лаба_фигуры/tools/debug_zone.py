"""Отладка: гипотезы в заданной прямоугольной зоне (координаты рабочего кадра)."""
import os
import sys

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shapes import features, hypotheses, preprocessing, verification  # noqa: E402
from shapes.symmetry import analyze  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "..", "..", "датасет")
OUT = os.environ.get("OUT", "/tmp/shapes_debug")
os.makedirs(OUT, exist_ok=True)
if len(sys.argv) >= 7:
    name, x0, y0, x1, y1, amin = sys.argv[1], *map(int, sys.argv[2:7])
else:
    name, x0, y0, x1, y1, amin = "1695128011374.jpg", 380, 20, 600, 230, 1000
prep = preprocessing.prepare(preprocessing.load(os.path.join(DATA, name)))
feats = features.compute(prep.luma, prep.flat)
regions, _, _ = hypotheses.generate(feats.stack)
st = verification.frame_stats(feats)
rows = []
for r in regions:
    cx, cy = r.centroid()
    if not (x0 <= cx <= x1 and y0 <= cy <= y1) or r.area < amin:
        continue
    s = analyze(r.mask)
    o = verification.objectness(r, feats, st)
    rows.append((s.q, r, s, o))
rows.sort(key=lambda t: -t[0])
vis = prep.bgr.copy()
for i, (q, r, s, o) in enumerate(rows[:25]):
    cx, cy = r.centroid()
    print(f"#{i:2d} q={q:.3f} {s.best[:3]} cons={s.consistent} rcv={s.radius_cv:.3f} sol={s.solidity:.2f} el={s.elongation:.2f} S4={s.S[3]:.2f} S6={s.S[5]:.2f} "
          f"area={r.area} contr={o['contrast']:.2f} tin={o['t_in']:.2f} E={o['edge']:.2f} sup={o['support']:.2f} c=({cx:.0f},{cy:.0f}) {r.source}")
    if i < 6:
        cv2.drawContours(vis, [r.contour()], -1, [(0, 0, 255), (0, 255, 0), (255, 0, 0), (0, 255, 255), (255, 0, 255), (255, 255, 0)][i], 2)
cv2.imwrite(os.path.join(OUT, "zone_" + name), vis[max(0, y0 - 60):y1 + 60, max(0, x0 - 60):x1 + 60])
