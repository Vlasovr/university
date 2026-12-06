"""Чертёж С2 «Схема СКС функциональная» (А2).

Все адреса, VLAN, модели, порты и розетки берутся из data.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import data as D  # noqa: E402
from gost import S_MAIN, S_THIN, Canvas, graph26, sheet, title_form1  # noqa: E402
import symbols as SY  # noqa: E402

OUT = HERE.parent.parent / "Чертежи"

DASH_WIFI = "3,2"
DASH_VPN = "6,2,1.2,2"
DASH_ROOM = "1.5,1.5"
DASH_BLDG = "5,2.5"


def _dev_labels(c: Canvas, cx, y0, lines, h=2.05, gap=1.05):
    for i, s in enumerate(lines):
        c.text(cx, y0 + i * (h + gap), s, h, anchor="middle")


def _pc_block(c: Canvas, cx, cy, pos: str, extra: str = ""):
    d = D.DEV[pos]
    SY.icon_pc(c, cx, cy, s=0.95)
    SY.port_dot(c, cx, cy - 6.2, r=0.8)
    c.text(cx + 1.8, cy - 6.8, f"eth0 ({d.socket})", 1.75)
    lbl = pos + (f" ({extra})" if extra else "")
    v6_short = f"SLAAC (:{d.b}{d.b}00:10::/64)"
    _dev_labels(c, cx, cy + 7.5, [
        lbl,
        d.model,
        f"{d.v4}/{D.prefix_len(d.b, d.vlan)}",
        v6_short,
    ], h=1.85, gap=0.9)


def _printer_block(c: Canvas, cx, cy, pos: str):
    d = D.DEV[pos]
    SY.icon_printer(c, cx, cy, s=0.95)
    SY.port_dot(c, cx, cy - 6.5, r=0.8)
    c.text(cx + 1.8, cy - 7.0, f"eth0 ({d.socket})", 1.75)
    _dev_labels(c, cx, cy + 8.5, [
        pos,
        d.model,
        f"{d.v4}/{D.prefix_len(d.b, d.vlan)}",
        f"{d.v6}/64",
    ], h=1.85, gap=0.9)


def _phones_group(c: Canvas, cx, cy, count: int, b: int):
    if count > 1:
        SY.icon_phone(c, cx - 7, cy, s=0.9)
        SY.icon_phone(c, cx + 7, cy, s=0.9)
        c.text(cx, cy + 1, "...", 2.8, anchor="middle")
        SY.port_dot(c, cx, cy - 6.2, r=0.8)
    else:
        SY.icon_phone(c, cx, cy, s=0.9)
        SY.port_dot(c, cx, cy - 6.2, r=0.8)
    v4 = D.SUBNETS_V4[b][20]
    v6 = D.v6_subnet(b, 20)
    lbl = f"{count} смартфонов" if count > 1 else "1 смартфон"
    _dev_labels(c, cx, cy + 8.0, [
        f"{lbl} (VLAN 20)",
        f"DHCP {v4}",
        f"SLAAC {v6}",
    ], h=1.85, gap=0.9)


def draw():
    c = sheet("А2")
    graph26(c, D.doc_id("C2"))

    c.text(320, 14, "Схема СКС функциональная", 4.5, anchor="middle", underline=True)

    # Internet (центр сверху)
    gx, gy = 304, 32
    SY.icon_globe(c, gx, gy, r=8.0)
    c.text(gx, gy - 10, "Internet", 3.2, anchor="middle")
    c.text(gx, gy + 12, "РУП «Белтелеком» (Gigabit Ethernet)", 2.3, anchor="middle")

    # Внешние рамки зданий
    c.rect(26, 50, 272, 298, 0.35, dash=DASH_BLDG)
    c.text(29, 55.5, "Здание 1", 3.2)
    c.rect(310, 50, 273, 298, 0.35, dash=DASH_BLDG)
    c.text(313, 55.5, "Здание 2", 3.2)

    # ========================================================== ЗДАНИЕ 1 ===
    # Серверная (10 м²)
    c.rect(31, 59, 262, 84, S_THIN, dash=DASH_ROOM)
    c.text(34, 63.5, "Служебное помещение (серверная, 10 м², шкаф ШТ1)", 2.3)

    rt1 = (160, 77)
    sw1 = (160, 125)
    fs1 = (258, 120)

    # RT1
    SY.icon_router(c, *rt1, s=1.15)
    SY.port_dot(c, rt1[0], rt1[1] - 4.2, r=0.8)
    c.text(rt1[0] + 2, rt1[1] - 5.2, "ether1 (WAN)", 1.9)
    SY.port_dot(c, rt1[0], rt1[1] + 4.2, r=0.8)
    c.text(rt1[0] + 2, rt1[1] + 6.5, "ether2 (trunk)", 1.9)

    # Подписи адресов RT1 слева
    rt1_info = [
        f"RT1 – {D.ROUTER_MODEL}",
        f"WAN: {D.WAN[1]['v4']}; {D.WAN[1]['v6']}",
        f"VLAN 10 (PC): {D.gw4(1, 10)}/{D.prefix_len(1, 10)}; 2001:db8:1100:10::1/64",
        f"VLAN 20 (WIFI): {D.gw4(1, 20)}/{D.prefix_len(1, 20)}; 2001:db8:1100:20::1/64",
        f"VLAN 30 (PRINT): {D.gw4(1, 30)}/{D.prefix_len(1, 30)}; 2001:db8:1100:30::1/64",
        f"VLAN 40 (SRV): {D.gw4(1, 40)}/{D.prefix_len(1, 40)}; 2001:db8:1100:40::1/64",
        f"VLAN 99 (MGMT): {D.gw4(1, 99)}/{D.prefix_len(1, 99)}",
    ]
    for i, ln in enumerate(rt1_info):
        c.text(35, 70 + i * 3.6, ln, 1.95 if i == 0 else 1.8)

    # WAN линия Internet -> RT1
    c.polyline([(gx - 8, gy), (rt1[0], gy), (rt1[0], rt1[1] - 5.0)], 0.45)
    c.text((gx - 8 + rt1[0]) / 2, gy - 2.0,
           f"1000BASE-T, шлюз {D.WAN[1]['v4_gw']} / {D.WAN[1]['v6_gw']}", 2.0, anchor="middle")

    # SW1
    SY.icon_switch(c, *sw1, s=1.45, ports=8)
    SY.port_dot(c, sw1[0], sw1[1] - 6.0, r=0.8)
    c.text(sw1[0] + 2, sw1[1] - 7.0, "G16 (trunk: 10,20,30,40,99)", 1.85)
    # RT1 -> SW1
    c.line(rt1[0], rt1[1] + 5.0, sw1[0], sw1[1] - 6.8, 0.75)

    # Подписи SW1 слева
    c.text(136, 120, "SW1", 2.2, anchor="end")
    c.text(136, 123.5, D.SWITCH_MODEL, 1.95, anchor="end")
    c.text(136, 127.0, f"MGMT (VLAN 99): {D.DEV['SW1'].v4}/{D.prefix_len(1, 99)}", 1.85, anchor="end")
    c.text(136, 130.5, "Порты G9–G15: отключены (резерв)", 1.75, anchor="end")

    # FS1 (в серверной)
    SY.icon_nas(c, *fs1, s=1.05)
    SY.port_dot(c, fs1[0] - 6.2, fs1[1], r=0.8)
    c.text(fs1[0] - 8.5, fs1[1] - 2, "eth0", 1.8, anchor="end")
    SY.port_dot(c, sw1[0] + 17.0, sw1[1], r=0.8)
    c.text(sw1[0] + 19.0, sw1[1] - 2, "G8 (V40)", 1.8)
    c.polyline([(sw1[0] + 17.8, sw1[1]), (fs1[0] - 7.0, sw1[1]), (fs1[0] - 7.0, fs1[1])], 0.45)
    _dev_labels(c, fs1[0], fs1[1] + 9.2, [
        f"FS1 – {D.NAS_MODEL}",
        f"VLAN 40: {D.DEV['FS1'].v4}/{D.prefix_len(1, 40)}",
        f"{D.DEV['FS1'].v6}/64",
    ], h=1.85, gap=0.9)

    # Лаборатория 1 (20 м²)
    c.rect(31, 150, 200, 192, S_THIN, dash=DASH_ROOM)
    c.text(34, 338.5, "Лаборатория (20 м²)", 2.3)

    # Кабинет директора (10 м²)
    c.rect(235, 150, 58, 192, S_THIN, dash=DASH_ROOM)
    c.text(237.5, 338.5, "Каб. директора (10 м²)", 2.15)

    # Размещение ПК и принтера в Здании 1
    b1_row = [
        ("PC1", 56, 188, "адм."),
        ("PC2", 94, 188, ""),
        ("PC3", 132, 188, ""),
        ("PC4", 170, 188, ""),
        ("PR1", 208, 188, ""),
        ("PC5", 264, 188, ""),
    ]
    # Точка доступа AP1 и мобильные
    ap1 = (114, 258)
    mob1_lab = (114, 312)
    mob1_dir = (264, 312)

    # Разводка портов SW1 (G1..G7 снизу коммутатора)
    sw1_ports = [
        ("G1", "AP1", 146, True),
        ("G2", "PC1", 150, False),
        ("G3", "PC2", 154, False),
        ("G4", "PC3", 158, False),
        ("G5", "PC4", 162, False),
        ("G6", "PC5", 166, False),
        ("G7", "PR1", 170, False),
    ]
    target_x = {p: x for p, x, _, _ in b1_row}
    target_y = {p: y - 7.0 for p, _, y, _ in b1_row}
    # y-уровни горизонтальных трасс от SW1 к устройствам (разнесены, чтобы не сливались)
    bus_y1 = {"AP1": 148, "PC1": 154, "PC2": 157, "PC3": 160, "PC4": 163, "PR1": 166, "PC5": 156}

    for pname, dev_pos, sx, is_trunk in sw1_ports:
        SY.port_dot(c, sx, sw1[1] + 6.0, r=0.7)
        by = bus_y1[dev_pos]
        if dev_pos == "AP1":
            c.polyline([(sx, sw1[1] + 6.7), (sx, by), (36, by), (36, ap1[1]), (ap1[0] - 7.5, ap1[1])], 0.7)
            c.text(38, ap1[1] - 2.0, "trunk (99u, 20t), PoE+, XS6", 1.8)
        else:
            tx, ty = target_x[dev_pos], target_y[dev_pos]
            c.polyline([(sx, sw1[1] + 6.7), (sx, by), (tx, by), (tx, ty)], 0.4)
        c.rect(sx - 1.8, sw1[1] + 7.2, 3.6, 2.3, 0, fill="white", color="white")
        c.text(sx, sw1[1] + 9.0, pname, 1.5, anchor="middle")

    for pos, x, y, extra in b1_row:
        if pos.startswith("PC"):
            _pc_block(c, x, y, pos, extra)
        else:
            _printer_block(c, x, y, pos)

    # AP1
    SY.icon_ap(c, *ap1, s=1.05)
    SY.port_dot(c, ap1[0] - 6.8, ap1[1], r=0.8)
    c.text(ap1[0] + 10, ap1[1] - 4.0, f"AP1 – {D.AP_MODEL}", 2.0)
    c.text(ap1[0] + 10, ap1[1] - 1.0, f"MGMT (VLAN 99): {D.DEV['AP1'].v4}/{D.prefix_len(1, 99)}", 1.85)
    c.text(ap1[0] + 10, ap1[1] + 2.0, f"SSID: {D.SSID['name']} (VLAN 20), 802.11ax", 1.85)
    c.text(ap1[0] + 10, ap1[1] + 5.0, "2,4 ГГц (кан. 1) / 5 ГГц (кан. 36)", 1.8)

    # Беспроводные линии от AP1
    c.line(ap1[0], ap1[1] + 4.5, mob1_lab[0], mob1_lab[1] - 7.0, 0.4, dash=DASH_WIFI)
    c.text(ap1[0] - 2, 286, "802.11ax", 1.85, anchor="end")
    c.polyline([(ap1[0], ap1[1] + 12), (mob1_dir[0], ap1[1] + 12), (mob1_dir[0], mob1_dir[1] - 7.0)],
               0.4, dash=DASH_WIFI)
    c.text(248, ap1[1] + 10, "802.11ax", 1.85, anchor="middle")
    _phones_group(c, *mob1_lab, 10, 1)
    _phones_group(c, *mob1_dir, 1, 1)

    # ========================================================== ЗДАНИЕ 2 ===
    c.rect(315, 59, 263, 84, S_THIN, dash=DASH_ROOM)
    c.text(318, 63.5, "Служебное помещение (серверная, 3 м², шкаф ШТ2)", 2.3)

    rt2 = (446, 77)
    sw2 = (446, 125)

    SY.icon_router(c, *rt2, s=1.15)
    SY.port_dot(c, rt2[0], rt2[1] - 4.2, r=0.8)
    c.text(rt2[0] + 2, rt2[1] - 5.2, "ether1 (WAN)", 1.9)
    SY.port_dot(c, rt2[0], rt2[1] + 4.2, r=0.8)
    c.text(rt2[0] + 2, rt2[1] + 6.5, "ether2 (trunk)", 1.9)

    rt2_info = [
        f"RT2 – {D.ROUTER_MODEL}",
        f"WAN: {D.WAN[2]['v4']}; {D.WAN[2]['v6']}",
        f"VLAN 10 (PC): {D.gw4(2, 10)}/{D.prefix_len(2, 10)}; 2001:db8:2200:10::1/64",
        f"VLAN 20 (WIFI): {D.gw4(2, 20)}/{D.prefix_len(2, 20)}; 2001:db8:2200:20::1/64",
        f"VLAN 30 (PRINT): {D.gw4(2, 30)}/{D.prefix_len(2, 30)}; 2001:db8:2200:30::1/64",
        f"VLAN 99 (MGMT): {D.gw4(2, 99)}/{D.prefix_len(2, 99)}",
    ]
    for i, ln in enumerate(rt2_info):
        c.text(468, 70 + i * 3.8, ln, 1.95 if i == 0 else 1.8)

    # WAN линия Internet -> RT2
    c.polyline([(gx + 8, gy), (rt2[0], gy), (rt2[0], rt2[1] - 5.0)], 0.45)
    c.text((gx + 8 + rt2[0]) / 2, gy - 2.0,
           f"1000BASE-T, шлюз {D.WAN[2]['v4_gw']} / {D.WAN[2]['v6_gw']}", 2.0, anchor="middle")

    # Туннель GRE/IPsec RT1 <-> RT2
    c.line(rt1[0] + 11, rt1[1], rt2[0] - 11, rt2[1], 0.6, dash=DASH_VPN)
    c.rect(256, rt1[1] - 6.0, 96, 5.2, 0, fill="white", color="white")
    c.rect(250, rt1[1] + 1.0, 108, 4.6, 0, fill="white", color="white")
    c.text(304, rt1[1] - 2.0, f"Туннель {D.TUNNEL['name']} (GRE/IPsec IKEv2, AES-GCM)", 2.1, anchor="middle")
    c.text(304, rt1[1] + 4.2, "172.16.0.1/30 ↔ .2/30; fd00:4e49:4f::1/64 ↔ ::2/64", 1.9, anchor="middle")

    # SW2
    SY.icon_switch(c, *sw2, s=1.45, ports=8)
    SY.port_dot(c, sw2[0], sw2[1] - 6.0, r=0.8)
    c.text(sw2[0] - 2.5, sw2[1] - 7.2, "G16 (trunk: 10,20,30,99)", 1.85, anchor="end")
    c.line(rt2[0], rt2[1] + 5.0, sw2[0], sw2[1] - 6.8, 0.75)

    c.text(470, 120, "SW2", 2.2)
    c.text(470, 123.5, D.SWITCH_MODEL, 1.95)
    c.text(470, 127.0, f"MGMT (VLAN 99): {D.DEV['SW2'].v4}/{D.prefix_len(2, 99)}", 1.85)
    c.text(470, 130.5, "Порты G10–G15: отключены (резерв)", 1.75)

    # Лаборатория 2 (40 м²)
    c.rect(315, 150, 204, 192, S_THIN, dash=DASH_ROOM)
    c.text(318, 338.5, "Лаборатория (40 м²)", 2.3)

    # Бухгалтерия (10 м²)
    c.rect(523, 150, 55, 192, S_THIN, dash=DASH_ROOM)
    c.text(525.5, 338.5, "Бухгалтерия (10 м²)", 2.15)

    # 2 ряда в лаборатории 2: верхний ряд PC6..PC9, нижний ряд PC10, PC11, PR2 + AP2
    b2_devs = [
        ("PC6", 352, 186),
        ("PC7", 392, 186),
        ("PC8", 432, 186),
        ("PC9", 472, 186),
        ("PC10", 352, 250),
        ("PC11", 392, 250),
        ("PR2", 432, 250),
        ("PC12", 550, 186),
    ]
    ap2 = (494, 252)
    mob2_lab = (470, 312)
    mob2_acc = (550, 312)

    # Порты SW2: G1 (AP2), G2..G7 (PC6..PC11), G8 (PC12), G9 (PR2)
    sw2_ports = [
        ("G1", "AP2", 430, True),
        ("G2", "PC6", 434, False),
        ("G3", "PC7", 438, False),
        ("G4", "PC8", 442, False),
        ("G5", "PC9", 446, False),
        ("G6", "PC10", 450, False),
        ("G7", "PC11", 454, False),
        ("G8", "PC12", 458, False),
        ("G9", "PR2", 462, False),
    ]
    t2_x = {p: x for p, x, _ in b2_devs}
    t2_y = {p: y - 7.0 for p, _, y in b2_devs}

    top_y = {"PC6": 154, "PC7": 157, "PC8": 160, "PC9": 163, "PC12": 156}
    bot_cfg = {
        "PC10": (146, 318, 226),
        "PC11": (149, 321, 229),
        "PR2":  (152, 324, 232),
    }
    for pname, dev_pos, sx, is_trunk in sw2_ports:
        SY.port_dot(c, sx, sw2[1] + 6.0, r=0.7)
        if dev_pos == "AP2":
            c.polyline([(sx, sw2[1] + 6.7), (sx, 143), (509, 143), (509, 240), (ap2[0], 240), (ap2[0], ap2[1] - 7.2)],
                       0.7)
            c.text(507.5, 220, "trunk (99u, 20t),", 1.7, anchor="end")
            c.text(507.5, 223.2, "PoE+, XS17", 1.7, anchor="end")
        elif dev_pos in top_y:
            by = top_y[dev_pos]
            c.polyline([(sx, sw2[1] + 6.7), (sx, by), (t2_x[dev_pos], by), (t2_x[dev_pos], t2_y[dev_pos])], 0.4)
        else:
            by1, cx_ch, by2 = bot_cfg[dev_pos]
            c.polyline([(sx, sw2[1] + 6.7), (sx, by1), (cx_ch, by1), (cx_ch, by2),
                        (t2_x[dev_pos], by2), (t2_x[dev_pos], t2_y[dev_pos])], 0.4)
        c.rect(sx - 1.8, sw2[1] + 7.2, 3.6, 2.3, 0, fill="white", color="white")
        c.text(sx, sw2[1] + 9.0, pname, 1.45, anchor="middle")

    for pos, x, y in b2_devs:
        if pos.startswith("PC"):
            _pc_block(c, x, y, pos)
        else:
            _printer_block(c, x, y, pos)

    # AP2
    SY.icon_ap(c, *ap2, s=1.05)
    SY.port_dot(c, ap2[0], ap2[1] - 6.4, r=0.8)
    _dev_labels(c, ap2[0] - 2, ap2[1] + 8.5, [
        f"AP2 – {D.AP_MODEL}",
        f"MGMT: {D.DEV['AP2'].v4}/{D.prefix_len(2, 99)}",
        f"SSID: {D.SSID['name']} (V20)",
    ], h=1.8, gap=0.85)

    # Беспроводные от AP2 (прямо от иконки AP2 влево и вправо)
    c.polyline([(ap2[0] - 7.0, ap2[1] + 1.5), (mob2_lab[0], ap2[1] + 1.5), (mob2_lab[0], mob2_lab[1] - 7.0)],
               0.4, dash=DASH_WIFI)
    c.text(468, 294, "802.11ax", 1.85, anchor="end")
    c.polyline([(ap2[0] + 7.0, ap2[1] + 1.5), (mob2_acc[0], ap2[1] + 1.5), (mob2_acc[0], mob2_acc[1] - 7.0)],
               0.4, dash=DASH_WIFI)
    c.text(536, ap2[1] - 0.5, "802.11ax", 1.8, anchor="middle")
    _phones_group(c, *mob2_lab, 10, 2)
    _phones_group(c, *mob2_acc, 1, 2)

    # ============================================== УСЛОВНЫЕ ОБОЗНАЧЕНИЯ ===
    lx, ly, lw, lh = 26, 354, 372, 57
    c.rect(lx, ly, lw, lh, S_THIN)
    c.text(lx + 4, ly + 6, "Условные обозначения и примечания:", 3.0)

    # Колонка 1: иконки устройств
    c1x = lx + 16
    SY.icon_router(c, c1x, ly + 15, s=0.75)
    c.text(c1x + 12, ly + 16, "– Маршрутизатор", 2.2)
    SY.icon_switch(c, c1x, ly + 26, s=0.72, ports=6)
    c.text(c1x + 12, ly + 27, "– Коммутатор", 2.2)
    SY.icon_nas(c, c1x, ly + 39, s=0.65)
    c.text(c1x + 12, ly + 40, "– Файловый сервер (NAS)", 2.2)
    SY.icon_globe(c, c1x, ly + 50, r=4.0)
    c.text(c1x + 12, ly + 51, "– Сеть Internet", 2.2)

    # Колонка 2: иконки оконечных
    c2x = lx + 92
    SY.icon_pc(c, c2x, ly + 15, s=0.72)
    c.text(c2x + 11, ly + 16, "– Рабочая станция (ПК)", 2.2)
    SY.icon_printer(c, c2x, ly + 27, s=0.72)
    c.text(c2x + 11, ly + 28, "– Сетевой принтер", 2.2)
    SY.icon_ap(c, c2x, ly + 39, s=0.75)
    c.text(c2x + 11, ly + 40, "– Точка доступа Wi-Fi", 2.2)
    SY.icon_phone(c, c2x, ly + 50, s=0.68)
    c.text(c2x + 11, ly + 51, "– Личный смартфон", 2.2)

    # Колонка 3: линии и примечания
    c3x = lx + 178
    c.line(c3x, ly + 14, c3x + 16, ly + 14, 0.45)
    c.text(c3x + 19, ly + 15, "– Витая пара Cat.5e (1000BASE-T)", 2.2)
    c.line(c3x, ly + 22, c3x + 16, ly + 22, 0.75)
    c.text(c3x + 19, ly + 23, "– Магистраль 802.1Q (trunk)", 2.2)
    c.line(c3x, ly + 30, c3x + 16, ly + 30, 0.4, dash=DASH_WIFI)
    c.text(c3x + 19, ly + 31, "– Беспроводной канал IEEE 802.11ax", 2.2)
    c.line(c3x, ly + 38, c3x + 16, ly + 38, 0.6, dash=DASH_VPN)
    c.text(c3x + 19, ly + 39, "– Туннель GRE/IPsec IKEv2", 2.2)
    c.text(c3x, ly + 47, "Примечания: публичные адреса IPv4 (RFC 5737) и IPv6 (RFC 3849) приведены", 1.9)
    c.text(c3x, ly + 51.5, "как документационные; сокращение (:1100:10::/64) = 2001:db8:1100:10::/64.", 1.9)

    title_form1(c, D.doc_id("C2"), ["Локальная компьютерная", "сеть.", "Схема СКС функциональная"],
                sheet_no=1, sheets=1, scale="")
    c.save(OUT / f"{D.doc_id('C2').replace(' ', '_')}")


if __name__ == "__main__":
    draw()
    print("ok")
