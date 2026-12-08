"""Стресс-тест классификатора на синтетических фигурах.

Сравниваются три способа отнести маску к классу:
  * наш: отбеливание + спектр (S4, S6) + k-средних с теоретическими центрами;
  * наш без отбеливания (чтобы показать, зачем оно нужно);
  * approxPolyDP + подсчёт вершин (учебный способ).
Факторы: наклон камеры, скругление углов, шум границы, малый размер.

Запуск: python tools/stress_test.py  ->  results/stress_test.png, results/stress_test.md
"""
import os
import sys

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shapes import baseline  # noqa: E402
from shapes import config as C  # noqa: E402
from shapes.classifier import classify_features  # noqa: E402
from shapes.hypotheses import fill_holes  # noqa: E402
from shapes.symmetry import analyze  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "results")
RNG = np.random.default_rng(42)
N_PER_CLASS = 40


def render(kind, R=80, tilt=1.0, round_frac=0.0, noise=0.0):
    """Бинарная маска фигуры с поворотом, аффинным «наклоном», скруглением углов и шумом границы."""
    if kind == "circle":
        a = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    else:
        n = 4 if kind == "square" else 6
        a = RNG.uniform(0, 2 * np.pi) + np.arange(n) * 2 * np.pi / n
    pts = np.stack([np.cos(a), np.sin(a)], 1) * R
    phi = RNG.uniform(0, np.pi)                           # ось наклона - случайная
    Rm = np.array([[np.cos(phi), -np.sin(phi)], [np.sin(phi), np.cos(phi)]])
    A = Rm @ np.diag([1.0, tilt]) @ Rm.T
    pts = pts @ A.T
    size = int(2 * R + 40)
    m = np.zeros((size, size), np.float32)
    cv2.fillPoly(m, [np.round((pts + size / 2) * 16).astype(np.int32)], 1.0, cv2.LINE_AA, 4)
    if round_frac > 0 and kind != "circle":
        side = 2 * R * np.sin(np.pi / (4 if kind == "square" else 6))
        r = max(1, int(round_frac * side))
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        m = cv2.morphologyEx((m > 0.5).astype(np.uint8), cv2.MORPH_OPEN, k).astype(np.float32)
    if noise > 0:
        m = cv2.GaussianBlur(m, (0, 0), 1.0) + RNG.normal(0, noise, m.shape).astype(np.float32)
        m = cv2.GaussianBlur(m, (0, 0), 0.7)
    mb = fill_holes((m > 0.5).astype(np.uint8))          # как в основном конвейере
    n, cc, st, _ = cv2.connectedComponentsWithStats(mb)
    return (cc == 1 + np.argmax(st[1:, 4])).astype(np.uint8) if n > 1 else mb


def ours(masks, whiten=True):
    X = np.array([[s.S[3], s.S[5]] for s in (analyze(m, whiten=whiten) for m in masks)])
    idx, _, _ = classify_features(X)
    return [C.CLASSES[i] for i in idx]


def evaluate(factor, values, **fixed):
    rows = []
    for v in values:
        params = dict(fixed, **{factor: v})
        masks, truth = [], []
        for kind in C.CLASSES:
            for _ in range(N_PER_CLASS):
                masks.append(render(kind, **params))
                truth.append(kind)
        acc = lambda pred: float(np.mean([p == t for p, t in zip(pred, truth)]))  # noqa: E731
        rows.append((v, acc(ours(masks)), acc(ours(masks, whiten=False)),
                     acc([baseline.classify_mask(m) for m in masks])))
        print(factor, v, rows[-1][1:])
    return rows


def whitening_demo(path):
    m = render("hexagon", R=90, tilt=0.55)
    s = analyze(m, keep_whitened=True)
    s0 = analyze(m, whiten=False)
    fig, ax = plt.subplots(1, 3, figsize=(12.5, 4.9))
    ax[0].imshow(m, cmap="gray")
    ax[0].set_title(f"Шестиугольник под наклоном камеры\nбез отбеливания: S4={s0.S[3]:.2f}, S6={s0.S[5]:.2f}", pad=10)
    ax[1].imshow(s.whitened, cmap="gray")
    ax[1].set_title(f"После отбеливания C^(-1/2)\nS4={s.S[3]:.2f}, S6={s.S[5]:.2f}", pad=10)
    ax[2].imshow(m, cmap="gray")
    for kind, col in (("circle", "orange"), ("square", "magenta"), ("hexagon", "gold")):
        T = np.vstack([s.templates[kind], s.templates[kind][:1]])
        ax[2].plot(T[:, 0], T[:, 1], color=col, lw=2, label=f"{C.CLASS_NAMES_RU[kind]}: IoU={s.iou[kind]:.3f}")
    ax[2].legend(fontsize=8, loc="lower right")
    ax[2].set_title("Шаблоны (поворот из фазы Z4 / Z6),\nвозвращённые в исходные координаты", pad=10)
    for a in ax:
        a.axis("off")
    fig.tight_layout(pad=1.5)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    tests = [
        ("tilt", [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4], "Наклон камеры (сжатие по оси)", dict(round_frac=0.1, noise=0.15)),
        ("round_frac", [0.0, 0.1, 0.2, 0.3, 0.4], "Скругление углов (доля стороны)", dict(tilt=0.9, noise=0.15)),
        ("noise", [0.0, 0.2, 0.4, 0.6, 0.8], "Шум границы (СКО)", dict(tilt=0.9, round_frac=0.1)),
        ("R", [80, 40, 20, 12, 8], "Радиус фигуры, px", dict(tilt=0.9, round_frac=0.1, noise=0.15)),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(19, 4.6))
    md = ["# Стресс-тест классификатора (синтетика)", "",
          f"По {N_PER_CLASS} фигур каждого класса на точку, случайный поворот и ось наклона.", ""]
    for ax, (factor, values, title, fixed) in zip(axes, tests):
        rows = evaluate(factor, values, **fixed)
        v = [r[0] for r in rows]
        ax.plot(v, [r[1] for r in rows], "o-", color="#d020d0", lw=2, label="спектр + отбеливание (наш)")
        ax.plot(v, [r[2] for r in rows], "s--", color="#888888", label="спектр без отбеливания")
        ax.plot(v, [r[3] for r in rows], "^-", color="#2a7fd4", label="approxPolyDP (учебный)")
        ax.set_title(title)
        ax.set_ylim(0, 1.03)
        ax.set_ylabel("точность")
        ax.grid(alpha=0.3)
        if factor in ("tilt", "R"):
            ax.invert_xaxis()
        md += [f"## {title}", "", f"Прочие условия: {fixed}", "",
               "| значение | наш | без отбеливания | approxPolyDP |", "|---|---|---|---|"]
        md += [f"| {r[0]} | {r[1]:.3f} | {r[2]:.3f} | {r[3]:.3f} |" for r in rows] + [""]
    axes[0].legend(loc="lower left", fontsize=9)
    fig.suptitle("Устойчивость классификации к искажениям (выше - лучше)")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "stress_test.png"), dpi=100)
    with open(os.path.join(OUT, "stress_test.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    whitening_demo(os.path.join(OUT, "whitening_synthetic.png"))
    print("готово")


if __name__ == "__main__":
    main()
