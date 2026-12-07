"""Чертёж С2 «Схема СКС функциональная» (А3).

Композиция и стиль соответствуют образцам кафедры ЭВМ БГУИР
(Второе здание слева, Первое здание справа – как на С1; глобус Интернет
сверху по центру; все модели, порты и адреса IPv4/IPv6 строго из data.py).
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
DASH_WIFI = "3,1.8"
DASH_VPN = "5,1.8,1.0,1.8"
DASH_ROOM = "1.2,1.2"
DASH_BLDG = "1.2,1.2"


def _lines_c(c: Canvas, cx, y0, lines, h=2.0, gap=0.95):
    for i, s in enumerate(lines):
        c.text(cx, y0 + i * (h + gap), s, h, anchor="middle")


def draw():
    c = sheet("А3")
    graph26(c, D.doc_id("C2"))

    # --- Верх по центру: Интернет ---
    gx, gy = 217.5, 45.0
    SY.icon_globe(c, gx, gy, r=8.0)
    SY.port_dot(c, gx - 9.2, gy, r=0.8)
    SY.port_dot(c, gx + 9.2, gy, r=0.8)

    # ===================================================== ВТОРОЕ ЗДАНИЕ (слева) ===
    c.polyline([
        (134, 10), (199, 10), (199, 224), (27, 224), (27, 62), (134, 62), (134, 10)
    ], 0.3, dash=DASH_BLDG)
    c.text(196, 221, "Второе здание", 2.5, anchor="end")

    # RT2
    rt2 = (160, 45)
    SY.icon_router(c, *rt2, s=1.0)
    SY.port_dot(c, rt2[0] + 10.2, rt2[1], r=0.8)
    c.text(rt2[0] + 13.5, rt2[1] - 1.8, "eth1", 1.65)
    SY.port_dot(c, rt2[0], rt2[1] + 4.5, r=0.8)
    c.text(rt2[0] + 2.0, rt2[1] + 6.4, "eth2", 1.65)
    _lines_c(c, rt2[0], 14.5, [
        "RT2",
        D.ROUTER_MODEL,
        f"WAN: {D.WAN[2]['v4']}",
        f"V10: {D.gw4(2,10)}/28 | :2200:10::1/64",
        f"V20: {D.gw4(2,20)}/27 | :2200:20::1/64",
        f"V30: {D.gw4(2,30)}/29 | :2200:30::1/64",
        f"V99: {D.gw4(2,99)}/29",
    ], h=1.8, gap=0.9)

    # WAN Интернет <-> RT2
    c.line(gx - 10.0, gy, rt2[0] + 11.0, rt2[1], 0.45)

    # SW2
    sw2 = (160, 86)
    SY.icon_switch(c, *sw2, s=1.1, ports=8)
    SY.port_dot(c, sw2[0], sw2[1] - 5.2, r=0.8)
    c.text(sw2[0] + 2.0, sw2[1] - 6.0, "G16 (trunk)", 1.65)
    c.line(rt2[0], rt2[1] + 5.3, sw2[0], sw2[1] - 6.0, 0.65)
    c.text(sw2[0] + 13.2, sw2[1] - 2.0, "SW2", 1.85)
    c.text(sw2[0] + 13.2, sw2[1] + 0.8, D.SWITCH_MODEL, 1.55)
    c.text(sw2[0] + 13.2, sw2[1] + 3.6, f"{D.DEV['SW2'].v4}/29", 1.6)

    # Лаборатория 2 (40 м²)
    c.rect(31, 120, 88, 92, 0.25, dash=DASH_ROOM)
    c.text(116.5, 209.5, "Лаборатория", 2.3, anchor="end")

    # 6 станций PC6–PC11 (компактно, как у Вадима)
    SY.icon_pc(c, 45, 140, s=0.88)
    c.text(59, 141, "...", 3.2, anchor="middle")
    SY.icon_pc(c, 73, 140, s=0.88)
    SY.port_dot(c, 59, 132, r=0.8)
    c.text(61, 131.5, "eth0", 1.6)
    _lines_c(c, 59, 148.5, [
        "6 станций: PC6–PC11",
        D.PC_MODEL,
        "10.2.0.34–39/28 (DHCP)",
        "SLAAC :2200:10::/64",
        "Розетки XS10–XS15",
    ], h=1.7, gap=0.85)

    # PR2
    SY.icon_printer(c, 102, 140, s=0.88)
    SY.port_dot(c, 102, 132, r=0.8)
    c.text(104, 131.5, "eth0", 1.6)
    _lines_c(c, 102, 149.5, [
        "PR2",
        D.PRINTER_MODEL,
        f"{D.DEV['PR2'].v4}/29",
        f":2200:30::10/64",
        "Розетка XS16",
    ], h=1.7, gap=0.85)

    # 10 смартфонов (Лаборатория 2)
    SY.icon_phone(c, 46, 187, s=0.9)
    c.text(60, 188, "...", 3.2, anchor="middle")
    SY.icon_phone(c, 74, 187, s=0.9)
    SY.port_dot(c, 81, 187, r=0.8)
    _lines_c(c, 60, 196.5, [
        "10 устройств (VLAN 20)",
        "DHCP 10.2.0.0/27",
        "SLAAC :2200:20::/64",
    ], h=1.7, gap=0.85)

    # AP2 (между Лабораторией и Бухгалтерией)
    ap2 = (133, 187)
    SY.icon_ap(c, *ap2, s=0.95)
    SY.port_dot(c, ap2[0], ap2[1] - 6.2, r=0.8)
    c.text(ap2[0] + 1.8, ap2[1] - 6.8, "eth0", 1.6)
    SY.port_dot(c, ap2[0] - 7.5, ap2[1], r=0.8)
    SY.port_dot(c, ap2[0] + 7.5, ap2[1], r=0.8)
    _lines_c(c, ap2[0], ap2[1] + 7.5, [
        "AP2",
        D.AP_MODEL,
        f"{D.DEV['AP2'].v4}/29",
        "SSID: NIO-Staff (V20)",
        "Розетка XS17",
    ], h=1.7, gap=0.85)

    # Бухгалтерия (10 м²)
    c.rect(147, 120, 48, 92, 0.25, dash=DASH_ROOM)
    c.text(192.5, 209.5, "Бухгалтерия", 2.3, anchor="end")

    # PC12
    SY.icon_pc(c, 171, 140, s=0.88)
    SY.port_dot(c, 171, 132, r=0.8)
    c.text(173, 131.5, "eth0", 1.6)
    _lines_c(c, 171, 148.5, [
        "PC12",
        D.PC_MODEL,
        f"{D.DEV['PC12'].v4}/28",
        "SLAAC :2200:10::/64",
        "Розетка XS19",
    ], h=1.7, gap=0.85)

    # 1 смартфон (Бухгалтерия)
    SY.icon_phone(c, 171, 187, s=0.9)
    SY.port_dot(c, 165, 187, r=0.8)
    _lines_c(c, 171, 196.5, [
        "1 устройство",
        "DHCP / SLAAC (V20)",
    ], h=1.7, gap=0.85)

    # Проводные линии от SW2
    SY.port_dot(c, sw2[0] - 13.0, sw2[1], r=0.8)
    c.text(sw2[0] - 14.5, sw2[1] - 1.8, "G2–G7", 1.65, anchor="end")
    c.polyline([(sw2[0] - 13.8, sw2[1]), (59, sw2[1]), (59, 131.2)], 0.45)

    SY.port_dot(c, sw2[0] - 6.0, sw2[1] + 5.2, r=0.8)
    c.text(sw2[0] - 7.5, sw2[1] + 7.5, "G9", 1.6, anchor="end")
    c.polyline([(sw2[0] - 6.0, sw2[1] + 6.0), (sw2[0] - 6.0, 106), (102, 106), (102, 131.2)], 0.45)

    SY.port_dot(c, sw2[0], sw2[1] + 5.2, r=0.8)
    c.text(sw2[0] + 1.3, sw2[1] + 7.8, "G1", 1.55)
    c.polyline([(sw2[0], sw2[1] + 6.0), (sw2[0], 112), (ap2[0], 112), (ap2[0], ap2[1] - 7.0)], 0.65)
    c.text(ap2[0] - 1.5, 148, "PoE+", 1.55, anchor="end")

    SY.port_dot(c, sw2[0] + 8.0, sw2[1] + 5.2, r=0.8)
    c.text(sw2[0] + 9.4, sw2[1] + 7.8, "G8", 1.55)
    c.polyline([(sw2[0] + 8.0, sw2[1] + 6.0), (sw2[0] + 8.0, 108), (171, 108), (171, 131.2)], 0.45)

    # Беспроводные от AP2
    c.line(ap2[0] - 8.3, ap2[1], 81.8, 187, 0.4, dash=DASH_WIFI)
    c.line(ap2[0] + 8.3, ap2[1], 164.2, 187, 0.4, dash=DASH_WIFI)

    # ===================================================== ПЕРВОЕ ЗДАНИЕ (справа) ===
    c.rect(236, 10, 174, 214, 0.3, dash=DASH_BLDG)
    c.text(239, 221, "Первое здание", 2.5, anchor="start")

    # RT1
    rt1 = (275, 45)
    SY.icon_router(c, *rt1, s=1.0)
    SY.port_dot(c, rt1[0] - 10.2, rt1[1], r=0.8)
    c.text(rt1[0] - 13.5, rt1[1] - 1.8, "eth1", 1.65, anchor="end")
    SY.port_dot(c, rt1[0], rt1[1] + 4.5, r=0.8)
    c.text(rt1[0] + 2.0, rt1[1] + 6.4, "eth2", 1.65)
    _lines_c(c, rt1[0], 13.5, [
        "RT1",
        D.ROUTER_MODEL,
        f"WAN: {D.WAN[1]['v4']}",
        f"V10: {D.gw4(1,10)}/28 | :1100:10::1/64",
        f"V20: {D.gw4(1,20)}/27 | :1100:20::1/64",
        f"V30: {D.gw4(1,30)}/29 | :1100:30::1/64",
        f"V40: {D.gw4(1,40)}/29 | :1100:40::1/64",
        f"V99: {D.gw4(1,99)}/29",
    ], h=1.7, gap=0.78)

    # WAN Интернет <-> RT1
    c.line(gx + 10.0, gy, rt1[0] - 11.0, rt1[1], 0.45)

    # Туннель GRE/IPsec поверх Internet (показан дугой над/под глобусом)
    c.polyline([(rt2[0] + 10.2, 54), (rt2[0] + 10.2, 59), (rt1[0] - 10.2, 59), (rt1[0] - 10.2, 54)],
               0.45, dash=DASH_VPN)
    c.rect(191, 56.5, 53, 6.2, 0, fill="white", color="white")
    c.text(gx, 58.6, "GRE/IPsec IKEv2 (gre-nio)", 1.65, anchor="middle")
    c.text(gx, 61.4, "172.16.0.2/30 ↔ .1/30", 1.55, anchor="middle")

    # SW1
    sw1 = (275, 86)
    SY.icon_switch(c, *sw1, s=1.1, ports=8)
    SY.port_dot(c, sw1[0], sw1[1] - 5.2, r=0.8)
    c.text(sw1[0] + 2.0, sw1[1] - 6.0, "G16 (trunk)", 1.65)
    c.line(rt1[0], rt1[1] + 5.3, sw1[0], sw1[1] - 6.0, 0.65)
    c.text(sw1[0] - 13.2, sw1[1] - 2.0, "SW1", 1.85, anchor="end")
    c.text(sw1[0] - 13.2, sw1[1] + 0.8, D.SWITCH_MODEL, 1.55, anchor="end")
    c.text(sw1[0] - 13.2, sw1[1] + 3.6, f"{D.DEV['SW1'].v4}/29", 1.6, anchor="end")

    # FS1 (Файловый сервер NAS, в шкафу ШТ1, подключён к SW1 G8!)
    fs1 = (356, 45)
    SY.icon_nas(c, *fs1, s=1.0)
    SY.port_dot(c, fs1[0] - 6.2, fs1[1], r=0.8)
    c.text(fs1[0] - 7.5, fs1[1] - 2.0, "eth0", 1.6, anchor="end")
    c.text(fs1[0] + 7.5, fs1[1] - 3.5, "FS1", 1.95)
    c.text(fs1[0] + 7.5, fs1[1] - 0.7, D.NAS_MODEL, 1.8)
    c.text(fs1[0] + 7.5, fs1[1] + 2.1, f"{D.DEV['FS1'].v4}/29", 1.7)
    c.text(fs1[0] + 7.5, fs1[1] + 4.9, ":1100:40::10/64", 1.7)
    c.text(fs1[0] + 7.5, fs1[1] + 7.7, "(VLAN 40, RAID 1)", 1.65)

    # Линия SW1 G8 -> FS1
    SY.port_dot(c, sw1[0] + 13.0, sw1[1] - 2.2, r=0.8)
    c.text(sw1[0] + 15.0, sw1[1] - 3.6, "G8 (V40)", 1.6)
    c.polyline([(sw1[0] + 13.8, sw1[1] - 2.2), (324, sw1[1] - 2.2), (324, fs1[1]), (fs1[0] - 7.0, fs1[1])], 0.45)

    # Кабинет директора (10 м²)
    c.rect(240, 120, 48, 92, 0.25, dash=DASH_ROOM)
    c.text(285.5, 209.5, "Кабинет директора", 2.15, anchor="end")

    # PC5
    SY.icon_pc(c, 264, 140, s=0.88)
    SY.port_dot(c, 264, 132, r=0.8)
    c.text(266, 131.5, "eth0", 1.6)
    _lines_c(c, 264, 148.5, [
        "PC5",
        D.PC_MODEL,
        f"{D.DEV['PC5'].v4}/28",
        "SLAAC :1100:10::/64",
        "Розетка XS8",
    ], h=1.7, gap=0.85)

    # 1 смартфон (каб. директора)
    SY.icon_phone(c, 264, 187, s=0.9)
    SY.port_dot(c, 270, 187, r=0.8)
    _lines_c(c, 264, 196.5, [
        "1 устройство",
        "DHCP / SLAAC (V20)",
    ], h=1.7, gap=0.85)

    # AP1 (между каб. директора и Лабораторией)
    ap1 = (302, 187)
    SY.icon_ap(c, *ap1, s=0.95)
    SY.port_dot(c, ap1[0], ap1[1] - 6.2, r=0.8)
    c.text(ap1[0] + 1.8, ap1[1] - 6.8, "eth0", 1.6)
    SY.port_dot(c, ap1[0] - 7.5, ap1[1], r=0.8)
    SY.port_dot(c, ap1[0] + 7.5, ap1[1], r=0.8)
    _lines_c(c, ap1[0], ap1[1] + 7.5, [
        "AP1",
        D.AP_MODEL,
        f"{D.DEV['AP1'].v4}/29",
        "SSID: NIO-Staff (V20)",
        "Розетка XS6",
    ], h=1.7, gap=0.85)

    # Лаборатория 1 (20 м²)
    c.rect(316, 120, 90, 92, 0.25, dash=DASH_ROOM)
    c.text(403.5, 209.5, "Лаборатория", 2.3, anchor="end")

    # PR1
    SY.icon_printer(c, 333, 140, s=0.88)
    SY.port_dot(c, 333, 132, r=0.8)
    c.text(335, 131.5, "eth0", 1.6)
    _lines_c(c, 333, 149.5, [
        "PR1",
        D.PRINTER_MODEL,
        f"{D.DEV['PR1'].v4}/29",
        ":1100:30::10/64",
        "Розетка XS5",
    ], h=1.7, gap=0.85)

    # 4 станции PC1–PC4
    SY.icon_pc(c, 362, 140, s=0.88)
    c.text(376, 141, "...", 3.2, anchor="middle")
    SY.icon_pc(c, 390, 140, s=0.88)
    SY.port_dot(c, 376, 132, r=0.8)
    c.text(378, 131.5, "eth0", 1.6)
    _lines_c(c, 376, 148.5, [
        "4 станции: PC1–PC4",
        D.PC_MODEL,
        "10.1.0.34–37/28 (DHCP)",
        "PC1 – ПК администратора",
        "Розетки XS1–XS4",
    ], h=1.7, gap=0.85)

    # 10 смартфонов (Лаборатория 1)
    SY.icon_phone(c, 359, 187, s=0.9)
    c.text(373, 188, "...", 3.2, anchor="middle")
    SY.icon_phone(c, 387, 187, s=0.9)
    SY.port_dot(c, 352, 187, r=0.8)
    _lines_c(c, 373, 196.5, [
        "10 устройств (VLAN 20)",
        "DHCP 10.1.0.0/27",
        "SLAAC :1100:20::/64",
    ], h=1.7, gap=0.85)

    # Проводные линии от SW1
    SY.port_dot(c, sw1[0] - 8.0, sw1[1] + 5.2, r=0.8)
    c.text(sw1[0] - 9.4, sw1[1] + 7.8, "G6", 1.55, anchor="end")
    c.polyline([(sw1[0] - 8.0, sw1[1] + 6.0), (sw1[0] - 8.0, 108), (264, 108), (264, 131.2)], 0.45)

    SY.port_dot(c, sw1[0], sw1[1] + 5.2, r=0.8)
    c.text(sw1[0] + 1.3, sw1[1] + 7.8, "G1", 1.55)
    c.polyline([(sw1[0], sw1[1] + 6.0), (sw1[0], 112), (ap1[0], 112), (ap1[0], ap1[1] - 7.0)], 0.65)
    c.text(ap1[0] + 1.5, 148, "PoE+", 1.55)

    SY.port_dot(c, sw1[0] + 8.0, sw1[1] + 5.2, r=0.8)
    c.text(sw1[0] + 9.4, sw1[1] + 7.8, "G7", 1.55)
    c.polyline([(sw1[0] + 8.0, sw1[1] + 6.0), (sw1[0] + 8.0, 106), (333, 106), (333, 131.2)], 0.45)

    SY.port_dot(c, sw1[0] + 13.0, sw1[1] + 2.2, r=0.8)
    c.text(sw1[0] + 15.0, sw1[1] + 4.4, "G2–G5", 1.6)
    c.polyline([(sw1[0] + 13.8, sw1[1] + 2.2), (376, sw1[1] + 2.2), (376, 131.2)], 0.45)

    # Беспроводные от AP1
    c.line(ap1[0] - 8.3, ap1[1], 270.8, 187, 0.4, dash=DASH_WIFI)
    c.line(ap1[0] + 8.3, ap1[1], 351.2, 187, 0.4, dash=DASH_WIFI)

    # ===================================================== УСЛОВНЫЕ ОБОЗНАЧЕНИЯ ===
    lx, ly, lw, lh = 27, 234, 195, 53
    c.rect(lx, ly, lw, lh, S_THIN)
    c.text(lx + 4, ly + 5.5, "Условные обозначения:", 2.8)

    c1x = lx + 15
    SY.icon_switch(c, c1x, ly + 13, s=0.62, ports=6)
    c.text(c1x + 10, ly + 14, "– Коммутатор", 2.1)
    SY.icon_router(c, c1x, ly + 23, s=0.65)
    c.text(c1x + 10, ly + 24, "– Маршрутизатор", 2.1)
    SY.icon_globe(c, c1x, ly + 35, r=4.2)
    c.text(c1x + 10, ly + 36, "– Интернет", 2.1)

    c2x = lx + 74
    SY.icon_pc(c, c2x, ly + 13, s=0.62)
    c.text(c2x + 9, ly + 14, "– Стационарные ПК", 2.1)
    SY.icon_printer(c, c2x, ly + 24, s=0.62)
    c.text(c2x + 9, ly + 25, "– Принтер", 2.1)
    SY.icon_nas(c, c2x, ly + 35, s=0.58)
    c.text(c2x + 9, ly + 36, "– Файловый сервер", 2.1)

    c3x = lx + 136
    SY.icon_ap(c, c3x, ly + 13, s=0.65)
    c.text(c3x + 9, ly + 14, "– Точка доступа", 2.1)
    SY.icon_phone(c, c3x, ly + 27, s=0.62)
    c.text(c3x + 9, ly + 28, "– Мобильные устр.", 2.1)

    # Типы линий внизу легенды
    ly_b = ly + 45.5
    c.line(lx + 6, ly_b, lx + 26, ly_b, 0.45)
    c.text(lx + 28, ly_b + 0.8, "Витая пара Cat.5e", 1.9)
    c.line(lx + 66, ly_b, lx + 86, ly_b, 0.65)
    c.text(lx + 88, ly_b + 0.8, "Trunk 802.1Q", 1.9)
    c.line(lx + 116, ly_b, lx + 134, ly_b, 0.4, dash=DASH_WIFI)
    c.text(lx + 136, ly_b + 0.8, "Wi-Fi", 1.9)
    c.line(lx + 149, ly_b, lx + 167, ly_b, 0.45, dash=DASH_VPN)
    c.text(lx + 169, ly_b + 0.8, "GRE/IPsec", 1.9)

    c.text(lx + 4, ly + 50.8, "Примечание: :1100: = 2001:db8:1100:, :2200: = 2001:db8:2200: (RFC 3849); WAN IPv4 – RFC 5737.", 1.65)

    title_form1(c, D.doc_id("C2"), ["Локальная компьютерная", "сеть.", "Схема СКС функциональная"],
                sheet_no=1, sheets=1, scale="")
    c.save(OUT / f"{D.doc_id('C2').replace(' ', '_')}")


if __name__ == "__main__":
    draw()
    print("ok")
