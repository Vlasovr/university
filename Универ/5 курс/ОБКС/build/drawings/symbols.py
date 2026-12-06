"""Условные графические обозначения для плана (С3) и схем (С1, С2)."""
from __future__ import annotations

from gost import S_MAIN, S_THIN, Canvas


# ------------------------------------------------------------------ план
def plan_pc(c: Canvas, x, y, s=6.0):
    c.rect(x - s / 2, y - s / 2, s, s, 0.4, fill="white")
    c.rect(x - s / 2 + 1.2, y - s / 2 + 1.2, s - 2.4, s - 2.4, 0.3)


def plan_printer(c: Canvas, x, y, s=6.0):
    c.rect(x - s / 2, y - s / 2, s, s, 0.4, fill="white")
    c.circle(x, y, s / 2 - 1.1, 0.3)


def plan_ap(c: Canvas, x, y, r=3.2):
    c.circle(x, y, r, 0.4, fill="white")
    c.circle(x, y, r - 1.3, 0.35)


def plan_socket(c: Canvas, x, y, wall: str, w=4.0, h=2.4):
    """Розетка RJ-45: прямоугольник у стены с треугольником (как в образцах кафедры)."""
    if wall in ("N", "S"):
        sgn = 1 if wall == "N" else -1
        y0 = y if wall == "N" else y - h
        c.rect(x - w / 2, y0, w, h, 0.35, fill="white")
        ty = y0 + (h if wall == "N" else 0)
        c.polyline([(x - w / 2, ty), (x, y0 + (0 if wall == "N" else h)), (x + w / 2, ty)], 0.3)
    else:
        sgn = 1 if wall == "W" else -1
        x0 = x if wall == "W" else x - h
        c.rect(x0, y - w / 2, h, w, 0.35, fill="white")
        tx = x0 + (h if wall == "W" else 0)
        c.polyline([(tx, y - w / 2), (x0 + (0 if wall == "W" else h), y), (tx, y + w / 2)], 0.3)


# ------------------------------------------------------------ стойка шкафа
def rack_unit(c: Canvas, x, y, w, h, kind):
    if kind == "empty":
        return
    c.rect(x, y, w, h, 0.35, fill="white")
    if kind == "pp":
        n = 24
        pw = (w - 6) / n
        for i in range(n):
            c.rect(x + 3 + i * pw + 0.25, y + h / 2 - 1, pw - 0.5, 2, 0.15)
    elif kind == "org":
        for i in range(5):
            cx = x + 6 + i * (w - 12) / 4
            c.rect(cx - 2, y + 1, 4, h - 2, 0.15, rx=1)
    elif kind == "sw":
        usable = w - 10
        step = (usable - 1.5) / 16
        pw = max(1.1, step * 0.72)
        for i in range(16):
            px = x + 3 + i * step + (1.5 if i >= 8 else 0)
            c.rect(px, y + h / 2 - 1.0, pw, 1.8, 0.14)
        c.rect(x + w - 5.5, y + 1.5, 3.5, 0.9, 0.14)
    elif kind == "rt":
        c.line(x, y + h - 0.6, x + w, y + h - 0.6, 0.15)
        bw = min(22, w - 6)
        bx = x + (w - bw) / 2
        c.rect(bx, y + 1.0, bw, h - 2.0, 0.3)
        for i in range(5):
            c.rect(bx + 2.5 + i * ((bw - 5) / 5), y + h / 2 - 0.8, 2.2, 1.6, 0.12)
    elif kind == "nas":
        c.line(x, y + h - 0.6, x + w, y + h - 0.6, 0.15)
        bw = min(18, w - 8)
        bx = x + (w - bw) / 2
        c.rect(bx, y + 1.5, bw, h - 3, 0.3)
        c.rect(bx + 2, y + 3, (bw - 6) / 2, h - 7, 0.15)
        c.rect(bx + 4 + (bw - 6) / 2, y + 3, (bw - 6) / 2, h - 7, 0.15)
    elif kind == "pdu":
        for i in range(8):
            c.circle(x + 6 + i * (w - 12) / 7, y + h / 2, 1.0, 0.15)


# ------------------------------------------------------------ схемы (иконки)
def icon_pc(c: Canvas, x, y, s=1.0):
    """Компьютер: монитор + системный блок. (x, y) – центр."""
    c.rect(x - 7 * s, y - 5.5 * s, 10 * s, 7 * s, 0.35, fill="white")
    c.rect(x - 6.2 * s, y - 4.7 * s, 8.4 * s, 5.4 * s, 0.2)
    c.line(x - 2 * s, y + 1.5 * s, x - 2 * s, y + 3 * s, 0.35)
    c.line(x - 4.5 * s, y + 3 * s, x + 0.5 * s, y + 3 * s, 0.35)
    c.rect(x + 4.2 * s, y - 5.5 * s, 3.6 * s, 8.5 * s, 0.35, fill="white")
    c.line(x + 4.9 * s, y - 4 * s, x + 7.1 * s, y - 4 * s, 0.2)
    c.circle(x + 6 * s, y + 1.2 * s, 0.5 * s, 0.2)


def icon_printer(c: Canvas, x, y, s=1.0):
    c.rect(x - 4 * s, y - 6 * s, 8 * s, 3.5 * s, 0.3, fill="white")
    c.rect(x - 7 * s, y - 2.5 * s, 14 * s, 6 * s, 0.35, fill="white", rx=0.8)
    c.rect(x - 4.5 * s, y + 1.5 * s, 9 * s, 4.5 * s, 0.3, fill="white")
    for k in range(3):
        c.line(x - 3 * s, y + (3 + k * 1.1) * s, x + 3 * s, y + (3 + k * 1.1) * s, 0.15)
    c.circle(x + 5 * s, y - 0.8 * s, 0.5 * s, 0.2)


def icon_ap(c: Canvas, x, y, s=1.0):
    c.rect(x - 6 * s, y + 0.5 * s, 12 * s, 3 * s, 0.35, fill="white", rx=1.2)
    for k in range(3):
        c.circle(x - 2 * s + k * 2 * s, y + 2 * s, 0.25 * s, 0.15, fill="black")
    c.circle(x, y - 2.2 * s, 0.6 * s, 0.25, fill="black")
    for r in (2.0, 3.6, 5.2):
        rr = r * s
        c.path(f"M{x - rr * 0.7},{y - 2.2 * s - rr * 0.7} A{rr},{rr} 0 0 0 {x - rr * 0.7},{y - 2.2 * s + rr * 0.7}",
               0.3)
        c.path(f"M{x + rr * 0.7},{y - 2.2 * s - rr * 0.7} A{rr},{rr} 0 0 1 {x + rr * 0.7},{y - 2.2 * s + rr * 0.7}",
               0.3)


def icon_switch(c: Canvas, x, y, s=1.0, ports=8):
    w = 22 * s
    c.rect(x - w / 2, y - 3.5 * s, w, 7 * s, 0.4, fill="white", rx=0.6)
    pw = 2.0 * s
    for i in range(ports):
        px = x - w / 2 + 3 * s + i * 2.4 * s
        c.rect(px, y - 1.0 * s, pw, 1.8 * s, 0.15)
    c.line(x - w / 2 + 1 * s, y + 3.5 * s, x - w / 2 + 1 * s, y + 4.3 * s, 0.35)
    c.line(x + w / 2 - 1 * s, y + 3.5 * s, x + w / 2 - 1 * s, y + 4.3 * s, 0.35)


def icon_router(c: Canvas, x, y, s=1.0):
    w = 18 * s
    c.rect(x - w / 2, y - 3 * s, w, 6 * s, 0.4, fill="white", rx=0.6)
    c.circle(x - w / 2 + 2 * s, y, 0.5 * s, 0.2)
    c.rect(x - w / 2 + 3.5 * s, y - 0.5 * s, 3 * s, 1 * s, 0.15)
    for i in range(5):
        c.rect(x - 1 * s + i * 2.0 * s, y - 0.9 * s, 1.6 * s, 1.6 * s, 0.15)


def icon_nas(c: Canvas, x, y, s=1.0):
    c.rect(x - 5 * s, y - 6 * s, 10 * s, 12 * s, 0.4, fill="white", rx=0.8)
    c.rect(x - 3.8 * s, y - 4.5 * s, 3.2 * s, 8 * s, 0.2)
    c.rect(x + 0.6 * s, y - 4.5 * s, 3.2 * s, 8 * s, 0.2)
    c.circle(x - 2.2 * s, y + 4.8 * s, 0.35 * s, 0.15, fill="black")
    c.circle(x + 2.2 * s, y + 4.8 * s, 0.35 * s, 0.15, fill="black")


def icon_phone(c: Canvas, x, y, s=1.0):
    c.rect(x - 2.6 * s, y - 5 * s, 5.2 * s, 10 * s, 0.35, fill="white", rx=0.9 * s)
    c.line(x - 0.8 * s, y - 4.2 * s, x + 0.8 * s, y - 4.2 * s, 0.2)


def icon_globe(c: Canvas, x, y, r=7.0):
    c.circle(x, y, r, 0.4, fill="white")
    c.path(f"M{x},{y - r} A{r * 0.45},{r} 0 0 0 {x},{y + r} A{r * 0.45},{r} 0 0 0 {x},{y - r}", 0.25)
    c.line(x, y - r, x, y + r, 0.25)
    c.line(x - r, y, x + r, y, 0.25)
    for k in (-0.55, 0.55):
        yy = y + k * r
        hw = (r ** 2 - (k * r) ** 2) ** 0.5
        c.line(x - hw, yy, x + hw, yy, 0.25)


def icon_ups(c: Canvas, x, y, s=1.0):
    c.rect(x - 4 * s, y - 5.5 * s, 8 * s, 11 * s, 0.4, fill="white", rx=0.6)
    c.polyline([(x + 0.6 * s, y - 3.5 * s), (x - 1.6 * s, y + 0.3 * s), (x + 0.4 * s, y + 0.3 * s),
                (x - 0.8 * s, y + 3.5 * s)], 0.3)


def port_dot(c: Canvas, x, y, r=0.9):
    c.circle(x, y, r, 0.3, fill="white")
