"""Визуализация результатов: подписи на фото, удаление фона, отладочные панели и графики.

Использует Pillow (DejaVu Sans) для корректной отрисовки кириллицы, так как встроенный
cv2.putText поддерживает только ASCII. Matplotlib работает в безэкранном режиме Agg.
"""
import os

import cv2
import matplotlib

matplotlib.use("Agg")                                             # сохраняем в файлы без GUI-окна
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from . import config as C  # noqa: E402

# Палитра контуров и подписей по классам (RGB): контрастирует с синими плитками и деревом
COLORS = {
    "circle": (255, 150, 0),
    "square": (230, 40, 230),
    "hexagon": (255, 215, 0),
    "не фигура": (160, 160, 160),
}
_FONT_PATH = font_manager.findfont("DejaVu Sans")                 # шрифт с поддержкой кириллицы


def _font(size: int) -> ImageFont.FreeTypeFont:
    """Загружает TrueType-шрифт нужного кегля."""
    return ImageFont.truetype(_FONT_PATH, max(10, size))


def _dashed(draw: ImageDraw.ImageDraw, pts: np.ndarray, color: tuple, width: int, dash: int = 10):
    """Рисует замкнутый пунктирный многоугольник (для подогнанной идеальной модели)."""
    pts = np.vstack([pts, pts[:1]])                               # замыкаем последнюю вершину на первую
    for a, b in zip(pts[:-1], pts[1:]):
        L = np.hypot(*(b - a))                                    # длина ребра
        n = max(1, int(L / dash))                                 # число штрихов и пробелов
        for i in range(0, n, 2):                                  # рисуем только чётные сегменты
            p0 = a + (b - a) * i / n
            p1 = a + (b - a) * min(i + 1, n) / n
            draw.line([tuple(p0), tuple(p1)], fill=color, width=width)


def annotate(bgr: np.ndarray, figures: list, labels: list, show_model: bool = True) -> np.ndarray:
    """Наносит на изображение полупрозрачную заливку, контур, пунктирную модель и подпись класса."""
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    overlay = rgb.copy()
    for r, lab in zip(figures, labels):
        col = COLORS.get(lab, COLORS["не фигура"])
        cv2.drawContours(overlay, [r.contour()], -1, col, -1)     # заливка внутри контура
    rgb = cv2.addWeighted(overlay, 0.15, rgb, 0.85, 0)            # 15 % прозрачности (чёрный фон остаётся 0)

    img = Image.fromarray(rgb)
    draw = ImageDraw.Draw(img)
    scale = max(bgr.shape[:2]) / 1600                             # адаптация кегля под размер кадра
    font = _font(int(30 * scale))
    small = _font(int(18 * scale))

    for r, lab in zip(figures, labels):
        col = COLORS.get(lab, COLORS["не фигура"])
        cnt = r.contour()[:, 0, :]
        draw.line([tuple(p) for p in np.vstack([cnt, cnt[:1]])], fill=col, width=max(2, int(4 * scale)))
        if show_model and "model" in r.info:
            _dashed(draw, r.info["model"], (255, 255, 255), max(1, int(2 * scale)))

        cx, cy = r.centroid()
        text = C.CLASS_NAMES_RU.get(lab, lab)                     # основная строка: имя класса
        s = r.info["shape"]
        sub = f"S4={s.S[3]:.2f}  S6={s.S[5]:.2f}"                 # подстрока: значения гармоник
        tw = draw.textlength(text, font=font)
        sw = draw.textlength(sub, font=small)
        w = max(tw, sw) + 12 * scale                              # ширина тёмной плашки
        h = 30 * scale + 22 * scale + 10 * scale                  # высота плашки
        x0, y0 = cx - w / 2, cy - h / 2
        draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=6 * scale, fill=(20, 20, 20))
        draw.text((cx - tw / 2, y0 + 3 * scale), text, font=font, fill=col)
        draw.text((cx - sw / 2, y0 + 36 * scale), sub, font=small, fill=(235, 235, 235))

    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def remove_background(bgr: np.ndarray, figures: list, labels=None, show_model: bool = True) -> np.ndarray:
    """Физически удаляет шум (фон): I_clean = I * M (вне найденных фигур - чёрный цвет).

    Если переданы labels, поверх очищенного кадра наносятся контуры, модели и подписи.
    """
    mask = np.zeros(bgr.shape[:2], np.uint8)
    for r in figures:
        mask |= r.full(mask.shape)                                # объединённая маска всех фигур
    clean = np.zeros_like(bgr)                                    # чёрный фон (0, 0, 0)
    clean[mask > 0] = bgr[mask > 0]                               # переносим только пиксели фигур
    if labels is not None:
        return annotate(clean, figures, labels, show_model=show_model)
    return clean


def _label_map_rgb(labels: np.ndarray) -> np.ndarray:
    """Раскрашивает карту кластеров k-means в оттенки серого (без синего, чтобы не путать с плитками)."""
    pal = np.array(
        [[40, 40, 40], [235, 235, 235], [140, 140, 140], [230, 140, 40], [90, 180, 90]],
        dtype=np.uint8,
    )
    return pal[labels % len(pal)]


def debug_panel(det, labels: list, path: str):
    """Сохраняет 8-шаговую отладочную панель (2x4) всех этапов обработки одного кадра."""
    prep, feats = det.prepared, det.feats
    is_land = prep.luma.shape[1] > prep.luma.shape[0]             # альбомная или портретная ориентация
    fig, axes = plt.subplots(2, 4, figsize=(21, 9.5) if is_land else (16.5, 13.5))
    ax = axes.ravel()

    ax[0].imshow(prep.luma, cmap="gray")
    ax[0].set_title("1. Яркость Y (без цвета)\n+ сглаживание Гаусса", fontsize=9.5)

    ov_pct = 100.0 * float((prep.overexposed > 0).mean())         # доля насыщенных пикселей, %
    ax[1].imshow(prep.overexposed * 255, cmap="gray", vmin=0, vmax=255)
    ax[1].set_title(f"2. Маска пересветов (Y≥{C.OVEREXPOSED_LEVEL})\nнасыщено: {ov_pct:.3f} %", fontsize=9.5)

    ax[2].imshow(prep.flat, cmap="gray")
    ax[2].set_title("3. Гомоморфный ДПФ-фильтр:\nосвещение выровнено", fontsize=9.5)

    ax[3].imshow(np.log(feats.tex_med + 0.05), cmap="magma")
    ax[3].set_title("4. Медианная текстура:\nпластик тёмный, фон светлый", fontsize=9.5)

    key = ((3,), 3) if ((3,), 3) in det.maps else (next(iter(det.maps)) if det.maps else None)
    if key is not None:
        ax[4].imshow(_label_map_rgb(det.maps[key]))
        ax[4].set_title(f"5. k-средних: признаки {key[0]}, K={key[1]}\n(одна из 12 карт гипотез)", fontsize=9.5)

    hyp = cv2.cvtColor(prep.bgr, cv2.COLOR_BGR2RGB) // 2          # затемнённый фон для контраста контуров
    for r in det.checked:
        st = r.info.get("status")
        if st == "форма":
            continue                                              # не захламляем заведомо кривыми пятнами
        col = (40, 220, 40) if st == "принята" else (230, 50, 50)
        cv2.drawContours(hyp, [r.contour()], -1, col, 1)
    for r in det.figures:
        cv2.drawContours(hyp, [r.contour()], -1, (40, 255, 40), 3)
    n_shape = sum(1 for r in det.checked if r.info.get("status") != "форма")
    ax[5].imshow(hyp)
    ax[5].set_title(f"6. Гипотез: {det.n_hypotheses}, форма: {n_shape},\nприняты: {len(det.figures)} (зелёные)", fontsize=9.5)

    ax[6].imshow(cv2.cvtColor(remove_background(prep.bgr, det.figures, labels=None), cv2.COLOR_BGR2RGB))
    ax[6].set_title("7. Фон удалён (I · M):\nтолько найденные фигуры", fontsize=9.5)

    ax[7].imshow(cv2.cvtColor(annotate(prep.bgr, det.figures, labels), cv2.COLOR_BGR2RGB))
    ax[7].set_title("8. Итог: подписи на фото\n+ деформируемый шаблон", fontsize=9.5)

    for a in ax:
        a.axis("off")
    fig.tight_layout(pad=0.9)
    fig.savefig(path, dpi=85, bbox_inches="tight")
    plt.close(fig)


def spectra_panel(det, labels: list, path: str):
    """Для каждой найденной фигуры рисует миниатюру и столбчатый спектр S_1..S_12."""
    n = len(det.figures)
    if n == 0:
        return
    fig, axes = plt.subplots(2, n, figsize=(2.6 * n, 5.2), squeeze=False)
    rgb = cv2.cvtColor(det.prepared.bgr, cv2.COLOR_BGR2RGB)
    for k, (r, lab) in enumerate(zip(det.figures, labels)):
        x, y, w, h = r.bbox
        pad = int(0.1 * max(w, h))                                # 10 % поля вокруг фигуры
        crop = rgb[max(0, y - pad):y + h + pad, max(0, x - pad):x + w + pad]
        axes[0, k].imshow(crop)
        axes[0, k].set_title(C.CLASS_NAMES_RU.get(lab, lab), fontsize=10)
        axes[0, k].axis("off")

        S = r.info["shape"].S
        cols = ["#bbbbbb"] * len(S)
        cols[3], cols[5] = "#e628e6", "#e0b000"                   # выделяем m=4 (пурпур) и m=6 (жёлтый)
        axes[1, k].bar(np.arange(1, len(S) + 1), S, color=cols)
        axes[1, k].set_ylim(0, 1)
        axes[1, k].set_xticks([1, 4, 6, 8, 12])
        axes[1, k].set_xlabel("m")
        if k == 0:
            axes[1, k].set_ylabel("S_m")
    fig.suptitle("Спектр симметрии границы: пик на m=4 - квадрат, на m=6 - шестиугольник, нет пиков - круг", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=90)
    plt.close(fig)


def scatter_classes(cls, path: str):
    """Диаграмма рассеяния всех найденных объектов в плоскости (S4, S6) и сдвиг центров k-means."""
    X = cls.X
    fig, ax = plt.subplots(figsize=(7, 6.5))
    for c in C.CLASSES + ("не фигура",):
        idx = [i for i, l in enumerate(cls.labels) if l == c]
        if idx:
            ax.scatter(
                X[idx, 0], X[idx, 1], s=40,
                color=np.array(COLORS[c]) / 255, edgecolor="k",
                label=f"{C.CLASS_NAMES_RU.get(c, c)} ({len(idx)})",
            )
    for c in C.CLASSES:
        a = C.ANCHORS[c]                                          # теоретический старт (*)
        m = cls.centers[c]                                        # итоговый центр после сходимости (X)
        ax.scatter(*a, marker="*", s=300, color=np.array(COLORS[c]) / 255, edgecolor="k")
        ax.annotate("", xy=m, xytext=a, arrowprops=dict(arrowstyle="->", color="k"))
        ax.scatter(*m, marker="X", s=120, color="k")
    ax.set_xlabel("S4 (4-кратная симметрия)")
    ax.set_ylabel("S6 (6-кратная симметрия)")
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(-0.05, 1.05)
    ax.set_title("k-средних в пространстве (S4, S6)\n* - теоретический старт центра, X - итоговый центр")
    ax.grid(alpha=0.3)
    ax.legend(loc="center right")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def whitening_demo(region, path: str):
    """Иллюстрация отбеливания реальной маски и наложения трёх шаблонов по фазе Z4 / Z6."""
    from .symmetry import analyze
    s = analyze(region.mask, keep_whitened=True)
    fig, ax = plt.subplots(1, 3, figsize=(12, 4.2))
    ax[0].imshow(region.mask, cmap="gray")
    ax[0].set_title(f"Маска области (вытянутость {s.elongation:.2f})")
    ax[1].imshow(s.whitened, cmap="gray")
    ax[1].set_title("После отбеливания C^(-1/2)")
    ax[2].imshow(region.mask, cmap="gray")
    for kind, col in (("circle", "orange"), ("square", "magenta"), ("hexagon", "gold")):
        T = np.vstack([s.templates[kind], s.templates[kind][:1]])
        ax[2].plot(T[:, 0], T[:, 1], color=col, lw=2, label=f"{C.CLASS_NAMES_RU[kind]}: IoU={s.iou[kind]:.3f}")
    ax[2].legend(fontsize=8, loc="lower right")
    ax[2].set_title("Шаблоны, повёрнутые по фазе Z4 / Z6")
    for a in ax:
        a.axis("off")
    fig.tight_layout(pad=1.4)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


def objectness_plot(unique_dets: list, path: str):
    """График разделения принятых фигур и отклонённых гипотез в пространстве признаков объектности."""
    rej = [
        r.info["obj"] for d in unique_dets for r in d.checked
        if r.info.get("status") == "объектность" and "obj" in r.info
    ]
    acc = [r.info["obj"] for d in unique_dets for r in d.figures if "obj" in r.info]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2))

    # Левая панель: внутренняя текстура t_in против поддержки границы
    ax = axes[0]
    if rej:
        ax.scatter(
            [min(o["t_in"], 3.0) for o in rej], [o["support"] for o in rej],
            s=22, marker="x", color="#d64040", alpha=0.65,
            label=f"отклонены по объектности ({len(rej)})",
        )
    if acc:
        ax.scatter(
            [o["t_in"] for o in acc], [o["support"] for o in acc],
            s=48, color="#23a047", edgecolor="k", zorder=5,
            label=f"принятые фигуры ({len(acc)})",
        )
    ax.axvline(C.INNER_TEXTURE_MAX, color="#333333", ls="--", lw=1.3,
               label=f"пороги: t_in ≤ {C.INNER_TEXTURE_MAX}, sup ≥ {C.EDGE_SUPPORT_MIN}")
    ax.axhline(C.EDGE_SUPPORT_MIN, color="#333333", ls="--", lw=1.3)
    ax.set_xlabel("Внутренняя текстура t_in (доля медианы кадра; обрезка на 3.0)")
    ax.set_ylabel("Поддержка границы (доля контура на перепаде)")
    ax.set_title("Отбор по гладкости внутри и наличию границы")
    ax.set_xlim(-0.05, 3.1)
    ax.set_ylim(-0.02, 1.05)
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right", fontsize=8.5)

    # Правая панель: внутренняя текстура t_in против текстурного контраста с окружением
    ax = axes[1]
    if rej:
        ax.scatter(
            [min(o["t_in"], 3.0) for o in rej], [min(o["contrast"], 10.0) for o in rej],
            s=22, marker="x", color="#d64040", alpha=0.65,
            label=f"отклонены по объектности ({len(rej)})",
        )
    if acc:
        ax.scatter(
            [o["t_in"] for o in acc], [min(o["contrast"], 10.0) for o in acc],
            s=48, color="#23a047", edgecolor="k", zorder=5,
            label=f"принятые фигуры ({len(acc)})",
        )
    ax.axvline(C.INNER_TEXTURE_MAX, color="#333333", ls="--", lw=1.3,
               label=f"пороги: t_in ≤ {C.INNER_TEXTURE_MAX}, контраст ≥ {C.TEXTURE_CONTRAST_MIN}")
    ax.axhline(C.TEXTURE_CONTRAST_MIN, color="#333333", ls="--", lw=1.3)
    ax.set_xlabel("Внутренняя текстура t_in (доля медианы кадра; обрезка на 3.0)")
    ax.set_ylabel("Текстурный контраст (снаружи + 0.1) / (внутри + 0.1)")
    ax.set_title("Отбор по текстурному контрасту с окружением")
    ax.set_xlim(-0.05, 3.1)
    ax.set_ylim(0, 10.3)
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right", fontsize=8.5)

    fig.suptitle(f"Проверка «объектности» гипотез без цвета ({len(unique_dets)} уникальных кадров)", fontsize=12)
    fig.tight_layout(pad=1.4)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


def ensure_dir(path: str) -> str:
    """Создаёт директорию (включая родительские) и возвращает её путь."""
    os.makedirs(path, exist_ok=True)
    return path
