#!/usr/bin/env python3
"""Генератор комплекта графических документов по СТП 01-2024 (БГУИР),
ГОСТ 2.104, ГОСТ 2.303 и ГОСТ 19.701-90 для проекта «PDF Converter Mobile».

Создаёт:
1) 13 векторных PDF-листов в ЖРЦПО/Схемы_ГОСТ/:
   - 00_vedomost.pdf (А4 книжный, Д1)
   - 01..11 — все 11 UML-диаграмм (А3 альбомный, рамка 20/5/5/5 мм, штамп 185×55 мм)
   - 12_program-flowchart.pdf — Схема программы по ГОСТ 19.701-90 (А3 альбомный, ПД)
   - 250541_Власов_РЕ_Схемы_ГОСТ_Альбом.pdf — сводный PDF-альбом всех 13 листов
2) 11 безрамочных ч/б PNG (300 DPI) в ЖРЦПО/tools/generated_figures/gost/
   для вставки в отчёты ЛР № 3 и ЛР № 4 (п. 2.5.7 СТП 01-2024).
"""
from __future__ import annotations

import sys
from pathlib import Path
from pypdf import PdfReader, PdfWriter
import matplotlib.pyplot as plt

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))

from gost_sheet import (
    Canvas,
    LW_DIAG,
    LW_FRAME,
    LW_THIN,
    create_a3_sheet,
    create_a4_vedomost_sheet,
    render_diagram_pair,
)

JR = TOOLS_DIR.parent
OUT_PDF_DIR = JR / "Схемы_ГОСТ"
OUT_PNG_DIR = TOOLS_DIR / "generated_figures" / "gost"

APP_LINE = "Мобильное приложение «PDF Converter Mobile»"


# ==============================================================================
# 01 — USE CASE (ГУИР.250541.001 РР.1)
# ==============================================================================

def draw_use_case(c: Canvas):
    # Внешняя граница системы
    c.rect(58, 4, 236, 194, zorder=1)
    c.label(176, 190.5, "PDF Converter Mobile", fs=11.0, bold=True)

    # Акторы: слева Пользователь, справа CloudConvert API и Платёжная платформа
    c.actor(21, 98, "Пользователь", scale=1.15, fs=10.0)
    c.actor(333, 142, "CloudConvert\nAPI", scale=1.05, fs=9.5)
    c.actor(333, 46, "Платёжная\nплатформа", scale=1.05, fs=9.5)

    # 12 вариантов использования в 2 столбца (полное соответствие use-case.puml)
    ys = [168, 139, 110, 81, 52, 23]
    col1 = [
        ("UC-01\nИмпорт документа", ys[0]),
        ("UC-03\nСохранение результата", ys[1]),
        ("UC-04\nЭкспорт / шаринг", ys[2]),
        ("UC-06\nПодпись и аннотации", ys[3]),
        ("UC-07\nУправление файлами", ys[4]),
        ("UC-08\nЭкран доступа (Paywall)", ys[5]),
    ]
    col2 = [
        ("UC-02\nКонвертация документа", ys[0]),
        ("UC-05\nPDF-инструменты", ys[1]),
        ("UC-12\nПроверка anti-abuse", ys[2]),
        ("UC-11\nОбработка ошибок", ys[3]),
        ("UC-09\nПокупка подписки", ys[4]),
        ("UC-10\nВосстановление подписки", ys[5]),
    ]
    ew, eh = 92.0, 22.0
    x1, x2 = 116.0, 236.0
    for txt, y in col1:
        c.ellipse_box(x1, y, ew, eh, txt, fs=8.8)
    for txt, y in col2:
        c.ellipse_box(x2, y, ew, eh, txt, fs=8.8)

    # Ортогональная шина от Пользователя к левому столбцу (x_bus1 = 46)
    x_u = 30.0
    x_bus1 = 46.0
    c.polyline([(x_u, 98), (x_bus1, 98)])
    c.polyline([(x_bus1, ys[0]), (x_bus1, ys[-1])])
    for _, y in col1:
        c.polyline([(x_bus1, y), (x1 - ew / 2, y)])

    # Ортогональный коридор в центральную шину (y = 95.5 — строго между рядами 110 и 81!)
    y_corr = 95.5
    x_bus2 = 176.0
    c.polyline([(x_bus1, y_corr), (x_bus2, y_corr)])
    c.polyline([(x_bus2, ys[0]), (x_bus2, ys[-1])])
    for _, y in col2:
        c.polyline([(x_bus2, y), (x2 - ew / 2, y)])

    # Связи с CloudConvert API: UC-02 (168), UC-05 (139), UC-11 (81)
    x_cc = 323.0
    x_bus_cc = 304.0
    c.polyline([(x2 + ew / 2, ys[0]), (x_bus_cc, ys[0])])
    c.polyline([(x2 + ew / 2, ys[1]), (x_bus_cc, ys[1])])
    c.polyline([(x2 + ew / 2, ys[3] + 2.5), (x_bus_cc, ys[3] + 2.5)])
    c.polyline([(x_bus_cc, ys[0]), (x_bus_cc, ys[3] + 2.5)])
    c.polyline([(x_bus_cc, 142), (x_cc, 142)])

    # Связи с Платёжной платформой: UC-11 (81), UC-09 (52), UC-10 (23)
    x_bl = 323.0
    x_bus_bl = 311.0
    c.polyline([(x2 + ew / 2, ys[3] - 2.5), (x_bus_bl, ys[3] - 2.5)])
    c.polyline([(x2 + ew / 2, ys[4]), (x_bus_bl, ys[4])])
    c.polyline([(x2 + ew / 2, ys[5]), (x_bus_bl, ys[5])])
    c.polyline([(x_bus_bl, ys[3] - 2.5), (x_bus_bl, ys[5])])
    c.polyline([(x_bus_bl, 46), (x_bl, 46)])


# ==============================================================================
# 02 — CLASS DOMAIN (ГУИР.250541.002 РР.2)
# ==============================================================================

def draw_class_domain(c: Canvas):
    # 5 классов предметной области (class-domain.puml)
    w = 96.0
    c.uml_class(
        18, 186, w, "User",
        ["+ id: UUID", "+ accessLevel: AccessLevel", "+ convertCount: Int", "+ lastResetDate: Date"],
        [], hdr_h=10.5, line_h=6.2, fs_title=10.5, fs_body=9.2,
    )
    c.uml_class(
        236, 186, w, "SubscriptionState",
        ["+ tier: Tier", "+ updatedAt: Date"],
        [], hdr_h=10.5, line_h=6.2, fs_title=10.5, fs_body=9.2,
    )
    # User 1 -- 1 SubscriptionState
    c.polyline([(114, 168), (236, 168)])
    c.label(121, 173, "1", fs=9.5)
    c.label(229, 173, "1", fs=9.5)

    doc_box = c.uml_class(
        18, 124, w, "Document",
        ["+ id: UUID", "+ name: String", "+ format: String", "+ createdAt: Date"],
        [], hdr_h=10.5, line_h=6.2, fs_title=10.5, fs_body=9.2,
    )
    op_box = c.uml_class(
        236, 124, w, "Operation",
        ["+ id: UUID", "+ type: OperationType", "+ status: OperationStatus", "+ startedAt: Date", "+ finishedAt: Date"],
        [], hdr_h=10.5, line_h=6.2, fs_title=10.5, fs_body=9.2,
    )
    # Document 1 -- 0..* Operation : input
    c.polyline([(114, 106), (236, 106)])
    c.label(121, 111, "1", fs=9.5)
    c.label(175, 111, "input", fs=9.5, italic=True)
    c.label(227, 111, "0..*", fs=9.5)
    # Operation 1 -- 0..1 Document : output
    c.polyline([(114, 88), (236, 88)])
    c.label(122, 93, "0..1", fs=9.5)
    c.label(175, 93, "output", fs=9.5, italic=True)
    c.label(229, 93, "1", fs=9.5)

    hi_box = c.uml_class(
        127, 46, w, "HistoryItem",
        ["+ id: UUID", "+ filePath: String", "+ savedAt: Date"],
        [], hdr_h=10.5, line_h=6.2, fs_title=10.5, fs_body=9.2,
    )
    # HistoryItem 1 -- 1 Document
    c.polyline([(127, 26), (66, 26), (66, doc_box[1])])
    c.label(120, 31, "1", fs=9.5)
    c.label(72, doc_box[1] - 5, "1", fs=9.5)
    # HistoryItem 1 -- 1 Operation
    c.polyline([(223, 26), (284, 26), (284, op_box[1])])
    c.label(230, 31, "1", fs=9.5)
    c.label(278, op_box[1] - 5, "1", fs=9.5)


# ==============================================================================
# 03 — ACTIVITY CONVERT FILE (ГУИР.250541.003 СА.1)
# ==============================================================================

def draw_activity_convert(c: Canvas):
    # 3 чистые вертикальные колонки (полное соответствие activity-convert-file.puml)
    x1, x2, x3 = 58.0, 184.0, 312.0
    bw, bh = 82.0, 16.5
    dw, dh = 54.0, 21.0

    # --- Колонка 1: импорт и проверка формата ---
    c.initial_dot(x1, 198, r=3.0)
    c.arrow_poly([(x1, 195), (x1, 185.5)])
    c.round_rect(x1, 177, bw, bh, "Открыть экран Selection", fs=9.0)
    c.arrow_poly([(x1, 168.75), (x1, 160.25)])
    c.round_rect(x1, 152, bw, bh, "Выбрать источник файла", fs=9.0)
    c.arrow_poly([(x1, 143.75), (x1, 134.5)])

    c.diamond(x1, 124, dw, dh, "Файл\nвыбран?", fs=8.4)
    # [нет] влево -> final
    c.arrow_poly([(x1 - dw / 2, 124), (11, 124), (11, 20), (22.4, 20)])
    c.label(22, 128.5, "[нет]", fs=8.2, italic=True)
    # [да] вниз
    c.arrow_poly([(x1, 113.5), (x1, 102.25)])
    c.label(x1 + 9, 108, "[да]", fs=8.2, italic=True)

    c.round_rect(x1, 94, bw, bh, "Проверить формат\nи доступность файла", fs=8.8)
    c.arrow_poly([(x1, 85.75), (x1, 76.5)])

    c.diamond(x1, 66, dw, dh, "Файл\nвалиден?", fs=8.4)
    # [нет] вниз -> сообщение -> final
    c.arrow_poly([(x1, 55.5), (x1, 46.25)])
    c.label(x1 + 10, 51, "[нет]", fs=8.2, italic=True)
    c.round_rect(x1, 38, bw, bh, "Показать сообщение\nо неподдерживаемом формате", fs=8.3)
    c.arrow_poly([(x1, 29.75), (x1, 20), (29.6, 20)])
    c.final_dot(26, 20, r_out=3.6)

    # Переход [да] в Колонку 2
    c.arrow_poly([(x1 + dw / 2, 66), (114, 66), (114, 177), (x2 - bw / 2, 177)])
    c.label(100, 70.5, "[да]", fs=8.2, italic=True)

    # --- Колонка 2: Anti-abuse preflight (60 МБ + apiWeeklyLimit) ---
    c.round_rect(x2, 177, bw, bh, "Проверить размер файла\n(<= 60 МБ)", fs=8.8)
    c.arrow_poly([(x2, 168.75), (x2, 158.5)])
    c.diamond(x2, 148, dw, dh, "Размер\nв лимите?", fs=8.4)

    # [нет] вправо-вниз? Лучше влево-вниз на локальную ветку ошибки в колонке 2!
    # Сделаем компактно: [да] вниз, [нет] направо до x=240 (чистый коридор между x2+41=225 и x3-41=271!)
    # Проверим ширину: x2=184, dw/2=27 -> 211; ошибка ниже или справа? Лучше сдвинем ошибки под ромбы не пересекая!
    # [да] вниз к проверке квоты
    c.arrow_poly([(x2, 137.5), (x2, 126.25)])
    c.label(x2 - 9, 132, "[да]", fs=8.2, italic=True)

    c.round_rect(x2, 118, bw, bh, "Проверить недельную квоту\n(apiWeeklyLimit)", fs=8.6)
    c.arrow_poly([(x2, 109.75), (x2, 99.5)])
    c.diamond(x2, 89, dw, dh, "Квота\nдоступна?", fs=8.4)

    # Ветки [нет] от обоих preflight-ромбов (чётко без пересечений)
    # От "Размер в лимите?" [нет] -> влево к x=130 -> вниз к блоку ошибки размера (y=46)
    c.round_rect(184, 52, bw, bh, "Показать ошибку ограничения\n(размер > 60 МБ / квота)", fs=8.3)
    c.arrow_poly([(x2 - dw / 2, 148), (128, 148), (128, 52), (184 - bw / 2, 52)])
    c.label(144, 152.5, "[нет]", fs=8.2, italic=True)
    # От "Квота доступна?" [нет] -> прямо вниз в блок ошибки
    c.arrow_poly([(x2, 78.5), (x2, 60.25)])
    c.label(x2 + 10, 70, "[нет]", fs=8.2, italic=True)

    c.arrow_poly([(184, 43.75), (184, 34.25)])
    c.round_rect(184, 26, bw, bh, "Остановить сценарий\nдо сетевого запроса", fs=8.6)
    c.arrow_poly([(184, 17.75), (184, 10.6)])
    c.final_dot(184, 7, r_out=3.6)

    # Переход [да] из "Квота доступна?" в Колонку 3
    c.arrow_poly([(x2 + dw / 2, 89), (244, 89), (244, 189), (x3 - bw / 2, 189)])
    c.label(228, 93.5, "[да]", fs=8.2, italic=True)

    # --- Колонка 3: CloudConvert API, результат и Retry ---
    c.round_rect(x3, 189, bw, bh, "Выбрать целевой формат\nи запустить конвертацию", fs=8.5)
    c.arrow_poly([(x3, 180.75), (x3, 172.25)])
    c.round_rect(x3, 164, bw, bh, "Показать in-progress,\nзапрос в CloudConvert API", fs=8.5)
    c.arrow_poly([(x3, 155.75), (x3, 145.5)])

    c.diamond(x3, 135, dw, dh, "Ответ\nуспешный?", fs=8.4)
    # [да] вниз -> успех -> share -> final
    c.arrow_poly([(x3, 124.5), (x3, 114.25)])
    c.label(x3 - 9, 119.5, "[да]", fs=8.2, italic=True)
    c.round_rect(x3, 106, bw, bh, "Показать status success,\nсохранить в историю Core Data", fs=8.2)
    c.arrow_poly([(x3, 97.75), (x3, 89.25)])
    c.round_rect(x3, 81, bw, bh, "Опционально открыть\nсистемный Share Sheet", fs=8.5)
    c.arrow_poly([(x3, 72.75), (x3, 64.6)])
    c.final_dot(x3, 61, r_out=3.6)

    # [нет] влево-вниз -> error -> Повторить?
    c.arrow_poly([(x3 - dw / 2, 135), (255, 135), (255, 42), (x3 - bw / 2, 42)])
    c.label(270, 139.5, "[нет]", fs=8.2, italic=True)
    c.round_rect(x3, 42, bw, bh, "Показать status error\nи предложить повтор", fs=8.5)
    c.arrow_poly([(x3, 33.75), (x3, 25.5)])
    c.diamond(x3, 16, 46, 18.5, "Повторить?", fs=8.0)
    # [нет] влево -> final
    c.arrow_poly([(x3 - 23, 16), (262.6, 16)])
    c.label(276, 20.5, "[нет]", fs=8.2, italic=True)
    c.final_dot(259, 16, r_out=3.6)
    # [да] вправо вверх к CloudConvert API
    c.arrow_poly([(x3 + 23, 16), (364, 16), (364, 164), (x3 + bw / 2, 164)])
    c.label(350, 20.5, "[да]", fs=8.2, italic=True)


# ==============================================================================
# 04 — ACTIVITY MANAGE SUBSCRIPTION (ГУИР.250541.004 СА.2)
# ==============================================================================

def draw_activity_subscription(c: Canvas):
    # activity-manage-subscription.puml
    cx = 175.0
    bw, bh = 88.0, 16.5
    dw, dh = 58.0, 21.0

    c.initial_dot(cx, 190, r=3.0)
    c.arrow_poly([(cx, 187), (cx, 178.25)])
    c.round_rect(cx, 170, bw, bh, "Открыть экран Paywall", fs=9.2)
    c.arrow_poly([(cx, 161.75), (cx, 152.5)])
    c.diamond(cx, 142, dw, dh, "Выбран\nPurchase?", fs=8.5)

    # Левая ветвь [да] — Purchase
    lx = 76.0
    c.arrow_poly([(cx - dw / 2, 142), (lx, 142), (lx, 130.25)])
    c.label(112, 146.5, "[да]", fs=8.5, italic=True)
    c.round_rect(lx, 122, bw, bh, "Выбрать продукт\nи подтвердить покупку", fs=8.8)
    c.arrow_poly([(lx, 113.75), (lx, 105.25)])
    c.round_rect(lx, 97, bw, bh, "Отправить запрос\nв платёжную платформу", fs=8.8)
    c.arrow_poly([(lx, 88.75), (lx, 78.5)])
    c.diamond(lx, 68, dw, dh, "Транзакция\nподтверждена?", fs=8.2)

    # Purchase [да] влево-вниз
    c.arrow_poly([(lx - dw / 2, 68), (34, 68), (34, 48.25)])
    c.label(40, 72.5, "[да]", fs=8.2, italic=True)
    c.round_rect(46, 40, 78, bh, "Обновить статус доступа,\nразблокировать функции", fs=8.2)
    c.arrow_poly([(46, 31.75), (46, 14), (72.4, 14)])

    # Purchase [нет] вправо-вниз
    c.arrow_poly([(lx + dw / 2, 68), (132, 68), (132, 48.25)])
    c.label(118, 72.5, "[нет]", fs=8.2, italic=True)
    c.round_rect(132, 40, 72, bh, "Показать сообщение\nоб ошибке / отмене", fs=8.2)
    c.arrow_poly([(132, 31.75), (132, 14), (79.6, 14)])
    c.final_dot(76, 14, r_out=3.6)

    # Правая ветвь [нет] — Restore?
    rx = 270.0
    c.arrow_poly([(cx + dw / 2, 142), (rx, 142), (rx, 132.5)])
    c.label(234, 146.5, "[нет]", fs=8.5, italic=True)
    c.diamond(rx, 122, dw, dh, "Выбран\nRestore?", fs=8.5)

    # Restore [нет] вправо к выходу
    c.arrow_poly([(rx + dw / 2, 122), (336, 122), (336, 14), (273.6, 14)])
    c.label(318, 126.5, "[нет]", fs=8.2, italic=True)

    # Restore [да] вниз
    c.arrow_poly([(rx, 111.5), (rx, 102.25)])
    c.label(rx - 10, 107, "[да]", fs=8.2, italic=True)
    c.round_rect(rx, 94, bw, bh, "Отправить запрос\nвосстановления покупок", fs=8.8)
    c.arrow_poly([(rx, 85.75), (rx, 76.5)])
    c.diamond(rx, 66, dw, dh, "Статус\nполучен?", fs=8.4)

    # Restore [да]
    c.arrow_poly([(rx - dw / 2, 66), (222, 66), (222, 48.25)])
    c.label(232, 70.5, "[да]", fs=8.2, italic=True)
    c.round_rect(222, 40, 72, bh, "Обновить доступ\nпользователя", fs=8.5)
    c.arrow_poly([(222, 31.75), (222, 14), (266.4, 14)])

    # Restore [нет]
    c.arrow_poly([(rx + dw / 2, 66), (308, 66), (308, 48.25)])
    c.label(306, 70.5, "[нет]", fs=8.2, italic=True)
    c.round_rect(308, 40, 68, bh, "Показать сообщение\nоб ошибке", fs=8.4)
    c.arrow_poly([(308, 31.75), (308, 14), (273.6, 14)])
    c.final_dot(270, 14, r_out=3.6)


# ==============================================================================
# 05 — SEQUENCE CONVERT FILE (ГУИР.250541.005 РР.3)
# ==============================================================================

def _draw_sequence_participants(c: Canvas, parts: list[tuple[float, str]], y_top: float, y_bot: float, box_w: float, box_h: float):
    for px, name in parts:
        c.rect(px - box_w / 2, y_top - box_h, box_w, box_h, zorder=3)
        c.fit_label(px, y_top - box_h / 2, box_w - 2.5, box_h - 1.5, name, fs=8.6, bold=True)
        # Линия жизни (пунктир)
        c.polyline([(px, y_top - box_h), (px, y_bot)], dashed=True, lw=c.lw() * 0.85)
        # Крест завершения линии жизни (как в А1 Диаграмма последовательности.pdf)
        cr = 2.0
        c.polyline([(px - cr, y_bot - cr), (px + cr, y_bot + cr)])
        c.polyline([(px - cr, y_bot + cr), (px + cr, y_bot - cr)])


def _seq_msg(c: Canvas, x0: float, x1: float, y: float, label: str, dashed: bool = False, fs: float = 7.8):
    head = "open60" if dashed else "filled"
    c.arrow_poly([(x0, y), (x1, y)], dashed=dashed, head=head, head_len=2.8)
    xm = (x0 + x1) / 2.0
    c.label(xm, y + 1.6, label, fs=fs, va="bottom", bg=True, pad=0.3)


def _seq_self(c: Canvas, x: float, y_top: float, y_bot: float, label: str, fs: float = 7.6):
    dx = 12.0
    c.arrow_poly([(x, y_top), (x + dx, y_top), (x + dx, y_bot), (x, y_bot)], head="filled", head_len=2.6)
    c.label(x + dx + 2.0, (y_top + y_bot) / 2.0, label, fs=fs, ha="left", bg=True, pad=0.3)


def draw_sequence_convert(c: Canvas):
    # sequence-convert-file.puml — 6 участников
    xs = [30.0, 94.0, 158.0, 224.0, 290.0, 348.0]
    names = [
        "Пользователь",
        "SelectionView",
        "Selection\nViewModel",
        "Documents\nService",
        "CloudConvert\nAPI",
        "FilesHistory\nService",
    ]
    _draw_sequence_participants(c, list(zip(xs, names)), y_top=202, y_bot=6, box_w=50.0, box_h=14.0)

    # Полосы активации (белые прямоугольники поверх линий жизни)
    aw = 4.2
    c.rect(xs[0] - aw / 2, 16, aw, 164, zorder=3)
    c.rect(xs[1] - aw / 2, 16, aw, 160, zorder=3)
    c.rect(xs[2] - aw / 2, 18, aw, 150, zorder=3)
    c.rect(xs[3] - aw / 2, 22, aw, 86, zorder=3)
    c.rect(xs[4] - aw / 2, 30, aw, 69, zorder=3)
    c.rect(xs[5] - aw / 2, 66, aw, 14, zorder=3)

    # Инициирующие сообщения и self-вызовы preflight
    _seq_msg(c, xs[0] + aw / 2, xs[1] - aw / 2, 176, "Выбрать файл и формат")
    _seq_msg(c, xs[1] + aw / 2, xs[2] - aw / 2, 167, "startConversion(input, target)")
    _seq_self(c, xs[2] + aw / 2, 162, 157, "validateInput()")
    _seq_self(c, xs[2] + aw / 2, 154, 149, "validateFileSize(max=60 МБ)")
    _seq_self(c, xs[2] + aw / 2, 146, 141, "validateUserQuota(apiWeeklyLimit)")

    # Фрагмент 1: alt [Ограничение размера / квоты нарушено] / else [Лимиты пройдены]
    c.seq_fragment(10, 48, 356, 89, "alt", "Ограничение размера / квоты нарушено", else_y=111, else_cond="Лимиты пройдены", cond_x=36.0)
    _seq_msg(c, xs[2] - aw / 2, xs[1] + aw / 2, 126, "state = error(limitExceeded)", dashed=True)
    _seq_msg(c, xs[1] - aw / 2, xs[0] + aw / 2, 117, "Показать причину ограничения", dashed=True)

    # Ветвь else [Лимиты пройдены]
    _seq_msg(c, xs[2] + aw / 2, xs[3] - aw / 2, 102, "convert(input, target)")
    _seq_msg(c, xs[3] + aw / 2, xs[4] - aw / 2, 94, "createJob(input, target)")
    _seq_msg(c, xs[4] - aw / 2, xs[3] + aw / 2, 86, "jobCompleted(outputFile)", dashed=True)
    _seq_msg(c, xs[3] - aw / 2, xs[2] + aw / 2, 78, "success(outputFile)", dashed=True)
    _seq_msg(c, xs[2] + aw / 2, xs[5] - aw / 2, 70, "save(outputFile)")
    _seq_msg(c, xs[5] - aw / 2, xs[2] + aw / 2, 62, "savedItem", dashed=True)
    _seq_msg(c, xs[2] - aw / 2, xs[1] + aw / 2, 56, "state = success(item)", dashed=True)
    _seq_msg(c, xs[1] - aw / 2, xs[0] + aw / 2, 50.5, "Показать результат", dashed=True)

    # Фрагмент 2: alt [Ошибка обработки]
    c.seq_fragment(10, 11, 356, 33, "alt", "Ошибка обработки", cond_x=36.0)
    _seq_msg(c, xs[4] - aw / 2, xs[3] + aw / 2, 34, "jobFailed(reason)", dashed=True)
    _seq_msg(c, xs[3] - aw / 2, xs[2] + aw / 2, 27, "error(reason)", dashed=True)
    _seq_msg(c, xs[2] - aw / 2, xs[1] + aw / 2, 20.5, "state = error(reason)", dashed=True)
    _seq_msg(c, xs[1] - aw / 2, xs[0] + aw / 2, 14, "Показать retry", dashed=True)


# ==============================================================================
# 06 — SEQUENCE MANAGE SUBSCRIPTION (ГУИР.250541.006 РР.4)
# ==============================================================================

def draw_sequence_subscription(c: Canvas):
    # sequence-manage-subscription.puml — 5 участников
    xs = [36.0, 108.0, 180.0, 252.0, 324.0]
    names = ["Пользователь", "PaywallView", "Paywall\nViewModel", "Purchase\nManager", "Store\nPlatform"]
    _draw_sequence_participants(c, list(zip(xs, names)), y_top=196, y_bot=6, box_w=54.0, box_h=14.0)

    aw = 4.4
    c.rect(xs[0] - aw / 2, 14, aw, 160, zorder=3)
    c.rect(xs[1] - aw / 2, 14, aw, 158, zorder=3)
    c.rect(xs[2] - aw / 2, 16, aw, 148, zorder=3)
    c.rect(xs[3] - aw / 2, 20, aw, 136, zorder=3)
    c.rect(xs[4] - aw / 2, 26, aw, 122, zorder=3)

    # Основной поток покупки
    _seq_msg(c, xs[0] + aw / 2, xs[1] - aw / 2, 171, "Нажать Purchase")
    _seq_msg(c, xs[1] + aw / 2, xs[2] - aw / 2, 162, "purchase(product)")
    _seq_msg(c, xs[2] + aw / 2, xs[3] - aw / 2, 153, "purchase(product)")
    _seq_msg(c, xs[3] + aw / 2, xs[4] - aw / 2, 144, "startTransaction(product)")
    _seq_msg(c, xs[4] - aw / 2, xs[3] + aw / 2, 135, "transactionResult", dashed=True)
    _seq_msg(c, xs[3] - aw / 2, xs[2] + aw / 2, 126, "accessUpdated", dashed=True)
    _seq_msg(c, xs[2] - aw / 2, xs[1] + aw / 2, 117, "state = active", dashed=True)
    _seq_msg(c, xs[1] - aw / 2, xs[0] + aw / 2, 108, "Расширенные функции доступны", dashed=True)

    # Фрагмент 1: alt [Восстановление]
    c.seq_fragment(12, 46, 336, 56, "alt", "Восстановление", cond_x=42.0)
    _seq_msg(c, xs[0] + aw / 2, xs[1] - aw / 2, 92, "Нажать Restore")
    _seq_msg(c, xs[1] + aw / 2, xs[2] - aw / 2, 84, "restore()")
    _seq_msg(c, xs[2] + aw / 2, xs[3] - aw / 2, 76, "restorePurchases()")
    _seq_msg(c, xs[3] + aw / 2, xs[4] - aw / 2, 68, "restoreTransactions()")
    _seq_msg(c, xs[4] - aw / 2, xs[3] + aw / 2, 60, "restoreResult", dashed=True)
    _seq_msg(c, xs[3] - aw / 2, xs[2] + aw / 2, 53.5, "accessUpdated", dashed=True)
    _seq_msg(c, xs[2] - aw / 2, xs[1] + aw / 2, 48, "state = restored", dashed=True)

    # Фрагмент 2: alt [Ошибка платформы]
    c.seq_fragment(12, 11, 336, 31, "alt", "Ошибка платформы", cond_x=42.0)
    _seq_msg(c, xs[4] - aw / 2, xs[3] + aw / 2, 32, "error", dashed=True)
    _seq_msg(c, xs[3] - aw / 2, xs[2] + aw / 2, 23.5, "failed(reason)", dashed=True)
    _seq_msg(c, xs[2] - aw / 2, xs[1] + aw / 2, 15, "state = error(reason)", dashed=True)


# ==============================================================================
# 07 — STATE MAIN SCREEN (ГУИР.250541.007 РР.5)
# ==============================================================================

def draw_state_main(c: Canvas):
    # state-main-screen.puml: Idle, Importing, FileReady, Processing, Success, Error, Sharing
    sw, sh = 56.0, 20.0

    # Координаты центров состояний
    p_idle = (70.0, 148.0)
    p_imp = (182.0, 148.0)
    p_ready = (294.0, 148.0)
    p_proc = (294.0, 92.0)
    p_err = (182.0, 92.0)
    p_succ = (294.0, 34.0)
    p_share = (182.0, 34.0)

    c.initial_dot(18.0, 148.0, r=3.2)
    c.arrow_poly([(21.2, 148.0), (p_idle[0] - sw / 2, 148.0)])

    for (cx, cy), title in [
        (p_idle, "Idle"), (p_imp, "Importing"), (p_ready, "FileReady"),
        (p_proc, "Processing"), (p_err, "Error"), (p_succ, "Success"), (p_share, "Sharing"),
    ]:
        c.round_rect(cx, cy, sw, sh, title, r=4.0, fs=10.2, bold=True)

    # Idle -> Importing
    c.arrow_poly([(p_idle[0] + sw / 2, 148), (p_imp[0] - sw / 2, 148)])
    c.label(126, 155, "Пользователь выбрал\nисточник файла", fs=8.4)

    # Importing -> Idle (сверху)
    c.arrow_poly([(p_imp[0], 158), (p_imp[0], 178), (p_idle[0], 178), (p_idle[0], 158)])
    c.label(126, 182.5, "Отмена выбора", fs=8.6)

    # Importing -> FileReady
    c.arrow_poly([(p_imp[0] + sw / 2, 148), (p_ready[0] - sw / 2, 148)])
    c.label(238, 154, "Файл успешно\nвыбран", fs=8.4)

    # FileReady -> Processing
    c.arrow_poly([(p_ready[0], 138), (p_proc[0], 102)])
    c.label(299, 120, "Запуск операции", fs=8.6, ha="left")

    # Processing -> Error (верхняя горизонталь y=96)
    c.arrow_poly([(p_proc[0] - sw / 2, 96), (p_err[0] + sw / 2, 96)])
    c.label(238, 101.5, "Ошибка обработки", fs=8.4)

    # Error -> Processing (нижняя горизонталь y=86)
    c.arrow_poly([(p_err[0] + sw / 2, 86), (p_proc[0] - sw / 2, 86)])
    c.label(238, 80.5, "Retry", fs=8.6)

    # Error -> Idle (влево, затем вверх в Idle)
    c.arrow_poly([(p_err[0] - sw / 2, 92), (76, 92), (76, 138)])
    c.label(115, 96.5, "Отмена", fs=8.6)

    # Processing -> Success
    c.arrow_poly([(p_proc[0], 82), (p_succ[0], 44)])
    c.label(299, 63, "Результат готов", fs=8.6, ha="left")

    # Success -> Sharing (y=38)
    c.arrow_poly([(p_succ[0] - sw / 2, 38), (p_share[0] + sw / 2, 38)])
    c.label(238, 43.5, "Нажать Share", fs=8.4)

    # Sharing -> Success (y=28)
    c.arrow_poly([(p_share[0] + sw / 2, 28), (p_succ[0] - sw / 2, 28)])
    c.label(238, 22.5, "Возврат в экран", fs=8.4)

    # Success -> Idle (внизу y=10, затем вверх x=60 в Idle)
    c.arrow_poly([(p_succ[0], 24), (p_succ[0], 10), (60, 10), (60, 138)])
    c.label(126, 14.5, "Завершить сценарий", fs=8.6)


# ==============================================================================
# 08 — STATE CONVERSION SESSION (ГУИР.250541.008 РР.6)
# ==============================================================================

def draw_state_session(c: Canvas):
    # state-conversion-session.puml: Draft, Validating, Ready, InProgress, Completed, Failed, Archived, Shared, Cancelled
    sw, sh = 54.0, 18.5

    p_draft = (68.0, 166.0)
    p_val = (176.0, 166.0)
    p_ready = (290.0, 166.0)
    p_fail = (176.0, 106.0)
    p_inprog = (290.0, 106.0)
    p_canc = (74.0, 44.0)
    p_comp = (290.0, 56.0)
    p_arch = (182.0, 26.0)
    p_shared = (290.0, 14.0)

    c.initial_dot(18.0, 166.0, r=3.2)
    c.arrow_poly([(21.2, 166.0), (p_draft[0] - sw / 2, 166.0)])

    for (cx, cy), title in [
        (p_draft, "Draft"), (p_val, "Validating"), (p_ready, "Ready"),
        (p_fail, "Failed"), (p_inprog, "InProgress"), (p_canc, "Cancelled"),
        (p_comp, "Completed"), (p_arch, "Archived"), (p_shared, "Shared"),
    ]:
        c.round_rect(cx, cy, sw, sh, title, r=4.0, fs=9.8, bold=True)

    # Draft -> Validating
    c.arrow_poly([(p_draft[0] + sw / 2, 166), (p_val[0] - sw / 2, 166)])
    c.label(122, 171.5, "start()", fs=8.8)

    # Validating -> Ready
    c.arrow_poly([(p_val[0] + sw / 2, 166), (p_ready[0] - sw / 2, 166)])
    c.label(233, 171.5, "input valid", fs=8.8)

    # Validating -> Failed
    c.arrow_poly([(p_val[0], 156.75), (p_fail[0], 115.25)])
    c.label(181, 136, "input invalid", fs=8.6, ha="left")

    # Ready -> InProgress
    c.arrow_poly([(p_ready[0], 156.75), (p_inprog[0], 115.25)])
    c.label(295, 136, "execute()", fs=8.6, ha="left")

    # InProgress -> Failed (y=110)
    c.arrow_poly([(p_inprog[0] - sw / 2, 110), (p_fail[0] + sw / 2, 110)])
    c.label(233, 115.5, "response error", fs=8.5)

    # Failed -> InProgress (y=101)
    c.arrow_poly([(p_fail[0] + sw / 2, 101), (p_inprog[0] - sw / 2, 101)])
    c.label(233, 95.5, "retry()", fs=8.6)

    # Failed -> Cancelled
    c.arrow_poly([(p_fail[0] - sw / 2, 106), (74, 106), (74, 53.25)])
    c.label(112, 111.0, "cancel()", fs=8.6)

    # InProgress -> Completed
    c.arrow_poly([(p_inprog[0], 96.75), (p_comp[0], 65.25)])
    c.label(295, 81, "response success", fs=8.6, ha="left")

    # Completed -> Archived
    c.arrow_poly([(p_comp[0] - sw / 2, 56), (182, 56), (182, 35.25)])
    c.label(222, 61, "saveToHistory()", fs=8.5)

    # Completed -> Shared
    c.arrow_poly([(p_comp[0], 46.75), (p_shared[0], 23.25)])
    c.label(295, 35, "openShareSheet()", fs=8.4, ha="left")

    # Терминальные переходы к конечному состоянию [*] (справа внизу)
    p_fin = (348.0, 14.0)
    c.final_dot(p_fin[0], p_fin[1], r_out=3.8)
    c.arrow_poly([(p_shared[0] + sw / 2, 14), (p_fin[0] - 3.8, 14)])
    c.arrow_poly([(p_arch[0], 16.75), (p_arch[0], 2.5), (348, 2.5), (348, 10.2)])
    c.arrow_poly([(p_canc[0], 34.75), (p_canc[0], 2.5), (348, 2.5)])


# ==============================================================================
# 09 — CLASS REFINED (ГУИР.250541.009 РР.7)
# ==============================================================================

def draw_class_refined(c: Canvas):
    # Все 10 классов и 8 связей из class-refined.puml
    w = 84.0
    xs = [12.0, 106.0, 200.0, 294.0]

    # Слой 1 — ViewModels
    b_home = c.uml_class(
        xs[0], 200, w, "HomeViewModel", [],
        ["+ onImportRequested()", "+ onToolSelected(type)", "+ onPaywallRequested()"],
        hdr_h=9.0, line_h=5.2, fs_title=9.2, fs_body=7.8,
    )
    b_sel = c.uml_class(
        xs[1], 200, w, "SelectionViewModel",
        ["+ selectedInput: URL?", "+ selectedTarget: String", "+ state: ConversionState", "+ isUserAbleToConvert: Bool", "+ maxFileSizeBytes: Int"],
        ["+ startConversion()", "+ retryConversion()"],
        hdr_h=9.0, line_h=4.6, fs_title=9.2, fs_body=7.4,
    )
    b_files = c.uml_class(
        xs[2], 200, w, "FilesViewModel",
        ["+ items: [HistoryItem]"],
        ["+ rename(item, newName)", "+ delete(item)", "+ share(item)"],
        hdr_h=9.0, line_h=5.2, fs_title=9.2, fs_body=7.6,
    )
    b_pay = c.uml_class(
        xs[3], 200, w, "PaywallViewModel",
        ["+ products: [Product]", "+ state: AccessState"],
        ["+ purchase(product)", "+ restore()"],
        hdr_h=9.0, line_h=5.2, fs_title=9.2, fs_body=7.6,
    )

    # Слой 2 — Policy и Domain Services
    y_tier2 = 122.0
    b_guard = c.uml_class(
        xs[0], y_tier2, w, "ConversionGuardPolicy",
        ["+ weeklyLimit: Int", "+ maxFileSizeBytes: Int"],
        ["+ validateQuota(user): Bool", "+ validateFileSize(bytes): Bool"],
        hdr_h=9.0, line_h=5.0, fs_title=8.8, fs_body=7.4,
    )
    b_doc = c.uml_class(
        xs[1], y_tier2, w, "DocumentsService", [],
        ["+ convert(input, target): URL", "+ merge(inputs): URL", "+ split(input): [URL]", "+ compress(input): URL"],
        hdr_h=9.0, line_h=5.0, fs_title=9.2, fs_body=7.5,
    )
    b_hist = c.uml_class(
        xs[2], y_tier2, w, "FilesHistoryService", [],
        ["+ save(file, op): HistoryItem", "+ fetchAll(): [HistoryItem]", "+ remove(item)"],
        hdr_h=9.0, line_h=5.0, fs_title=9.2, fs_body=7.5,
    )
    b_purch = c.uml_class(
        xs[3], y_tier2, w, "PurchaseManager", [],
        ["+ purchase(product): AccessState", "+ restorePurchases(): AccessState"],
        hdr_h=9.0, line_h=5.0, fs_title=9.2, fs_body=7.4,
    )

    # Слой 3 — Внешние клиенты / Remote Config
    y_tier3 = 48.0
    b_rc = c.uml_class(
        xs[0], y_tier3, 96.0, "AppRemoteConfigService", [],
        ["+ fetchConfig()", "+ value(forKey): String"],
        hdr_h=9.0, line_h=5.2, fs_title=8.8, fs_body=7.6,
    )
    b_cc = c.uml_class(
        xs[1] + 12, y_tier3, 96.0, "CloudConvertClient", [],
        ["+ createJob(input, target): JobId", "+ pollJobStatus(jobId): JobStatus", "+ downloadResult(jobId): URL"],
        hdr_h=9.0, line_h=5.2, fs_title=9.0, fs_body=7.4,
    )

    # 8 ортогональных направленных связей (-->)
    # 1. SelectionViewModel --> DocumentsService
    c.arrow_poly([(xs[1] + 42, b_sel[1]), (xs[1] + 42, y_tier2)])
    # 2. SelectionViewModel --> ConversionGuardPolicy
    c.arrow_poly([(xs[1] + 18, b_sel[1]), (xs[1] + 18, 134), (xs[0] + 64, 134), (xs[0] + 64, y_tier2)])
    # 3. SelectionViewModel --> FilesHistoryService
    c.arrow_poly([(xs[1] + 68, b_sel[1]), (xs[1] + 68, 134), (xs[2] + 22, 134), (xs[2] + 22, y_tier2)])
    # 4. FilesViewModel --> FilesHistoryService
    c.arrow_poly([(xs[2] + 50, b_files[1]), (xs[2] + 50, y_tier2)])
    # 5. PaywallViewModel --> PurchaseManager
    c.arrow_poly([(xs[3] + 42, b_pay[1]), (xs[3] + 42, y_tier2)])
    # 6. ConversionGuardPolicy --> AppRemoteConfigService
    c.arrow_poly([(xs[0] + 48, b_guard[1]), (xs[0] + 48, y_tier3)])
    # 7. DocumentsService --> CloudConvertClient
    c.arrow_poly([(xs[1] + 48, b_doc[1]), (xs[1] + 48, y_tier3)])
    # 8. HomeViewModel --> AppRemoteConfigService (чисто по левому полю x=4)
    c.arrow_poly([(xs[0], b_home[1] + 14), (4, b_home[1] + 14), (4, y_tier3 - 15), (xs[0], y_tier3 - 15)])


# ==============================================================================
# 10 — COMPONENT (ГУИР.250541.010 С1)
# ==============================================================================

def draw_component(c: Canvas):
    # Все 10 компонентов и 10 связей из component.puml
    c.uml_component(190, 189, 112, 22, "iOS UI Layer\n(SwiftUI Views)", fs=9.2)
    c.uml_component(190, 145, 92, 20, "ViewModels", fs=9.4)
    c.uml_component(132, 99, 92, 22, "Domain Services", fs=9.2)
    c.uml_component(304, 99, 114, 22, "Client Abuse Guard\n(Quota + File Size)", fs=8.8)

    # Нижний ряд из 5 адаптеров / персистенции
    ax_list = [38.0, 114.0, 190.0, 266.0, 342.0]
    ad_names = [
        "Persistence\n(FilesHistoryService /\nCoreData)",
        "CloudConvert\nAdapter",
        "Subscription\nAdapter",
        "Amplitude Adapter\n(Product Analytics)",
        "Firebase Adapter\n(Remote Config +\nCrashlytics)",
    ]
    for cx, name in zip(ax_list, ad_names):
        c.uml_component(cx, 50, 68, 26, name, fs=7.8)

    c.uml_component(114, 10, 82, 18, "CloudConvert API", fs=9.0)

    # Связи:
    # UI -> ViewModels
    c.arrow_poly([(190, 178), (190, 155)])
    c.label(195, 166.5, "user actions / state binding", fs=8.0, ha="left", italic=True)

    # ViewModels -> Domain Services
    c.arrow_poly([(170, 135), (170, 122), (132, 122), (132, 110)])
    c.label(125, 125.5, "business operations", fs=8.0, italic=True)

    # ViewModels -> Client Abuse Guard
    c.arrow_poly([(212, 135), (212, 122), (304, 122), (304, 110)])
    c.label(268, 125.5, "validate limits", fs=8.0, italic=True)

    # Client Abuse Guard -> Firebase Adapter
    c.arrow_poly([(342, 88), (342, 63)])
    c.label(346, 76, "read\napiWeeklyLimit", fs=7.6, ha="left", italic=True)

    # Domain Services -> 5 адаптеров через общую ортогональную шину y = 75
    c.polyline([(132, 88), (132, 75)])
    c.polyline([(ax_list[0], 75), (324, 75)])
    bus_labels = [
        (ax_list[0], "save/load\nhistory", "left"),
        (ax_list[1], "document\noperations", "left"),
        (ax_list[2], "purchase /\nrestore", "left"),
        (ax_list[3], "product\nevents", "left"),
        (324.0, "config / crash\ndiagnostics", "right"),
    ]
    for tx, lbl, ha in bus_labels:
        c.arrow_poly([(tx, 75), (tx, 63)])
        dx = 2.0 if ha == "left" else -2.0
        c.label(tx + dx, 69.5, lbl, fs=7.2, ha=ha, italic=True)

    # CloudConvert Adapter -> CloudConvert API
    c.arrow_poly([(114, 37), (114, 19)])
    c.label(118, 28, "conversion jobs", fs=8.0, ha="left", italic=True)


# ==============================================================================
# 11 — DEPLOYMENT (ГУИР.250541.011 С6)
# ==============================================================================

def draw_deployment(c: Canvas):
    # deployment.puml: iOS Device -> App Process -> 2 artifacts + 4 cloud nodes
    c.uml_node_3d(10, 12, 162, 174, "«device»\niOS Device", depth=5.5, fs=9.4, title_in_top=True)
    c.uml_node_3d(22, 24, 136, 134, "«executionEnvironment»\nApp Process", depth=4.5, fs=8.8, title_in_top=True)

    c.uml_artifact(90, 114, 114, 32, "«artifact»\nPDF Converter Mobile.app", fs=8.8)
    c.uml_artifact(90, 50, 114, 32, "«artifact»\nLocal Storage\n(CoreData + Files)", fs=8.6)

    # App -> Local Storage
    c.arrow_poly([(90, 98), (90, 66)])
    c.label(94, 82, "read / write history", fs=8.2, ha="left", italic=True)

    # 4 облачных узла справа
    clouds = [
        (154, "«cloud»\nCloudConvert API", "HTTPS conversion requests"),
        (108, "«cloud»\nSubscription Platform\n(Adapty / StoreKit)", "purchase / restore"),
        (62, "«cloud»\nFirebase\n(Remote Config + Crashlytics)", "config + crash diagnostics"),
        (16, "«cloud»\nAmplitude\nAnalytics Cloud", "product analytics events"),
    ]
    cx0, cw, ch = 248.0, 112.0, 32.0
    x_bus = 192.0
    c.polyline([(147, 114), (x_bus, 114)])
    c.polyline([(x_bus, 170), (x_bus, 32)])

    for ly, title, edge_lbl in clouds:
        c.uml_node_3d(cx0, ly, cw, ch, title, depth=4.5, fs=8.4, title_in_top=False)
        ym = ly + ch / 2
        c.arrow_poly([(x_bus, ym), (cx0, ym)])
        c.label((x_bus + cx0) / 2, ym + 4.2, edge_lbl, fs=7.8, italic=True)


# ==============================================================================
# 12 — PROGRAM FLOWCHART (ГУИР.250541.012 ПД, ГОСТ 19.701-90)
# ==============================================================================

def draw_program_flowchart(c: Canvas):
    """Схема программы по ГОСТ 19.701-90 с координатной сеткой зон (как в А1 Схема программы.pdf)."""
    # Координатная сетка по верхнему и левому краю (табл. 3.23 СТП 01-2024)
    cols = [38.0, 102.0, 166.0, 232.0, 296.0, 356.0]
    rows = [184.0, 156.0, 128.0, 98.0, 68.0, 38.0, 12.0]
    row_names = ["A", "B", "C", "D", "E", "F", "G"]

    # Верхняя линейка столбцов 01..06
    c.polyline([(12, 200), (380, 200)], lw=c.lw() * 0.7)
    for idx, x in enumerate(cols, 1):
        c.polyline([(x, 198.5), (x, 201.5)], lw=c.lw() * 0.7)
        c.label(x, 204.2, f"0{idx}", fs=7.8, italic=True)

    # Левая линейка строк A..G
    c.polyline([(8, 196), (8, 4)], lw=c.lw() * 0.7)
    for rname, y in zip(row_names, rows):
        c.polyline([(6.5, y), (9.5, y)], lw=c.lw() * 0.7)
        c.label(3.0, y, rname, fs=7.8, italic=True)

    bw, bh = 52.0, 15.0
    dw, dh = 46.0, 18.0
    cr = 5.0

    # --- Столбец 01: Запуск и инициализация ---
    c.gost_terminator(cols[0], rows[0], 38, 11.5, "Начало", tag="A01")
    c.polyline([(cols[0], rows[0] - 5.75), (cols[0], rows[1] + bh / 2)])
    c.gost_process(cols[0], rows[1], bw, bh, "Инициализация\nCoordinator, Core Data\nи Keychain", tag="B01")
    c.polyline([(cols[0], rows[1] - bh / 2), (cols[0], rows[2] + bh / 2)])
    c.gost_process(cols[0], rows[2], bw, bh, "Загрузка Remote Config\n(apiWeeklyLimit)", tag="C01")
    c.polyline([(cols[0], rows[2] - bh / 2), (cols[0], rows[3] + dh / 2)])
    c.gost_decision(cols[0], rows[3], dw, dh, "Первый\nзапуск?", tag="D01")
    # Да -> E01 Onboarding
    c.label(cols[0] + 4.5, rows[3] - dh / 2 - 3.5, "Да", fs=7.0, ha="left")
    c.polyline([(cols[0], rows[3] - dh / 2), (cols[0], rows[4] + bh / 2)])
    c.gost_process(cols[0], rows[4], bw, bh, "Отображение\nOnboarding", tag="E01")
    c.polyline([(cols[0], rows[4] - bh / 2), (cols[0], rows[5] + cr)])
    c.gost_connector(cols[0], rows[5], cr, "A02")
    # Нет -> обход к соединителю F01
    c.label(cols[0] + dw / 2 + 2.0, rows[3] + 2.5, "Нет", fs=7.0, ha="left")
    c.arrow_poly([(cols[0] + dw / 2, rows[3]), (69, rows[3]), (69, rows[5]), (cols[0] + cr, rows[5])])

    # --- Столбец 02: Главный экран и маршрутизация ---
    c.gost_process(cols[1], rows[0], bw, bh, "Отображение Home\n(инструменты, история)", tag="A02")
    c.polyline([(cols[1], rows[0] - bh / 2), (cols[1], rows[1] + dh / 2)])
    c.gost_decision(cols[1], rows[1], dw, dh, "Выбран\nсценарий?", tag="B02")
    # Нет -> выход?
    c.label(cols[1] - dw / 2 - 2.0, rows[1] + 2.5, "Нет", fs=7.0, ha="right")
    c.arrow_poly([(cols[1] - dw / 2, rows[1]), (73, rows[1]), (73, rows[5]), (cols[1] - (dw - 6) / 2, rows[5])])
    c.gost_decision(cols[1], rows[5], dw - 6, dh, "Выход из\nприложения?", tag="F02")
    c.label(cols[1] + 4.0, rows[5] - dh / 2 - 3.0, "Да", fs=7.0, ha="left")
    c.polyline([(cols[1], rows[5] - dh / 2), (cols[1], rows[6] + 5.75)])
    c.gost_terminator(cols[1], rows[6], 38, 11.5, "Конец", tag="G02")
    # Нет -> соединитель A02 справа (без пересечений с A05/A06!)
    c.label(123.5, rows[5] + 3.3, "Нет", fs=6.6, ha="center")
    c.polyline([(cols[1] + (dw - 6) / 2, rows[5]), (131.5 - 4.4, rows[5])])
    c.gost_connector(131.5, rows[5], 4.4, "A02")

    # Да -> История Files?
    c.label(cols[1] + 4.0, rows[1] - dh / 2 - 3.0, "Да", fs=7.0, ha="left")
    c.polyline([(cols[1], rows[1] - dh / 2), (cols[1], rows[2] + dh / 2)])
    c.gost_decision(cols[1], rows[2], dw - 6, dh, "История\nFiles?", tag="C02")
    c.label(cols[1] + (dw - 6) / 2 + 0.8, rows[2] + 3.2, "Да", fs=6.6, ha="left")
    c.polyline([(cols[1] + (dw - 6) / 2, rows[2]), (131.5 - 4.4, rows[2])])
    c.gost_connector(131.5, rows[2], 4.4, "A06")

    # Нет -> Требуется Paywall?
    c.label(cols[1] + 4.0, rows[2] - dh / 2 - 3.0, "Нет", fs=7.0, ha="left")
    c.polyline([(cols[1], rows[2] - dh / 2), (cols[1], rows[3] + dh / 2)])
    c.gost_decision(cols[1], rows[3], dw - 6, dh, "Нужен\nPaywall?", tag="D02")
    c.label(cols[1] + (dw - 6) / 2 + 0.8, rows[3] + 3.2, "Да", fs=6.6, ha="left")
    c.polyline([(cols[1] + (dw - 6) / 2, rows[3]), (131.5 - 4.4, rows[3])])
    c.gost_connector(131.5, rows[3], 4.4, "A05")

    c.label(cols[1] + 4.0, rows[3] - dh / 2 - 3.0, "Нет", fs=7.0, ha="left")
    c.polyline([(cols[1], rows[3] - dh / 2), (cols[1], rows[4] + cr)])
    c.gost_connector(cols[1], rows[4], cr, "A03")

    # --- Столбец 03: Импорт и Anti-abuse Preflight ---
    c.gost_data(cols[2], rows[0], bw, bh, "Импорт файла\n(Files / Photos /\nScanner)", tag="A03")
    c.polyline([(cols[2], rows[0] - bh / 2), (cols[2], rows[1] + dh / 2)])
    c.gost_decision(cols[2], rows[1], dw - 4, dh, "Валиден и\n<= 60 МБ?", tag="B03")

    c.label(cols[2] + 4.0, rows[1] - dh / 2 - 3.0, "Да", fs=7.0, ha="left")
    c.polyline([(cols[2], rows[1] - dh / 2), (cols[2], rows[2] + dh / 2)])
    c.gost_decision(cols[2], rows[2], dw - 4, dh, "Квота\nдоступна?", tag="C03")

    c.label(cols[2] + 4.0, rows[2] - dh / 2 - 3.0, "Да", fs=7.0, ha="left")
    c.polyline([(cols[2], rows[2] - dh / 2), (cols[2], rows[3] + dh / 2)])
    c.gost_decision(cols[2], rows[3], dw - 4, dh, "Подпись /\nаннотация?", tag="D03")

    # Да -> E03 SignViewModel -> E04
    c.label(cols[2] + 4.0, rows[3] - dh / 2 - 3.0, "Да", fs=7.0, ha="left")
    c.polyline([(cols[2], rows[3] - dh / 2), (cols[2], rows[4] + bh / 2)])
    c.gost_process(cols[2], rows[4], bw, bh, "Подпись PDF\n(SignViewModel)", tag="E03", predefined=True)
    c.arrow_poly([(cols[2] + bw / 2, rows[4]), (cols[3] - bw / 2, rows[4])])

    # Нет (из D03) -> переход вверх по правому коридору x=198 в A04 (без пересечения E03->E04!)
    c.label(cols[2] + (dw - 4) / 2 + 1.5, rows[3] + 2.5, "Нет", fs=7.0, ha="left")
    c.arrow_poly([(cols[2] + (dw - 4) / 2, rows[3]), (198, rows[3]), (198, rows[0]), (cols[3] - bw / 2, rows[0])])

    # Ветви Нет из B03 и C03 -> по чистому левому коридору x=138.5 вниз в F03 -> A02
    c.gost_process(cols[2], rows[5], bw, bh, "Отображение ошибки\n(alertType, до сети)", tag="F03")
    c.label(142.2, rows[1] + 3.2, "Нет", fs=6.6, ha="center")
    c.arrow_poly([(cols[2] - (dw - 4) / 2, rows[1]), (138.5, rows[1]), (138.5, rows[5]), (cols[2] - bw / 2, rows[5])])
    c.label(142.2, rows[2] + 3.2, "Нет", fs=6.6, ha="center")
    c.polyline([(cols[2] - (dw - 4) / 2, rows[2]), (138.5, rows[2])])
    c.polyline([(cols[2], rows[5] - bh / 2), (cols[2], rows[6] + cr)])
    c.gost_connector(cols[2], rows[6], cr, "A02")

    # --- Столбец 04: CloudConvert API v2 + Proxy/Direct Fallback + Core Data ---
    c.gost_process(cols[3], rows[0], bw, bh, "Создание Job API v2\n(HTTPS proxy, 15 с)", tag="A04")
    c.polyline([(cols[3], rows[0] - bh / 2), (cols[3], rows[1] + dh / 2)])
    c.gost_decision(cols[3], rows[1], dw, dh, "Proxy OK\n(не 407)?", tag="B04")
    # Нет -> C04 directSession
    c.label(cols[3] + 4.0, rows[1] - dh / 2 - 3.0, "Нет", fs=7.0, ha="left")
    c.polyline([(cols[3], rows[1] - dh / 2), (cols[3], rows[2] + bh / 2)])
    c.gost_process(cols[3], rows[2], bw, bh, "Fallback directSession\n(таймаут 45 с)", tag="C04")
    c.polyline([(cols[3], rows[2] - bh / 2), (cols[3], rows[3] + bh / 2)])
    # Да -> обход C04 справа прямо к D04
    c.label(cols[3] + dw / 2 + 1.5, rows[1] + 2.5, "Да", fs=7.0, ha="left")
    c.arrow_poly([(cols[3] + dw / 2, rows[1]), (262, rows[1]), (262, rows[3]), (cols[3] + bw / 2, rows[3])])

    c.gost_process(cols[3], rows[3], bw, bh, "Опрос (polling)\nи загрузка результата", tag="D04", predefined=True)
    c.polyline([(cols[3], rows[3] - bh / 2), (cols[3], rows[4] + bh / 2)])
    c.gost_process(cols[3], rows[4], bw, bh, "Сохранение в Documents\nи Core Data (History)", tag="E04")
    c.polyline([(cols[3], rows[4] - bh / 2), (cols[3], rows[5] + bh / 2)])
    c.gost_data(cols[3], rows[5], bw, bh, "Показ результата\nи Share Sheet", tag="F04")
    c.polyline([(cols[3], rows[5] - bh / 2), (cols[3], rows[6] + cr)])
    c.gost_connector(cols[3], rows[6], cr, "A02")

    # --- Столбец 05: Подписка Adapty / StoreKit ---
    c.gost_process(cols[4], rows[0], bw, bh, "Загрузка Paywall\nи тарифов (Adapty)", tag="A05")
    c.polyline([(cols[4], rows[0] - bh / 2), (cols[4], rows[1] + dh / 2)])
    c.gost_decision(cols[4], rows[1], dw, dh, "Покупка /\nRestore?", tag="B05")
    # Нет -> по левому коридору x=267 прямо в G05 (A02), не мешая D05 [Нет]!
    c.label(cols[4] - dw / 2 - 1.5, rows[1] + 2.5, "Нет", fs=6.8, ha="right")
    c.arrow_poly([(cols[4] - dw / 2, rows[1]), (267, rows[1]), (267, rows[6]), (cols[4] - cr, rows[6])])

    c.label(cols[4] + 4.0, rows[1] - dh / 2 - 3.0, "Да", fs=7.0, ha="left")
    c.polyline([(cols[4], rows[1] - dh / 2), (cols[4], rows[2] + bh / 2)])
    c.gost_process(cols[4], rows[2], bw, bh, "Транзакция StoreKit /\nRestore (Adapty)", tag="C05", predefined=True)
    c.polyline([(cols[4], rows[2] - bh / 2), (cols[4], rows[3] + dh / 2)])
    c.gost_decision(cols[4], rows[3], dw, dh, "Доступ\nподтверждён?", tag="D05")
    c.label(cols[4] + 4.0, rows[3] - dh / 2 - 3.0, "Да", fs=7.0, ha="left")
    c.polyline([(cols[4], rows[3] - dh / 2), (cols[4], rows[4] + bh / 2)])
    c.gost_process(cols[4], rows[4], bw, bh, "Обновление статуса\nisPremium = true", tag="E05")
    c.polyline([(cols[4] - bw / 2, rows[4]), (267, rows[4])])

    c.label(cols[4] + dw / 2 + 1.5, rows[3] + 2.5, "Нет", fs=6.8, ha="left")
    c.arrow_poly([(cols[4] + dw / 2, rows[3]), (323, rows[3]), (323, rows[5]), (cols[4] + bw / 2, rows[5])])
    c.gost_process(cols[4], rows[5], bw, bh, "Показ ошибки\nAdaptyErrorManager", tag="F05")
    c.polyline([(cols[4], rows[5] - bh / 2), (cols[4], rows[6] + cr)])
    c.gost_connector(cols[4], rows[6], cr, "A02")

    # --- Столбец 06: История файлов Core Data ---
    c.gost_process(cols[5], rows[0], bw - 2, bh, "Загрузка истории\n(fetchAllHistoryItems)", tag="A06")
    c.polyline([(cols[5], rows[0] - bh / 2), (cols[5], rows[1] + dh / 2)])
    c.gost_decision(cols[5], rows[1], dw - 2, dh, "Просмотр /\nShare?", tag="B06")
    c.label(cols[5] + 4.0, rows[1] - dh / 2 - 3.0, "Да", fs=7.0, ha="left")
    c.polyline([(cols[5], rows[1] - dh / 2), (cols[5], rows[2] + bh / 2)])
    c.gost_process(cols[5], rows[2], bw - 2, bh, "QuickLook /\nShare Sheet", tag="C06")
    c.polyline([(cols[5], rows[2] - bh / 2), (cols[5], rows[3] + dh / 2)])
    c.label(cols[5] + (dw - 2) / 2 + 1.2, rows[1] + 2.5, "Нет", fs=7.0, ha="left")
    c.arrow_poly([(cols[5] + (dw - 2) / 2, rows[1]), (384, rows[1]), (384, rows[3]), (cols[5] + (dw - 2) / 2, rows[3])])

    c.gost_decision(cols[5], rows[3], dw - 2, dh, "Rename /\nDelete?", tag="D06")
    c.label(cols[5] + 4.0, rows[3] - dh / 2 - 3.0, "Да", fs=7.0, ha="left")
    c.polyline([(cols[5], rows[3] - dh / 2), (cols[5], rows[4] + bh / 2)])
    c.gost_process(cols[5], rows[4], bw - 2, bh, "Обновление Core Data\nи файлов Documents", tag="E06")
    c.polyline([(cols[5], rows[4] - bh / 2), (cols[5], rows[5] + cr)])
    c.label(cols[5] - (dw - 2) / 2 - 1.2, rows[3] + 2.5, "Нет", fs=6.8, ha="right")
    c.arrow_poly([(cols[5] - (dw - 2) / 2, rows[3]), (329, rows[3]), (329, rows[5]), (cols[5] - cr, rows[5])])
    c.gost_connector(cols[5], rows[5], cr, "A02")


# ==============================================================================
# 00 — ВЕДОМОСТЬ ГРАФИЧЕСКИХ ДОКУМЕНТОВ (А4 КНИЖНЫЙ, ГУИР.250541.000 Д1)
# ==============================================================================

SHEETS_SPEC = [
    ("01_use-case", "use-case", "ГУИР.250541.001 РР.1",
     [APP_LINE, "Диаграмма вариантов использования"], draw_use_case, 360.0, 200.0),
    ("02_class-domain", "class-domain", "ГУИР.250541.002 РР.2",
     [APP_LINE, "Диаграмма классов предметной области"], draw_class_domain, 350.0, 192.0),
    ("03_activity-convert-file", "activity-convert-file", "ГУИР.250541.003 СА.1",
     [APP_LINE, "Диаграмма активностей конвертации файла"], draw_activity_convert, 372.0, 204.0),
    ("04_activity-manage-subscription", "activity-manage-subscription", "ГУИР.250541.004 СА.2",
     [APP_LINE, "Диаграмма активностей управления подпиской"], draw_activity_subscription, 350.0, 196.0),
    ("05_sequence-convert-file", "sequence-convert-file", "ГУИР.250541.005 РР.3",
     [APP_LINE, "Диаграмма последовательности конвертации файла"], draw_sequence_convert, 376.0, 206.0),
    ("06_sequence-manage-subscription", "sequence-manage-subscription", "ГУИР.250541.006 РР.4",
     [APP_LINE, "Диаграмма последовательности управления подпиской"], draw_sequence_subscription, 360.0, 200.0),
    ("07_state-main-screen", "state-main-screen", "ГУИР.250541.007 РР.5",
     [APP_LINE, "Диаграмма состояний главного экрана"], draw_state_main, 354.0, 192.0),
    ("08_state-conversion-session", "state-conversion-session", "ГУИР.250541.008 РР.6",
     [APP_LINE, "Диаграмма состояний сессии конвертации"], draw_state_session, 364.0, 184.0),
    ("09_class-refined", "class-refined", "ГУИР.250541.009 РР.7",
     [APP_LINE, "Диаграмма классов уточнённая"], draw_class_refined, 386.0, 206.0),
    ("10_component", "component", "ГУИР.250541.010 С1",
     [APP_LINE, "Диаграмма компонентов"], draw_component, 386.0, 204.0),
    ("11_deployment", "deployment", "ГУИР.250541.011 С6",
     [APP_LINE, "Диаграмма развёртывания"], draw_deployment, 372.0, 194.0),
    ("12_program-flowchart", None, "ГУИР.250541.012 ПД",
     [APP_LINE, "Схема программы"], draw_program_flowchart, 390.0, 209.0),
]


def build_vedomost(pdf_path: Path):
    """Строит Ведомость документов (А4 книжный, форма по Приложению Д СТП 01-2024)."""
    fig, ax = create_a4_vedomost_sheet(
        code="ГУИР.250541.000 Д1",
        title_lines=[APP_LINE, "Ведомость документов"],
    )
    # Таблица внутри рамки: x in [20, 205] (185 мм), y in [45, 292] (247 мм)
    x0, x1, x2, x3 = 20.0, 68.0, 173.0, 205.0  # 48 / 105 / 32 мм = 185 мм
    y_top, y_bot = 292.0, 45.0
    hdr_h = 12.0

    # Вертикальные линии колонок
    ax.plot([x1, x1], [y_bot, y_top], color="black", lw=LW_FRAME)
    ax.plot([x2, x2], [y_bot, y_top], color="black", lw=LW_FRAME)
    # Линия под шапкой таблицы
    ax.plot([x0, x3], [y_top - hdr_h, y_top - hdr_h], color="black", lw=LW_FRAME)

    ax.text((x0 + x1) / 2, y_top - hdr_h / 2, "Обозначение", ha="center", va="center", fontsize=10.0, fontstyle="italic")
    ax.text((x1 + x2) / 2, y_top - hdr_h / 2, "Наименование", ha="center", va="center", fontsize=10.0, fontstyle="italic")
    ax.text((x2 + x3) / 2, y_top - hdr_h / 2, "Примечание", ha="center", va="center", fontsize=10.0, fontstyle="italic")

    # Список строк ведомости (ровно 29 строк по 8 мм = 232 мм + 3 мм до низа)
    rows: list[tuple[str, str, str, bool]] = [
        ("", "Графические документы", "", True),
    ]
    for _, _, code, title_lines, _, _, _ in SHEETS_SPEC:
        rows.append((code, title_lines[1], "Формат А3", False))

    rows.append(("", "", "", False))
    rows.append(("", "Текстовые и презентационные документы", "", True))
    rows.append(("250541_Отчёт_Л2", "Отчёт по лабораторной работе № 2 (SRS)", "12 с., А4", False))
    rows.append(("250541_Отчёт_Л3", "Отчёт по лабораторной работе № 3 (UML ч. 1)", "12 с., А4", False))
    rows.append(("250541_Отчёт_Л4", "Отчёт по лабораторной работе № 4 (UML ч. 2)", "11 с., А4", False))
    rows.append(("250541_Отчёт_Л5", "Отчёт по лабораторной работе № 5 (Реализация)", "12 с., А4", False))
    rows.append(("250541_Отчёт_Л6", "Отчёт по лабораторной работе № 6 (Тестирование)", "14 с., А4", False))
    rows.append(("250541_Презентация", "Презентация к защите проекта (.pptx)", "7 сл., 16:9", False))

    max_rows = 29
    row_h = (y_top - hdr_h - y_bot) / max_rows
    y_cur = y_top - hdr_h
    for i in range(max_rows):
        y_next = y_cur - row_h
        if i < max_rows - 1:
            ax.plot([x0, x3], [y_next, y_next], color="black", lw=LW_THIN)
        if i < len(rows):
            col_code, col_name, col_note, is_sec = rows[i]
            ym = (y_cur + y_next) / 2.0
            if is_sec:
                # Подчёркнутый заголовок раздела по центру средней графы (как в Приложении Д)
                ax.text((x1 + x2) / 2, ym, col_name, ha="center", va="center", fontsize=9.5, fontstyle="italic", fontweight="bold")
                ax.plot([x1 + 14, x2 - 14], [ym - 2.3, ym - 2.3], color="black", lw=LW_THIN)
            else:
                if col_code:
                    ax.text(x0 + 1.8, ym, col_code, ha="left", va="center", fontsize=8.3, fontstyle="italic")
                if col_name:
                    ax.text(x1 + 2.0, ym, col_name, ha="left", va="center", fontsize=8.5, fontstyle="italic")
                if col_note:
                    ax.text((x2 + x3) / 2, ym, col_note, ha="center", va="center", fontsize=8.3, fontstyle="italic")
        y_cur = y_next

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(pdf_path), format="pdf")
    plt.close(fig)


def main():
    OUT_PDF_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PNG_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Ведомость А4
    ved_pdf = OUT_PDF_DIR / "00_vedomost.pdf"
    build_vedomost(ved_pdf)
    pdf_order = [ved_pdf]

    # 2. Все 12 листов А3 + 11 безрамочных PNG
    for stem, png_stem, code, title_lines, fn, lw_u, lh_u in SHEETS_SPEC:
        pdf_path = OUT_PDF_DIR / f"{stem}.pdf"
        png_path = (OUT_PNG_DIR / f"{png_stem}.png") if png_stem else None
        # Для плотной Схемы программы чуть расширяем рабочее поле на левой половине не трогая штампы
        safe_box = (23.0, 64.0, 412.0, 275.0) if stem == "12_program-flowchart" else (26.0, 66.0, 409.0, 274.0)
        render_diagram_pair(
            fn, lw_u, lh_u,
            pdf_path=pdf_path, png_path=png_path,
            code=code, title_lines=title_lines,
            safe_box=safe_box,
        )
        pdf_order.append(pdf_path)

    # 3. Сводный альбом PDF
    album_path = OUT_PDF_DIR / "250541_Власов_РЕ_Схемы_ГОСТ_Альбом.pdf"
    writer = PdfWriter()
    for p in pdf_order:
        r = PdfReader(str(p))
        for page in r.pages:
            writer.add_page(page)
    with open(album_path, "wb") as f:
        writer.write(f)

    # 4. Автоматическая проверка физических размеров всех 13 листов
    print("=== ПРОВЕРКА ФИЗИЧЕСКИХ РАЗМЕРОВ PDF ===")
    for p in pdf_order:
        r = PdfReader(str(p))
        pg = r.pages[0]
        w_mm = float(pg.mediabox.width) * 25.4 / 72.0
        h_mm = float(pg.mediabox.height) * 25.4 / 72.0
        exp = (210.0, 297.0) if p.name == "00_vedomost.pdf" else (420.0, 297.0)
        assert abs(w_mm - exp[0]) < 0.3 and abs(h_mm - exp[1]) < 0.3, f"{p.name}: {w_mm:.1f}x{h_mm:.1f} != {exp}"
        print(f"  OK {p.name:36s} {w_mm:5.1f} x {h_mm:5.1f} mm  ({p.stat().st_size / 1024:5.1f} КБ)")
    print(f"  OK {album_path.name} ({len(pdf_order)} листов, {album_path.stat().st_size / 1024:.1f} КБ)")
    print(f"  OK Безрамочных PNG в {OUT_PNG_DIR}: {len(list(OUT_PNG_DIR.glob('*.png')))} шт.")


if __name__ == "__main__":
    main()
