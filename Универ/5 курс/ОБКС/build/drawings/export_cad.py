"""Экспорт векторных чертежей SVG (ГОСТ 2.104, миллиметры) в редактируемые форматы:
  * DXF (AutoCAD R2010 / AC1024, UTF-8, мм) — AutoCAD, КОМПАС-3D, NanoCAD, LibreCAD, QCAD, Visio;
  * VSDX (Microsoft Visio 2013–2024 XML ZIP, мм/дюймы) — Visio, LibreOffice Draw, draw.io.

Примечание: формат .spl8 (ABACOM sPlan 8.0) — закрытый проприетарный бинарный формат
без открытой спецификации и кодировщика, поэтому программно не формируется.
"""
from __future__ import annotations

import html
import math
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import gost  # noqa: E402

SVG_DIR = ROOT / "Чертежи"
EDIT_ROOT = ROOT / "Для_редактирования"
DXF_DIR = EDIT_ROOT / "Чертежи_DXF"
VSDX_DIR = EDIT_ROOT / "Чертежи_Visio_VSDX"

AUTHOR = "Власов Р. Е."
STAMP_ISO = "2026-12-08T08:30:00Z"
MM_PER_INCH = 25.4
CAP = gost.CAP  # 0.716


# ---------------------------------------------------------------------------
# Геометрия: отсечение отрезков (Liang-Barsky), вычитание прямоугольников,
# штриховка 45° и разбор SVG-путей (M, H, V, L, A, Z).
# ---------------------------------------------------------------------------
def _clip_seg_rect(x1, y1, x2, y2, rx, ry, rw, rh):
    """Возвращает (nx1, ny1, nx2, ny2) внутри прямоугольника или None."""
    dx, dy = x2 - x1, y2 - y1
    p = (-dx, dx, -dy, dy)
    q = (x1 - rx, rx + rw - x1, y1 - ry, ry + rh - y1)
    u1, u2 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if abs(pi) < 1e-12:
            if qi < 0:
                return None
        else:
            t = qi / pi
            if pi < 0:
                if t > u2:
                    return None
                if t > u1:
                    u1 = t
            else:
                if t < u1:
                    return None
                if t < u2:
                    u2 = t
    if u2 - u1 < 1e-6:
        return None
    return (x1 + u1 * dx, y1 + u1 * dy, x1 + u2 * dx, y1 + u2 * dy)


def _subtract_rect_from_seg(seg, rx, ry, rw, rh, eps=1e-4):
    """Вырезает из отрезка (x1,y1,x2,y2) часть, попавшую внутрь прямоугольника."""
    x1, y1, x2, y2 = seg
    dx, dy = x2 - x1, y2 - y1
    p = (-dx, dx, -dy, dy)
    q = (x1 - (rx + eps), (rx + rw - eps) - x1, y1 - (ry + eps), (ry + rh - eps) - y1)
    u1, u2 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if abs(pi) < 1e-12:
            if qi < 0:
                return [seg]
        else:
            t = qi / pi
            if pi < 0:
                if t > u2:
                    return [seg]
                if t > u1:
                    u1 = t
            else:
                if t < u1:
                    return [seg]
                if t < u2:
                    u2 = t
    if u2 <= u1 + 1e-6:
        return [seg]
    out = []
    if u1 > 1e-5:
        out.append((x1, y1, x1 + u1 * dx, y1 + u1 * dy))
    if u2 < 1.0 - 1e-5:
        out.append((x1 + u2 * dx, y1 + u2 * dy, x2, y2))
    return out


def _subtract_rects(segs, holes):
    res = list(segs)
    for rx, ry, rw, rh in holes:
        nxt = []
        for s in res:
            nxt.extend(_subtract_rect_from_seg(s, rx, ry, rw, rh))
        res = nxt
    return res


def _hatch45_rect(rx, ry, rw, rh, step=1.6, holes=()):
    """Штриховка под углом 45° (как pattern rotate(45) width=1.6 в SVG) с вырезом отверстий."""
    d_step = step * math.sqrt(2.0)
    # x + y = c (в SVG rotate(45) вертикальной линии даёт наклон dx=-1, dy=+1 -> x+y=const)
    c_min = rx + ry
    c_max = rx + rw + ry + rh
    c = math.floor(c_min / d_step) * d_step
    segs = []
    while c <= c_max:
        cl = _clip_seg_rect(rx - 2, c - (rx - 2), rx + rw + 2, c - (rx + rw + 2), rx, ry, rw, rh)
        if cl:
            segs.append(cl)
        c += d_step
    return _subtract_rects(segs, holes)


def _svg_arc_to_center(x1, y1, rx, ry, phi_deg, large_arc, sweep, x2, y2):
    """W3C SVG 1.1 F.6.5: перевод дуги из endpoint-формы в (cx, cy, rx, ry, theta1, dtheta)."""
    rx, ry = abs(rx), abs(ry)
    if rx < 1e-9 or ry < 1e-9 or (abs(x1 - x2) < 1e-9 and abs(y1 - y2) < 1e-9):
        return None
    phi = math.radians(phi_deg)
    cp, sp = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2.0, (y1 - y2) / 2.0
    x1p = cp * dx + sp * dy
    y1p = -sp * dx + cp * dy
    lam = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry)
    if lam > 1.0:
        s = math.sqrt(lam)
        rx *= s
        ry *= s
    num = max(0.0, rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p)
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    coef = math.sqrt(num / den) if den > 1e-12 else 0.0
    if large_arc == sweep:
        coef = -coef
    cxp = coef * (rx * y1p) / ry
    cyp = coef * -(ry * x1p) / rx
    cx = cp * cxp - sp * cyp + (x1 + x2) / 2.0
    cy = sp * cxp + cp * cyp + (y1 + y2) / 2.0

    def _ang(ux, uy, vx, vy):
        dot = ux * vx + uy * vy
        mag = math.hypot(ux, uy) * math.hypot(vx, vy)
        c = max(-1.0, min(1.0, dot / mag)) if mag > 1e-12 else 1.0
        a = math.acos(c)
        return -a if (ux * vy - uy * vx) < 0 else a

    ux, uy = (x1p - cxp) / rx, (y1p - cyp) / ry
    vx, vy = (-x1p - cxp) / rx, (-y1p - cyp) / ry
    th1 = _ang(1.0, 0.0, ux, uy)
    dth = _ang(ux, uy, vx, vy)
    if not sweep and dth > 0:
        dth -= 2 * math.pi
    elif sweep and dth < 0:
        dth += 2 * math.pi
    return cx, cy, rx, ry, th1, dth


def _sample_arc(cx, cy, rx, ry, th1, dth, n=24):
    return [(cx + rx * math.cos(th1 + dth * i / n), cy + ry * math.sin(th1 + dth * i / n))
            for i in range(n + 1)]


def _parse_path_d(d: str):
    """Разбирает M/L/H/V/A/Z из SVG-пути в список примитивов ('subpoly', pts, closed) | ('arc', params)."""
    tokens = re.findall(r"[A-Za-z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d)
    i = 0
    cmd = ""
    cx = cy = sx = sy = 0.0
    cur_pts: list[tuple[float, float]] = []
    out = []

    def _flush(closed=False):
        nonlocal cur_pts
        if len(cur_pts) >= 2:
            out.append(("poly", cur_pts, closed))
        cur_pts = []

    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
            if cmd in ("Z", "z"):
                if cur_pts:
                    _flush(closed=True)
                cx, cy = sx, sy
            continue
        if cmd == "M":
            _flush(False)
            cx, cy = float(tokens[i]), float(tokens[i + 1])
            sx, sy = cx, cy
            cur_pts = [(cx, cy)]
            i += 2
            cmd = "L"
        elif cmd == "L":
            cx, cy = float(tokens[i]), float(tokens[i + 1])
            cur_pts.append((cx, cy))
            i += 2
        elif cmd == "H":
            cx = float(tokens[i])
            cur_pts.append((cx, cy))
            i += 1
        elif cmd == "V":
            cy = float(tokens[i])
            cur_pts.append((cx, cy))
            i += 1
        elif cmd == "A":
            rx, ry = float(tokens[i]), float(tokens[i + 1])
            rot = float(tokens[i + 2])
            large = int(float(tokens[i + 3]))
            sweep = int(float(tokens[i + 4]))
            nx, ny = float(tokens[i + 5]), float(tokens[i + 6])
            i += 7
            _flush(False)
            arc = _svg_arc_to_center(cx, cy, rx, ry, rot, large, sweep, nx, ny)
            if arc:
                out.append(("arc", arc))
            cx, cy = nx, ny
            cur_pts = [(cx, cy)]
        else:
            raise ValueError(f"Unsupported SVG path cmd {cmd!r} in {d!r}")
    _flush(False)
    return out


def _rot_pt(x, y, deg, cx, cy):
    r = math.radians(deg)
    ca, sa = math.cos(r), math.sin(r)
    dx, dy = x - cx, y - cy
    return cx + dx * ca - dy * sa, cy + dx * sa + dy * ca


def _dash_kind(dash: str | None) -> str:
    if not dash:
        return "SOLID"
    parts = [float(x) for x in re.split(r"[,\s]+", dash.strip()) if x]
    if len(parts) >= 4:
        return "DASHDOT"
    if len(parts) == 2 and parts[0] <= 1.6:
        return "DOT"
    return "DASHED"


def _dxf_lw(sw_mm: float) -> int:
    """Ближайшая стандартная толщина линии DXF (в сотых долях мм)."""
    std = [13, 15, 18, 20, 25, 30, 35, 40, 50, 53, 60, 70, 80, 100]
    v = sw_mm * 100.0
    return min(std, key=lambda s: abs(s - v))


def _rounded_rect_pts(x, y, w, h, rx, segs=6):
    r = min(rx, w / 2.0, h / 2.0)
    if r <= 1e-4:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    corners = [
        (x + w - r, y + r, -math.pi / 2, 0.0),
        (x + w - r, y + h - r, 0.0, math.pi / 2),
        (x + r, y + h - r, math.pi / 2, math.pi),
        (x + r, y + r, math.pi, 3 * math.pi / 2),
    ]
    pts = []
    for ccx, ccy, a0, a1 in corners:
        for k in range(segs + 1):
            a = a0 + (a1 - a0) * k / segs
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    return pts


def _parse_svg_dims(root: ET.Element) -> tuple[float, float]:
    vb = root.attrib.get("viewBox", "")
    parts = [float(x) for x in vb.split()]
    if len(parts) == 4:
        return parts[2], parts[3]
    w = float(re.sub(r"[^\d.]", "", root.attrib["width"]))
    h = float(re.sub(r"[^\d.]", "", root.attrib["height"]))
    return w, h


def _load_clips(root: ET.Element) -> dict[str, tuple[float, float, float, float]]:
    clips = {}
    for cp in root.findall(".//{http://www.w3.org/2000/svg}clipPath"):
        cid = cp.attrib.get("id", "")
        rc = cp.find("{http://www.w3.org/2000/svg}rect")
        if cid and rc is not None:
            clips[cid] = (
                float(rc.attrib["x"]), float(rc.attrib["y"]),
                float(rc.attrib["width"]), float(rc.attrib["height"]),
            )
    return clips


def _poly_to_rect(pts) -> tuple[float, float, float, float]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def _rect_border_segs(rx, ry, rw, rh):
    return [
        (rx, ry, rx + rw, ry),
        (rx + rw, ry, rx + rw, ry + rh),
        (rx + rw, ry + rh, rx, ry + rh),
        (rx, ry + rh, rx, ry),
    ]


# ---------------------------------------------------------------------------
# 1. Экспорт в AutoCAD R2010 DXF (AC1024, UTF-8, миллиметры)
# ---------------------------------------------------------------------------
def svg_to_dxf(svg_path: Path, dxf_path: Path, title: str):
    root = ET.fromstring(svg_path.read_bytes())
    W, H = _parse_svg_dims(root)
    clips = _load_clips(root)

    doc = ezdxf.new("R2010", setup=True)
    doc.header["$INSUNITS"] = 4       # миллиметры
    doc.header["$MEASUREMENT"] = 1    # метрическая система
    doc.header["$LTSCALE"] = 1.0
    doc.header["$LWDISPLAY"] = 1
    doc.header["$LASTSAVEDBY"] = AUTHOR
    doc.header["$EXTMIN"] = (0.0, 0.0, 0.0)
    doc.header["$EXTMAX"] = (W, H, 0.0)
    doc.header["$LIMMIN"] = (0.0, 0.0)
    doc.header["$LIMMAX"] = (W, H)

    # Очищаем метаданные ezdxf
    md = doc.ezdxf_metadata()
    md.created_by = AUTHOR
    md.title = title
    md.subject = ""
    md.comments = ""

    # Собственные типы линий в масштабе мм (ГОСТ 2.303)
    for lt_name, desc, pat in [
        ("GOST_DASH", "Штриховая 3,0 / 1,5 мм", [4.5, 3.0, -1.5]),
        ("GOST_DOT", "Мелкая штриховая 1,3 / 1,1 мм", [2.4, 1.3, -1.1]),
        ("GOST_DASHDOT", "Штрихпунктирная 5,5 / 1,5 / 0,8 / 1,5 мм", [9.3, 5.5, -1.5, 0.8, -1.5]),
    ]:
        if lt_name not in doc.linetypes:
            doc.linetypes.add(lt_name, pattern=pat, description=desc)

    # Слои
    doc.layers.add("SHEET", color=8, lineweight=13)
    doc.layers.add("MAIN", color=7, lineweight=60)
    doc.layers.add("THIN", color=7, lineweight=25)
    doc.layers.add("DASHED", color=7, lineweight=35, linetype="GOST_DASH")
    doc.layers.add("DOT", color=7, lineweight=25, linetype="GOST_DOT")
    doc.layers.add("DASHDOT", color=7, lineweight=35, linetype="GOST_DASHDOT")
    doc.layers.add("HATCH", color=8, lineweight=15)
    doc.layers.add("TEXT", color=7, lineweight=25)

    # Стиль шрифта ГОСТ (Arial Italic)
    if "GOST_B" not in doc.styles:
        doc.styles.add("GOST_B", font="ariali.ttf")

    msp = doc.modelspace()

    # Настраиваем лист VPORT так, чтобы при открытии в AutoCAD/LibreCAD лист был по центру
    doc.set_modelspace_vport(height=H * 1.06, center=(W / 2.0, H / 2.0))

    # Граница формата листа (тонкая серая на слое SHEET)
    msp.add_lwpolyline([(0, 0), (W, 0), (W, H), (0, H)], close=True,
                       dxfattribs={"layer": "SHEET", "lineweight": 13})

    def fy(y):
        return H - y

    def _layer_for(sw: float, dash: str | None) -> tuple[str, dict]:
        dk = _dash_kind(dash)
        if dk == "DASHDOT":
            return "DASHDOT", {"layer": "DASHDOT", "linetype": "GOST_DASHDOT", "lineweight": _dxf_lw(sw)}
        if dk == "DOT":
            return "DOT", {"layer": "DOT", "linetype": "GOST_DOT", "lineweight": _dxf_lw(sw)}
        if dk == "DASHED":
            return "DASHED", {"layer": "DASHED", "linetype": "GOST_DASH", "lineweight": _dxf_lw(sw)}
        lay = "MAIN" if sw >= 0.48 else "THIN"
        return lay, {"layer": lay, "lineweight": _dxf_lw(sw)}

    children = list(root)

    # Собираем все белые перекрывающие прямоугольники (окна/двери/проёмы), чтобы вырезать из штриховки стен
    def _later_white_rects(start_idx: int) -> list[tuple[float, float, float, float]]:
        out = []
        for el in children[start_idx + 1:]:
            if el.tag.split("}")[-1] == "rect":
                fl = el.attrib.get("fill", "none")
                if fl == "white":
                    rw, rh = float(el.attrib["width"]), float(el.attrib["height"])
                    if not (abs(rw - W) < 0.5 and abs(rh - H) < 0.5):
                        out.append((float(el.attrib["x"]), float(el.attrib["y"]), rw, rh))
        return out

    def _emit_solid_fill_poly(pts, color=7):
        h = msp.add_hatch(color=color, dxfattribs={"layer": "MAIN"})
        h.paths.add_polyline_path([(x, fy(y)) for x, y in pts], is_closed=True)

    for idx, el in enumerate(children):
        tag = el.tag.split("}")[-1]
        if tag == "defs":
            continue

        if tag == "g":
            cp_ref = el.attrib.get("clip-path", "")
            m_cp = re.search(r"url\(#([^)]+)\)", cp_ref)
            clip_r = clips.get(m_cp.group(1)) if m_cp else None
            for sub in el:
                if sub.tag.split("}")[-1] == "line":
                    x1, y1 = float(sub.attrib["x1"]), float(sub.attrib["y1"])
                    x2, y2 = float(sub.attrib["x2"]), float(sub.attrib["y2"])
                    sw = float(sub.attrib.get("stroke-width", "0.18"))
                    if clip_r:
                        cl = _clip_seg_rect(x1, y1, x2, y2, *clip_r)
                        if not cl:
                            continue
                        x1, y1, x2, y2 = cl
                    msp.add_line((x1, fy(y1)), (x2, fy(y2)),
                                 dxfattribs={"layer": "HATCH", "lineweight": _dxf_lw(sw)})
            continue

        if tag == "line":
            stroke = el.attrib.get("stroke", "black")
            if stroke == "white" or stroke == "none":
                continue
            x1, y1 = float(el.attrib["x1"]), float(el.attrib["y1"])
            x2, y2 = float(el.attrib["x2"]), float(el.attrib["y2"])
            sw = float(el.attrib.get("stroke-width", "0.25"))
            _, att = _layer_for(sw, el.attrib.get("stroke-dasharray"))
            msp.add_line((x1, fy(y1)), (x2, fy(y2)), dxfattribs=att)

        elif tag == "rect":
            x, y = float(el.attrib["x"]), float(el.attrib["y"])
            w, h = float(el.attrib["width"]), float(el.attrib["height"])
            rx = float(el.attrib.get("rx", "0") or 0)
            fill = el.attrib.get("fill", "none")
            stroke = el.attrib.get("stroke", "none")
            sw = float(el.attrib.get("stroke-width", "0.25"))
            # Пропускаем белый фон всего листа
            if abs(x) < 0.1 and abs(y) < 0.1 and abs(w - W) < 0.5 and abs(h - H) < 0.5 and fill == "white":
                continue
            if "url(#hatch)" in fill:
                holes = _later_white_rects(idx)
                for hx1, hy1, hx2, hy2 in _hatch45_rect(x, y, w, h, step=1.6, holes=holes):
                    msp.add_line((hx1, fy(hy1)), (hx2, fy(hy2)),
                                 dxfattribs={"layer": "HATCH", "lineweight": 15})
                # Контур перегородки с вырезом дверных/оконных проёмов
                if stroke not in ("none", "white"):
                    _, att = _layer_for(sw, el.attrib.get("stroke-dasharray"))
                    for bx1, by1, bx2, by2 in _subtract_rects(_rect_border_segs(x, y, w, h), holes):
                        msp.add_line((bx1, fy(by1)), (bx2, fy(by2)), dxfattribs=att)
                continue
            pts = _rounded_rect_pts(x, y, w, h, rx)
            if fill == "black":
                _emit_solid_fill_poly(pts, color=7)
            if stroke not in ("none", "white"):
                _, att = _layer_for(sw, el.attrib.get("stroke-dasharray"))
                msp.add_lwpolyline([(px, fy(py)) for px, py in pts], close=True, dxfattribs=att)

        elif tag in ("polyline", "polygon"):
            stroke = el.attrib.get("stroke", "black")
            fill = el.attrib.get("fill", "none")
            sw = float(el.attrib.get("stroke-width", "0.25"))
            pts = []
            for pair in el.attrib["points"].strip().split():
                px, py = pair.split(",")
                pts.append((float(px), float(py)))
            if fill == "black" and len(pts) >= 3:
                _emit_solid_fill_poly(pts, color=7)
            if stroke not in ("none", "white") and len(pts) >= 2:
                _, att = _layer_for(sw, el.attrib.get("stroke-dasharray"))
                # Вырезаем белые маскирующие прямоугольники без обводки (например, подпись под GRE/IPsec на С2)
                masks = [
                    (float(e2.attrib["x"]), float(e2.attrib["y"]),
                     float(e2.attrib["width"]), float(e2.attrib["height"]))
                    for e2 in children[idx + 1:]
                    if e2.tag.split("}")[-1] == "rect"
                    and e2.attrib.get("fill") == "white"
                    and e2.attrib.get("stroke", "none") in ("none", "white")
                ]
                if masks and tag == "polyline":
                    segs = [(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1]) for k in range(len(pts) - 1)]
                    for sx1, sy1, sx2, sy2 in _subtract_rects(segs, masks):
                        msp.add_line((sx1, fy(sy1)), (sx2, fy(sy2)), dxfattribs=att)
                else:
                    msp.add_lwpolyline([(px, fy(py)) for px, py in pts],
                                       close=(tag == "polygon"), dxfattribs=att)

        elif tag == "circle":
            cx, cy = float(el.attrib["cx"]), float(el.attrib["cy"])
            r = float(el.attrib["r"])
            fill = el.attrib.get("fill", "none")
            stroke = el.attrib.get("stroke", "black")
            sw = float(el.attrib.get("stroke-width", "0.25"))
            if fill == "black":
                ht = msp.add_hatch(color=7, dxfattribs={"layer": "MAIN"})
                ep = ht.paths.add_edge_path()
                ep.add_arc(center=(cx, fy(cy)), radius=r, start_angle=0, end_angle=360)
            if stroke not in ("none", "white"):
                _, att = _layer_for(sw, el.attrib.get("stroke-dasharray"))
                msp.add_circle((cx, fy(cy)), r, dxfattribs=att)

        elif tag == "path":
            d = el.attrib.get("d", "")
            fill = el.attrib.get("fill", "none")
            stroke = el.attrib.get("stroke", "black")
            sw = float(el.attrib.get("stroke-width", "0.25"))
            prims = _parse_path_d(d)
            if "url(#hatch)" in fill:
                # Внешний контур стены с внутренним вырезом (evenodd) + вырезы окон/дверей
                polys = [p[1] for p in prims if p[0] == "poly"]
                rects = [_poly_to_rect(pl) for pl in polys]
                outer = max(rects, key=lambda r: r[2] * r[3])
                holes = [r for r in rects if r != outer] + _later_white_rects(idx)
                for hx1, hy1, hx2, hy2 in _hatch45_rect(*outer, step=1.6, holes=holes):
                    msp.add_line((hx1, fy(hy1)), (hx2, fy(hy2)),
                                 dxfattribs={"layer": "HATCH", "lineweight": 15})
                if stroke not in ("none", "white"):
                    _, att = _layer_for(sw, el.attrib.get("stroke-dasharray"))
                    openings = _later_white_rects(idx)
                    for rr in rects:
                        for bx1, by1, bx2, by2 in _subtract_rects(_rect_border_segs(*rr), openings):
                            msp.add_line((bx1, fy(by1)), (bx2, fy(by2)), dxfattribs=att)
                continue
            if stroke in ("none", "white"):
                continue
            _, att = _layer_for(sw, el.attrib.get("stroke-dasharray"))
            for kind, *rest in prims:
                if kind == "poly":
                    pts, closed = rest
                    msp.add_lwpolyline([(px, fy(py)) for px, py in pts], close=closed, dxfattribs=att)
                elif kind == "arc":
                    acx, acy, arx, ary, th1, dth = rest[0]
                    if abs(arx - ary) < 1e-4:
                        # В DXF Y вверх, углы инвертируются: a_dxf = -a_svg
                        a1 = -math.degrees(th1)
                        a2 = -math.degrees(th1 + dth)
                        start_a, end_a = (a1, a2) if dth < 0 else (a2, a1)
                        msp.add_arc((acx, fy(acy)), arx, start_angle=start_a, end_angle=end_a, dxfattribs=att)
                    else:
                        spts = _sample_arc(acx, acy, arx, ary, th1, dth, n=32)
                        msp.add_lwpolyline([(px, fy(py)) for px, py in spts], close=False, dxfattribs=att)

        elif tag == "text":
            txt = "".join(el.itertext())
            if not txt:
                continue
            x, y = float(el.attrib["x"]), float(el.attrib["y"])
            em = float(el.attrib.get("font-size", "4.89"))
            cap_h = em * CAP
            anchor = el.attrib.get("text-anchor", "start")
            rot_svg = 0.0
            tr = el.attrib.get("transform", "")
            m_rot = re.search(r"rotate\(\s*([-+\d.]+)(?:[\s,]+([-+\d.]+)[\s,]+([-+\d.]+))?\s*\)", tr)
            if m_rot:
                rot_svg = float(m_rot.group(1))
                if m_rot.group(2) is not None:
                    rcx, rcy = float(m_rot.group(2)), float(m_rot.group(3))
                    x, y = _rot_pt(x, y, rot_svg, rcx, rcy)
            align = {
                "start": TextEntityAlignment.LEFT,
                "middle": TextEntityAlignment.CENTER,
                "end": TextEntityAlignment.RIGHT,
            }.get(anchor, TextEntityAlignment.LEFT)
            t_ent = msp.add_text(
                txt,
                height=cap_h,
                rotation=-rot_svg,
                dxfattribs={"layer": "TEXT", "style": "GOST_B"},
            )
            t_ent.set_placement((x, fy(y)), align=align)

    auditor = doc.audit()
    if auditor.has_errors:
        raise RuntimeError(f"DXF audit errors in {dxf_path.name}: {auditor.errors[:5]}")
    dxf_path.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(str(dxf_path), encoding="utf-8")


# ---------------------------------------------------------------------------
# 2. Экспорт в нативный Microsoft Visio .vsdx (2013–2024 OPC ZIP + XML)
# ---------------------------------------------------------------------------
NS_VISIO = "http://schemas.microsoft.com/office/visio/2012/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def _vsdx_line_pattern(dash: str | None) -> int:
    dk = _dash_kind(dash)
    if dk == "DASHDOT":
        return 4   # dash-dot
    if dk == "DOT":
        return 10  # fine dashed
    if dk == "DASHED":
        return 2   # standard dashed
    return 1       # solid


def _vsdx_page_xml(svg_path: Path) -> tuple[str, float, float]:
    """Собирает visio/pages/pageN.xml из одного SVG (возвращает xml, W_in, H_in)."""
    root = ET.fromstring(svg_path.read_bytes())
    W, H = _parse_svg_dims(root)
    clips = _load_clips(root)
    W_in, H_in = W / MM_PER_INCH, H / MM_PER_INCH

    shapes: list[str] = []
    sid = 0

    def next_id() -> int:
        nonlocal sid
        sid += 1
        return sid

    def mm2in(v: float) -> float:
        return v / MM_PER_INCH

    def fy_in(y_mm: float) -> float:
        return (H - y_mm) / MM_PER_INCH

    def add_poly_shape(pts_mm, sw_mm=0.25, stroke="#000000", fill=None, closed=False,
                       line_pat=1, rounding_mm=0.0):
        if len(pts_mm) < 2:
            return
        xs = [mm2in(p[0]) for p in pts_mm]
        ys = [fy_in(p[1]) for p in pts_mm]
        minx, maxx = min(xs), max(xs)
        miny, maxy = min(ys), max(ys)
        w = max(maxx - minx, 1e-4)
        h = max(maxy - miny, 1e-4)
        pinx = (minx + maxx) / 2.0
        piny = (miny + maxy) / 2.0
        locx, locy = w / 2.0, h / 2.0
        rows = [f'<Row T="MoveTo" IX="1"><Cell N="X" V="{xs[0]-minx:.6f}"/><Cell N="Y" V="{ys[0]-miny:.6f}"/></Row>']
        for k in range(1, len(xs)):
            rows.append(
                f'<Row T="LineTo" IX="{k+1}"><Cell N="X" V="{xs[k]-minx:.6f}"/><Cell N="Y" V="{ys[k]-miny:.6f}"/></Row>'
            )
        if closed and (abs(xs[-1] - xs[0]) > 1e-6 or abs(ys[-1] - ys[0]) > 1e-6):
            rows.append(
                f'<Row T="LineTo" IX="{len(xs)+1}"><Cell N="X" V="{xs[0]-minx:.6f}"/><Cell N="Y" V="{ys[0]-miny:.6f}"/></Row>'
            )
        lp = 0 if not stroke else line_pat
        lc = stroke or "#000000"
        fp = 1 if (fill and closed) else 0
        fc = fill or "#FFFFFF"
        rnd = f'<Cell N="Rounding" V="{mm2in(rounding_mm):.6f}"/>' if rounding_mm > 1e-4 else ""
        no_fill = "0" if (fill and closed) else "1"
        no_line = "1" if not stroke else "0"
        shapes.append(
            f'<Shape ID="{next_id()}" Type="Shape" LineStyle="0" FillStyle="0" TextStyle="0">'
            f'<Cell N="PinX" V="{pinx:.6f}"/><Cell N="PinY" V="{piny:.6f}"/>'
            f'<Cell N="Width" V="{w:.6f}"/><Cell N="Height" V="{h:.6f}"/>'
            f'<Cell N="LocPinX" V="{locx:.6f}"/><Cell N="LocPinY" V="{locy:.6f}"/>'
            f'<Cell N="LineWeight" V="{mm2in(sw_mm):.6f}"/>'
            f'<Cell N="LineColor" V="{lc}"/><Cell N="LinePattern" V="{lp}"/>'
            f'<Cell N="LineCap" V="2"/>'
            f'{rnd}'
            f'<Cell N="FillForegnd" V="{fc}"/><Cell N="FillBkgnd" V="{fc}"/><Cell N="FillPattern" V="{fp}"/>'
            f'<Section N="Geometry" IX="0">'
            f'<Cell N="NoFill" V="{no_fill}"/><Cell N="NoLine" V="{no_line}"/>'
            f'{"".join(rows)}'
            f'</Section></Shape>'
        )

    def add_circle_shape(cx_mm, cy_mm, r_mm, sw_mm=0.25, stroke="#000000", fill=None):
        pts = [(cx_mm + r_mm * math.cos(2 * math.pi * i / 36),
                cy_mm + r_mm * math.sin(2 * math.pi * i / 36)) for i in range(36)]
        add_poly_shape(pts, sw_mm=sw_mm, stroke=stroke, fill=fill, closed=True)

    def add_text_shape(x_mm, y_base_mm, em_mm, text, anchor="start", rot_svg=0.0, rcx=None, rcy=None,
                       italic=True, bold=False):
        cap_h = em_mm * CAP
        tw = max(gost.text_width(text, cap_h) * 1.18 + 2.5, 4.0)
        th = em_mm * 1.35
        # Визуальный вертикальный центр строки относительно базовой линии SVG
        ym = y_base_mm - cap_h * 0.44
        px_mm, py_mm = x_mm, ym
        if abs(rot_svg) > 1e-4 and rcx is not None and rcy is not None:
            px_mm, py_mm = _rot_pt(px_mm, py_mm, rot_svg, rcx, rcy)
        w_in, h_in = mm2in(tw), mm2in(th)
        if anchor == "middle":
            locx_in, halign = w_in / 2.0, 1
        elif anchor == "end":
            locx_in, halign = w_in, 2
        else:
            locx_in, halign = 0.0, 0
        angle_rad = -math.radians(rot_svg)
        style_bits = (1 if bold else 0) | (2 if italic else 0)
        shapes.append(
            f'<Shape ID="{next_id()}" Type="Shape" LineStyle="0" FillStyle="0" TextStyle="0">'
            f'<Cell N="PinX" V="{mm2in(px_mm):.6f}"/><Cell N="PinY" V="{fy_in(py_mm):.6f}"/>'
            f'<Cell N="Width" V="{w_in:.6f}"/><Cell N="Height" V="{h_in:.6f}"/>'
            f'<Cell N="LocPinX" V="{locx_in:.6f}"/><Cell N="LocPinY" V="{h_in/2.0:.6f}"/>'
            f'<Cell N="Angle" V="{angle_rad:.6f}"/>'
            f'<Cell N="LinePattern" V="0"/><Cell N="FillPattern" V="0"/>'
            f'<Cell N="TopMargin" V="0"/><Cell N="BottomMargin" V="0"/>'
            f'<Cell N="LeftMargin" V="0"/><Cell N="RightMargin" V="0"/>'
            f'<Cell N="VerticalAlign" V="1"/>'
            f'<Cell N="TxtPinX" V="{w_in/2.0:.6f}"/><Cell N="TxtPinY" V="{h_in/2.0:.6f}"/>'
            f'<Cell N="TxtWidth" V="{w_in:.6f}"/><Cell N="TxtHeight" V="{h_in:.6f}"/>'
            f'<Cell N="TxtLocPinX" V="{w_in/2.0:.6f}"/><Cell N="TxtLocPinY" V="{h_in/2.0:.6f}"/>'
            f'<Section N="Character"><Row IX="0">'
            f'<Cell N="Font" V="Arial"/>'
            f'<Cell N="Color" V="#000000"/>'
            f'<Cell N="Style" V="{style_bits}"/>'
            f'<Cell N="Size" V="{mm2in(em_mm):.6f}"/>'
            f'</Row></Section>'
            f'<Section N="Paragraph"><Row IX="0">'
            f'<Cell N="HorzAlign" V="{halign}"/>'
            f'<Cell N="SpLine" V="-1"/>'
            f'</Row></Section>'
            f'<Text><cp IX="0"/><pp IX="0"/>{html.escape(text)}</Text>'
            f'</Shape>'
        )

    def _color_hex(c: str | None) -> str | None:
        if not c or c == "none":
            return None
        if c == "black":
            return "#000000"
        if c == "white":
            return "#FFFFFF"
        return c

    children = list(root)
    for idx, el in enumerate(children):
        tag = el.tag.split("}")[-1]
        if tag == "defs":
            continue
        if tag == "g":
            cp_ref = el.attrib.get("clip-path", "")
            m_cp = re.search(r"url\(#([^)]+)\)", cp_ref)
            clip_r = clips.get(m_cp.group(1)) if m_cp else None
            for sub in el:
                if sub.tag.split("}")[-1] == "line":
                    x1, y1 = float(sub.attrib["x1"]), float(sub.attrib["y1"])
                    x2, y2 = float(sub.attrib["x2"]), float(sub.attrib["y2"])
                    sw = float(sub.attrib.get("stroke-width", "0.18"))
                    if clip_r:
                        cl = _clip_seg_rect(x1, y1, x2, y2, *clip_r)
                        if not cl:
                            continue
                        x1, y1, x2, y2 = cl
                    add_poly_shape([(x1, y1), (x2, y2)], sw_mm=sw, stroke="#000000")
            continue

        if tag == "line":
            sc = _color_hex(el.attrib.get("stroke", "black"))
            if not sc:
                continue
            x1, y1 = float(el.attrib["x1"]), float(el.attrib["y1"])
            x2, y2 = float(el.attrib["x2"]), float(el.attrib["y2"])
            sw = float(el.attrib.get("stroke-width", "0.25"))
            add_poly_shape([(x1, y1), (x2, y2)], sw_mm=sw, stroke=sc,
                           line_pat=_vsdx_line_pattern(el.attrib.get("stroke-dasharray")))

        elif tag == "rect":
            x, y = float(el.attrib["x"]), float(el.attrib["y"])
            w, h = float(el.attrib["width"]), float(el.attrib["height"])
            rx = float(el.attrib.get("rx", "0") or 0)
            fill = el.attrib.get("fill", "none")
            sc = _color_hex(el.attrib.get("stroke", "none"))
            sw = float(el.attrib.get("stroke-width", "0.25"))
            if abs(x) < 0.1 and abs(y) < 0.1 and abs(w - W) < 0.5 and abs(h - H) < 0.5 and fill == "white":
                continue
            if "url(#hatch)" in fill:
                # Белый фон + штриховка 45° + контур (последующие окна/двери в painter's order перекроют сверху!)
                add_poly_shape([(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
                               sw_mm=0.0, stroke=None, fill="#FFFFFF", closed=True)
                for hx1, hy1, hx2, hy2 in _hatch45_rect(x, y, w, h, step=1.6):
                    add_poly_shape([(hx1, hy1), (hx2, hy2)], sw_mm=0.14, stroke="#000000")
                if sc:
                    add_poly_shape([(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
                                   sw_mm=sw, stroke=sc, fill=None, closed=True)
                continue
            pts = _rounded_rect_pts(x, y, w, h, rx) if rx > 1e-4 else [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
            add_poly_shape(pts, sw_mm=sw, stroke=sc, fill=_color_hex(fill), closed=True,
                           line_pat=_vsdx_line_pattern(el.attrib.get("stroke-dasharray")))

        elif tag in ("polyline", "polygon"):
            sc = _color_hex(el.attrib.get("stroke", "black"))
            fc = _color_hex(el.attrib.get("fill", "none"))
            sw = float(el.attrib.get("stroke-width", "0.25"))
            pts = [(float(p.split(",")[0]), float(p.split(",")[1])) for p in el.attrib["points"].strip().split()]
            add_poly_shape(pts, sw_mm=sw, stroke=sc, fill=fc, closed=(tag == "polygon"),
                           line_pat=_vsdx_line_pattern(el.attrib.get("stroke-dasharray")))

        elif tag == "circle":
            cx, cy = float(el.attrib["cx"]), float(el.attrib["cy"])
            r = float(el.attrib["r"])
            sc = _color_hex(el.attrib.get("stroke", "black"))
            fc = _color_hex(el.attrib.get("fill", "none"))
            sw = float(el.attrib.get("stroke-width", "0.25"))
            add_circle_shape(cx, cy, r, sw_mm=sw, stroke=sc, fill=fc)

        elif tag == "path":
            d = el.attrib.get("d", "")
            fill = el.attrib.get("fill", "none")
            sc = _color_hex(el.attrib.get("stroke", "black"))
            sw = float(el.attrib.get("stroke-width", "0.25"))
            prims = _parse_path_d(d)
            if "url(#hatch)" in fill:
                polys = [p[1] for p in prims if p[0] == "poly"]
                rects = [_poly_to_rect(pl) for pl in polys]
                outer = max(rects, key=lambda r: r[2] * r[3])
                inners = [r for r in rects if r != outer]
                for hx1, hy1, hx2, hy2 in _hatch45_rect(*outer, step=1.6, holes=inners):
                    add_poly_shape([(hx1, hy1), (hx2, hy2)], sw_mm=0.14, stroke="#000000")
                if sc:
                    for rx0, ry0, rw0, rh0 in rects:
                        add_poly_shape([(rx0, ry0), (rx0 + rw0, ry0), (rx0 + rw0, ry0 + rh0), (rx0, ry0 + rh0)],
                                       sw_mm=sw, stroke=sc, fill=None, closed=True)
                continue
            lp = _vsdx_line_pattern(el.attrib.get("stroke-dasharray"))
            for kind, *rest in prims:
                if kind == "poly":
                    pts, closed = rest
                    add_poly_shape(pts, sw_mm=sw, stroke=sc, fill=_color_hex(fill) if closed else None,
                                   closed=closed, line_pat=lp)
                elif kind == "arc":
                    acx, acy, arx, ary, th1, dth = rest[0]
                    spts = _sample_arc(acx, acy, arx, ary, th1, dth, n=28)
                    add_poly_shape(spts, sw_mm=sw, stroke=sc, fill=None, closed=False, line_pat=lp)

        elif tag == "text":
            txt = "".join(el.itertext())
            if not txt:
                continue
            x, y = float(el.attrib["x"]), float(el.attrib["y"])
            em = float(el.attrib.get("font-size", "4.89"))
            anchor = el.attrib.get("text-anchor", "start")
            italic = el.attrib.get("font-style", "italic") == "italic"
            bold = el.attrib.get("font-weight", "normal") == "bold"
            rot_svg, rcx, rcy = 0.0, None, None
            tr = el.attrib.get("transform", "")
            m_rot = re.search(r"rotate\(\s*([-+\d.]+)(?:[\s,]+([-+\d.]+)[\s,]+([-+\d.]+))?\s*\)", tr)
            if m_rot:
                rot_svg = float(m_rot.group(1))
                if m_rot.group(2) is not None:
                    rcx, rcy = float(m_rot.group(2)), float(m_rot.group(3))
            add_text_shape(x, y, em, txt, anchor=anchor, rot_svg=rot_svg, rcx=rcx, rcy=rcy,
                           italic=italic, bold=bold)

    xml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        f'<PageContents xmlns="{NS_VISIO}" xmlns:r="{NS_REL}" xml:space="preserve">'
        f'<Shapes>{"".join(shapes)}</Shapes>'
        '</PageContents>'
    )
    return xml, W_in, H_in


def svgs_to_vsdx(page_specs: list[tuple[str, Path]], vsdx_path: Path, title: str):
    """Упаковывает один или несколько SVG-листов в один нативный файл .vsdx (Visio 2013–2024)."""
    page_xmls = []
    for pname, spath in page_specs:
        pxml, w_in, h_in = _vsdx_page_xml(spath)
        page_xmls.append((pname, pxml, w_in, h_in))

    ct_overrides = [
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>',
        '<Override PartName="/visio/document.xml" ContentType="application/vnd.ms-visio.drawing.main+xml"/>',
        '<Override PartName="/visio/pages/pages.xml" ContentType="application/vnd.ms-visio.pages+xml"/>',
    ]
    pages_entries = []
    pages_rels = []
    for i, (pname, _, w_in, h_in) in enumerate(page_xmls, start=1):
        ct_overrides.append(
            f'<Override PartName="/visio/pages/page{i}.xml" ContentType="application/vnd.ms-visio.page+xml"/>'
        )
        orient = 2 if w_in > h_in else 1  # 2=landscape, 1=portrait
        pages_entries.append(
            f'<Page ID="{i-1}" NameU="{html.escape(pname)}" Name="{html.escape(pname)}">'
            f'<PageSheet>'
            f'<Cell N="PageWidth" V="{w_in:.6f}" U="MM"/>'
            f'<Cell N="PageHeight" V="{h_in:.6f}" U="MM"/>'
            f'<Cell N="PageScale" V="1" U="MM"/>'
            f'<Cell N="DrawingScale" V="1" U="MM"/>'
            f'<Cell N="DrawingSizeType" V="4"/>'
            f'<Cell N="DrawingScaleType" V="0"/>'
            f'<Cell N="PrintPageOrientation" V="{orient}"/>'
            f'</PageSheet>'
            f'<Rel r:id="rId{i}"/>'
            f'</Page>'
        )
        pages_rels.append(
            f'<Relationship Id="rId{i}" '
            'Type="http://schemas.microsoft.com/visio/2010/relationships/page" '
            f'Target="page{i}.xml"/>'
        )

    content_types = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        f'{"".join(ct_overrides)}</Types>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.microsoft.com/visio/2010/relationships/document" Target="visio/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        '</Relationships>'
    )
    doc_rels = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.microsoft.com/visio/2010/relationships/pages" Target="pages/pages.xml"/>'
        '</Relationships>'
    )
    core_xml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<cp:coreProperties '
        'xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        f'<dc:title>{html.escape(title)}</dc:title>'
        f'<dc:creator>{html.escape(AUTHOR)}</dc:creator>'
        f'<cp:lastModifiedBy>{html.escape(AUTHOR)}</cp:lastModifiedBy>'
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{STAMP_ISO}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{STAMP_ISO}</dcterms:modified>'
        '</cp:coreProperties>'
    )
    document_xml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        f'<VisioDocument xmlns="{NS_VISIO}" xmlns:r="{NS_REL}" xml:space="preserve">'
        '<DocumentProperties>'
        f'<Title>{html.escape(title)}</Title>'
        f'<Creator>{html.escape(AUTHOR)}</Creator>'
        '</DocumentProperties>'
        '<DocumentSettings DefaultTextStyle="0" DefaultLineStyle="0" DefaultFillStyle="0"/>'
        '<Colors>'
        '<ColorEntry IX="0" RGB="#000000"/>'
        '<ColorEntry IX="1" RGB="#FFFFFF"/>'
        '</Colors>'
        '<FaceNames>'
        '<FaceName ID="1" Name="Arial" NameU="Arial" UnicodeRanges="-536859905 -1073711013 9 0" CharSets="536871423 0" Panos="2 11 6 4 2 2 2 2 2 4" Flags="325"/>'
        '</FaceNames>'
        '<StyleSheets>'
        '<StyleSheet ID="0" NameU="No Style" Name="No Style">'
        '<Cell N="LineWeight" V="0.009843"/>'
        '<Cell N="LineColor" V="#000000"/>'
        '<Cell N="LinePattern" V="1"/>'
        '<Cell N="FillForegnd" V="#FFFFFF"/>'
        '<Cell N="FillBkgnd" V="#FFFFFF"/>'
        '<Cell N="FillPattern" V="0"/>'
        '<Section N="Character"><Row IX="0">'
        '<Cell N="Font" V="Arial"/><Cell N="Color" V="#000000"/><Cell N="Style" V="2"/><Cell N="Size" V="0.138889"/>'
        '</Row></Section>'
        '<Section N="Paragraph"><Row IX="0"><Cell N="HorzAlign" V="0"/></Row></Section>'
        '</StyleSheet>'
        '</StyleSheets>'
        '</VisioDocument>'
    )
    pages_xml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        f'<Pages xmlns="{NS_VISIO}" xmlns:r="{NS_REL}" xml:space="preserve">'
        f'{"".join(pages_entries)}</Pages>'
    )
    pages_rels_xml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'{"".join(pages_rels)}</Relationships>'
    )

    vsdx_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(vsdx_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr("[Content_Types].xml", content_types.encode("utf-8"))
        zf.writestr("_rels/.rels", root_rels.encode("utf-8"))
        zf.writestr("docProps/core.xml", core_xml.encode("utf-8"))
        zf.writestr("visio/document.xml", document_xml.encode("utf-8"))
        zf.writestr("visio/_rels/document.xml.rels", doc_rels.encode("utf-8"))
        zf.writestr("visio/pages/pages.xml", pages_xml.encode("utf-8"))
        zf.writestr("visio/pages/_rels/pages.xml.rels", pages_rels_xml.encode("utf-8"))
        for i, (_, pxml, _, _) in enumerate(page_xmls, start=1):
            zf.writestr(f"visio/pages/page{i}.xml", pxml.encode("utf-8"))


def export_all():
    dxf_specs = [
        ("ГУИР.400201.004_С1.svg", "02_А3_Прил_А_С1_Схема_структурная.dxf", "ГУИР.400201.004 С1 — Схема СКС структурная"),
        ("ГУИР.400201.004_С2.svg", "03_А3_Прил_Б_С2_Схема_функциональная.dxf", "ГУИР.400201.004 С2 — Схема СКС функциональная"),
        ("ГУИР.400201.004_С3_лист1.svg", "04_А3_Прил_В_С3_План_здания_лист1.dxf", "ГУИР.400201.004 С3 — План здания (лист 1)"),
        ("ГУИР.400201.004_С3_лист2.svg", "04_А3_Прил_В_С3_План_здания_лист2.dxf", "ГУИР.400201.004 С3 — План здания (лист 2)"),
        ("ГУИР.400201.004_ПЭ_лист1.svg", "06_А4_Прил_Д_ПЭ_Перечень_оборудования_лист1.dxf", "ГУИР.400201.004 ПЭ — Перечень оборудования (лист 1)"),
        ("ГУИР.400201.004_ПЭ_лист2.svg", "06_А4_Прил_Д_ПЭ_Перечень_оборудования_лист2.dxf", "ГУИР.400201.004 ПЭ — Перечень оборудования (лист 2)"),
        ("ГУИР.400201.004_Д1.svg", "07_А4_Прил_Е_Д1_Ведомость_документов.dxf", "ГУИР.400201.004 Д1 — Ведомость документов"),
    ]
    for src_name, dst_name, title in dxf_specs:
        out_p = DXF_DIR / dst_name
        svg_to_dxf(SVG_DIR / src_name, out_p, title)
        print(f"DXF  OK: {dst_name} ({out_p.stat().st_size // 1024} КБ)")

    vsdx_specs = [
        ("02_А3_Прил_А_С1_Схема_структурная.vsdx", "ГУИР.400201.004 С1 — Схема СКС структурная",
         [("Лист 1", SVG_DIR / "ГУИР.400201.004_С1.svg")]),
        ("03_А3_Прил_Б_С2_Схема_функциональная.vsdx", "ГУИР.400201.004 С2 — Схема СКС функциональная",
         [("Лист 1", SVG_DIR / "ГУИР.400201.004_С2.svg")]),
        ("04_А3_Прил_В_С3_План_здания_2л.vsdx", "ГУИР.400201.004 С3 — План здания",
         [("Здание 1", SVG_DIR / "ГУИР.400201.004_С3_лист1.svg"),
          ("Здание 2", SVG_DIR / "ГУИР.400201.004_С3_лист2.svg")]),
        ("06_А4_Прил_Д_ПЭ_Перечень_оборудования_2л.vsdx", "ГУИР.400201.004 ПЭ — Перечень оборудования",
         [("Лист 1", SVG_DIR / "ГУИР.400201.004_ПЭ_лист1.svg"),
          ("Лист 2", SVG_DIR / "ГУИР.400201.004_ПЭ_лист2.svg")]),
        ("07_А4_Прил_Е_Д1_Ведомость_документов.vsdx", "ГУИР.400201.004 Д1 — Ведомость документов",
         [("Лист 1", SVG_DIR / "ГУИР.400201.004_Д1.svg")]),
    ]
    for dst_name, title, pages in vsdx_specs:
        out_p = VSDX_DIR / dst_name
        svgs_to_vsdx(pages, out_p, title)
        print(f"VSDX OK: {dst_name} ({out_p.stat().st_size // 1024} КБ, {len(pages)} л.)")


if __name__ == "__main__":
    export_all()
