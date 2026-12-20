"""Векторная графическая библиотека оформления схем по СТП 01-2024 (БГУИР),
ГОСТ 2.104 (основная надпись), ГОСТ 2.303 (линии), UML 2.5 и ГОСТ 19.701-90.

Все размеры на листах А3 (420×297 мм) и А4 (210×297 мм) заданы в реальных миллиметрах.
Стиль строго чёрно-белый векторный (без заливок, теней и цветных акцентов).
"""
from __future__ import annotations

import math
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42

# Толщины линий по ГОСТ 2.303-68 (в пунктах: 1 мм = 2.83465 pt)
MM_TO_PT = 72.0 / 25.4
LW_FRAME = 0.65 * MM_TO_PT     # ~1.84 pt — основная толстая (рамка, контуры штампа)
LW_THIN = 0.28 * MM_TO_PT      # ~0.79 pt — тонкая линия (внутренние строки штампа)
LW_DIAG = 0.35 * MM_TO_PT      # ~1.00 pt — контуры УГО, блоков и линий связи на схемах
LW_DASH = 0.32 * MM_TO_PT      # ~0.91 pt — пунктирные/штриховые линии


# ==============================================================================
# РАМКИ И ОСНОВНЫЕ НАДПИСИ ПО ГОСТ 2.104 / СТП 01-2024 (РАЗДЕЛ 3)
# ==============================================================================

def create_a3_sheet(
    code: str,
    title_lines: list[str],
    *,
    litera: str = "Т",
    sheet_num: str = "",
    sheets_total: str = "1",
    dept_group: str = "ЭВМ, гр. 250541",
    developer: str = "Власов",
    reviewer: str = "Искра",
):
    """Создаёт лист формата А3 альбомный (420×297 мм) с рамкой, штампом 185×55 мм
    (форма 1, рис. 3.1.2 а СТП 01-2024) и перевёрнутым шифром в левом верхнем углу.
    """
    w_mm, h_mm = 420.0, 297.0
    fig = plt.figure(figsize=(w_mm / 25.4, h_mm / 25.4), dpi=300)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, w_mm)
    ax.set_ylim(0.0, h_mm)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("white")

    # Внутренняя рамка: слева 20 мм, сверху/справа/снизу 5 мм (п. 3.1.3 СТП 01-2024)
    ax.add_patch(Rectangle((20.0, 5.0), 395.0, 287.0, facecolor="none", edgecolor="black", linewidth=LW_FRAME))

    # Дополнительная графа в левом верхнем углу (70×14 мм, перевёрнутый на 180° шифр)
    ax.add_patch(Rectangle((20.0, 278.0), 70.0, 14.0, facecolor="white", edgecolor="black", linewidth=LW_FRAME))
    ax.text(
        55.0, 285.0, code,
        ha="center", va="center", rotation=180,
        fontsize=11.0, fontstyle="italic", color="black",
    )

    # Основная надпись (форма 1, 185×55 мм): x in [230, 415], y in [5, 60]
    _draw_stamp_form1(
        ax, x0=230.0, y0=5.0,
        code=code, title_lines=title_lines,
        litera=litera, sheet_num=sheet_num, sheets_total=sheets_total,
        dept_group=dept_group, developer=developer, reviewer=reviewer,
    )
    return fig, ax


def _draw_stamp_form1(
    ax, x0: float, y0: float,
    code: str, title_lines: list[str],
    litera: str, sheet_num: str, sheets_total: str,
    dept_group: str, developer: str, reviewer: str,
):
    """Основная надпись 185×55 мм по ГОСТ 2.104 форма 1 / СТП 01-2024 рис. 3.1.2 а."""
    # Внешний контур штампа
    ax.add_patch(Rectangle((x0, y0), 185.0, 55.0, facecolor="white", edgecolor="black", linewidth=LW_FRAME))

    # Главные вертикальные линии: 7, 10, 23, 15, 10 | 70 | 50
    xs_left = [x0 + 7, x0 + 17, x0 + 40, x0 + 55, x0 + 65]
    x_mid = x0 + 135.0   # граница между графой 1 (70 мм) и правым блоком (50 мм)
    x_end = x0 + 185.0

    # Левый блок (65 мм × 55 мм): 11 строк по 5 мм
    # Вертикальные линии левого блока
    ax.plot([x0 + 7, x0 + 7], [y0 + 30, y0 + 55], color="black", lw=LW_FRAME)
    for xv in (x0 + 17, x0 + 40, x0 + 55, x0 + 65):
        ax.plot([xv, xv], [y0, y0 + 55], color="black", lw=LW_FRAME)

    # Горизонтальные линии левого блока (шаг 5 мм)
    for i in range(1, 11):
        yv = y0 + i * 5.0
        # Толстые линии под заголовком (y0+30) и над заголовком (y0+35); остальные тонкие
        lw = LW_FRAME if i in (6, 7) else LW_THIN
        ax.plot([x0, x0 + 65], [yv, yv], color="black", lw=lw)

    # Заголовок таблицы изменений (строка y0+30 .. y0+35)
    hdrs = [
        (x0 + 3.5, "Изм."),
        (x0 + 12.0, "Л."),
        (x0 + 28.5, "№ докум."),
        (x0 + 47.5, "Подп."),
        (x0 + 60.0, "Дата"),
    ]
    for hx, text in hdrs:
        ax.text(hx, y0 + 32.5, text, ha="center", va="center", fontsize=7.5, fontstyle="italic")

    # Строки должностей (снизу вверх: Утв., Н.контр., Реценз., Т.контр., Пров., Разраб.)
    roles = [
        (0, "Утв.", ""),
        (1, "Н. контр.", ""),
        (2, "Реценз.", ""),
        (3, "Т. контр.", ""),
        (4, "Пров.", reviewer),
        (5, "Разраб.", developer),
    ]
    for idx, role, fio in roles:
        yc = y0 + idx * 5.0 + 2.5
        ax.text(x0 + 1.2, yc, role, ha="left", va="center", fontsize=7.5, fontstyle="italic")
        if fio:
            ax.text(x0 + 18.2, yc, fio, ha="left", va="center", fontsize=8.0, fontstyle="italic")

    # Правая часть (120 мм × 55 мм):
    # Графа 2 (верхняя, y0+40 .. y0+55, ширина 120 мм) — шифр документа
    ax.plot([x0 + 65, x_end], [y0 + 40, y0 + 40], color="black", lw=LW_FRAME)
    ax.text(x0 + 125.0, y0 + 47.5, code, ha="center", va="center", fontsize=12.5, fontstyle="italic")

    # Вертикальный разделитель между графой 1 (70 мм) и правым блоком (50 мм)
    ax.plot([x_mid, x_mid], [y0, y0 + 40], color="black", lw=LW_FRAME)

    # Графа 1 (70 × 40 мм): наименование изделия и документа
    title_str = "\n".join(title_lines)
    _fit_text_mm(
        ax, x0 + 100.0, y0 + 20.0, 66.0, 36.0, title_str,
        fs=10.5, min_fs=7.5, italic=True, linespacing=1.18,
    )

    # Правый блок (50 × 40 мм, x in [x_mid, x_end]):
    # Горизонтальные линии: y0+35 (под Лит/Масса/Масштаб), y0+20 (над Лист/Листов), y0+15 (над графой 9)
    ax.plot([x_mid, x_end], [y0 + 35, y0 + 35], color="black", lw=LW_FRAME)
    ax.plot([x_mid, x_end], [y0 + 20, y0 + 20], color="black", lw=LW_FRAME)
    ax.plot([x_mid, x_end], [y0 + 15, y0 + 15], color="black", lw=LW_FRAME)

    # Вертикальные линии верхней части правого блока (y0+20 .. y0+40): Лит. (15 мм), Масса (17 мм), Масштаб (18 мм)
    ax.plot([x_mid + 15, x_mid + 15], [y0 + 20, y0 + 40], color="black", lw=LW_FRAME)
    ax.plot([x_mid + 32, x_mid + 32], [y0 + 20, y0 + 40], color="black", lw=LW_FRAME)
    # 3 подклетки литеры (по 5 мм, y0+20 .. y0+35)
    ax.plot([x_mid + 5, x_mid + 5], [y0 + 20, y0 + 35], color="black", lw=LW_THIN)
    ax.plot([x_mid + 10, x_mid + 10], [y0 + 20, y0 + 35], color="black", lw=LW_THIN)

    ax.text(x_mid + 7.5, y0 + 37.5, "Лит.", ha="center", va="center", fontsize=7.5, fontstyle="italic")
    ax.text(x_mid + 23.5, y0 + 37.5, "Масса", ha="center", va="center", fontsize=7.5, fontstyle="italic")
    ax.text(x_mid + 41.0, y0 + 37.5, "Масштаб", ha="center", va="center", fontsize=7.5, fontstyle="italic")
    if litera:
        ax.text(x_mid + 2.5, y0 + 27.5, litera, ha="center", va="center", fontsize=9.5, fontstyle="italic")

    # Строка Лист (20 мм) | Листов (30 мм) на y0+15 .. y0+20
    ax.plot([x_mid + 20, x_mid + 20], [y0 + 15, y0 + 20], color="black", lw=LW_FRAME)
    lbl_sheet = f"Лист {sheet_num}".strip()
    ax.text(x_mid + 2.0, y0 + 17.5, lbl_sheet, ha="left", va="center", fontsize=7.5, fontstyle="italic")
    ax.text(x_mid + 22.0, y0 + 17.5, f"Листов  {sheets_total}", ha="left", va="center", fontsize=7.5, fontstyle="italic")

    # Графа 9 (50 × 15 мм, y0 .. y0+15): кафедра и группа
    ax.text(x_mid + 25.0, y0 + 7.5, dept_group, ha="center", va="center", fontsize=9.5, fontstyle="italic")


def create_a4_vedomost_sheet(
    code: str,
    title_lines: list[str],
    *,
    litera: str = "Т",
    dept_group: str = "ЭВМ, гр. 250541",
    developer: str = "Власов",
    reviewer: str = "Искра",
):
    """Создаёт лист формата А4 книжный (210×297 мм) с рамкой и основной надписью
    форма 2 (185×40 мм, рис. 3.1.2 б / Приложение Д СТП 01-2024) для Ведомости документов.
    """
    w_mm, h_mm = 210.0, 297.0
    fig = plt.figure(figsize=(w_mm / 25.4, h_mm / 25.4), dpi=300)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, w_mm)
    ax.set_ylim(0.0, h_mm)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("white")

    # Внутренняя рамка А4: слева 20 мм, справа/сверху/снизу 5 мм -> 185 × 287 мм
    ax.add_patch(Rectangle((20.0, 5.0), 185.0, 287.0, facecolor="none", edgecolor="black", linewidth=LW_FRAME))

    # Основная надпись форма 2 (185 × 40 мм): x in [20, 205], y in [5, 45]
    x0, y0 = 20.0, 5.0
    x_mid = x0 + 135.0
    x_end = x0 + 185.0
    ax.add_patch(Rectangle((x0, y0), 185.0, 40.0, facecolor="white", edgecolor="black", linewidth=LW_FRAME))

    # Левый блок: 8 строк по 5 мм
    ax.plot([x0 + 7, x0 + 7], [y0 + 25, y0 + 40], color="black", lw=LW_FRAME)
    for xv in (x0 + 17, x0 + 40, x0 + 55, x0 + 65):
        ax.plot([xv, xv], [y0, y0 + 40], color="black", lw=LW_FRAME)
    for i in range(1, 8):
        yv = y0 + i * 5.0
        lw = LW_FRAME if i in (5, 6) else LW_THIN
        ax.plot([x0, x0 + 65], [yv, yv], color="black", lw=lw)

    for hx, text in [
        (x0 + 3.5, "Изм."), (x0 + 12.0, "Лист"),
        (x0 + 28.5, "№ докум."), (x0 + 47.5, "Подп."), (x0 + 60.0, "Дата"),
    ]:
        ax.text(hx, y0 + 27.5, text, ha="center", va="center", fontsize=7.3, fontstyle="italic")

    for idx, role, fio in [
        (0, "Утв.", ""), (1, "Н. контр.", ""), (2, "Т. контр.", ""),
        (3, "Пров.", reviewer), (4, "Разраб.", developer),
    ]:
        yc = y0 + idx * 5.0 + 2.5
        ax.text(x0 + 1.2, yc, role, ha="left", va="center", fontsize=7.5, fontstyle="italic")
        if fio:
            ax.text(x0 + 18.2, yc, fio, ha="left", va="center", fontsize=8.0, fontstyle="italic")

    # Графа 2 (верхняя, y0+25 .. y0+40, 120×15 мм)
    ax.plot([x0 + 65, x_end], [y0 + 25, y0 + 25], color="black", lw=LW_FRAME)
    ax.text(x0 + 125.0, y0 + 32.5, code, ha="center", va="center", fontsize=12.0, fontstyle="italic")

    # Графа 1 (70×25 мм, y0 .. y0+25)
    ax.plot([x_mid, x_mid], [y0, y0 + 25], color="black", lw=LW_FRAME)
    _fit_text_mm(ax, x0 + 100.0, y0 + 12.5, 66.0, 22.0, "\n".join(title_lines), fs=9.5, min_fs=7.0, italic=True)

    # Правый блок (50×25 мм): y0+20..25 (Лит|Лист|Листов), y0+15..20 (значения), y0..15 (ЭВМ, гр. 250541)
    ax.plot([x_mid, x_end], [y0 + 20, y0 + 20], color="black", lw=LW_FRAME)
    ax.plot([x_mid, x_end], [y0 + 15, y0 + 15], color="black", lw=LW_FRAME)
    ax.plot([x_mid + 15, x_mid + 15], [y0 + 15, y0 + 25], color="black", lw=LW_FRAME)
    ax.plot([x_mid + 30, x_mid + 30], [y0 + 15, y0 + 25], color="black", lw=LW_FRAME)
    ax.plot([x_mid + 5, x_mid + 5], [y0 + 15, y0 + 20], color="black", lw=LW_THIN)
    ax.plot([x_mid + 10, x_mid + 10], [y0 + 15, y0 + 20], color="black", lw=LW_THIN)

    ax.text(x_mid + 7.5, y0 + 22.5, "Лит.", ha="center", va="center", fontsize=7.5, fontstyle="italic")
    ax.text(x_mid + 22.5, y0 + 22.5, "Лист", ha="center", va="center", fontsize=7.5, fontstyle="italic")
    ax.text(x_mid + 40.0, y0 + 22.5, "Листов", ha="center", va="center", fontsize=7.5, fontstyle="italic")
    ax.text(x_mid + 2.5, y0 + 17.5, litera, ha="center", va="center", fontsize=8.5, fontstyle="italic")
    ax.text(x_mid + 22.5, y0 + 17.5, "1", ha="center", va="center", fontsize=8.5, fontstyle="italic")
    ax.text(x_mid + 40.0, y0 + 17.5, "1", ha="center", va="center", fontsize=8.5, fontstyle="italic")
    ax.text(x_mid + 25.0, y0 + 7.5, dept_group, ha="center", va="center", fontsize=9.5, fontstyle="italic")
    return fig, ax


# ==============================================================================
# ПРОЕКЦИЯ ЛОГИЧЕСКИХ КООРДИНАТ В ПОЛЕ А3 ИЛИ БЕЗРАМОЧНЫЙ PNG
# ==============================================================================

class Canvas:
    """Единый холст, рендерящий схему либо в рабочее поле листа А3 (в мм),
    либо в чистый безрамочный PNG (300 DPI) для отчётов Л3/Л4 (п. 2.5.7 СТП).
    """

    def __init__(self, ax, x_off: float, y_off: float, scale: float, lw_scale: float = 1.0):
        self.ax = ax
        self.x_off = x_off
        self.y_off = y_off
        self.scale = scale
        self.lw_scale = lw_scale

    def x(self, lx: float) -> float:
        return self.x_off + lx * self.scale

    def y(self, ly: float) -> float:
        return self.y_off + ly * self.scale

    def d(self, ld: float) -> float:
        return ld * self.scale

    def lw(self, base: float = LW_DIAG) -> float:
        return base * self.lw_scale

    # --- Базовые линии и стрелки ---

    def polyline(self, pts: list[tuple[float, float]], dashed: bool = False, lw: float | None = None):
        xs = [self.x(p[0]) for p in pts]
        ys = [self.y(p[1]) for p in pts]
        self.ax.plot(
            xs, ys, color="black",
            lw=lw if lw is not None else self.lw(),
            ls=(0, (5, 3)) if dashed else "-",
            solid_capstyle="butt", solid_joinstyle="miter",
            zorder=3,
        )

    def arrow_poly(
        self, pts: list[tuple[float, float]],
        dashed: bool = False,
        head: str = "open60",  # open60 | filled | hollow_tri | none
        head_len: float = 3.2,
        lw: float | None = None,
    ):
        """Рисует ортогональную или прямую линию по точкам pts со стрелкой в конце."""
        if len(pts) < 2:
            return
        x0, y0 = self.x(pts[-2][0]), self.y(pts[-2][1])
        x1, y1 = self.x(pts[-1][0]), self.y(pts[-1][1])
        dx, dy = x1 - x0, y1 - y0
        seg_len = math.hypot(dx, dy)
        if seg_len < 1e-6:
            self.polyline(pts, dashed=dashed, lw=lw)
            return
        ux, uy = dx / seg_len, dy / seg_len
        hl = self.d(head_len)
        # Если треугольная стрелка — укорачиваем линию до основания треугольника
        trim = hl if head in ("filled", "hollow_tri") else 0.0
        draw_pts = list(pts)
        if trim > 0 and seg_len > trim:
            draw_pts[-1] = (pts[-1][0] - (dx / seg_len) * head_len, pts[-1][1] - (dy / seg_len) * head_len)
        self.polyline(draw_pts, dashed=dashed, lw=lw)

        if head == "none":
            return
        # Развал 60° (полуугол 30°, tan(30°)=0.577) по п. 3.2.11 СТП 01-2024
        half_w = hl * (0.48 if head == "open60" else 0.36)
        bx, by = x1 - ux * hl, y1 - uy * hl
        px, py = -uy * half_w, ux * half_w
        p_left = (bx + px, by + py)
        p_right = (bx - px, by - py)
        line_w = lw if lw is not None else self.lw()
        if head == "open60":
            self.ax.plot(
                [p_left[0], x1, p_right[0]], [p_left[1], y1, p_right[1]],
                color="black", lw=line_w, solid_capstyle="butt", zorder=4,
            )
        elif head == "filled":
            self.ax.add_patch(Polygon([(x1, y1), p_left, p_right], closed=True,
                                      facecolor="black", edgecolor="black", lw=line_w * 0.6, zorder=4))
        elif head == "hollow_tri":
            self.ax.add_patch(Polygon([(x1, y1), p_left, p_right], closed=True,
                                      facecolor="white", edgecolor="black", lw=line_w, zorder=4))

    def label(
        self, lx: float, ly: float, text: str,
        fs: float = 8.5, ha: str = "center", va: str = "center",
        bold: bool = False, italic: bool = False,
        bg: bool = False, pad: float = 0.6,
    ):
        bbox = dict(facecolor="white", edgecolor="none", pad=pad) if bg else None
        return self.ax.text(
            self.x(lx), self.y(ly), text,
            ha=ha, va=va,
            fontsize=fs * self.scale,
            fontweight="bold" if bold else "normal",
            fontstyle="italic" if italic else "normal",
            color="black", linespacing=1.15, bbox=bbox, zorder=6,
        )

    def fit_label(
        self, cx: float, cy: float, max_w: float, max_h: float, text: str,
        fs: float = 8.8, min_fs: float = 5.2, bold: bool = False, italic: bool = False,
        ha: str = "center", linespacing: float = 1.15,
    ):
        return _fit_text_mm(
            self.ax, self.x(cx), self.y(cy), self.d(max_w), self.d(max_h), text,
            fs=fs * self.scale, min_fs=min_fs * self.scale,
            bold=bold, italic=italic, ha=ha, linespacing=linespacing,
        )

    # --- UML Примитивы ---

    def rect(self, lx: float, ly: float, w: float, h: float, lw: float | None = None,
             dashed: bool = False, fill: str = "white", zorder: int = 2):
        self.ax.add_patch(Rectangle(
            (self.x(lx), self.y(ly)), self.d(w), self.d(h),
            facecolor=fill, edgecolor="black",
            linewidth=lw if lw is not None else self.lw(),
            linestyle=(0, (5, 3)) if dashed else "-",
            zorder=zorder,
        ))

    def round_rect(self, cx: float, cy: float, w: float, h: float, text: str,
                   r: float = 3.0, fs: float = 8.2, bold: bool = False, italic: bool = False):
        rr = min(r, h * 0.45, w * 0.25)
        box = FancyBboxPatch(
            (self.x(cx - w / 2 + rr), self.y(cy - h / 2)),
            self.d(w - 2 * rr), self.d(h),
            boxstyle=f"round,pad=0,rounding_size={self.d(rr)}",
            facecolor="white", edgecolor="black", linewidth=self.lw(), zorder=2,
        )
        self.ax.add_patch(box)
        self.fit_label(cx, cy, w - 2.0, h - 1.4, text, fs=fs, bold=bold, italic=italic)

    def ellipse_box(self, cx: float, cy: float, w: float, h: float, text: str, fs: float = 8.0):
        self.ax.add_patch(Ellipse(
            (self.x(cx), self.y(cy)), self.d(w), self.d(h),
            facecolor="white", edgecolor="black", linewidth=self.lw(), zorder=2,
        ))
        self.fit_label(cx, cy, w * 0.78, h * 0.74, text, fs=fs)

    def actor(self, cx: float, cy: float, name: str, scale: float = 1.0, fs: float = 8.5):
        """Стандартный актор UML (человечек) с подписью снизу."""
        s = scale
        head_r = 2.6 * s
        # Голова
        self.ax.add_patch(Circle(
            (self.x(cx), self.y(cy + 8.5 * s)), self.d(head_r),
            facecolor="white", edgecolor="black", linewidth=self.lw(), zorder=3,
        ))
        # Тело, руки, ноги
        self.polyline([(cx, cy + 5.9 * s), (cx, cy - 1.5 * s)])
        self.polyline([(cx - 4.8 * s, cy + 3.2 * s), (cx + 4.8 * s, cy + 3.2 * s)])
        self.polyline([(cx, cy - 1.5 * s), (cx - 4.2 * s, cy - 8.5 * s)])
        self.polyline([(cx, cy - 1.5 * s), (cx + 4.2 * s, cy - 8.5 * s)])
        self.label(cx, cy - 11.2 * s, name, fs=fs, va="top")

    def uml_class(
        self, lx: float, ly_top: float, w: float,
        name: str, attrs: list[str], methods: list[str],
        hdr_h: float = 8.5, line_h: float = 4.6, pad_v: float = 2.2,
        fs_title: float = 8.8, fs_body: float = 7.4,
    ) -> tuple[float, float, float, float]:
        """Трёхсекционный класс UML (строго ч/б, без цветных иконок).
        Возвращает (lx, ly_bottom, w, total_h).
        """
        a_h = max(5.0, len(attrs) * line_h + 2 * pad_v) if attrs else 4.5
        m_h = max(5.0, len(methods) * line_h + 2 * pad_v) if methods else 4.5
        total_h = hdr_h + a_h + m_h
        ly_bot = ly_top - total_h

        self.rect(lx, ly_bot, w, total_h, zorder=2)
        y_sep1 = ly_top - hdr_h
        y_sep2 = y_sep1 - a_h
        self.polyline([(lx, y_sep1), (lx + w, y_sep1)])
        self.polyline([(lx, y_sep2), (lx + w, y_sep2)])

        self.fit_label(lx + w / 2, ly_top - hdr_h / 2, w - 3.0, hdr_h - 1.5, name, fs=fs_title, bold=True)

        # Поля (выравнивание по левому краю)
        if attrs:
            body_a = "\n".join(attrs)
            _fit_text_left_mm(
                self.ax, self.x(lx + 2.2), self.y(y_sep1 - a_h / 2),
                self.d(w - 4.4), self.d(a_h - 1.6), body_a,
                fs=fs_body * self.scale, min_fs=4.6 * self.scale, linespacing=1.18,
            )
        if methods:
            body_m = "\n".join(methods)
            _fit_text_left_mm(
                self.ax, self.x(lx + 2.2), self.y(y_sep2 - m_h / 2),
                self.d(w - 4.4), self.d(m_h - 1.6), body_m,
                fs=fs_body * self.scale, min_fs=4.6 * self.scale, linespacing=1.18,
            )
        return (lx, ly_bot, w, total_h)

    def initial_dot(self, cx: float, cy: float, r: float = 2.6):
        self.ax.add_patch(Circle(
            (self.x(cx), self.y(cy)), self.d(r),
            facecolor="black", edgecolor="black", linewidth=self.lw(), zorder=4,
        ))

    def final_dot(self, cx: float, cy: float, r_out: float = 3.6):
        self.ax.add_patch(Circle(
            (self.x(cx), self.y(cy)), self.d(r_out),
            facecolor="white", edgecolor="black", linewidth=self.lw(), zorder=4,
        ))
        self.ax.add_patch(Circle(
            (self.x(cx), self.y(cy)), self.d(r_out * 0.56),
            facecolor="black", edgecolor="black", linewidth=self.lw() * 0.5, zorder=5,
        ))

    def diamond(self, cx: float, cy: float, w: float, h: float, text: str = "", fs: float = 7.6):
        pts = [
            (self.x(cx), self.y(cy + h / 2)),
            (self.x(cx + w / 2), self.y(cy)),
            (self.x(cx), self.y(cy - h / 2)),
            (self.x(cx - w / 2), self.y(cy)),
        ]
        self.ax.add_patch(Polygon(pts, closed=True, facecolor="white", edgecolor="black",
                                  linewidth=self.lw(), zorder=2))
        if text:
            self.fit_label(cx, cy, w * 0.64, h * 0.58, text, fs=fs, linespacing=1.1)

    def uml_component(self, cx: float, cy: float, w: float, h: float, text: str, fs: float = 8.2):
        """Компонент UML со стандартным значком компонента в правом верхнем углу."""
        lx, ly = cx - w / 2, cy - h / 2
        self.rect(lx, ly, w, h, zorder=2)
        # Значок компонента в правом верхнем углу
        iw, ih = 4.2, 5.4
        ix, iy = lx + w - iw - 1.8, ly + h - ih - 1.6
        self.rect(ix, iy, iw, ih, lw=self.lw() * 0.85, zorder=3)
        self.rect(ix - 1.3, iy + ih - 1.8, 2.4, 1.1, lw=self.lw() * 0.85, zorder=4)
        self.rect(ix - 1.3, iy + 0.9, 2.4, 1.1, lw=self.lw() * 0.85, zorder=4)
        self.fit_label(cx - 2.0, cy - 0.5, w - 8.5, h - 2.5, text, fs=fs)

    def uml_node_3d(self, lx: float, ly: float, w: float, h: float, title: str,
                    depth: float = 4.5, fs: float = 8.8, title_in_top: bool = True):
        """Узел развёртывания UML в виде 3D-куба (строго ч/б)."""
        d = depth
        # Задние/боковые грани 3D-куба
        top_poly = [
            (self.x(lx), self.y(ly + h)),
            (self.x(lx + d), self.y(ly + h + d)),
            (self.x(lx + w + d), self.y(ly + h + d)),
            (self.x(lx + w), self.y(ly + h)),
        ]
        right_poly = [
            (self.x(lx + w), self.y(ly)),
            (self.x(lx + w + d), self.y(ly + d)),
            (self.x(lx + w + d), self.y(ly + h + d)),
            (self.x(lx + w), self.y(ly + h)),
        ]
        self.ax.add_patch(Polygon(top_poly, closed=True, facecolor="white", edgecolor="black", lw=self.lw(), zorder=1))
        self.ax.add_patch(Polygon(right_poly, closed=True, facecolor="white", edgecolor="black", lw=self.lw(), zorder=1))
        self.rect(lx, ly, w, h, zorder=2)
        if title_in_top:
            self.label(lx + w / 2, ly + h - 4.5, title, fs=fs, bold=True)
        else:
            self.fit_label(lx + w / 2, ly + h / 2, w - 4.0, h - 4.0, title, fs=fs, bold=True)

    def uml_artifact(self, cx: float, cy: float, w: float, h: float, text: str, fs: float = 8.0):
        """Артефакт UML с иконкой документа с загнутым уголком."""
        lx, ly = cx - w / 2, cy - h / 2
        self.rect(lx, ly, w, h, zorder=3)
        # Иконка документа в правом верхнем углу
        iw, ih, dog = 3.8, 5.0, 1.4
        ix, iy = lx + w - iw - 1.8, ly + h - ih - 1.6
        doc_pts = [
            (self.x(ix), self.y(iy)),
            (self.x(ix + iw), self.y(iy)),
            (self.x(ix + iw), self.y(iy + ih - dog)),
            (self.x(ix + iw - dog), self.y(iy + ih)),
            (self.x(ix), self.y(iy + ih)),
        ]
        self.ax.add_patch(Polygon(doc_pts, closed=True, facecolor="white", edgecolor="black", lw=self.lw() * 0.85, zorder=4))
        self.polyline([
            (ix + iw - dog, iy + ih),
            (ix + iw - dog, iy + ih - dog),
            (ix + iw, iy + ih - dog),
        ], lw=self.lw() * 0.85)
        self.fit_label(cx - 1.5, cy, w - 7.5, h - 2.5, text, fs=fs)

    def seq_fragment(self, lx: float, ly_bot: float, w: float, h: float, tag: str, cond: str,
                     else_y: float | None = None, else_cond: str = "", fs: float = 7.6,
                     cond_x: float | None = None):
        """Комбинированный фрагмент UML Sequence (alt / else / opt)."""
        ly_top = ly_bot + h
        self.rect(lx, ly_bot, w, h, fill="none", zorder=4)
        # Пятиугольный ярлык тега в верхнем левом углу
        tw, th, cut = 14.0, 6.2, 2.2
        pent = [
            (self.x(lx), self.y(ly_top)),
            (self.x(lx + tw), self.y(ly_top)),
            (self.x(lx + tw), self.y(ly_top - th + cut)),
            (self.x(lx + tw - cut), self.y(ly_top - th)),
            (self.x(lx), self.y(ly_top - th)),
        ]
        self.ax.add_patch(Polygon(pent, closed=True, facecolor="white", edgecolor="black", lw=self.lw(), zorder=5))
        self.label(lx + (tw - cut / 2) / 2, ly_top - th / 2, tag, fs=fs, bold=True)
        cx_lbl = cond_x if cond_x is not None else (lx + tw + 2.5)
        self.label(cx_lbl, ly_top - th / 2, f"[{cond}]", fs=fs, ha="left", italic=True, bg=True)
        if else_y is not None:
            self.polyline([(lx, else_y), (lx + w, else_y)], dashed=True)
            if else_cond:
                self.label(cx_lbl, else_y - 3.2, f"[{else_cond}]", fs=fs, ha="left", italic=True, bg=True)

    # --- Примитивы ГОСТ 19.701-90 (Схема программы ПД) ---

    def _zone_tag(self, x: float, y: float, tag: str | None):
        if tag:
            self.label(x, y, tag, fs=6.4, ha="left", va="center", italic=True, bg=True, pad=0.35)

    def gost_terminator(self, cx: float, cy: float, w: float, h: float, text: str, tag: str | None = None, fs: float = 7.6):
        r = h / 2.0
        box = FancyBboxPatch(
            (self.x(cx - w / 2 + r), self.y(cy - h / 2)),
            self.d(w - 2 * r), self.d(h),
            boxstyle=f"round,pad=0,rounding_size={self.d(r)}",
            facecolor="white", edgecolor="black", linewidth=self.lw(), zorder=2,
        )
        self.ax.add_patch(box)
        self.fit_label(cx, cy, w - h * 0.65, h - 1.2, text, fs=fs)
        self._zone_tag(cx - w / 2 + r * 0.7, cy + h / 2, tag)

    def gost_process(self, cx: float, cy: float, w: float, h: float, text: str,
                     tag: str | None = None, predefined: bool = False, fs: float = 7.4):
        self.rect(cx - w / 2, cy - h / 2, w, h, zorder=2)
        inner_w = w - 2.0
        if predefined:
            dx = 2.6
            self.polyline([(cx - w / 2 + dx, cy - h / 2), (cx - w / 2 + dx, cy + h / 2)])
            self.polyline([(cx + w / 2 - dx, cy - h / 2), (cx + w / 2 - dx, cy + h / 2)])
            inner_w = w - 2 * dx - 1.6
        self.fit_label(cx, cy, inner_w, h - 1.4, text, fs=fs)
        self._zone_tag(cx - w / 2 + 1.4, cy + h / 2, tag)

    def gost_data(self, cx: float, cy: float, w: float, h: float, text: str, tag: str | None = None, fs: float = 7.4):
        skew = 3.0
        pts = [
            (self.x(cx - w / 2 + skew), self.y(cy + h / 2)),
            (self.x(cx + w / 2 + skew), self.y(cy + h / 2)),
            (self.x(cx + w / 2 - skew), self.y(cy - h / 2)),
            (self.x(cx - w / 2 - skew), self.y(cy - h / 2)),
        ]
        self.ax.add_patch(Polygon(pts, closed=True, facecolor="white", edgecolor="black", lw=self.lw(), zorder=2))
        self.fit_label(cx, cy, w - 2 * skew - 1.0, h - 1.4, text, fs=fs)
        self._zone_tag(cx - w / 2 + skew + 1.0, cy + h / 2, tag)

    def gost_decision(self, cx: float, cy: float, w: float, h: float, text: str, tag: str | None = None, fs: float = 7.0):
        self.diamond(cx, cy, w, h, text, fs=fs)
        self._zone_tag(cx - w * 0.28, cy + h * 0.30, tag)

    def gost_connector(self, cx: float, cy: float, r: float, text: str, fs: float = 6.8):
        self.ax.add_patch(Circle(
            (self.x(cx), self.y(cy)), self.d(r),
            facecolor="white", edgecolor="black", linewidth=self.lw(), zorder=3,
        ))
        self.fit_label(cx, cy, r * 1.75, r * 1.75, text, fs=fs, italic=True)


# ==============================================================================
# АВТОПОДБОР КЕГЛЯ ТЕКСТА (ГАРАНТИЯ ОТСУТСТВИЯ ВЫХОДА ЗА ГРАНИЦЫ БЛОКА)
# ==============================================================================

def _fit_text_mm(
    ax, cx_mm: float, cy_mm: float, max_w_mm: float, max_h_mm: float, text: str,
    fs: float = 9.0, min_fs: float = 4.8, bold: bool = False, italic: bool = False,
    ha: str = "center", linespacing: float = 1.15,
):
    fig = ax.figure
    t = ax.text(
        cx_mm, cy_mm, text, ha=ha, va="center",
        fontsize=fs, fontweight="bold" if bold else "normal",
        fontstyle="italic" if italic else "normal",
        color="black", linespacing=linespacing, zorder=6,
    )
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    p0 = ax.transData.transform((cx_mm - max_w_mm / 2, cy_mm - max_h_mm / 2))
    p1 = ax.transData.transform((cx_mm + max_w_mm / 2, cy_mm + max_h_mm / 2))
    box_w = max(1.0, p1[0] - p0[0])
    box_h = max(1.0, p1[1] - p0[1])

    cur_fs = fs
    for _ in range(18):
        bb = t.get_window_extent(renderer=renderer)
        if bb.width <= box_w * 0.94 and bb.height <= box_h * 0.92:
            break
        scale = min((box_w * 0.92) / max(bb.width, 1.0), (box_h * 0.90) / max(bb.height, 1.0))
        nxt = max(min_fs, cur_fs * max(0.70, min(0.95, scale)))
        if abs(nxt - cur_fs) < 0.05:
            break
        cur_fs = nxt
        t.set_fontsize(cur_fs)
        fig.canvas.draw()
    return t


def _fit_text_left_mm(
    ax, lx_mm: float, cy_mm: float, max_w_mm: float, max_h_mm: float, text: str,
    fs: float = 7.5, min_fs: float = 4.4, linespacing: float = 1.18,
):
    fig = ax.figure
    t = ax.text(
        lx_mm, cy_mm, text, ha="left", va="center",
        fontsize=fs, color="black", linespacing=linespacing, zorder=6,
    )
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    p0 = ax.transData.transform((lx_mm, cy_mm - max_h_mm / 2))
    p1 = ax.transData.transform((lx_mm + max_w_mm, cy_mm + max_h_mm / 2))
    box_w = max(1.0, p1[0] - p0[0])
    box_h = max(1.0, p1[1] - p0[1])

    cur_fs = fs
    for _ in range(18):
        bb = t.get_window_extent(renderer=renderer)
        if bb.width <= box_w * 0.96 and bb.height <= box_h * 0.94:
            break
        scale = min((box_w * 0.94) / max(bb.width, 1.0), (box_h * 0.92) / max(bb.height, 1.0))
        nxt = max(min_fs, cur_fs * max(0.70, min(0.95, scale)))
        if abs(nxt - cur_fs) < 0.05:
            break
        cur_fs = nxt
        t.set_fontsize(cur_fs)
        fig.canvas.draw()
    return t


# ==============================================================================
# ЭКСПОРТЕР: А3 ВЕКТОРНЫЙ PDF + БЕЗРАМОЧНЫЙ PNG (300 DPI)
# ==============================================================================

def render_diagram_pair(
    draw_fn,
    logical_w: float,
    logical_h: float,
    *,
    pdf_path: Path,
    png_path: Path | None,
    code: str,
    title_lines: list[str],
    safe_box: tuple[float, float, float, float] = (26.0, 66.0, 409.0, 274.0),
):
    """Рендерит схему дважды из одного описания draw_fn(canvas):
    1) Векторный PDF формата А3 альбомный (420×297 мм) с рамкой и штампом 185×55 мм;
    2) Опционально — безрамочный ч/б PNG (300 DPI) для отчётов Л3/Л4 (п. 2.5.7 СТП).
    """
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = create_a3_sheet(code=code, title_lines=title_lines)

    x_min, y_min, x_max, y_max = safe_box
    avail_w = x_max - x_min
    avail_h = y_max - y_min
    scale = min(avail_w / logical_w, avail_h / logical_h)
    x_off = x_min + (avail_w - logical_w * scale) / 2.0
    y_off = y_min + (avail_h - logical_h * scale) / 2.0

    canvas = Canvas(ax, x_off=x_off, y_off=y_off, scale=scale, lw_scale=1.0)
    draw_fn(canvas)

    fig.savefig(str(pdf_path), format="pdf")
    plt.close(fig)

    if png_path is not None:
        png_path.parent.mkdir(parents=True, exist_ok=True)
        # Масштабируем безрамочный рисунок под ширину 160 мм (текстовое поле А4)
        target_w_mm = 165.0
        png_scale = target_w_mm / logical_w
        target_h_mm = logical_h * png_scale
        pad_mm = 3.0
        fig2 = plt.figure(
            figsize=((target_w_mm + 2 * pad_mm) / 25.4, (target_h_mm + 2 * pad_mm) / 25.4),
            dpi=300,
        )
        ax2 = fig2.add_axes([0.0, 0.0, 1.0, 1.0])
        ax2.set_xlim(0.0, target_w_mm + 2 * pad_mm)
        ax2.set_ylim(0.0, target_h_mm + 2 * pad_mm)
        ax2.set_aspect("equal")
        ax2.axis("off")
        fig2.patch.set_facecolor("white")

        # Делаем линии пропорционально аккуратными в А4-масштабе
        canvas2 = Canvas(ax2, x_off=pad_mm, y_off=pad_mm, scale=png_scale, lw_scale=0.85)
        draw_fn(canvas2)
        fig2.savefig(str(png_path), dpi=300, facecolor="white")
        plt.close(fig2)
