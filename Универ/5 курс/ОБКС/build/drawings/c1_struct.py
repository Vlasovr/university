"""Чертёж С1 «Схема структурная» (А3)."""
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


def block(c: Canvas, cx, cy, w, h, lines, sw=0.45):
    c.rect(cx - w / 2, cy - h / 2, w, h, sw, fill="white")
    lh = 2.6 if len(lines) <= 2 else 2.3
    gap = 1.4
    tot = len(lines) * lh + (len(lines) - 1) * gap
    for i, s in enumerate(lines):
        c.text_fit(cx, cy - tot / 2 + i * (lh + gap) + lh / 2, s, lh, w - 3, anchor="middle")


def draw():
    c = sheet("А3")
    graph26(c, D.doc_id("C1"))

    # Заголовок схемы
    c.text(245, 13, "Схема структурная локальной компьютерной сети", 4.0, anchor="middle", underline=True)

    # Верх: Internet + Провайдер
    gx, gy = 217.5, 31
    SY.icon_globe(c, gx, gy, r=8.5)
    c.text(gx, gy - 11, "Internet", 3.2, anchor="middle")
    c.text(gx, gy + 13, "Провайдер (Gigabit Ethernet)", 2.5, anchor="middle")

    # Рамки двух зданий
    b1_x, b1_y, b1_w, b1_h = 26, 54, 184, 174
    b2_x, b2_y, b2_w, b2_h = 224, 54, 184, 174
    c.rect(b1_x, b1_y, b1_w, b1_h, 0.35, dash=DASH_BLDG)
    c.text(b1_x + 3, b1_y + 5.5, "Здание 1", 3.2)
    c.rect(b2_x, b2_y, b2_w, b2_h, 0.35, dash=DASH_BLDG)
    c.text(b2_x + 3, b2_y + 5.5, "Здание 2", 3.2)

    # Расстояние между зданиями
    c.text(217.5, 59, "5 км", 2.8, anchor="middle")

    # -------- Здание 1 --------
    # Серверная (10 м²)
    c.rect(32, 62, 172, 56, S_THIN, dash=DASH_ROOM)
    c.text(35, 66.5, "Служебное помещение (серверная, 10 м²)", 2.4)

    rt1 = (88, 76)
    sw1 = (88, 104)
    fs1 = (165, 104)
    block(c, *rt1, 56, 13, ["Блок маршрутизации", "(RT1)"])
    block(c, *sw1, 56, 13, ["Блок коммутации", "(SW1)"])
    block(c, *fs1, 58, 15, ["Блок файлового сервера", "(FS1, VLAN 40)"])

    # Связь Internet -> RT1
    c.polyline([(gx - 8.5, gy), (rt1[0], gy), (rt1[0], rt1[1] - 6.5)], 0.45)
    c.text((gx - 8.5 + rt1[0]) / 2, gy - 2, "1000BASE-T (WAN)", 2.3, anchor="middle")

    # Связь RT1 -> SW1 (802.1Q trunk)
    c.line(rt1[0], rt1[1] + 6.5, sw1[0], sw1[1] - 6.5, 0.7)
    c.text(rt1[0] + 2.5, (rt1[1] + sw1[1]) / 2 + 1, "1000BASE-T, 802.1Q", 2.2)

    # Связь SW1 -> FS1
    c.line(sw1[0] + 28, sw1[1], fs1[0] - 29, fs1[1], 0.45)
    c.text((sw1[0] + 28 + fs1[0] - 29) / 2, sw1[1] - 2, "1000BASE-T", 2.1, anchor="middle")

    # Лаборатория 1 (20 м²)
    c.rect(32, 124, 114, 98, S_THIN, dash=DASH_ROOM)
    c.text(35, 219.5, "Лаборатория (20 м²)", 2.4)
    pc_l1 = (60, 146)
    pr1 = (116, 146)
    ap1 = (88, 174)
    mob_l1 = (88, 206)
    block(c, *pc_l1, 46, 15, ["Блок ПК", "4 шт. (VLAN 10)"])
    block(c, *pr1, 48, 15, ["Блок печати", "PR1, 1 шт. (VLAN 30)"])
    block(c, *ap1, 56, 14, ["Блок беспроводного доступа", "(AP1, PoE+)"])
    block(c, *mob_l1, 64, 15, ["Блок мобильных устройств", "10 смартфонов (VLAN 20)"])

    # Кабинет директора (10 м²)
    c.rect(150, 124, 54, 98, S_THIN, dash=DASH_ROOM)
    c.text(152.5, 128.5, "Каб. директора", 2.3)
    c.text(152.5, 132.5, "(10 м²)", 2.2)
    pc_d1 = (177, 150)
    mob_d1 = (177, 206)
    block(c, *pc_d1, 46, 15, ["Блок ПК", "1 шт. (VLAN 10)"])
    block(c, *mob_d1, 46, 15, ["Мобильные устр.", "1 шт. (VLAN 20)"])

    # Линии от SW1 к помещениям
    bus1_y = 119.5
    c.line(sw1[0], sw1[1] + 6.5, sw1[0], bus1_y, 0.45)
    c.line(pc_l1[0], bus1_y, pc_d1[0], bus1_y, 0.45)
    c.line(pc_l1[0], bus1_y, pc_l1[0], pc_l1[1] - 7.5, 0.45)
    c.line(pr1[0], bus1_y, pr1[0], pr1[1] - 7.5, 0.45)
    c.line(pc_d1[0], bus1_y, pc_d1[0], pc_d1[1] - 7.5, 0.45)
    # к AP1 (trunk + PoE+)
    c.line(ap1[0], bus1_y, ap1[0], ap1[1] - 7, 0.7)
    c.text(ap1[0] + 1.8, 161, "802.1Q,", 1.9)
    c.text(ap1[0] + 1.8, 164.5, "PoE+", 1.9)
    c.text(136, bus1_y - 1.5, "1000BASE-T", 2.0, anchor="middle")

    # Беспроводные от AP1
    c.line(ap1[0], ap1[1] + 7, mob_l1[0], mob_l1[1] - 7.5, 0.4, dash=DASH_WIFI)
    c.text(ap1[0] - 2, 190, "802.11ax", 2.1, anchor="end")
    c.polyline([(ap1[0] + 28, ap1[1]), (mob_d1[0], ap1[1]), (mob_d1[0], mob_d1[1] - 7.5)], 0.4, dash=DASH_WIFI)
    c.text(163, ap1[1] - 2, "802.11ax", 2.0, anchor="middle")

    # -------- Здание 2 --------
    c.rect(230, 62, 172, 56, S_THIN, dash=DASH_ROOM)
    c.text(233, 66.5, "Служебное помещение (серверная, 3 м²)", 2.4)

    rt2 = (316, 76)
    sw2 = (316, 104)
    block(c, *rt2, 56, 13, ["Блок маршрутизации", "(RT2)"])
    block(c, *sw2, 56, 13, ["Блок коммутации", "(SW2)"])

    # Связь Internet -> RT2
    c.polyline([(gx + 8.5, gy), (rt2[0], gy), (rt2[0], rt2[1] - 6.5)], 0.45)
    c.text((gx + 8.5 + rt2[0]) / 2, gy - 2, "1000BASE-T (WAN)", 2.3, anchor="middle")

    # Туннель GRE/IPsec между RT1 и RT2
    c.line(rt1[0] + 28, rt1[1], rt2[0] - 28, rt2[1], 0.55, dash=DASH_VPN)
    c.rect(193, rt1[1] - 5.5, 49, 4.6, 0, fill="white", color="white")
    c.rect(203, rt1[1] + 1.1, 29, 3.8, 0, fill="white", color="white")
    c.text(217.5, rt1[1] - 2.2, "Туннель GRE/IPsec IKEv2", 2.4, anchor="middle")
    c.text(217.5, rt1[1] + 4.0, "(поверх Internet)", 2.1, anchor="middle")

    # RT2 -> SW2
    c.line(rt2[0], rt2[1] + 6.5, sw2[0], sw2[1] - 6.5, 0.7)
    c.text(rt2[0] + 2.5, (rt2[1] + sw2[1]) / 2 + 1, "1000BASE-T, 802.1Q", 2.2)

    # Лаборатория 2 (40 м²)
    c.rect(230, 124, 114, 98, S_THIN, dash=DASH_ROOM)
    c.text(233, 219.5, "Лаборатория (40 м²)", 2.4)
    pc_l2 = (258, 146)
    pr2 = (314, 146)
    ap2 = (286, 174)
    mob_l2 = (286, 206)
    block(c, *pc_l2, 46, 15, ["Блок ПК", "6 шт. (VLAN 10)"])
    block(c, *pr2, 48, 15, ["Блок печати", "PR2, 1 шт. (VLAN 30)"])
    block(c, *ap2, 56, 14, ["Блок беспроводного доступа", "(AP2, PoE+)"])
    block(c, *mob_l2, 64, 15, ["Блок мобильных устройств", "10 смартфонов (VLAN 20)"])

    # Бухгалтерия (10 м²)
    c.rect(348, 124, 54, 98, S_THIN, dash=DASH_ROOM)
    c.text(350.5, 128.5, "Бухгалтерия", 2.3)
    c.text(350.5, 132.5, "(10 м²)", 2.2)
    pc_b2 = (375, 150)
    mob_b2 = (375, 206)
    block(c, *pc_b2, 46, 15, ["Блок ПК", "1 шт. (VLAN 10)"])
    block(c, *mob_b2, 46, 15, ["Мобильные устр.", "1 шт. (VLAN 20)"])

    # Линии от SW2
    bus2_y = 119.5
    c.line(sw2[0], sw2[1] + 6.5, sw2[0], bus2_y, 0.45)
    c.line(pc_l2[0], bus2_y, pc_b2[0], bus2_y, 0.45)
    c.line(pc_l2[0], bus2_y, pc_l2[0], pc_l2[1] - 7.5, 0.45)
    c.line(pr2[0], bus2_y, pr2[0], pr2[1] - 7.5, 0.45)
    c.line(pc_b2[0], bus2_y, pc_b2[0], pc_b2[1] - 7.5, 0.45)
    c.line(ap2[0], bus2_y, ap2[0], ap2[1] - 7, 0.7)
    c.text(ap2[0] + 1.8, 161, "802.1Q,", 1.9)
    c.text(ap2[0] + 1.8, 164.5, "PoE+", 1.9)
    c.text(339, bus2_y - 1.5, "1000BASE-T", 2.0, anchor="middle")

    # Беспроводные от AP2
    c.line(ap2[0], ap2[1] + 7, mob_l2[0], mob_l2[1] - 7.5, 0.4, dash=DASH_WIFI)
    c.text(ap2[0] - 2, 190, "802.11ax", 2.1, anchor="end")
    c.polyline([(ap2[0] + 28, ap2[1]), (mob_b2[0], ap2[1]), (mob_b2[0], mob_b2[1] - 7.5)], 0.4, dash=DASH_WIFI)
    c.text(361, ap2[1] - 2, "802.11ax", 2.0, anchor="middle")

    # Условные обозначения (левый нижний угол)
    lx, ly, lw, lh = 26, 236, 194, 52
    c.rect(lx, ly, lw, lh, S_THIN)
    c.text(lx + 4, ly + 6, "Условные обозначения:", 3.0)
    leg = [
        ("wire", "Проводное соединение 1000BASE-T (витая пара Cat.5e)"),
        ("trunk", "Магистральное соединение 802.1Q (trunk)"),
        ("wifi", "Беспроводное соединение IEEE 802.11ax (Wi-Fi 6)"),
        ("vpn", "Защищённый туннель GRE/IPsec IKEv2 поверх Internet"),
        ("bldg", "Граница здания / помещения"),
    ]
    yy = ly + 13
    for kind, label in leg:
        sx0, sx1 = lx + 6, lx + 24
        if kind == "wire":
            c.line(sx0, yy, sx1, yy, 0.45)
        elif kind == "trunk":
            c.line(sx0, yy, sx1, yy, 0.75)
        elif kind == "wifi":
            c.line(sx0, yy, sx1, yy, 0.4, dash=DASH_WIFI)
        elif kind == "vpn":
            c.line(sx0, yy, sx1, yy, 0.55, dash=DASH_VPN)
        elif kind == "bldg":
            c.line(sx0, yy, sx1, yy, 0.35, dash=DASH_BLDG)
        c.text(lx + 27, yy + 1, "– " + label, 2.5)
        yy += 8.2

    title_form1(c, D.doc_id("C1"), ["Локальная компьютерная", "сеть.", "Схема структурная"],
                sheet_no=1, sheets=1, scale="")
    c.save(OUT / f"{D.doc_id('C1').replace(' ', '_')}")


if __name__ == "__main__":
    draw()
    print("ok")
