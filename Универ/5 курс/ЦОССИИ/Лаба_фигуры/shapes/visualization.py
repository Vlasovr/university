"""Визуализация результатов: подписи на фото, удаление фона, отладочные панели и графики.

Встроенная функция cv2.putText в OpenCV не поддерживает кириллицу, поэтому подписи
классов («Круг», «Квадрат», «Шестиугольник») выводятся через Pillow шрифтом
DejaVu Sans. Библиотека Matplotlib переводится в безэкранный режим Agg для
сохранения графиков напрямую в файлы без создания GUI-окон.
"""
import os

import cv2
import matplotlib

matplotlib.use("Agg")                                 # безэкранный бэкенд (до импорта pyplot)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from . import config as C  # noqa: E402

# Контрастная RGB-палитра контуров и плашек (хорошо видна на синем пластике и дереве).
COLORS = {
    "circle": (255, 150, 0),
    "square": (230, 40, 230),
    "hexagon": (255, 215, 0),
    "не фигура": (160, 160, 160),
}
_FONT_PATH = font_manager.findfont("DejaVu Sans")     # путь к системному TrueType-шрифту


def _font(size: int) -> ImageFont.FreeTypeFont:
    """Загружает TrueType-шрифт DejaVu Sans заданного размера (не менее 10 пт)."""
    return ImageFont.truetype(_FONT_PATH, max(10, size))


def _dashed(draw: ImageDraw.ImageDraw, pts: np.ndarray, color: tuple, width: int, dash: int = 10):
    """Рисует замкнутый пунктирный многоугольник (контур подогнанного шаблона).

    Параметры:
        draw:  контекст рисования Pillow ImageDraw.
        pts:   массив вершин формы (M, 2) в координатах изображения.
        color: RGB-цвет линии (например, (255, 255, 255)).
        width: толщина штриха в пикселях.
        dash:  ориентировочная длина одного штриха/пробела, пкс.
    """
    pts = np.vstack([pts, pts[:1]])                   # замыкаем последнюю вершину на первую
    for a, b in zip(pts[:-1], pts[1:]):
        L = np.hypot(*(b - a))
        n = max(1, int(L / dash))                     # делим ребро на n равных отрезков
        for i in range(0, n, 2):                      # рисуем только чётные (штрихи), нечётные -- пробелы
            p0 = a + (b - a) * i / n
            p1 = a + (b - a) * min(i + 1, n) / n
            draw.line([tuple(p0), tuple(p1)], fill=color, width=width)


def annotate(bgr: np.ndarray, figures: list, labels: list, show_model: bool = True) -> np.ndarray:
    """Наносит на изображение полупрозрачную заливку, контур, модель и подпись каждой фигуры.

    Параметры:
        bgr:        исходное (или очищенное от фона) изображение (H, W, 3), uint8, BGR.
        figures:    список принятых областей Region.
        labels:     список предсказанных классов для figures.
        show_model: рисовать ли белый пунктирный контур деформируемого шаблона.

    Возвращает:
        Новое аннотированное изображение BGR формы (H, W, 3), uint8.
    """
    # Шаг 1. Переводим BGR в RGB и добавляем 15%-ную полупрозрачную заливку внутри масок.
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    overlay = rgb.copy()
    for r, lab in zip(figures, labels):
        col = COLORS.get(lab, COLORS["не фигура"])
        cv2.drawContours(overlay, [r.contour()], -1, col, -1)
    rgb = cv2.addWeighted(overlay, 0.15, rgb, 0.85, 0)

    # Шаг 2. Подготавливаем холст Pillow и масштабируем кегль шрифта от длинной стороны.
    img = Image.fromarray(rgb)
    draw = ImageDraw.Draw(img)
    scale = max(bgr.shape[:2]) / 1600
    font = _font(int(30 * scale))
    small = _font(int(18 * scale))

    # Шаг 3. Для каждой фигуры рисуем контур, пунктирную модель и центрированную тёмную плашку.
    for r, lab in zip(figures, labels):
        col = COLORS.get(lab, COLORS["не фигура"])
        cnt = r.contour()[:, 0, :]
        draw.line([tuple(p) for p in np.vstack([cnt, cnt[:1]])], fill=col, width=max(2, int(4 * scale)))
        if show_model and "model" in r.info:
            _dashed(draw, r.info["model"], (255, 255, 255), max(1, int(2 * scale)))

        cx, cy = r.centroid()
        text = C.CLASS_NAMES_RU.get(lab, lab)
        s = r.info["shape"]
        sub = f"S4={s.S[3]:.2f}  S6={s.S[5]:.2f}"     # значения ключевых гармоник под именем класса
        tw = draw.textlength(text, font=font)
        sw = draw.textlength(sub, font=small)
        w = max(tw, sw) + 12 * scale
        h = 30 * scale + 22 * scale + 10 * scale
        x0, y0 = cx - w / 2, cy - h / 2
        draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=6 * scale, fill=(20, 20, 20))
        draw.text((cx - tw / 2, y0 + 3 * scale), text, font=font, fill=col)
        draw.text((cx - sw / 2, y0 + 36 * scale), sub, font=small, fill=(235, 235, 235))

    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def remove_background(bgr: np.ndarray, figures: list, labels=None, show_model: bool = True) -> np.ndarray:
    """Физически удаляет шум (фон) по объединённой маске найденных фигур: I_clean = I * M.

    Все пиксели вне найденных фигур (стол, кабель, пульт, коврик, тетрадь, камуфляж)
    обнуляются в чёрный цвет (0, 0, 0).

    Параметры:
        bgr:        исходное рабочее изображение BGR (H, W, 3).
        figures:    список принятых областей Region.
        labels:     если задан, поверх очищенного кадра наносятся контуры, модели и подписи.
        show_model: показывать ли пунктирную модель (при labels != None).

    Возвращает:
        Изображение BGR (H, W, 3) с чёрным фоном.
    """
    mask = np.zeros(bgr.shape[:2], np.uint8)
    for r in figures:
        mask |= r.full(mask.shape)                    # объединяем маски всех фигур логическим ИЛИ
    clean = np.zeros_like(bgr)                        # чёрный холст (0, 0, 0)
    clean[mask > 0] = bgr[mask > 0]                   # копируем только пиксели фигур
    if labels is not None:
        return annotate(clean, figures, labels, show_model=show_model)
    return clean


def _label_map_rgb(labels: np.ndarray) -> np.ndarray:
    """Окрашивает карту кластеров k-means в нейтральные оттенки (без синего цвета)."""
    pal = np.array(
        [[40, 40, 40], [235, 235, 235], [140, 140, 140], [230, 140, 40], [90, 180, 90]],
        dtype=np.uint8,
    )
    return pal[labels % len(pal)]


def debug_panel(det, labels: list, path: str):
    """Сохраняет 8-шаговую отладочную панель (сетка 2x4) всех этапов обработки кадра.

    Панели: (1) яркость Y; (2) маска пересветов; (3) гомоморфный ДПФ; (4) медианная текстура;
    (5) пример карты k-means; (6) проверенные гипотезы (красные) и принятые (зелёные);
    (7) кадр с удалённым фоном I * M; (8) итоговый подписанный кадр с моделями.
    """
    prep, feats = det.prepared, det.feats
    is_land = prep.luma.shape[1] > prep.luma.shape[0]
    fig, axes = plt.subplots(2, 4, figsize=(21, 9.5) if is_land else (16.5, 13.5))
    ax = axes.ravel()

    ax[0].imshow(prep.luma, cmap="gray")
    ax[0].set_title("1. Яркость Y (без цвета)\n+ сглаживание Гаусса", fontsize=9.5)

    ov_pct = 100.0 * float((prep.overexposed > 0).mean())
    ax[1].imshow(prep.overexposed * 255, cmap="gray", vmin=0, vmax=255)
    ax[1].set_title(f"2. Маска пересветов (Y≥{C.OVEREXPOSED_LEVEL})\nнасыщено: {ov_pct:.3f} %", fontsize=9.5)

    ax[2].imshow(prep.flat, cmap="gray")
    ax[2].set_title("3. Гомоморфный ДПФ-фильтр:\nосвещение выровнено", fontsize=9.5)

    ax[3].imshow(np.log(feats.tex_med + 0.05), cmap="magma")
    ax[3].set_title("4. Медианная текстура:\nпластик тёмный, фон светлый", fontsize=9.5)

    # Показываем предпочтительную карту ((3,), K=3) или первую доступную карту из det.maps.
    key = ((3,), 3) if ((3,), 3) in det.maps else (next(iter(det.maps)) if det.maps else None)
    if key is not None:
        ax[4].imshow(_label_map_rgb(det.maps[key]))
        ax[4].set_title(f"5. k-средних: признаки {key[0]}, K={key[1]}\n(одна из 12 карт гипотез)", fontsize=9.5)

    # Панель 6: на затемнённом вдвое кадре показываем гипотезы, прошедшие фильтр формы.
    hyp = cv2.cvtColor(prep.bgr, cv2.COLOR_BGR2RGB) // 2
    for r in det.checked:
        st = r.info.get("status")
        if st == "форма":
            continue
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
    """Сохраняет сводку (2xN): вырезки найденных фигур и их спектры гармоник S_1..S_12."""
    n = len(det.figures)
    if n == 0:
        return
    fig, axes = plt.subplots(2, n, figsize=(2.6 * n, 5.2), squeeze=False)
    rgb = cv2.cvtColor(det.prepared.bgr, cv2.COLOR_BGR2RGB)
    for k, (r, lab) in enumerate(zip(det.figures, labels)):
        x, y, w, h = r.bbox
        pad = int(0.1 * max(w, h))                    # добавляем 10 % поля вокруг bbox
        crop = rgb[max(0, y - pad):y + h + pad, max(0, x - pad):x + w + pad]
        axes[0, k].imshow(crop)
        axes[0, k].set_title(C.CLASS_NAMES_RU.get(lab, lab), fontsize=10)
        axes[0, k].axis("off")

        S = r.info["shape"].S
        cols = ["#bbbbbb"] * len(S)
        cols[3], cols[5] = "#e628e6", "#e0b000"       # акцентируем ключевые гармоники m=4 и m=6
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
    """Строит диаграмму рассеяния объектов в плоскости (S_4, S_6) и векторы сдвига центров k-means."""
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
    # Отмечаем теоретические якоря (*), итоговые центры (X) и стрелки сдвига между ними.
    for c in C.CLASSES:
        a = C.ANCHORS[c]
        m = cls.centers[c]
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
    """Сохраняет 3-панельную иллюстрацию отбеливания реальной маски и наложения шаблонов."""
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
    """Строит 2-панельный график разделения принятых и отклонённых гипотез по объектности."""
    rej = [
        r.info["obj"] for d in unique_dets for r in d.checked
        if r.info.get("status") == "объектность" and "obj" in r.info
    ]
    acc = [r.info["obj"] for d in unique_dets for r in d.figures if "obj" in r.info]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2))

    # Левая панель: внутренняя текстура t_in против двухканальной поддержки границы support.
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

    # Правая панель: внутренняя текстура t_in против текстурного контраста с окружением.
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
    """Создаёт каталог (включая промежуточные родительские) и возвращает его путь."""
    os.makedirs(path, exist_ok=True)
    return path
