"""Отладка: печать всех гипотез, прошедших проверку формой, с признаками объектности."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shapes.pipeline import detect  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "..", "..", "датасет")
OUT = os.environ.get("OUT", "/tmp/shapes_debug")
os.makedirs(OUT, exist_ok=True)

names = sys.argv[1:] or ["1695128011374.jpg"]
for name in names:
    d = detect(os.path.join(DATA, name))
    print(f"\n{name}: {d.n_hypotheses} гипотез, {len(d.figures)} фигур, {d.seconds:.1f} c")
    vis = d.prepared.bgr.copy()
    shown = [r for r in d.checked if "obj" in r.info]
    shown.sort(key=lambda r: -r.info["shape"].q)
    drawn = []
    for r in shown:
        if any(abs(r.x - a.x) < 6 and abs(r.y - a.y) < 6 and abs(r.area - a.area) < 0.05 * a.area for a in drawn):
            continue
        drawn.append(r)
        o, s = r.info["obj"], r.info["shape"]
        i = len(drawn) - 1
        cx, cy = r.centroid()
        print(f"  #{i:2d} {r.info['status']:12s} q={s.q:.3f} {s.best[:3]} S4={s.S[3]:.2f} S6={s.S[5]:.2f} "
              f"contr={o['contrast']:5.2f} tin={o['t_in']:.2f} E={o['edge']:.2f} sup={o['support']:.2f} "
              f"c=({cx:.0f},{cy:.0f}) {r.source}")
        col = (0, 200, 0) if r.info["status"] == "ok" else (0, 0, 255)
        cv2.drawContours(vis, [r.contour()], -1, col, 2)
        cv2.putText(vis, str(i), (int(cx) - 8, int(cy) + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 3)
    for r in d.checked:
        if "final_reject" in r.info:
            fr = r.info["final_reject"]
            print(f"  REJECT c={tuple(int(v) for v in r.centroid())} q={fr['q']:.3f} cons={fr['consistent']} tin={fr['t_in']:.2f} msup={fr['msup']:.2f}")
    for r in d.figures:
        s = r.info["shape"]
        print(f"  FINAL q={s.q:.3f} {s.best} S4={s.S[3]:.2f} S6={s.S[5]:.2f} c={tuple(int(v) for v in r.centroid())} sup={r.info['obj']['support']:.2f} msup={r.info['model_support']:.2f} pass={r.info.get('pass')}")
        cv2.drawContours(vis, [r.contour()], -1, (255, 0, 255), 3)
    cv2.imwrite(os.path.join(OUT, name), cv2.resize(vis, None, fx=0.6, fy=0.6))
    fin = d.prepared.bgr.copy()
    for r in d.figures:
        s = r.info["shape"]
        cv2.drawContours(fin, [r.contour()], -1, (0, 0, 255) if r.info.get("pass") == 1 else (255, 0, 255), 3)
        cx, cy = r.centroid()
        cv2.polylines(fin, [np.round(r.info["model"]).astype(np.int32)], True, (255, 255, 255), 2)
        cv2.putText(fin, f"{s.best[:3]} {s.q:.2f}", (int(cx) - 40, int(cy)), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    cv2.imwrite(os.path.join(OUT, "final_" + name), cv2.resize(fin, None, fx=0.6, fy=0.6))
