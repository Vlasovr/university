"""Чертёж С1 «Схема СКС структурная» (А3, ГОСТ 2.701 / 2.702).

Композиция и стиль точно соответствуют образцам кафедры ЭВМ БГУИР
(прямоугольные функциональные блоки без пиктограмм, группировка пунктирными
рамками по помещениям и зданиям, без лишних надписей на поле чертежа).
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import data as D  # noqa: E402
from gost import S_MAIN, S_THIN, Canvas, graph26, sheet, title_form1  # noqa: E402

OUT = HERE.parent.parent / "Чертежи"
DASH = "4,2"


def fblock(c: Canvas, x, y, w, h, lines, font_h=3.6):
    """Строгий прямоугольник функционального блока по ГОСТ 2.701."""
    c.rect(x, y, w, h, 0.5, fill="white")
    gap = 1.9
    tot = len(lines) * font_h + (len(lines) - 1) * gap
    for i, s in enumerate(lines):
        cy = y + h / 2 - tot / 2 + i * (font_h + gap) + font_h / 2
        c.text_fit(x + w / 2, cy, s, font_h, w - 3, anchor="middle")


def draw():
    c = sheet("А3")
    graph26(c, D.doc_id("C1"))

    # Размеры стандартного блока (как в образце кафедры)
    bw, bh = 50.0, 29.0

    # --- Верх по центру: Интернет ---
    inet_x, inet_y = 188.5, 26.0
    fblock(c, inet_x, inet_y, bw, bh, ["Интернет"])

    # ===================================================== ВТОРОЕ ЗДАНИЕ (слева) ===
    # Координаты колонок: левая (лаборатория) x=42, правая (шкаф / бухгалтерия) x=121
    l_x1, l_x2 = 42.0, 121.0
    y_rt = 26.0
    y_sw = 71.0
    y_ap = 71.0
    y_pr = 112.0
    y_pc = 148.0
    y_mob = 184.0

    # Внешняя пунктирная рамка «Второе здание» (ступенчатая, как в образце)
    c.polyline([
        (106, 17), (182, 17), (182, 232), (30, 232), (30, 62), (106, 62), (106, 17)
    ], 0.35, dash=DASH)
    c.text(179, 229, "Второе здание", 3.0, anchor="end")

    # Рамка «Сетевой шкаф» (RT2 + SW2)
    c.rect(113, 22, 65, 92, 0.3, dash=DASH)
    c.text(175.5, 108, "Сетевой", 2.7, anchor="end")
    c.text(175.5, 112, "шкаф", 2.7, anchor="end")

    # Рамка «Лаборатория» (принтер, ПК, мобильные)
    c.rect(38, 107, 63, 117, 0.3, dash=DASH)
    c.text(98.5, 221, "Лаборатория", 2.7, anchor="end")

    # Рамка «Бухгалтерия» (ПК, мобильное)
    c.rect(113, 142, 65, 82, 0.3, dash=DASH)
    c.text(175.5, 221, "Бухгалтерия", 2.7, anchor="end")

    # Блоки второго здания
    fblock(c, l_x2, y_rt, bw, bh, ["Маршрутизатор"])
    fblock(c, l_x2, y_sw, bw, bh, ["Коммутатор"])
    fblock(c, l_x1, y_ap, bw, bh, ["Точка доступа"])
    fblock(c, l_x1, y_pr, bw, bh, ["Цветной принтер"])
    fblock(c, l_x1, y_pc, bw, bh, ["Персональные", "компьютеры"])
    fblock(c, l_x1, y_mob, bw, bh, ["Мобильные", "устройства"])
    fblock(c, l_x2, y_pc, bw, bh, ["Персональный", "компьютер"])
    fblock(c, l_x2, y_mob, bw, bh, ["Мобильное", "устройство"])

    # Линии связей второго здания
    # Интернет — Маршрутизатор — Коммутатор
    c.line(inet_x, y_rt + bh / 2, l_x2 + bw, y_rt + bh / 2, 0.5)
    c.line(l_x2 + bw / 2, y_rt + bh, l_x2 + bw / 2, y_sw, 0.5)
    # Коммутатор — Точка доступа (влево)
    c.line(l_x2, y_sw + bh / 2, l_x1 + bw, y_ap + bh / 2, 0.5)
    # Вертикальная шина проводных подключений между колонками (x=106.5)
    bus_l = 106.5
    c.line(bus_l, y_sw + bh / 2, bus_l, y_pc + bh / 2, 0.5)
    c.line(bus_l, y_pr + bh / 2, l_x1 + bw, y_pr + bh / 2, 0.5)
    c.line(bus_l, y_pc + bh / 2, l_x1 + bw, y_pc + bh / 2, 0.5)
    c.line(bus_l, y_pc + bh / 2, l_x2, y_pc + bh / 2, 0.5)
    # Беспроводная шина от Точки доступа (обходит слева по x=34 к мобильным лаб. и бухг.)
    c.polyline([
        (l_x1, y_ap + bh / 2), (34, y_ap + bh / 2), (34, 228), (106.5, 228),
        (106.5, y_mob + bh / 2), (l_x1 + bw, y_mob + bh / 2)
    ], 0.5)
    c.line(106.5, y_mob + bh / 2, l_x2, y_mob + bh / 2, 0.5)

    # ===================================================== ПЕРВОЕ ЗДАНИЕ (справа) ===
    # Координаты колонок: левая (шкаф / каб. директора) x=256, правая (сервер / ТД / лаб.) x=335
    r_x1, r_x2 = 256.0, 335.0

    # Внешняя пунктирная рамка «Первое здание»
    c.rect(244, 17, 154, 215, 0.35, dash=DASH)
    c.text(247, 229, "Первое здание", 3.0, anchor="start")

    # Ступенчатая рамка «Сетевой шкаф» (RT1 + SW1 + FS1 — все внутри шкафа ШТ1!)
    c.polyline([
        (249, 22), (390, 22), (390, 62), (313, 62), (313, 114), (249, 114), (249, 22)
    ], 0.3, dash=DASH)
    c.text(310.5, 108, "Сетевой", 2.7, anchor="end")
    c.text(310.5, 112, "шкаф", 2.7, anchor="end")

    # Рамка «Кабинет директора»
    c.rect(249, 142, 65, 82, 0.3, dash=DASH)
    c.text(311.5, 217, "Кабинет", 2.7, anchor="end")
    c.text(311.5, 221, "директора", 2.7, anchor="end")

    # Рамка «Лаборатория»
    c.rect(327, 107, 63, 117, 0.3, dash=DASH)
    c.text(387.5, 221, "Лаборатория", 2.7, anchor="end")

    # Блоки первого здания
    fblock(c, r_x1, y_rt, bw, bh, ["Маршрутизатор"])
    fblock(c, r_x1, y_sw, bw, bh, ["Коммутатор"])
    fblock(c, r_x2, y_rt, bw, bh, ["Файловый сервер"])
    fblock(c, r_x2, y_ap, bw, bh, ["Точка доступа"])
    fblock(c, r_x2, y_pr, bw, bh, ["Цветной принтер"])
    fblock(c, r_x2, y_pc, bw, bh, ["Персональные", "компьютеры"])
    fblock(c, r_x2, y_mob, bw, bh, ["Мобильные", "устройства"])
    fblock(c, r_x1, y_pc, bw, bh, ["Персональный", "компьютер"])
    fblock(c, r_x1, y_mob, bw, bh, ["Мобильное", "устройство"])

    # Линии связей первого здания
    # Интернет — Маршрутизатор — Коммутатор
    c.line(inet_x + bw, y_rt + bh / 2, r_x1, y_rt + bh / 2, 0.5)
    c.line(r_x1 + bw / 2, y_rt + bh, r_x1 + bw / 2, y_sw, 0.5)
    # Коммутатор — Файловый сервер (подключён к коммутатору SW1, порт G8!)
    bus_r = 320.5
    c.polyline([
        (r_x1 + bw, y_sw + bh / 2), (bus_r, y_sw + bh / 2), (bus_r, y_rt + bh / 2), (r_x2, y_rt + bh / 2)
    ], 0.5)
    # Коммутатор — Точка доступа (вправо) и точка разветвления шины от SW1
    c.line(bus_r, y_sw + bh / 2, r_x2, y_ap + bh / 2, 0.5)
    c.circle(bus_r, y_sw + bh / 2, 0.85, sw=0.2, fill="black")
    # Проводная шина к принтеру и ПК обоих помещений
    c.line(bus_r, y_sw + bh / 2, bus_r, y_pc + bh / 2, 0.5)
    c.line(bus_r, y_pr + bh / 2, r_x2, y_pr + bh / 2, 0.5)
    c.line(bus_r, y_pc + bh / 2, r_x2, y_pc + bh / 2, 0.5)
    c.line(bus_r, y_pc + bh / 2, r_x1 + bw, y_pc + bh / 2, 0.5)
    # Беспроводная шина от Точки доступа (обходит справа по x=394 к мобильным лаб. и каб. директора)
    c.polyline([
        (r_x2 + bw, y_ap + bh / 2), (394, y_ap + bh / 2), (394, 228), (bus_r, 228),
        (bus_r, y_mob + bh / 2), (r_x2, y_mob + bh / 2)
    ], 0.5)
    c.line(bus_r, y_mob + bh / 2, r_x1 + bw, y_mob + bh / 2, 0.5)

    # Основная надпись форма 1
    title_form1(c, D.doc_id("C1"), ["Локальная компьютерная", "сеть.", "Схема СКС структурная"],
                sheet_no=1, sheets=1, scale="")
    c.save(OUT / f"{D.doc_id('C1').replace(' ', '_')}")


if __name__ == "__main__":
    draw()
    print("ok")
