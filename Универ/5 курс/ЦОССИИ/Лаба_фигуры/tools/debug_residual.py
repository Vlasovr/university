"""Отладка второго прохода: гипотезы-остатки в зоне (координаты рабочего кадра)."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shapes import config as C  # noqa: E402
from shapes import features, hypotheses, preprocessing, verification  # noqa: E402
from shapes.symmetry import analyze  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "..", "..", "датасет")
OUT = os.environ.get("OUT", "/tmp/shapes_debug")
os.makedirs(OUT, exist_ok=True)
if len(sys.argv) >= 6:
    name, x0, y0, x1, y1 = sys.argv[1], *map(int, sys.argv[2:6])
else:
    name, x0, y0, x1, y1 = "1695128011374.jpg", 380, 20, 600, 230
prep = preprocessing.prepare(preprocessing.load(os.path.join(DATA, name)))
feats = features.compute(prep.luma, prep.flat)
regions, _, piece_masks = hypotheses.generate(feats.stack)
figs, _ = verification.select(regions, feats)
explained = np.zeros(prep.luma.shape, np.uint8)
for r in figs:
    explained |= r.full(explained.shape)
margin = max(2, int(C.EXPLAINED_MARGIN_FRAC * max(explained.shape)))
ex = cv2.dilate(explained, hypotheses.disk(margin))
extra = hypotheses.residual(piece_masks, ex)
st = verification.frame_stats(feats)
rows = []
for r in extra:
    cx, cy = r.centroid()
    if not (x0 <= cx <= x1 and y0 <= cy <= y1):
        continue
    s = analyze(r.mask)
    o = verification.objectness(r, feats, st, exclude=ex)
    rows.append((s.q, r, s, o))
rows.sort(key=lambda t: -t[0])
vis = prep.bgr.copy()
vis[ex > 0] = (vis[ex > 0] * 0.4).astype(np.uint8)
for i, (q, r, s, o) in enumerate(rows[:20]):
    cx, cy = r.centroid()
    print(f"#{i:2d} q={q:.3f} {s.best[:3]} cons={s.consistent} sol={s.solidity:.2f} el={s.elongation:.2f} S4={s.S[3]:.2f} S6={s.S[5]:.2f} "
          f"area={r.area} contr={o['contrast']:.2f} tin={o['t_in']:.2f} E={o['edge']:.2f} sup={o['support']:.2f} c=({cx:.0f},{cy:.0f}) {r.source}")
    if i < 4:
        cv2.drawContours(vis, [r.contour()], -1, [(0, 0, 255), (0, 255, 0), (255, 0, 0), (0, 255, 255)][i], 2)
for src, m in piece_masks[:2]:
    rest = (m.astype(bool) & (ex == 0))
    vis[rest & (np.indices(rest.shape).sum(0) % 6 == 0)] = (255, 255, 255)
cv2.imwrite(os.path.join(OUT, "rest_" + name), vis[max(0, y0 - 150):y1 + 150, max(0, x0 - 150):x1 + 150])

more, checked = verification.select(extra, feats, accepted_before=figs, exclude=ex)
for r in checked:
    cx, cy = r.centroid()
    if x0 <= cx <= x1 and y0 <= cy <= y1:
        print("status:", r.info.get("status"), f"q={r.info['shape'].q:.3f}", r.source)
for r in more:
    print("ACCEPTED", r.centroid(), r.info["shape"].q)
st2 = verification.frame_stats(feats)
for q, r, s, o in rows[:2]:
    rr = verification.evaluate(verification.refine(r, feats), feats, st2, ex)
    print("refined:", f"q={rr.info['shape'].q:.3f} cons={rr.info['shape'].consistent} tin={rr.info['obj']['t_in']:.2f} el={rr.info['shape'].elongation:.2f}")
if not rows:
    sys.exit(0)
vis2 = prep.bgr.copy()
r0 = rows[0][1]
cv2.drawContours(vis2, [r0.contour()], -1, (0, 0, 255), 1)
rr = r0
for it in range(3):
    rr = verification.refine(rr, feats)
    cv2.drawContours(vis2, [rr.contour()], -1, [(0, 255, 0), (255, 0, 0), (0, 255, 255)][it], 1)
    print("iter", it, analyze(rr.mask).q)
s0 = analyze(r0.mask)
T = s0.templates[s0.best] + [r0.x, r0.y]
cv2.polylines(vis2, [np.round(T).astype(np.int32)], True, (255, 255, 255), 1)
crop = vis2[max(0, y0 - 100):y1 + 100, max(0, x0 - 100):x1 + 100]
cv2.imwrite(os.path.join(OUT, "refine_" + name), cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))
