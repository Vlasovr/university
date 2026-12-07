"""Чертёж С3 «План здания» (два листа А3, М 1:50)."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import data as D  # noqa: E402
from gost import (S_MAIN, S_THIN, Canvas, graph26, sheet, text_width,  # noqa: E402
                  title_form1, title_form2a)
import symbols as SY  # noqa: E402

OUT = HERE.parent.parent / "Чертежи"
SCALE = 20.0  # мм на листе в 1 м (М 1:50)
WALL = 0.4
PART = 0.12

ROUTE_DASH = "3,1.5"


class Plan:
    def __init__(self, c: Canvas, b: D.Building, ox: float, oy: float):
        self.c, self.b, self.ox, self.oy = c, b, ox, oy
        c.defs.append('<pattern id="hatch" patternUnits="userSpaceOnUse" width="1.6" height="1.6" '
                      'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="1.6" stroke="black" '
                      'stroke-width="0.18"/></pattern>')

    def p(self, x, y):
        return self.ox + x * SCALE, self.oy + y * SCALE

    def L(self, v):
        return v * SCALE

    def walls(self):
        c, b = self.c, self.b
        W, H = b.size
        x0, y0 = self.p(-WALL, -WALL)
        x1, y1 = self.p(W + WALL, H + WALL)
        ix0, iy0 = self.p(0, 0)
        ix1, iy1 = self.p(W, H)
        d = f"M{x0},{y0} H{x1} V{y1} H{x0} Z M{ix0},{iy0} V{iy1} H{ix1} V{iy0} Z"
        c.raw(f'<path d="{d}" fill="url(#hatch)" fill-rule="evenodd" stroke="black" stroke-width="{S_MAIN}"/>')
        for (ax, ay), (bx, by) in b.partitions:
            if ax == bx:
                px, py = self.p(ax - PART / 2, ay)
                c.rect(px, py, self.L(PART), self.L(by - ay), S_MAIN, fill="url(#hatch)")
            else:
                px, py = self.p(ax, ay - PART / 2)
                c.rect(px, py, self.L(bx - ax), self.L(PART), S_MAIN, fill="url(#hatch)")

    def _thickness(self, x, y, orient):
        W, H = self.b.size
        if orient == "h" and (abs(y) < 1e-6 or abs(y - H) < 1e-6):
            return WALL, (-1 if abs(y) < 1e-6 else 1)
        if orient == "v" and (abs(x) < 1e-6 or abs(x - W) < 1e-6):
            return WALL, (-1 if abs(x) < 1e-6 else 1)
        return PART, 0

    def _gap(self, x, y, length, orient):
        t, side = self._thickness(x, y, orient)
        if orient == "h":
            if side == 0:
                yy0, yy1 = y - t / 2, y + t / 2
            elif side < 0:
                yy0, yy1 = y - t, y
            else:
                yy0, yy1 = y, y + t
            a = self.p(x, yy0)
            bb = self.p(x + length, yy1)
            self.c.rect(a[0] + 0.05, a[1] - 0.35, bb[0] - a[0] - 0.1, bb[1] - a[1] + 0.7,
                        0, fill="white", color="white")
        else:
            if side == 0:
                xx0, xx1 = x - t / 2, x + t / 2
            elif side < 0:
                xx0, xx1 = x - t, x
            else:
                xx0, xx1 = x, x + t
            a = self.p(xx0, y)
            bb = self.p(xx1, y + length)
            self.c.rect(a[0] - 0.35, a[1] + 0.05, bb[0] - a[0] + 0.7, bb[1] - a[1] - 0.1,
                        0, fill="white", color="white")
        return a, bb

    def windows(self):
        c = self.c
        for (x0, y0, x1, y1) in self.b.windows:
            orient = "h" if y0 == y1 else "v"
            length = (x1 - x0) if orient == "h" else (y1 - y0)
            a, bb = self._gap(x0, y0, length, orient)
            if orient == "h":
                c.line(a[0], a[1], a[0], bb[1], S_MAIN)
                c.line(bb[0], a[1], bb[0], bb[1], S_MAIN)
                for f in (0.0, 0.5, 1.0):
                    yy = a[1] + (bb[1] - a[1]) * f
                    c.line(a[0], yy, bb[0], yy, S_THIN)
            else:
                c.line(a[0], a[1], bb[0], a[1], S_MAIN)
                c.line(a[0], bb[1], bb[0], bb[1], S_MAIN)
                for f in (0.0, 0.5, 1.0):
                    xx = a[0] + (bb[0] - a[0]) * f
                    c.line(xx, a[1], xx, bb[1], S_THIN)

    def doors(self):
        c = self.c
        for (x, y, wdt, orient, side) in self.b.doors:
            a, bb = self._gap(x, y, wdt, orient)
            r = self.L(wdt)
            if orient == "h":
                c.line(a[0], a[1], a[0], bb[1], S_MAIN)
                c.line(bb[0], a[1], bb[0], bb[1], S_MAIN)
                hx = a[0]
                hy = a[1] if side == "up" else bb[1]
                sgn = -1 if side == "up" else 1
                c.line(hx, hy, hx, hy + sgn * r, 0.4)
                sweep = 1 if side == "up" else 0
                c.path(f"M{hx},{hy + sgn * r} A{r},{r} 0 0 {sweep} {hx + r},{hy}", 0.2)
            else:
                c.line(a[0], a[1], bb[0], a[1], S_MAIN)
                c.line(a[0], bb[1], bb[0], bb[1], S_MAIN)
                hy = a[1]
                hx = a[0] if side == "left" else bb[0]
                sgn = -1 if side == "left" else 1
                c.line(hx, hy, hx + sgn * r, hy, 0.4)
                sweep = 0 if side == "left" else 1
                c.path(f"M{hx + sgn * r},{hy} A{r},{r} 0 0 {sweep} {hx},{hy + r}", 0.2)

    def room_labels(self, offsets=None, short_map=None):
        offsets = offsets or {}
        short_map = short_map or {}
        for rm in self.b.rooms:
            x0, y0, x1, y1 = rm.rect
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            dx, dy = offsets.get(rm.key, (0, 0))
            px, py = self.p(cx + dx, cy + dy)
            name = short_map.get(rm.key, rm.name.replace("Служебное помещение (серверная)", "Серверная"))
            maxw = self.L(x1 - x0) - 4
            lines = self.c.wrap(name, 3.2, maxw)
            for i, s in enumerate(lines):
                self.c.text(px, py + i * 4.5, s, 3.2, anchor="middle")
            area = f"{rm.label_area:.1f}".replace(".", ",") + " м²"
            ay = py + len(lines) * 4.5
            self.c.text(px, ay, area, 3.2, anchor="middle")
            tw = text_width(area, 3.2)
            self.c.line(px - tw / 2 - 1, ay + 1.1, px + tw / 2 + 1, ay + 1.1, S_THIN)

    def dim_h(self, xs, y_m, off_mm, labels=None):
        c = self.c
        y_wall = self.p(0, y_m)[1]
        yy = y_wall + off_mm
        pts = [self.p(x, y_m)[0] for x in xs]
        c.line(pts[0] - 2, yy, pts[-1] + 2, yy, S_THIN)
        for px in pts:
            c.line(px, y_wall + (-1 if off_mm < 0 else 1) * 1.5,
                   px, yy + (-2 if off_mm < 0 else 2), S_THIN)
            c.line(px - 1, yy + 1, px + 1, yy - 1, 0.45)
        for i in range(len(xs) - 1):
            v = round((xs[i + 1] - xs[i]) * 1000)
            s = labels[i] if labels else str(v)
            c.text((pts[i] + pts[i + 1]) / 2, yy - 1, s, 2.5, anchor="middle")

    def dim_v(self, ys, x_m, off_mm, labels=None):
        c = self.c
        x_wall = self.p(x_m, 0)[0]
        xx = x_wall + off_mm
        pts = [self.p(x_m, y)[1] for y in ys]
        c.line(xx, pts[0] - 2, xx, pts[-1] + 2, S_THIN)
        for py in pts:
            c.line(x_wall + (-1 if off_mm < 0 else 1) * 1.5, py, xx + (-2 if off_mm < 0 else 2), py, S_THIN)
            c.line(xx - 1, py + 1, xx + 1, py - 1, 0.45)
        for i in range(len(ys) - 1):
            v = round((ys[i + 1] - ys[i]) * 1000)
            s = labels[i] if labels else str(v)
            c.text(xx - 1, (pts[i] + pts[i + 1]) / 2, s, 2.5, anchor="middle", rot=-90)

    def cabinet(self):
        cab = self.b.cabinet
        w, d = cab["w"], cab["d"]
        if cab["wall"] == "W":
            x0, y0 = cab["x"] + PART / 2, cab["y"]
            rw, rh = d, w
        else:
            x0, y0 = cab["x"] - d, cab["y"]
            rw, rh = d, w
        px, py = self.p(x0, y0)
        self.c.hatch_rect(px, py, self.L(rw), self.L(rh), step=1.0)
        return (px, py, self.L(rw), self.L(rh))

    def routes(self):
        for s in self.b.sockets:
            pts = [self.p(x, y) for x, y in D.main_path(s)]
            self.c.polyline(pts, 0.45, dash=ROUTE_DASH)
            if s.ceiling:
                br = [self.p(x, y) for x, y in D.branch_path(s)]
                self.c.polyline(br, 0.3, dash="1.5,1")

    def sockets(self, label_off=None):
        label_off = label_off or {}
        for s in self.b.sockets:
            x, y = self.p(*s.pos)
            if s.ceiling:
                sx_off, sy_off, sw = label_off.get(f"{s.sid}_icon", (4.5, 0.0, "W"))
                SY.plan_socket(self.c, x + sx_off, y + sy_off, sw)
                dx, dy = label_off.get(s.sid, (7.6, 0.9))
                anchor = "middle" if sw in "NS" else ("start" if sw == "W" else "end")
                self.c.text(x + dx, y + dy, s.sid, 2.3, anchor=anchor)
                continue
            SY.plan_socket(self.c, x, y, s.wall)
            dx, dy = label_off.get(s.sid, {"N": (0, 6.2), "S": (0, -4.2), "W": (4.6, 1), "E": (-4.6, 1)}[s.wall])
            anchor = "middle" if s.wall in "NS" else ("start" if s.wall == "W" else "end")
            self.c.text(x + dx, y + dy, s.sid, 2.3, anchor=anchor)

    def devices(self, place):
        for pos, (x, y, ldx, ldy) in place.items():
            d = D.DEV[pos]
            px, py = self.p(x, y)
            if d.kind == "pc":
                SY.plan_pc(self.c, px, py)
            elif d.kind == "printer":
                SY.plan_printer(self.c, px, py)
            elif d.kind == "ap":
                SY.plan_ap(self.c, px, py)
            self.c.text(px + ldx, py + ldy, pos, 2.5, anchor="middle")


def cabinet_view(c: Canvas, x, y, b: int, w_in=46.0):
    cab = D.BUILDINGS[b].cabinet
    units = cab["units"]
    u = 5.6
    content = {
        1: [("X1", "Патч-панель 24×RJ-45", 1, "pp"),
            ("", "Органайзер 1U", 1, "org"),
            ("SW1", "TL-SG2016P", 1, "sw"),
            ("RT1", "hEX refresh (полка)", 1, "rt"),
            ("FS1", "Synology DS223j (полка)", 4, "nas"),
            ("", "PDU-19H807 (8 роз.)", 1, "pdu")],
        2: [("X2", "Патч-панель 24×RJ-45", 1, "pp"),
            ("", "Органайзер 1U", 1, "org"),
            ("SW2", "TL-SG2016P", 1, "sw"),
            ("RT2", "hEX refresh (полка)", 1, "rt"),
            ("", "PDU-19H807 (8 роз.)", 1, "pdu"),
            ("", "Резерв 1U", 1, "empty")],
    }[b]
    H = units * u
    c.text(x + w_in / 2 + 5, y - 3.5, f"Шкаф ШТ{b} ({units}U)", 3.2, anchor="middle")
    c.rect(x, y, w_in + 10, H + 6, S_MAIN)
    c.rect(x + 3.5, y + 3, 1.8, H, S_THIN)
    c.rect(x + w_in + 4.7, y + 3, 1.8, H, S_THIN)
    yy = y + 3
    for k in range(units + 1):
        c.line(x + 3.5, y + 3 + k * u, x + 5.3, y + 3 + k * u, S_THIN)
        c.line(x + w_in + 4.7, y + 3 + k * u, x + w_in + 6.5, y + 3 + k * u, S_THIN)
    for i in range(units):
        c.text(x + 1.8, y + 3 + i * u + u / 2, str(i + 1), 1.8, anchor="middle", vcenter=True)
    max_lbl_w = 413 - (x + w_in + 14)
    for pos, name, n_u, kind in content:
        h = n_u * u
        SY.rack_unit(c, x + 5.7, yy + 0.35, w_in - 1.4, h - 0.7, kind)
        lx = x + w_in + 13
        c.line(x + w_in + 6.5, yy + h / 2, lx - 1, yy + h / 2, S_THIN)
        txt = (pos + " – " if pos else "") + name
        c.text_fit(lx, yy + h / 2, txt, 2.2, max_lbl_w)
        yy += h
    ups = ("UPS1", "CyberPower UT850EG") if b == 1 else ("UPS2", "IPPON Back Basic 650")
    uy = y + H + 11
    c.rect(x + 12, uy, 26, 12, S_THIN)
    c.text(x + 25, uy + 6, "ИБП", 2.4, anchor="middle", vcenter=True)
    c.text_fit(x + 41, uy + 4, ups[0], 2.3, 413 - (x + 41))
    c.text_fit(x + 41, uy + 8.5, ups[1], 2.1, 413 - (x + 41))
    c.text(x + 25, uy + 15.5, "(на полу под шкафом)", 2.0, anchor="middle")
    return (x, y, w_in + 10, H + 6)


def legend(c: Canvas, x, y, w, h, b: int):
    c.rect(x, y, w, h, S_THIN)
    c.text(x + 4, y + 6.5, "Условные обозначения:", 3.2)
    rows = [
        ("pc", f"Рабочая станция {D.PC_MODEL}"),
        ("printer", f"Принтер {D.PRINTER_MODEL}"),
        ("ap", f"Точка доступа {D.AP_MODEL} (на потолке)"),
        ("socket", "Розетка RJ-45 Cat.5e Cabeus WS-8P8C-Cat.5e-1, h = 0,3 м (у ТД – 3,0 м)"),
        ("cab", f"Шкаф телекоммуникационный ШТ{b}, низ на h = 1,2 м"),
        ("route", "Короб 40×25 на h = 2,3 м с кабелем U/UTP Cat.5e"),
        ("branch", "Отвод к точке доступа по потолку (короб 16×16)"),
        ("isp", "Ввод кабеля провайдера"),
    ]
    yy = y + 13.5
    step = (h - 17) / len(rows)
    for kind, label in rows:
        sx = x + 12
        if kind == "pc":
            SY.plan_pc(c, sx, yy)
        elif kind == "printer":
            SY.plan_printer(c, sx, yy)
        elif kind == "ap":
            SY.plan_ap(c, sx, yy)
        elif kind == "socket":
            SY.plan_socket(c, sx, yy + 1, "S")
        elif kind == "cab":
            c.hatch_rect(sx - 5, yy - 2.3, 10, 4.6, step=1.0)
        elif kind == "route":
            c.line(sx - 7, yy, sx + 7, yy, 0.45, dash=ROUTE_DASH)
        elif kind == "branch":
            c.line(sx - 7, yy, sx + 7, yy, 0.3, dash="1.5,1")
        elif kind == "isp":
            c.line(sx - 7, yy, sx + 7, yy, 0.45, dash="6,1.5,1,1.5")
        c.text_fit(x + 23, yy + 0.5, "– " + label, 2.6, w - 26)
        yy += step


def tech_req(c: Canvas, x, y, w, h, b: int, font_h=2.3):
    c.rect(x, y, w, h, S_THIN)
    c.text(x + w / 2, y + 5.2, "Технические требования", 3.1, anchor="middle")
    wall_desc = "внутренней стене (перегородке)" if b == 1 else "капитальной стене"
    ceil_sid = "XS6" if b == 1 else "XS17"
    reqs = [
        "Горизонтальные линии выполнить кабелем U/UTP Cat.5e 4×2×0,5 (медь) в коробе ПВХ 40×25 на высоте 2,3 м; "
        "спуски к розеткам и отводы к точке доступа – в коробе 16×16. Заполнение короба не более 40 %.",
        f"Настенные розетки RJ-45 установить на высоте 0,3 м от пола, потолочную {ceil_sid} – на высоте 3,0 м у точки "
        "доступа; разделка по схеме T568B на розетке и патч-панели.",
        "Расстояние от кабелей СКС до силовых кабелей 230 В при параллельной прокладке – не менее 200 мм; "
        "пересечение – под углом 90°.",
        "Точку доступа закрепить на потолке на штатном кронштейне; питание по PoE+ (802.3at) от коммутатора.",
        f"Шкаф ШТ{b} закрепить на {wall_desc}, низ шкафа на высоте 1,2 м; корпус, дверь и блок розеток заземлить "
        "на шину PE электрощита.",
        "Радиус изгиба кабеля не менее 50 мм; запас кабеля 1,5 м в шкафу и 0,3 м у розетки.",
        f"Все линии промаркировать с обеих сторон: «здание–порт панели» (например, {b}-07); после монтажа "
        "выполнить тестирование линий на соответствие классу D.",
    ]
    yy = y + 10.5
    line_step = font_h * 1.48
    for i, r in enumerate(reqs, start=1):
        lines = c.wrap(f"{i}. {r}", font_h, w - 7)
        for ln in lines:
            c.text(x + 3.5, yy, ln, font_h)
            yy += line_step
        yy += 0.35


def isp_entry(c: Canvas, plan: Plan, pts_m, label_lines, lpos, anchor="start"):
    pts = [plan.p(x, y) for x, y in pts_m]
    c.polyline(pts, 0.45, dash="6,1.5,1,1.5")
    for i, s in enumerate(label_lines):
        c.text(lpos[0], lpos[1] + i * 3.3, s, 2.0, anchor=anchor)


def leader(c: Canvas, a, b):
    c.line(a[0], a[1], b[0], b[1], S_THIN, dash="4,1.5")


def draw_b1():
    b = D.B1
    c = sheet("А3")
    graph26(c, D.doc_id("C3"))
    pl = Plan(c, b, 50, 50)
    pl.walls()
    pl.windows()
    pl.doors()
    pl.routes()
    cab = pl.cabinet()
    pl.sockets(label_off={"XS5": (-2.0, -4.4), "XS9": (2.0, -4.4)})
    pl.devices({
        "PC1": (0.95, 1.0, 0, -4.5), "PC2": (0.95, 2.6, 0, -4.5), "PC3": (1.0, 3.25, 0, -4.5),
        "PC4": (2.4, 3.25, 0, -4.5), "PR1": (4.6, 3.25, 0, -4.5), "AP1": (3.0, 2.0, 0, -5.5),
        "PC5": (7.0, 3.25, 0, -4.5),
    })
    pl.room_labels({"lab": (-0.25, -1.15), "dir": (0, -1.0), "srv": (0.25, 0.55), "cor": (0.55, -0.2),
                    "aux": (-0.28, 0.05)})
    isp_entry(c, pl, [(10.9, 0.55), (7.8, 0.55), (7.8, 0.9)],
              ["Ввод провайдера", "(1000BASE-T)"], (pl.p(10.52, 0.55)[0], pl.p(10.52, 0.55)[1] + 4.0))
    W, H = b.size
    pl.dim_h([-WALL, 0, 5.0, 7.5, W, W + WALL], -WALL, -9)
    pl.dim_h([-WALL, W + WALL], -WALL, -17)
    pl.dim_v([-WALL, 0, 4.0, H, H + WALL], -WALL, -9)
    pl.dim_v([-WALL, H + WALL], -WALL, -17)
    pl.dim_h([-WALL, 0, 2.5, W, W + WALL], H + WALL, 9)
    cv = cabinet_view(c, 286, 20, 1, w_in=46.0)
    leader(c, (cab[0] + cab[2], cab[1]), (cv[0], cv[1] + 10))
    legend(c, 25, 198, 192, 88, 1)
    tech_req(c, 284, 128, 129, 106, 1, font_h=2.25)
    title_form1(c, D.doc_id("C3"), ["Локальная компьютерная", "сеть.", "План здания 1"], sheet_no=1, sheets=2,
                scale="1:50")
    c.save(OUT / f"{D.doc_id('C3').replace(' ', '_')}_лист1")


def draw_b2():
    b = D.B2
    c = sheet("А3")
    graph26(c, D.doc_id("C3"))
    pl = Plan(c, b, 43, 41)
    pl.walls()
    pl.windows()
    pl.doors()
    pl.routes()
    cab = pl.cabinet()
    pl.sockets(label_off={
        "XS19": (-4.5, 4.2), "XS20": (4.5, -2.5),
        "XS17_icon": (0.0, 4.6, "N"), "XS17": (0.0, 10.8),
    })
    pl.devices({
        "PC6": (1.5, 0.8, 6.2, 1), "PC7": (3.5, 0.8, 6.2, 1), "PC8": (5.5, 0.8, 6.2, 1),
        "PC9": (1.5, 4.2, 6.2, 1), "PC10": (3.5, 4.2, 6.5, 1), "PC11": (5.5, 4.2, 6.5, 1),
        "PR2": (1.1, 2.5, 0, -4.5), "AP2": (4.0, 2.5, 0, -5.5), "PC12": (10.9, 1.2, 0, -4.5),
    })
    pl.room_labels({"lab": (1.85, -0.35), "acc": (-0.25, -0.25), "srv": (-0.32, 0.2), "hall": (-1.05, -0.35)})
    isp_entry(c, pl, [(11.35, 5.95), (11.35, 4.35), (11.6, 4.35)],
              ["Ввод провайдера (1000BASE-T)"], (pl.p(11.35, 5.95)[0] + 15.0, pl.p(11.35, 5.95)[1] + 5.2),
              anchor="start")
    W, H = b.size
    pl.dim_h([-WALL, 0, 8.0, W, W + WALL], -WALL, -9)
    pl.dim_h([-WALL, W + WALL], -WALL, -17)
    pl.dim_v([-WALL, 0, H, H + WALL], -WALL, -9)
    pl.dim_v([-WALL, H + WALL], -WALL, -17)
    pl.dim_v([-WALL, 0, 2.5, 3.5, H, H + WALL], W + WALL, 8)
    pl.dim_h([-WALL, 0, 8.0, 10.0, W, W + WALL], H + WALL, 8)
    cv = cabinet_view(c, 314, 24, 2, w_in=42.0)
    leader(c, (cab[0] + cab[2], cab[1]), (cv[0], cv[1] + 10))
    legend(c, 25, 198, 195, 88, 2)
    tech_req(c, 226, 198, 187, 74, 2, font_h=2.15)
    title_form2a(c, D.doc_id("C3"), sheet_no=2)
    c.save(OUT / f"{D.doc_id('C3').replace(' ', '_')}_лист2")


if __name__ == "__main__":
    draw_b1()
    draw_b2()
    print("ok")
