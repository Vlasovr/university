"""Мини-библиотека для чертежей по ГОСТ 2.104 в SVG (единицы – миллиметры).

Рамка: поле 20 мм слева, 5 мм с остальных сторон. Основные надписи:
форма 1 (185×55) – чертежи и схемы; форма 2 (185×40) – первый лист текстовых документов;
форма 2а (185×15) – последующие листы. Графа 26 (70×14), повёрнутая на 180°, – в левом верхнем углу.
Шрифт – Arial курсив (приближение к ГОСТ 2.304 тип Б, как в образцах кафедры).
"""
from __future__ import annotations

import html
import math
import os
import subprocess
import sys
from pathlib import Path

from PIL import ImageFont

FONT_FILE = "/System/Library/Fonts/Supplemental/Arial Italic.ttf"
FONT_FAMILY = "Arial"
CAP = 0.716          # высота прописной буквы Arial в долях кегля
S_MAIN = 0.6         # толщина основной линии, мм
S_THIN = 0.25

_font_cache: dict = {}


def text_width(s: str, h: float) -> float:
    """Ширина строки в мм при высоте прописных h (размер шрифта по ГОСТ)."""
    em = h / CAP
    key = 200
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_FILE, key)
    f = _font_cache[key]
    return f.getlength(s) / key * em


def fit_font_h(lines: list[str], h: float, maxw: float, h_min: float = 1.8) -> float:
    """Единая высота шрифта h для всех строк блока, чтобы ни одна не превышала maxw."""
    hh = h
    while hh > h_min and any(text_width(s, hh) > maxw for s in lines):
        hh = round(hh - 0.1, 2)
    return hh


class Canvas:
    def __init__(self, w: float, h: float):
        self.w, self.h = w, h
        self.items: list[str] = []
        self.defs: list[str] = []

    # --- примитивы -------------------------------------------------------
    def raw(self, s: str):
        self.items.append(s)

    def line(self, x1, y1, x2, y2, w=S_THIN, dash=None, color="black"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<line x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" '
                          f'stroke="{color}" stroke-width="{w}" stroke-linecap="butt"{d}/>')

    def polyline(self, pts, w=S_THIN, dash=None, fill="none", close=False, color="black"):
        p = " ".join(f"{x:.3f},{y:.3f}" for x, y in pts)
        tag = "polygon" if close else "polyline"
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<{tag} points="{p}" fill="{fill}" stroke="{color}" stroke-width="{w}" '
                          f'stroke-linejoin="miter"{d}/>')

    def rect(self, x, y, w, h, sw=S_THIN, fill="none", dash=None, rx=0, color="black"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        r = f' rx="{rx}"' if rx else ""
        self.items.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}"{r} '
                          f'fill="{fill}" stroke="{color}" stroke-width="{sw}"{d}/>')

    def circle(self, cx, cy, r, sw=S_THIN, fill="none"):
        self.items.append(f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{r:.3f}" fill="{fill}" '
                          f'stroke="black" stroke-width="{sw}"/>')

    def path(self, d, sw=S_THIN, fill="none", dash=None):
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<path d="{d}" fill="{fill}" stroke="black" stroke-width="{sw}"{ds}/>')

    def text(self, x, y, s, h=3.5, anchor="start", rot=0, italic=True, weight="normal", vcenter=False,
             underline=False):
        """x, y – точка базовой линии (или центр по вертикали при vcenter)."""
        if s is None or s == "":
            return
        em = h / CAP
        if vcenter:
            y = y + h / 2
        st = "italic" if italic else "normal"
        tr = f' transform="rotate({rot} {x:.3f} {y - (h / 2 if vcenter else 0):.3f})"' if rot else ""
        ud = ' text-decoration="underline"' if underline else ""
        self.items.append(
            f'<text x="{x:.3f}" y="{y:.3f}" font-family="{FONT_FAMILY}" font-style="{st}" '
            f'font-weight="{weight}" font-size="{em:.3f}" text-anchor="{anchor}"{tr}{ud}>'
            f'{html.escape(str(s))}</text>')
        if underline:
            tw = text_width(str(s), h)
            x0 = x if anchor == "start" else (x - tw / 2 if anchor == "middle" else x - tw)
            self.line(x0, y + 0.8, x0 + tw, y + 0.8, 0.2)

    def text_fit(self, x, y, s, h, maxw, anchor="start", vcenter=True):
        """Текст с уменьшением кегля, если не помещается в maxw."""
        hh = h
        while hh > 1.8 and text_width(s, hh) > maxw:
            hh -= 0.1
        self.text(x, y, s, hh, anchor=anchor, vcenter=vcenter)

    def text_lines(self, x, y, lines, h=3.5, gap=1.6, anchor="start"):
        for i, s in enumerate(lines):
            self.text(x, y + i * (h + gap), s, h, anchor)

    def wrap(self, s: str, h: float, maxw: float) -> list[str]:
        words, out, cur = s.split(), [], ""
        for wd in words:
            t = (cur + " " + wd).strip()
            if text_width(t, h) <= maxw:
                cur = t
            else:
                if cur:
                    out.append(cur)
                cur = wd
        if cur:
            out.append(cur)
        return out

    def hatch_rect(self, x, y, w, h, step=1.2, sw=0.18):
        """Прямоугольник с перекрёстной штриховкой (шкаф на плане)."""
        cid = f"clip{len(self.defs)}"
        self.defs.append(f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>')
        lines = []
        n = int((w + h) / step) + 2
        for i in range(n):
            o = i * step
            lines.append(f'<line x1="{x + o}" y1="{y}" x2="{x + o - h}" y2="{y + h}" stroke="black" stroke-width="{sw}"/>')
            lines.append(f'<line x1="{x + o - h}" y1="{y}" x2="{x + o}" y2="{y + h}" stroke="black" stroke-width="{sw}"/>')
        self.items.append(f'<g clip-path="url(#{cid})">{"".join(lines)}</g>')
        self.rect(x, y, w, h, 0.35)

    # --- вывод ------------------------------------------------------------
    def svg(self) -> str:
        defs = f"<defs>{''.join(self.defs)}</defs>" if self.defs else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}mm" height="{self.h}mm" '
                f'viewBox="0 0 {self.w} {self.h}">{defs}<rect x="0" y="0" width="{self.w}" height="{self.h}" '
                f'fill="white"/>' + "".join(self.items) + "</svg>")

    def save(self, base: Path, png_dpi=200):
        base.parent.mkdir(parents=True, exist_ok=True)
        svg_path = base.parent / (base.name + ".svg")
        svg_path.write_text(self.svg(), encoding="utf-8")
        render(svg_path, base.parent / (base.name + ".pdf"), base.parent / (base.name + ".png"), png_dpi)
        return svg_path


def render(svg_path: Path, pdf_path: Path, png_path: Path, dpi=200):
    """Конвертация через cairosvg в отдельном процессе (нужен путь к libcairo из Homebrew).

    В PDF-бэкенде Cairo подряд идущие <text> одного кегля на одной базовой линии
    склеиваются в один массив TJ с относительным смещением; из-за расхождения ширин
    глифов между CoreText и таблицей /W соседние столбцы (например «Кол.» в ПЭ)
    съезжают влево. Микроточка цвета фона в углу (0, 0) принудительно закрывает BT/ET
    только в потоке для svg2pdf, оставляя .svg чистым и задавая каждому <text> свой Tm.
    """
    code = (
        "import cairosvg, pathlib, re, sys;"
        "src = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8');"
        "pdf_src = re.sub(r'</text>(?=\\s*<text\\b)', "
        "'</text><rect x=\"0\" y=\"0\" width=\"0.001\" height=\"0.001\" fill=\"white\"/>', src);"
        "cairosvg.svg2pdf(bytestring=pdf_src.encode('utf-8'), write_to=sys.argv[2]);"
        "cairosvg.svg2png(url=sys.argv[1], write_to=sys.argv[3], dpi=int(sys.argv[4]))"
    )
    env = dict(os.environ, DYLD_FALLBACK_LIBRARY_PATH="/opt/homebrew/lib")
    subprocess.run([sys.executable, "-c", code, str(svg_path), str(pdf_path), str(png_path), str(dpi)],
                   check=True, env=env)
    # Очищаем producer (cairo) и выставляем автора «Власов Р. Е.»
    from datetime import datetime
    import pymupdf
    stamp = datetime.now().strftime("D:%Y%m%d%H%M%S+03'00'")
    tmp_pdf = pdf_path.with_suffix(".clean.tmp.pdf")
    with pymupdf.open(str(pdf_path)) as pd:
        pd.del_xml_metadata()
        pd.set_metadata({
            "author": "Власов Р. Е.",
            "title": pdf_path.stem.replace("_", " "),
            "subject": "",
            "keywords": "",
            "creator": "",
            "producer": "",
            "creationDate": stamp,
            "modDate": stamp,
        })
        pd.save(str(tmp_pdf), garbage=3, deflate=True)
    tmp_pdf.replace(pdf_path)


# --------------------------------------------------------------------------
# Форматы и рамки
# --------------------------------------------------------------------------
FORMATS = {"А4": (210, 297), "А3": (420, 297), "А2": (594, 420), "А1": (841, 594)}


def sheet(fmt: str):
    w, h = FORMATS[fmt]
    c = Canvas(w, h)
    c.rect(20, 5, w - 25, h - 10, S_MAIN)
    # Обозначение формата под правым нижним углом рамки по ГОСТ 2.104 (СТП 01-2024 Прил. Д)
    c.text(w - 6, h - 1.5, f"Формат {fmt}", 2.3, anchor="end")
    return c


def graph26(c: Canvas, designation: str, w=70, h=14):
    """Дополнительная графа 26 – обозначение документа, повёрнутое на 180°, в левом верхнем углу."""
    x, y = 20, 5
    c.rect(x, y, w, h, S_MAIN)
    c.text(x + w / 2, y + h / 2, designation, 5, anchor="middle", rot=180, vcenter=True)


def _left_block(c, x0, y0, rows_changes, signers, header_row_h=5):
    """Левая часть основной надписи (графы 10–18): ширины 7, 10, 23, 15, 10."""
    cols = [7, 10, 23, 15, 10]
    xs = [x0]
    for cw in cols:
        xs.append(xs[-1] + cw)
    n_rows = rows_changes + 1 + len(signers)
    y_end = y0 + n_rows * 5
    # горизонтальные линии
    for r in range(1, n_rows):
        yy = y0 + r * 5
        thick = (r == rows_changes or r == rows_changes + 1)
        c.line(x0, yy, xs[-1], yy, S_MAIN if thick else S_THIN)
    # вертикальные (включая правую границу левого блока xs[-1]!)
    for i, xx in enumerate(xs[1:], start=1):
        if i == 1:  # между «Изм» и «Лист» – только в верхних строках
            c.line(xx, y0, xx, y0 + (rows_changes + 1) * 5, S_MAIN)
        else:
            c.line(xx, y0, xx, y_end, S_MAIN)
    hy = y0 + rows_changes * 5
    heads = ["Изм.", "Лист", "№ докум.", "Подп.", "Дата"]
    for i, s in enumerate(heads):
        c.text_fit(xs[i] + cols[i] / 2, hy + 2.5, s, 2.5, cols[i] - 0.6, anchor="middle")
    for k, (role, name) in enumerate(signers):
        yy = hy + 5 + k * 5 + 2.5
        c.text_fit(xs[0] + 0.8, yy, role, 2.5, 16)
        c.text_fit(xs[2] + 0.8, yy, name, 2.5, 22)
    return xs[-1]


def title_form1(c: Canvas, designation: str, name_lines: list[str], sheet_no=1, sheets=1, scale="",
                org="ЭВМ, гр. 250541", developer="Власов", checker="Смирнов", lit="У"):
    x0 = c.w - 5 - 185
    y0 = c.h - 5 - 55
    c.rect(x0, y0, 185, 55, S_MAIN, fill="white")
    signers = [("Разраб.", developer), ("Пров.", checker), ("Т. контр.", ""), ("Реценз.", ""), ("Н. контр.", ""),
               ("Утверд.", "")]
    xl = _left_block(c, x0, y0, 4, signers)
    # правая часть
    c.line(xl, y0 + 15, x0 + 185, y0 + 15, S_MAIN)
    c.line(xl, y0 + 40, x0 + 185, y0 + 40, S_MAIN)
    xr = xl + 70
    c.line(xr, y0 + 15, xr, y0 + 55, S_MAIN)
    c.text_fit(xl + 60, y0 + 7.5, designation, 7, 115, anchor="middle")
    # наименование (единый кегль для всех строк, без перекоса толщины штриха)
    nh = fit_font_h(name_lines, 5.0 if len(name_lines) <= 3 else 3.5, 64.0)
    gap = 2.2
    tot = len(name_lines) * nh + (len(name_lines) - 1) * gap
    for i, s in enumerate(name_lines):
        c.text(xl + 35, y0 + 27.5 - tot / 2 + i * (nh + gap) + nh / 2, s, nh, anchor="middle", vcenter=True)
    # Лит / Масса / Масштаб
    c.line(xr, y0 + 20, x0 + 185, y0 + 20, S_MAIN)
    c.line(xr, y0 + 35, x0 + 185, y0 + 35, S_MAIN)
    for dx in (15, 32):
        c.line(xr + dx, y0 + 15, xr + dx, y0 + 35, S_MAIN)
    for dx in (5, 10):
        c.line(xr + dx, y0 + 20, xr + dx, y0 + 35, S_THIN)
    c.text(xr + 7.5, y0 + 17.5, "Лит.", 2.5, anchor="middle", vcenter=True)
    c.text(xr + 23.5, y0 + 17.5, "Масса", 2.5, anchor="middle", vcenter=True)
    c.text(xr + 41, y0 + 17.5, "Масштаб", 2.5, anchor="middle", vcenter=True)
    c.text(xr + 2.5, y0 + 27.5, lit, 3.5, anchor="middle", vcenter=True)
    c.text(xr + 41, y0 + 27.5, scale, 3.5, anchor="middle", vcenter=True)
    # Лист / Листов (СТП 01-2024 п. 3.1.4.1: если документ состоит из одного листа, графу «Лист» не заполняют)
    c.line(xr + 20, y0 + 35, xr + 20, y0 + 40, S_MAIN)
    sheet_lbl = "Лист" if sheets == 1 else f"Лист {sheet_no}"
    c.text(xr + 10, y0 + 37.5, sheet_lbl, 2.5, anchor="middle", vcenter=True)
    c.text(xr + 35, y0 + 37.5, f"Листов {sheets}", 2.5, anchor="middle", vcenter=True)
    c.text_fit(xr + 25, y0 + 47.5, org, 5, 48, anchor="middle")


def title_form2(c: Canvas, designation: str, name_lines: list[str], sheet_no=1, sheets=1,
                org="ЭВМ, гр. 250541", developer="Власов", checker="Смирнов", lit="У"):
    x0 = c.w - 5 - 185
    y0 = c.h - 5 - 40
    c.rect(x0, y0, 185, 40, S_MAIN, fill="white")
    signers = [("Разраб.", developer), ("Пров.", checker), ("Т. контр.", ""), ("Н. контр.", ""), ("Утв.", "")]
    xl = _left_block(c, x0, y0, 2, signers)
    c.line(xl, y0 + 15, x0 + 185, y0 + 15, S_MAIN)
    xr = xl + 70
    c.line(xr, y0 + 15, xr, y0 + 40, S_MAIN)
    c.text_fit(xl + 60, y0 + 7.5, designation, 7, 115, anchor="middle")
    nh = fit_font_h(name_lines, 3.5, 64.0)
    gap = 1.8
    tot = len(name_lines) * nh + (len(name_lines) - 1) * gap
    for i, s in enumerate(name_lines):
        c.text(xl + 35, y0 + 27.5 - tot / 2 + i * (nh + gap) + nh / 2, s, nh, anchor="middle", vcenter=True)
    c.line(xr, y0 + 20, x0 + 185, y0 + 20, S_MAIN)
    c.line(xr, y0 + 25, x0 + 185, y0 + 25, S_MAIN)
    c.line(xr + 15, y0 + 15, xr + 15, y0 + 25, S_MAIN)
    c.line(xr + 30, y0 + 15, xr + 30, y0 + 25, S_MAIN)
    for dx in (5, 10):
        c.line(xr + dx, y0 + 20, xr + dx, y0 + 25, S_THIN)
    c.text(xr + 7.5, y0 + 17.5, "Лит.", 2.5, anchor="middle", vcenter=True)
    c.text(xr + 22.5, y0 + 17.5, "Лист", 2.5, anchor="middle", vcenter=True)
    c.text(xr + 40, y0 + 17.5, "Листов", 2.5, anchor="middle", vcenter=True)
    c.text(xr + 2.5, y0 + 22.5, lit, 3.5, anchor="middle", vcenter=True)
    if sheets > 1:
        c.text(xr + 22.5, y0 + 22.5, str(sheet_no), 3.5, anchor="middle", vcenter=True)
    c.text(xr + 40, y0 + 22.5, str(sheets), 3.5, anchor="middle", vcenter=True)
    c.text_fit(xr + 25, y0 + 32.5, org, 5, 48, anchor="middle")


def title_form2a(c: Canvas, designation: str, sheet_no: int):
    x0 = c.w - 5 - 185
    y0 = c.h - 5 - 15
    c.rect(x0, y0, 185, 15, S_MAIN, fill="white")
    cols = [7, 10, 23, 15, 10]
    xs = [x0]
    for cw in cols:
        xs.append(xs[-1] + cw)
    for r in (5, 10):
        c.line(x0, y0 + r, xs[-1], y0 + r, S_MAIN if r == 10 else S_THIN)
    for xx in xs[1:]:
        c.line(xx, y0, xx, y0 + 15, S_MAIN)
    for i, s in enumerate(["Изм.", "Лист", "№ докум.", "Подп.", "Дата"]):
        c.text_fit(xs[i] + cols[i] / 2, y0 + 12.5, s, 2.5, cols[i] - 0.6, anchor="middle")
    xl = xs[-1]
    xn = x0 + 185 - 10
    c.line(xn, y0, xn, y0 + 15, S_MAIN)
    c.line(xn, y0 + 7, x0 + 185, y0 + 7, S_MAIN)
    c.text(xn + 5, y0 + 3.5, "Лист", 2.5, anchor="middle", vcenter=True)
    c.text(xn + 5, y0 + 11, str(sheet_no), 3.5, anchor="middle", vcenter=True)
    c.text_fit((xl + xn) / 2, y0 + 7.5, designation, 7, xn - xl - 4, anchor="middle")
