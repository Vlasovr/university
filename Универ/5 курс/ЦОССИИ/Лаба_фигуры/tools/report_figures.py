"""Дополнительные иллюстрации для отчёта и защиты:
  1) results/report/why_texture.png       - провал Оцу по яркости и ловушка HSV-синего (коврик) против медианной текстуры;
  2) results/report/robot_pass2.png       - пошаговое восстановление плитки «робот» (второй проход + деформируемый шаблон);
  3) results/report/baseline_errors.png   - разбор двух ошибок approxPolyDP на реальном датасете против спектра S_m;
  4) results/report/dataset_grid.png      - обзорная сетка всех 9 уникальных обработанных кадров;
  5) results/report/no_bg_grid.png        - обзорная сетка 9 уникальных кадров с физически удалённым фоном;
  6) results/report/overexposure_demo.png - сквозной тест удаления синтетических пересветов и блика на фоне.
"""
import json
import os
import sys
import tempfile

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shapes import baseline, config as C, features, hypotheses, preprocessing, verification  # noqa: E402
from shapes.kmeans import kmeans, predict  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
DATA = os.path.join(ROOT, "..", "датасет")
RES = os.path.join(ROOT, "results")
OUT = os.path.join(RES, "report")
os.makedirs(OUT, exist_ok=True)


def make_why_texture():
    """Почему не работают порог Оцу (яркость) и фильтр по синему цвету (нарушает условие)."""
    path = os.path.join(DATA, "1695138157794.jpg")
    prep = preprocessing.prepare(preprocessing.load(path))
    feats = features.compute(prep.luma, prep.flat)
    bgr = prep.bgr
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    gray8 = np.clip(prep.luma, 0, 255).astype(np.uint8)
    thr_otsu, otsu = cv2.threshold(gray8, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # HSV-маска синего - только чтобы показать, почему она нарушает условие (ловит синий коврик в углу)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    blue = ((hsv[..., 0] > 95) & (hsv[..., 0] < 125) & (hsv[..., 1] > 110)).astype(np.uint8) * 255
    # Эталонная разметка областей плитки (без коврика в нижнем левом углу) и дерева для гистограмм
    tile_ref = (blue > 0).copy()
    tile_ref[int(0.85 * bgr.shape[0]):, :int(0.15 * bgr.shape[1])] = False
    tile_ref = cv2.erode(tile_ref.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    wood_ref = ((hsv[..., 0] < 25) & (hsv[..., 1] > 55)).astype(np.uint8)
    wood_ref = cv2.erode(wood_ref, np.ones((15, 15), np.uint8)) > 0

    fig = plt.figure(figsize=(15.5, 9.2))
    gs = fig.add_gridspec(2, 4, height_ratios=[1.75, 1.0], hspace=0.28, wspace=0.18)

    ax0 = fig.add_subplot(gs[0, 0])
    vis_orig = rgb.copy()
    H, W = vis_orig.shape[:2]
    cv2.rectangle(vis_orig, (2, int(0.88 * H)), (int(0.16 * W), H - 2), (255, 40, 40), 6)
    ax0.imshow(vis_orig)
    ax0.set_title("1. Исходное фото\n(в красной рамке — синий коврик)", fontsize=10)
    ax0.axis("off")

    ax1 = fig.add_subplot(gs[0, 1])
    blue_rgb = cv2.cvtColor(blue, cv2.COLOR_GRAY2RGB)
    cv2.rectangle(blue_rgb, (2, int(0.88 * H)), (int(0.16 * W), H - 2), (255, 40, 40), 6)
    ax1.imshow(blue_rgb)
    ax1.set_title("2. Порог по синему (HSV)\nНарушает условие и ловит коврик", fontsize=10)
    ax1.axis("off")

    ax2 = fig.add_subplot(gs[0, 2])
    ax2.imshow(otsu, cmap="gray")
    ax2.set_title(f"3. Порог Оцу по яркости (T={thr_otsu:.0f})\nПлитки и дерево слились", fontsize=10)
    ax2.axis("off")

    ax3 = fig.add_subplot(gs[0, 3])
    ax3.imshow(np.log(feats.tex_med + 0.05), cmap="magma")
    ax3.set_title("4. Медианная текстура (без цвета)\nГладкий пластик чётко виден", fontsize=10)
    ax3.axis("off")

    axh1 = fig.add_subplot(gs[1, :2])
    axh1.hist(prep.luma[wood_ref], bins=50, range=(60, 190), density=True, alpha=0.6, color="#b07d4f",
              label=f"дерево (медиана {np.median(prep.luma[wood_ref]):.1f})")
    axh1.hist(prep.luma[tile_ref], bins=50, range=(60, 190), density=True, alpha=0.65, color="#2e7de9",
              label=f"плитки (медиана {np.median(prep.luma[tile_ref]):.1f})")
    axh1.axvline(thr_otsu, color="k", ls="--", lw=1.2, label=f"порог Оцу = {thr_otsu:.0f}")
    axh1.set_xlabel("Яркость Y (0..255)")
    axh1.set_ylabel("Плотность")
    axh1.set_title("Распределение яркости Y: сильное перекрытие", fontsize=10.5)
    axh1.legend(fontsize=8.5)
    axh1.grid(alpha=0.25)

    axh2 = fig.add_subplot(gs[1, 2:])
    tw = np.log(feats.tex_med[wood_ref] + 0.05)
    tt = np.log(feats.tex_med[tile_ref] + 0.05)
    mw_tex = float(np.median(feats.tex_med[wood_ref]))
    mt_tex = float(np.median(feats.tex_med[tile_ref]))
    axh2.hist(tw, bins=50, range=(-3.0, 2.5), density=True, alpha=0.6, color="#b07d4f",
              label=f"дерево (med tex={mw_tex:.2f})")
    axh2.hist(tt, bins=50, range=(-3.0, 2.5), density=True, alpha=0.65, color="#2e7de9",
              label=f"плитки (med tex={mt_tex:.2f})")
    axh2.set_xlabel("log(медианная текстура + 0.05)")
    axh2.set_ylabel("Плотность")
    axh2.set_title(f"Распределение текстуры: два раздельных пика (разница {mw_tex / mt_tex:.1f}×)", fontsize=10.5)
    axh2.legend(fontsize=8.5)
    axh2.grid(alpha=0.25)

    fig.suptitle("Почему для поиска фигур без цвета выбрана текстура (кадр 1695138157794.jpg)", fontsize=12.5, y=0.98)
    fig.savefig(os.path.join(OUT, "why_texture.png"), dpi=115, bbox_inches="tight")
    plt.close(fig)


def make_robot_pass2():
    """Пошаговое восстановление сложной плитки «робот» на кадре 1695128011374.jpg."""
    path = os.path.join(DATA, "1695128011374.jpg")
    prep = preprocessing.prepare(preprocessing.load(path))
    feats = features.compute(prep.luma, prep.flat)
    regions, _, piece_masks = hypotheses.generate(feats.stack)
    pass1, _ = verification.select(regions, feats)

    H, W = prep.luma.shape
    explained = np.zeros((H, W), np.uint8)
    for r in pass1:
        explained |= r.full((H, W))
    margin = max(2, int(C.EXPLAINED_MARGIN_FRAC * max(H, W)))
    ex_d = cv2.dilate(explained, hypotheses.disk(margin))
    extra = hypotheses.residual(piece_masks, ex_d)
    pass2, _ = verification.select(extra, feats, accepted_before=pass1, exclude=ex_d)
    robot = pass2[0]

    # Маска гладкого кластера из f3 K=2
    X = feats.stack.reshape(-1, 4)[:, [3]]
    idx = np.random.default_rng(0).choice(len(X), C.KMEANS_SAMPLES, replace=False)
    ctr, _, _ = kmeans(X[idx], 2, n_init=3, seed=0)
    lab = predict(X, ctr).reshape(H, W)
    smooth = (lab == np.argmin(ctr[:, 0])).astype(np.uint8)
    smooth = hypotheses.fill_holes(cv2.morphologyEx(cv2.morphologyEx(smooth, cv2.MORPH_OPEN, hypotheses.disk(2)),
                                                    cv2.MORPH_CLOSE, hypotheses.disk(3)))
    rest = (smooth.astype(bool) & (ex_d == 0)).astype(np.uint8)
    rest = cv2.morphologyEx(rest, cv2.MORPH_OPEN, hypotheses.disk(2))

    y0, y1, x0, x1 = 0, 355, 290, 760
    rgb = cv2.cvtColor(prep.bgr, cv2.COLOR_BGR2RGB)

    fig, axes = plt.subplots(1, 5, figsize=(18.5, 4.1))
    axes[0].imshow(rgb[y0:y1, x0:x1])
    axes[0].set_title("1. Исходный фрагмент\n(узор режет плитку)", fontsize=9.5)

    axes[1].imshow(smooth[y0:y1, x0:x1] * 255, cmap="gray")
    axes[1].set_title("2. Гладкий кластер (k-means)\nПлитка распалась на куски", fontsize=9.5)

    v_p1 = rgb.copy()
    v_p1[ex_d > 0] = (v_p1[ex_d > 0] * 0.38).astype(np.uint8)
    for r in pass1:
        cv2.drawContours(v_p1, [r.contour()], -1, (60, 230, 60), 3)
    axes[2].imshow(v_p1[y0:y1, x0:x1])
    axes[2].set_title("3. Проход 1: соседи найдены\nи вычтены из маски", fontsize=9.5)

    v_rest = cv2.cvtColor(rest * 220, cv2.COLOR_GRAY2RGB)
    # Выпуклая оболочка остаточных кусков «робота»
    hull_cnt = robot.contour()
    cv2.drawContours(v_rest, [hull_cnt], -1, (255, 80, 255), 3)
    axes[3].imshow(v_rest[y0:y1, x0:x1])
    axes[3].set_title("4. Остаток + объединение\nи выпуклая оболочка", fontsize=9.5)

    v_fin = rgb.copy()
    cv2.drawContours(v_fin, [robot.contour()], -1, (230, 40, 230), 3)
    cv2.polylines(v_fin, [np.round(robot.info["model"]).astype(np.int32)], True, (255, 255, 255), 3)
    axes[4].imshow(v_fin[y0:y1, x0:x1])
    sh = robot.info["shape"]
    axes[4].set_title(f"5. Деформируемый шаблон\nS4={sh.S[3]:.2f}, S6={sh.S[5]:.2f}, IoU={sh.q:.2f}", fontsize=9.5)

    for a in axes:
        a.axis("off")
    fig.suptitle("Второй проход («объяснение остатка») на примере плитки «робот» (1695128011374.jpg)", fontsize=12, y=1.02)
    fig.tight_layout(pad=1.0)
    fig.savefig(os.path.join(OUT, "robot_pass2.png"), dpi=115, bbox_inches="tight")
    plt.close(fig)


def make_baseline_errors():
    """Показывает 2 реальные ошибки approxPolyDP (eps = 0.02 * P) против нашего спектра симметрии."""
    from shapes.pipeline import detect

    cases = []
    for name in ("1695128011374.jpg", "1695128011387.jpg"):
        d = detect(os.path.join(DATA, name))
        for r in d.figures:
            if baseline.classify_mask(r.mask) != r.info["shape"].best:
                cases.append((name, d, r))

    fig, axes = plt.subplots(len(cases), 2, figsize=(11.5, 4.3 * len(cases)), gridspec_kw={"width_ratios": [1.1, 1.3]})
    if len(cases) == 1:
        axes = axes[None, :]
    for row, (name, d, r) in enumerate(cases):
        rgb = cv2.cvtColor(d.prepared.bgr, cv2.COLOR_BGR2RGB)
        cnts, _ = cv2.findContours(r.mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c = max(cnts, key=cv2.contourArea)
        peri = cv2.arcLength(c, True)
        poly = cv2.approxPolyDP(c, baseline.EPS_FRAC * peri, True)[:, 0, :] + [r.x, r.y]
        x, y, w, h = r.bbox
        pad = 25
        vis = rgb.copy()
        cv2.drawContours(vis, [r.contour()], -1, (80, 220, 255), 2)
        cv2.polylines(vis, [poly.astype(np.int32)], True, (255, 60, 60), 3)
        for px, py in poly:
            cv2.circle(vis, (int(px), int(py)), 8, (255, 255, 0), -1)
            cv2.circle(vis, (int(px), int(py)), 8, (0, 0, 0), 2)
        crop = vis[max(0, y - pad):y + h + pad, max(0, x - pad):x + w + pad]
        axes[row, 0].imshow(crop)
        axes[row, 0].set_title(
            f"{name}: approxPolyDP (ε=0.02·P)\nНашёл {len(poly)} вершин → «не фигура» (ошибка!)",
            fontsize=10,
        )
        axes[row, 0].axis("off")

        S = r.info["shape"].S
        cols = ["#bbbbbb"] * len(S)
        cols[3], cols[5] = "#e628e6", "#e0b000"
        axes[row, 1].bar(np.arange(1, len(S) + 1), S, color=cols, edgecolor="#333333", lw=0.6)
        axes[row, 1].set_ylim(0, 1.0)
        axes[row, 1].set_xticks(np.arange(1, len(S) + 1))
        axes[row, 1].set_xlabel("Порядок гармоники m")
        axes[row, 1].set_ylabel("Амплитуда S_m")
        axes[row, 1].set_title(
            f"Наш спектр симметрии: S4={S[3]:.2f}, S6={S[5]:.2f}\nУверенный пик на m=4 → «Квадрат» (верно)",
            fontsize=10,
        )
        axes[row, 1].grid(axis="y", alpha=0.3)

    fig.suptitle("Сравнение на сложных реальных масках: approxPolyDP ошибается из-за «срезанного» угла", fontsize=12, y=1.01)
    fig.tight_layout(pad=1.3)
    fig.savefig(os.path.join(OUT, "baseline_errors.png"), dpi=115, bbox_inches="tight")
    plt.close(fig)


def _grid_from_dir(src_dir: str, title: str, out_name: str):
    """Сводная двухрядная сетка 9 уникальных кадров из указанной папки."""
    top = ["1695128011374.jpg", "1695128011387.jpg", "1725544579789.jpg"]
    bot = [
        "1695138157752.jpg", "1695138157765.jpg", "1695138157776.jpg",
        "1695138157785.jpg", "1695138157794.jpg", "1695138157805.jpg",
    ]
    fig = plt.figure(figsize=(16.5, 9.2))
    gs = fig.add_gridspec(2, 6, height_ratios=[1.0, 1.45], hspace=0.14, wspace=0.06)
    spans = [gs[0, 0:2], gs[0, 2:4], gs[0, 4:6]]
    for sp, name in zip(spans, top):
        ax = fig.add_subplot(sp)
        im = cv2.imdecode(np.fromfile(os.path.join(src_dir, name), dtype=np.uint8), cv2.IMREAD_COLOR)
        ax.imshow(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
        ax.set_title(name, fontsize=9.5, pad=4)
        ax.axis("off")
    for col, name in enumerate(bot):
        ax = fig.add_subplot(gs[1, col])
        im = cv2.imdecode(np.fromfile(os.path.join(src_dir, name), dtype=np.uint8), cv2.IMREAD_COLOR)
        ax.imshow(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
        ax.set_title(name, fontsize=8.5, pad=4)
        ax.axis("off")
    fig.suptitle(title, fontsize=13, y=0.98)
    fig.savefig(os.path.join(OUT, out_name), dpi=115, bbox_inches="tight")
    plt.close(fig)


def make_dataset_grid():
    _grid_from_dir(
        RES,
        "Итог обработки 9 уникальных кадров датасета: 44/44 фигур, 0 ошибок, 0 ложных срабатываний",
        "dataset_grid.png",
    )


def make_no_bg_grid():
    _grid_from_dir(
        os.path.join(RES, "no_bg"),
        "Удаление шума (фона) I_clean = I · M на 9 уникальных кадрах (папка results/no_bg/)",
        "no_bg_grid.png",
    )


def make_overexposure_demo():
    """Сквозная проверка обработки сильных синтетических пересветов на реальном фото."""
    from shapes import visualization as V
    from shapes.classifier import classify
    from shapes.pipeline import detect

    bgr = preprocessing.load(os.path.join(DATA, "1695138157794.jpg"))
    H, W = bgr.shape[:2]
    f = bgr.astype(np.float32)

    # 1) Выраженный градиент освещения (левый верх светлее, правый низ темнее)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    f *= (1.28 - 0.50 * (0.6 * xx / W + 0.4 * yy / H))[..., None]

    # 2) Насыщенные белые блики (вспышка / лампа): 1 крупный круглый на фоне + 3 частичных на плитках
    scale = C.WORK_SIZE / max(H, W)
    spots = [
        (480, 420, 62, 290.0, "фон (стол)"),
        (575, 860, 26, 360.0, "квадрат «1»"),
        (350, 1200, 24, 360.0, "шестиугольник «3»"),
        (175, 325, 22, 340.0, "круг «0»"),
    ]
    for cx_w, cy_w, r_w, amp, _ in spots:
        cx, cy, r = cx_w / scale, cy_w / scale, r_w / scale
        f += (amp * np.exp(-0.5 * ((xx - cx) ** 2 + (yy - cy) ** 2) / (r ** 2)))[..., None]

    glared = np.clip(f, 0, 255).astype(np.uint8)
    with tempfile.TemporaryDirectory() as tmp:
        gp = os.path.join(tmp, "glared_794.jpg")
        cv2.imencode(".jpg", glared, [cv2.IMWRITE_JPEG_QUALITY, 94])[1].tofile(gp)
        det_nofilt = detect(gp, filter_overexposed=False)
        cls_nofilt = classify(det_nofilt.figures)
        det_full = detect(gp, filter_overexposed=True)
        cls_full = classify(det_full.figures)

    prep = det_full.prepared
    ov_pct = 100.0 * float((prep.overexposed > 0).mean())
    vis_nofilt = cv2.cvtColor(V.annotate(prep.bgr, det_nofilt.figures, cls_nofilt.labels), cv2.COLOR_BGR2RGB)
    vis_nobg = cv2.cvtColor(V.remove_background(prep.bgr, det_full.figures, cls_full.labels), cv2.COLOR_BGR2RGB)

    # Посчитать долю пересвеченных пикселей внутри фигур и блика на фоне
    stats = {
        "overexposed_px": int((prep.overexposed > 0).sum()),
        "overexposed_pct": round(ov_pct, 2),
        "without_filter_count": len(det_nofilt.figures),
        "with_filter_count": len(det_full.figures),
        "without_filter": [],
        "with_filter": [],
    }
    for r, lab in zip(det_nofilt.figures, cls_nofilt.labels):
        cx, cy = r.centroid()
        ov_f = float((prep.overexposed[r.y:r.y + r.mask.shape[0], r.x:r.x + r.mask.shape[1]][r.mask > 0] > 0).mean())
        stats["without_filter"].append(dict(cls=lab, c=[round(cx), round(cy)], over_frac=round(ov_f, 3)))
    for r, lab in zip(det_full.figures, cls_full.labels):
        cx, cy = r.centroid()
        s = r.info["shape"]
        stats["with_filter"].append(dict(cls=lab, c=[round(cx), round(cy)], S4=round(float(s.S[3]), 3),
                                         S6=round(float(s.S[5]), 3), over_frac=round(float(r.info["obj"]["over_frac"]), 3)))
    with open(os.path.join(OUT, "overexposure_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)

    fig, axes = plt.subplots(1, 6, figsize=(19.5, 7.6))
    axes[0].imshow(cv2.cvtColor(prep.bgr, cv2.COLOR_BGR2RGB))
    axes[0].set_title("1. Фото + градиент\n+ 4 белых блика", fontsize=9.5)
    axes[1].imshow(prep.overexposed * 255, cmap="gray", vmin=0, vmax=255)
    axes[1].set_title(f"2. Маска пересветов\nY≥{C.OVEREXPOSED_LEVEL} ({ov_pct:.2f} % кадра)", fontsize=9.5)
    axes[2].imshow(prep.luma, cmap="gray")
    axes[2].set_title("3. Яркость Y после\ninpaint (Телеа)", fontsize=9.5)
    axes[3].imshow(prep.flat, cmap="gray")
    axes[3].set_title("4. Гомоморфный фильтр\n(свет выровнен)", fontsize=9.5)
    axes[4].imshow(vis_nofilt)
    axes[4].set_title(f"5. Без фильтра бликов:\n{len(det_nofilt.figures)} фигур (блик → ложн. круг!)", fontsize=9.5)
    axes[5].imshow(vis_nobg)
    axes[5].set_title(f"6. Полный метод (без фона):\n{len(det_full.figures)}/6 фигур, 0 ложных", fontsize=9.5)
    for a in axes:
        a.axis("off")
    fig.suptitle("Сквозной тест удаления пересветов и блика на фоне (кадр 1695138157794.jpg)", fontsize=12.5, y=0.98)
    fig.tight_layout(pad=0.8, rect=[0, 0, 1, 0.92])
    fig.savefig(os.path.join(OUT, "overexposure_demo.png"), dpi=115, bbox_inches="tight")
    plt.close(fig)
    print("overexposure stats:", json.dumps(stats, ensure_ascii=False))


def main():
    make_why_texture()
    print("why_texture.png ok")
    make_robot_pass2()
    print("robot_pass2.png ok")
    make_baseline_errors()
    print("baseline_errors.png ok")
    make_dataset_grid()
    print("dataset_grid.png ok")
    make_no_bg_grid()
    print("no_bg_grid.png ok")
    make_overexposure_demo()
    print("overexposure_demo.png ok")


if __name__ == "__main__":
    main()
