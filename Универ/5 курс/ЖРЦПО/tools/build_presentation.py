"""Генератор презентации к защите проекта PDF Converter Mobile (ЖЦРПО, этапы 2–6).

Создаёт 16:9 презентацию 250541_Власов_РЕ_Презентация.pptx в чистом академическом стиле
(аналогично папке ЦОССИИ) с реальными UML-диаграммами, скриншотами iOS Simulator и графиками.
"""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image

JR = Path("/Users/roman/Documents/university/Универ/5 курс/ЖРЦПО")
FIGS = JR / "tools" / "generated_figures"
UML = FIGS / "gost"
OUT_PPTX = JR / "250541_Власов_РЕ_Презентация.pptx"

NAVY = RGBColor(0x0F, 0x2B, 0x4C)
BLUE = RGBColor(0x1E, 0x6B, 0xC8)
LIGHT_BG = RGBColor(0xF6, 0xF9, 0xFC)
CARD_BG = RGBColor(0xFF, 0xFF, 0xFF)
BORDER = RGBColor(0xD2, 0xDF, 0xEE)
TEXT = RGBColor(0x1A, 0x20, 0x2C)
MUTED = RGBColor(0x52, 0x60, 0x71)
GREEN = RGBColor(0x1E, 0x7E, 0x4F)
RED = RGBColor(0xC5, 0x30, 0x30)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Arial"


def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, subtitle: str, page_num: int):
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.1))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.28), Inches(11.3), Inches(0.65))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = FONT
    r.font.size = Pt(24)
    r.font.bold = True
    r.font.color.rgb = NAVY

    if subtitle:
        p2 = tf.add_paragraph()
        p2.space_before = Pt(2)
        r2 = p2.add_run()
        r2.text = subtitle
        r2.font.name = FONT
        r2.font.size = Pt(13)
        r2.font.color.rgb = MUTED

    # Slide badge / footer
    ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.08), Inches(10.0), Inches(0.3))
    p_f = ft.text_frame.paragraphs[0]
    rf = p_f.add_run()
    rf.text = "PDF Converter Mobile  |  ЖЦРПО (БГУИР, ФКСиС, гр. 250541)  |  Р. Е. Власов"
    rf.font.name = FONT
    rf.font.size = Pt(10)
    rf.font.color.rgb = MUTED

    pn = slide.shapes.add_textbox(Inches(12.0), Inches(7.05), Inches(0.8), Inches(0.3))
    p_n = pn.text_frame.paragraphs[0]
    p_n.alignment = PP_ALIGN.RIGHT
    rn = p_n.add_run()
    rn.text = f"{page_num}"
    rn.font.name = FONT
    rn.font.size = Pt(11)
    rn.font.bold = True
    rn.font.color.rgb = BLUE


def add_card(slide, left, top, width, height, title: str | None = None, bullets: list[str] | None = None,
             fill_color=CARD_BG, title_color=NAVY, body_size: int = 14):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.color.rgb = BORDER
    shape.line.width = Pt(1.0)

    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.22)
    tf.margin_right = Inches(0.22)
    tf.margin_top = Inches(0.18)
    tf.margin_bottom = Inches(0.15)

    first = True
    if title:
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = title
        r.font.name = FONT
        r.font.size = Pt(16)
        r.font.bold = True
        r.font.color.rgb = title_color
        first = False

    if bullets:
        for b in bullets:
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.space_before = Pt(6)
            r = p.add_run()
            r.text = f"–  {b}"
            r.font.name = FONT
            r.font.size = Pt(body_size)
            r.font.color.rgb = TEXT
    return shape


def add_picture_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float):
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    w = max_w
    h = w / ratio
    if h > max_h:
        h = max_h
        w = h * ratio
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def add_kpi_box(slide, left: float, top: float, width: float, height: float, value: str, label: str, accent=BLUE):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.adjustments[0] = 0.08
    box.fill.solid()
    box.fill.fore_color.rgb = CARD_BG
    box.line.color.rgb = accent
    box.line.width = Pt(1.5)

    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    r1 = p1.add_run()
    r1.text = value
    r1.font.name = FONT
    r1.font.size = Pt(24)
    r1.font.bold = True
    r1.font.color.rgb = accent

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(4)
    r2 = p2.add_run()
    r2.text = label
    r2.font.name = FONT
    r2.font.size = Pt(11.5)
    r2.font.color.rgb = MUTED


def build_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # SLIDE 1 — Title
    s = prs.slides.add_slide(blank)
    set_bg(s, NAVY)
    band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(6.85), Inches(13.333), Inches(0.65))
    band.fill.solid()
    band.fill.fore_color.rgb = BLUE
    band.line.fill.background()

    tb = s.shapes.add_textbox(Inches(0.85), Inches(1.2), Inches(11.6), Inches(4.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = "БГУИР  •  ФКСиС  •  Кафедра ЭВМ  •  ЖЦРПО"
    r0.font.name = FONT
    r0.font.size = Pt(14)
    r0.font.color.rgb = RGBColor(0x90, 0xC2, 0xF9)

    p1 = tf.add_paragraph()
    p1.space_before = Pt(18)
    r1 = p1.add_run()
    r1.text = "PDF Converter Mobile"
    r1.font.name = FONT
    r1.font.size = Pt(44)
    r1.font.bold = True
    r1.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.space_before = Pt(14)
    r2 = p2.add_run()
    r2.text = "Полный жизненный цикл разработки iOS-приложения:\nтребования → UML → архитектура и реализация → тестирование"
    r2.font.name = FONT
    r2.font.size = Pt(20)
    r2.font.color.rgb = RGBColor(0xE2, 0xEC, 0xF7)

    p3 = tf.add_paragraph()
    p3.space_before = Pt(42)
    r3 = p3.add_run()
    r3.text = "Выполнил: студент группы 250541 Р. Е. Власов\nПроверил: преподаватель Н. А. Искра\nМинск, 2026"
    r3.font.name = FONT
    r3.font.size = Pt(15)
    r3.font.color.rgb = RGBColor(0xC5, 0xD7, 0xEB)

    # SLIDE 2 — Vision, Domain & SRS (Lab 2)
    s = prs.slides.add_slide(blank)
    set_bg(s, LIGHT_BG)
    add_header(s, "Этап 2: Требования, предметная область и SRS",
               "Vision & Scope, анализ аналогов и спецификация по IEEE 29148", 2)

    add_kpi_box(s, 0.6, 1.2, 2.85, 1.15, "14 FR", "Функциональные требования")
    add_kpi_box(s, 3.68, 1.2, 2.85, 1.15, "9 NFR + 4 PR", "Качество и производительность")
    add_kpi_box(s, 6.76, 1.2, 2.85, 1.15, "12 UC", "Варианты использования")
    add_kpi_box(s, 9.84, 1.2, 2.89, 1.15, "60 МБ / 40", "Anti-abuse лимиты клиента")

    add_card(s, 0.6, 2.6, 5.95, 4.15, "Концепция и анализ аналогов", [
        "Единый iOS-инструмент цикла «импорт – обработка – история – шаринг».",
        "Сравнение Adobe Scan, iLovePDF и Smallpdf: взят короткий UX 2–4 шага и богатая матрица операций.",
        "Границы: клиент отвечает за UI, Core Data и preflight-лимиты; обработка вынесена в CloudConvert API v2.",
        "Макеты экранов (Onboarding, Home, Tools, Selection, Files, Edit/Sign, Paywall, Settings) в Figma.",
    ])
    add_card(s, 6.78, 2.6, 5.95, 4.15, "Ключевые требования SRS v2.1", [
        "FR-001–FR-008: импорт, конвертация, статусы, Core Data история, шаринг, PDF-инструменты и подпись.",
        "FR-009–FR-012: Paywall, покупка/restore (Adapty + StoreKit) и единая обработка ошибок ViewModel.",
        "FR-013–FR-014 (Anti-abuse): недельная квота apiWeeklyLimit (Remote Config) и порог 60 МБ до сети.",
        "Сквозная матрица трассируемости FR → UC → экран → UML → тест-кейсы.",
    ])

    # SLIDE 3 — UML Behavioral & Structural Models (Labs 3–4)
    s = prs.slides.add_slide(blank)
    set_bg(s, LIGHT_BG)
    add_header(s, "Этапы 3–4: Проектирование системы в UML (11 диаграмм + ГОСТ)",
               "PlantUML исходники + векторные ч/б листы А3 по СТП 01-2024 и ГОСТ 19.701-90", 3)

    add_card(s, 0.6, 1.2, 5.9, 5.6, "Sequence: Конвертация и anti-abuse проверки", None)
    add_picture_fit(s, UML / "sequence-convert-file.png", 0.75, 1.75, 5.6, 4.9)

    add_card(s, 6.75, 1.2, 5.98, 3.05, "Component: Слои и внешние интеграции", None)
    add_picture_fit(s, UML / "component.png", 6.9, 1.72, 5.68, 2.42)

    add_card(s, 6.75, 4.42, 5.98, 2.38, "Покрытие методики UML и ГОСТ (13 листов)", [
        "Модель предметной области (Class Domain) + глоссарий (20 терминов).",
        "Use Case (UC-01–UC-12), Flow of Events (A1–A4, B1–B2, C1), Activity (2), Sequence (2).",
        "State (2), Class Refined, Component, Deployment + Схема программы (ГОСТ 19.701-90) и Д1.",
    ], body_size=12.5)

    # SLIDE 4 — Architecture & Implementation (Lab 5)
    s = prs.slides.add_slide(blank)
    set_bg(s, LIGHT_BG)
    add_header(s, "Этап 5: Архитектура и реализация (MVVM + Coordinator)",
               "SwiftUI, паттерны проектирования, сетевой слой CloudConvert и Style Guide", 4)

    add_card(s, 0.6, 1.2, 5.4, 5.55, "Инженерная архитектура и паттерны", [
        "MVVM + Coordinator: Views декларативны; логика во ViewModel; навигация в Coordinator.",
        "Persistence: FilesHistoryService (Repository) поверх Core Data (History.xcdatamodeld) и Documents.",
        "NetworkService (HttpClient): HTTPS-прокси (15 с) с автоматическим fallback на direct (45 с), URLSessionTaskDelegate и redaction секретов/JSON в логах (<redacted>).",
        "Паттерны: Repository, Facade (PurchaseManager), Adapter (AdaptyErrorManager, TaskType), Observer (Combine), Guard Clauses, Extract Method.",
        "ConfigValues: безопасный fallback isRunningTests для автономного XCTest.",
    ], body_size=13)

    add_card(s, 6.2, 1.2, 6.53, 5.55, "Реализованные экраны (iPhone 17 Pro, iOS 27.0)", None)
    add_picture_fit(s, FIGS / "fig_l5_screens_core.png", 6.32, 1.78, 6.3, 4.85)

    # SLIDE 5 — Live CloudConvert E2E & Screens
    s = prs.slides.add_slide(blank)
    set_bg(s, LIGHT_BG)
    add_header(s, "Этап 6: Живой E2E-прогон CloudConvert API v2 и интерфейсов",
               "6 реальных заданий через прокси (Route: proxy) + сохранение в Core Data", 5)

    add_card(s, 0.6, 1.2, 5.85, 5.55, "Реальные задачи CloudConvert API v2 (13.12.2026)", [
        "TXT → PDF (Report 2026.txt): 5 437 Б, 1 стр., 8,37 с – Pass.",
        "JPG → PDF (photo_sample.jpg): 16 230 Б, 1 стр., 4,87 с – Pass.",
        "Merge 3 PDFs (part1..3.pdf): 21 725 Б, 3 стр., 4,81 с – Pass.",
        "Compress PDF (web): 8 127 → 4 075 Б (−49,9 %), 5,48 с – Pass.",
        "Archive ZIP (2 файла): 299 Б, сигнатура PK, 5,79 с – Pass.",
        "Повреждённый PDF → Compress: CREATE_FAILED перехвачен без crash – Pass.",
        "Перезапуск приложения: 5 / 5 файлов сохранены в Core Data (Files).",
    ], body_size=13.5)

    add_card(s, 6.65, 1.2, 6.08, 5.55, "Сценарий Selection и тёмная тема", None)
    add_picture_fit(s, FIGS / "fig_l5_screens_flow.png", 6.78, 1.78, 5.82, 4.85)

    # SLIDE 6 — Test Results, Performance & Multi-Device
    s = prs.slides.add_slide(blank)
    set_bg(s, LIGHT_BG)
    add_header(s, "Этап 6: Итоги тестирования и метрики PR-001–PR-004",
               "115 unit-тестов (100 % Pass) + 128 кейсов каталога (78 Pass / 8 Fail / 42 Blocked)", 6)

    add_kpi_box(s, 0.6, 1.15, 2.85, 1.05, "115 / 115", "Unit-тесты (0,515 с)", GREEN)
    add_kpi_box(s, 3.68, 1.15, 2.85, 1.05, "78 / 86", "Pass (90,7 % выполн.)", BLUE)
    add_kpi_box(s, 6.76, 1.15, 2.85, 1.05, "0 Crit/Blk", "6 открытых (2 Med, 4 Low)", GREEN)
    add_kpi_box(s, 9.84, 1.15, 2.89, 1.05, "42 Blocked", "Камера / Sandbox / Дашборд", MUTED)

    add_card(s, 0.6, 2.38, 12.13, 4.45, "Статистика по наборам и сравнение задержек с допусками SRS", None)
    add_picture_fit(s, FIGS / "fig_l6_test_summary.png", 0.78, 2.92, 11.77, 3.82)

    # SLIDE 7 — Multi-Device, Defects & Roadmap
    s = prs.slides.add_slide(blank)
    set_bg(s, LIGHT_BG)
    add_header(s, "Дефекты, мультидевайс-проверка и план развития",
               "Честная фиксация найденных проблем и конкретные шаги следующей итерации", 7)

    add_card(s, 0.6, 1.2, 6.1, 3.15, "Выявленные дефекты (6 открытых, 1 исправлен)", [
        "DEF-000 (High, Исправлен): восстановлен fallback Config.swift и тест URL Config.limit.",
        "DEF-001 (Med): Dynamic Type (accessibility-large) переносит RU TabBar; усечение «сжим...» и «Аутентификац / ия».",
        "DEF-003 (Med): renameHistoryItem пропускает имя из пробелов без валидации.",
        "DEF-002 / 004 / 005 / 006 (Low): Auto Dark Mode, коллизия имён в Documents, опечатка «occured», проверка 0 Б.",
    ], body_size=12.5)

    add_card(s, 0.6, 4.5, 6.1, 2.3, "Направления дальнейшего развития", [
        "Исправить DEF-001–DEF-006 (валидация rename, уникальные пути, Dynamic Type TabBar).",
        "Провести TestFlight-прогон на физическом iPhone (Scanner, Sandbox, Amplitude/Crashlytics).",
        "Добавить XCUITest в Codemagic CI и мигрировать обработку PDF на собственный backend.",
    ], body_size=12.5)

    add_card(s, 6.9, 1.2, 5.83, 5.6, "Проверка на iPhone SE 3, iPhone 17 Pro и iPad Pro 13\"", None)
    add_picture_fit(s, FIGS / "fig_l6_multidevice.png", 7.02, 1.78, 5.6, 4.88)

    prs.save(str(OUT_PPTX))
    print(f"Saved {OUT_PPTX} ({len(prs.slides)} slides, {OUT_PPTX.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    build_presentation()
