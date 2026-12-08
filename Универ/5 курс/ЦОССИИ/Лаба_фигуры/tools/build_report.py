"""Сборка отчёта Отчёт.docx в формате БГУИР (Times New Roman 14 pt, поля 2/2/2/1.5 см).

Все числовые результаты скрипт читает из results/results.json, results/stress_test.md
и results/report/overexposure_stats.json, поэтому таблицы всегда совпадают с последним прогоном.
Запуск: python tools/build_report.py
"""
import json
import os

import numpy as np
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # папка Лаба_фигуры/
RES = os.path.join(ROOT, "results")                                 # папка с графиками и JSON
OUT_PATH = os.path.join(ROOT, "Отчёт.docx")                         # итоговый документ Word

# Цветовая палитра оформления документа
DARK = RGBColor(0x1B, 0x2A, 0x4A)   # тёмно-синий акцент для заголовков и формул
MUTED = RGBColor(0x44, 0x44, 0x44)  # серый для подписей к рисункам и колонтитулов
BLACK = RGBColor(0x00, 0x00, 0x00)  # основной текст


def set_cell_shading(cell, fill_hex: str):
    """Задаёт фоновую заливку ячейки таблицы Word через XML-элемент w:shd."""
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=70, bottom=70, left=105, right=105):
    """Задаёт внутренние отступы ячейки в единицах dxa (1 pt = 20 dxa)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, color="B8C4D4", sz="4"):
    """Добавляет тонкие внешние и внутренние границы таблицы."""
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    table._tbl.tblPr.append(borders)


def remove_table_borders(table):
    """Скрывает все границы таблицы (для формул и блока подписей на титульнике)."""
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
        '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    table._tbl.tblPr.append(borders)


def add_page_number_field(run):
    """Вставляет динамическое поле Word PAGE для автоматической нумерации страниц."""
    fld_begin = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instr = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fld_sep = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fld_end = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.extend([fld_begin, instr, fld_sep, fld_end])


def style_run(run, size=14, bold=False, italic=False, color=BLACK, font="Times New Roman"):
    """Настраивает шрифт, кегль, начертание и цвет фрагмента текста."""
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    return run


def add_p(doc, text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=1.25, before=0, after=5,
          line=1.18, size=14, bold=False, italic=False, color=BLACK, keep_next=False):
    """Добавляет абзац с заданными отступами, интервалом и стилем."""
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.first_line_indent = Cm(indent) if indent else Cm(0)
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.keep_with_next = keep_next
    if text:
        style_run(p.add_run(text), size=size, bold=bold, italic=italic, color=color)
    return p


def add_bullet(doc, lead: str, body: str, size=13.5):
    """Добавляет пункт маркированного списка с жирным заголовком и маркером '•'."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.left_indent = Cm(1.25)
    pf.first_line_indent = Cm(-0.42)
    pf.space_before = Pt(1)
    pf.space_after = Pt(3)
    pf.line_spacing = 1.16
    style_run(p.add_run("• "), size=size, bold=True, color=DARK)
    if lead:
        style_run(p.add_run(lead), size=size, bold=True)
    style_run(p.add_run(body), size=size)
    return p


def add_h1(doc, text: str, page_break=False):
    """Заголовок раздела первого уровня с нижней линией; page_break_before без пустых страниц."""
    p = add_p(doc, text, align=WD_ALIGN_PARAGRAPH.LEFT, indent=0, before=0 if page_break else 13,
              after=6, line=1.15, size=15.5, bold=True, color=DARK, keep_next=True)
    if page_break:
        p.paragraph_format.page_break_before = True
    bdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        '<w:bottom w:val="single" w:sz="6" w:space="3" w:color="1B2A4A"/>'
        '</w:pBdr>'
    )
    p._p.get_or_add_pPr().append(bdr)
    return p


def add_h2(doc, text: str):
    """Заголовок подраздела (не отрывается от следующего абзаца)."""
    return add_p(doc, text, align=WD_ALIGN_PARAGRAPH.LEFT, indent=0, before=10, after=4,
                 line=1.15, size=14, bold=True, color=DARK, keep_next=True)


def add_formula(doc, expr: str, num: str = "", note: str = ""):
    """Выделенный блок с центрированной формулой и номером справа."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    remove_table_borders(tbl)
    c0, c1 = tbl.rows[0].cells
    c0.width = Cm(15.2)
    c1.width = Cm(2.0)
    set_cell_shading(c0, "F4F7FB")
    set_cell_shading(c1, "F4F7FB")
    set_cell_margins(c0, top=80, bottom=80, left=130, right=60)
    set_cell_margins(c1, top=80, bottom=80, left=40, right=100)
    c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(0)
    style_run(p0.add_run(expr), size=13, italic=True, color=DARK)
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(0)
    p1.paragraph_format.space_after = Pt(0)
    if num:
        style_run(p1.add_run(f"({num})"), size=12, color=MUTED)
    if note:
        add_p(doc, note, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=0, before=2, after=5,
              line=1.14, size=12.5, color=MUTED)
    else:
        add_p(doc, "", indent=0, before=0, after=3, size=4)


def add_note_box(doc, title: str, text: str):
    """Акцентная врезка с левой синей полосой для технических пояснений."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.rows[0].cells[0]
    cell.width = Cm(17.2)
    set_cell_shading(cell, "EEF3F9")
    set_cell_margins(cell, top=85, bottom=85, left=150, right=130)
    cell._tc.get_or_add_tcPr().append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        '<w:top w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/>'
        '<w:left w:val="single" w:sz="18" w:space="0" w:color="1B2A4A"/>'
        '</w:tcBorders>'
    ))
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.15
    style_run(p.add_run(title + " "), size=12.5, bold=True, color=DARK)
    style_run(p.add_run(text), size=12.5, color=BLACK)
    add_p(doc, "", indent=0, before=0, after=4, size=4)


def add_table(doc, headers: list, rows: list, widths_cm=None, caption=None,
              font_size=10.5, align_cols=None, after_space: bool = True):
    """Строит таблицу с повторяющейся шапкой, запретом разрыва строк и зеброй."""
    if caption:
        add_p(doc, caption, align=WD_ALIGN_PARAGRAPH.LEFT, indent=0, before=5, after=3,
              line=1.1, size=12, italic=True, color=MUTED, keep_next=True)
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)
    if widths_cm:
        twips = [int(round(w * 567)) for w in widths_cm]
        tblPr = tbl._tbl.tblPr
        for tag in ("w:tblW", "w:tblLayout"):
            old = tblPr.find(qn(tag))
            if old is not None:
                tblPr.remove(old)
        tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{sum(twips)}" w:type="dxa"/>'))
        tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
        old_grid = tbl._tbl.find(qn("w:tblGrid"))
        if old_grid is not None:
            tbl._tbl.remove(old_grid)
        cols_xml = "".join(f'<w:gridCol w:w="{tw}"/>' for tw in twips)
        tblPr.addnext(parse_xml(f'<w:tblGrid {nsdecls("w")}>{cols_xml}</w:tblGrid>'))
    for r_idx, row in enumerate(tbl.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))                     # строка не разрывается на две страницы
        if r_idx == 0:
            trPr.append(OxmlElement("w:tblHeader"))                 # шапка повторяется при переносе
    for j, h in enumerate(headers):
        cell = tbl.rows[0].cells[j]
        if widths_cm:
            cell.width = Cm(widths_cm[j])
        set_cell_shading(cell, "DCE6F2")
        set_cell_margins(cell, top=55, bottom=55, left=75, right=75)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.08
        style_run(p.add_run(str(h)), size=font_size, bold=True, color=DARK)
    for i, rdata in enumerate(rows):
        bg = "F8FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(rdata):
            cell = tbl.rows[i + 1].cells[j]
            if widths_cm:
                cell.width = Cm(widths_cm[j])
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=46, bottom=46, left=75, right=75)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = align_cols[j] if align_cols else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            style_run(p.add_run(str(val)), size=font_size)
    if after_space:
        add_p(doc, "", indent=0, before=0, after=3, size=4)
    return tbl


def add_figure(doc, img_path: str, caption: str, width_cm: float = 16.0):
    """Вставляет центрированный рисунок, привязанный к подписи под ним."""
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(5)
    p_img.paragraph_format.space_after = Pt(2.5)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(img_path, width=Cm(width_cm))
    add_p(doc, caption, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, before=0, after=6,
          line=1.12, size=11.5, italic=True, color=MUTED)


def parse_stress_tables(md_path: str) -> dict:
    """Извлекает строки Markdown-таблиц из results/stress_test.md."""
    with open(md_path, encoding="utf-8") as f:
        txt = f.read()
    out = {}
    for block in txt.split("\n## ")[1:]:
        lines = [line.strip() for line in block.strip().splitlines() if line.strip()]
        title = lines[0]
        rows = [
            [cell.strip() for cell in line.strip("|").split("|")]
            for line in lines
            if line.startswith("|") and not line.startswith("|---") and "значение" not in line
        ]
        out[title] = rows
    return out


def build():
    """Читает актуальные данные из results/ и собирает Отчёт.docx."""
    with open(os.path.join(RES, "results.json"), encoding="utf-8") as f:
        results = json.load(f)
    with open(os.path.join(ROOT, "labels.json"), encoding="utf-8") as f:
        dups = json.load(f)["_duplicates"]
    with open(os.path.join(RES, "report", "overexposure_stats.json"), encoding="utf-8") as f:
        ov_stats = json.load(f)
    unique_names = sorted(k for k in results if k not in dups)
    stress = parse_stress_tables(os.path.join(RES, "stress_test.md"))

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(2.0)
    sec.right_margin = Cm(1.5)
    sec.different_first_page_header_footer = True                   # на титульном листе номера нет

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_pg = fp.add_run()
    style_run(r_pg, size=11.5, color=MUTED)
    add_page_number_field(r_pg)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)

    # ==================== ТИТУЛЬНЫЙ ЛИСТ ====================
    add_p(doc, "Министерство образования Республики Беларусь", WD_ALIGN_PARAGRAPH.CENTER, 0, 0, 2, 1.15, 13.5)
    add_p(doc, "Учреждение образования", WD_ALIGN_PARAGRAPH.CENTER, 0, 0, 2, 1.15, 13.5)
    add_p(doc, "БЕЛОРУССКИЙ ГОСУДАРСТВЕННЫЙ УНИВЕРСИТЕТ\nИНФОРМАТИКИ И РАДИОЭЛЕКТРОНИКИ",
          WD_ALIGN_PARAGRAPH.CENTER, 0, 2, 6, 1.15, 14, bold=True)
    add_p(doc, "Факультет компьютерных систем и сетей", WD_ALIGN_PARAGRAPH.CENTER, 0, 2, 2, 1.15, 13.5)
    add_p(doc, "Кафедра электронных вычислительных машин", WD_ALIGN_PARAGRAPH.CENTER, 0, 0, 4, 1.15, 13.5)

    for _ in range(4):
        add_p(doc, "", indent=0, after=6, size=12)

    add_p(doc, "ОТЧЁТ ПО ЛАБОРАТОРНОЙ РАБОТЕ", WD_ALIGN_PARAGRAPH.CENTER, 0, 0, 6, 1.15, 16, bold=True, color=DARK)
    add_p(doc, "по дисциплине «Цифровая обработка сигналов и изображений»", WD_ALIGN_PARAGRAPH.CENTER, 0, 0, 6, 1.15, 14.5)
    add_p(doc, "по теме:", WD_ALIGN_PARAGRAPH.CENTER, 0, 2, 6, 1.15, 14)
    add_p(doc, "«Поиск и распознавание геометрических фигур\nбез использования цвета методом аффинно-нормированного\nспектра вращательной симметрии»",
          WD_ALIGN_PARAGRAPH.CENTER, 0, 0, 10, 1.22, 16.5, bold=True)

    for _ in range(4):
        add_p(doc, "", indent=0, after=6, size=12)

    sign = doc.add_table(rows=1, cols=2)
    sign.alignment = WD_TABLE_ALIGNMENT.CENTER
    sign.autofit = False
    remove_table_borders(sign)
    sc0, sc1 = sign.rows[0].cells
    sc0.width = Cm(9.5)
    sc1.width = Cm(7.7)
    p_s = sc1.paragraphs[0]
    p_s.paragraph_format.line_spacing = 1.25
    style_run(p_s.add_run("Выполнил:\n"), size=13.5, bold=True)
    style_run(p_s.add_run("студент группы 250541\nВласов Р. Е.\n\n"), size=13.5)
    style_run(p_s.add_run("Проверил:\n"), size=13.5, bold=True)
    style_run(p_s.add_run("Перцев Д. Ю."), size=13.5)

    for _ in range(4):
        add_p(doc, "", indent=0, after=6, size=12)

    add_p(doc, "Минск 2026", WD_ALIGN_PARAGRAPH.CENTER, 0, 0, 0, 1.15, 14)

    # ==================== СОДЕРЖАНИЕ ====================
    add_h1(doc, "Содержание", page_break=True)
    toc = [
        "1. Цель работы и постановка задачи",
        "2. Анализ датасета и выбор подхода",
        "3. Описание метода (АНСС)",
        "   3.1. Предобработка: яркость, пересветы и гомоморфный фильтр",
        "   3.2. Текстурные признаки без цвета",
        "   3.3. Генерация гипотез алгоритмом k-средних",
        "   3.4. Аффинное отбеливание и спектр симметрии",
        "   3.5. Проверка объектности по двум каналам границ",
        "   3.6. Второй проход (объяснение остатка) и деформируемый шаблон",
        "   3.7. Классификация k-средних с теоретическим стартом",
        "4. Программная реализация и параметры",
        "5. Результаты на реальном датасете",
        "   5.1. Удаление фона (папка results/no_bg/)",
        "   5.2. Метрики качества и матрица ошибок",
        "6. Сравнение, тест пересветов и стресс-тест",
        "   6.1. Сравнение с approxPolyDP",
        "   6.2. Сквозной тест удаления пересветов и бликов",
        "   6.3. Синтетический стресс-тест",
        "7. Ограничения метода",
        "Заключение",
        "Список использованных источников",
    ]
    for line in toc:
        is_sub = line.startswith("   ")
        add_p(doc, line.strip(), WD_ALIGN_PARAGRAPH.LEFT, indent=0.9 if is_sub else 0.0,
              before=1, after=2.5, line=1.18, size=13 if is_sub else 13.5, bold=not is_sub)

    # ==================== 1. ПОСТАНОВКА ЗАДАЧИ ====================
    add_h1(doc, "1. Цель работы и постановка задачи", page_break=True)
    add_p(doc,
          "Задача работы: найти на фотографиях плоские геометрические фигуры трёх типов "
          "(круг, квадрат, шестиугольник), убрать шум и фон, обработать пересветы и подписать "
          "каждую фигуру. Программу нужно написать на Python без учёта цвета и без нейросетей.")
    add_p(doc, "Ограничения из задания:")
    add_bullet(doc, "Три класса: ", "круг, квадрат и шестиугольник (в тексте задания указан термин «шестигранник»; для плоской 2D-фигуры в отчёте используется «шестиугольник», подпись меняется одной строкой в shapes/config.py). Посторонние предметы программа пропускает.")
    add_bullet(doc, "Запрет на цвет: ", "синий цвет объекта не доказывает, что перед нами фигура. Цвет отбрасываем на первом шаге.")
    add_bullet(doc, "Предобработка: ", "сглаживание фильтром Гаусса, удаление фона, обработка пересветов и неравномерного света.")
    add_bullet(doc, "Кластеризация: ", "использование метода k-средних по рекомендации курса. Обучать нейросеть на 9 уникальных кадрах бессмысленно.")
    add_bullet(doc, "Выходные файлы: ", "подписанные исходные фото (results/), очищенные кадры с чёрным фоном I_clean = I · M (results/no_bg/), 8-шаговые панели этапов (results/debug/) и таблица метрик.")

    # ==================== 2. АНАЛИЗ ДАТАСЕТА ====================
    add_h1(doc, "2. Анализ датасета и выбор подхода")
    add_p(doc,
          "В папке датасета лежит 11 JPEG-файлов. Проверка хешей MD5 выявила две точные копии: "
          "1695138157734.jpg повторяет 1695128011374.jpg (MD5: 992a3994...), "
          "1695138157743.jpg повторяет 1695128011387.jpg (MD5: 07f126e7...). "
          "Скрипт обрабатывает все 11 файлов, но копии кеширует по MD5. Метрики мы считаем "
          "отдельно для 9 уникальных фото (44 фигуры) и для полного комплекта из 11 файлов (54 фигуры).")

    ds_rows = [
        ("1695128011374.jpg", "4624x2080", "5 (0 / 4 / 1)", "Наложение плиток, узор «робот»"),
        ("1695128011387.jpg", "4624x2080", "5 (0 / 4 / 1)", "Наложение плиток, узор «робот», сдвиг ракурса"),
        ("1695138157752.jpg", "2080x4624", "6 (2 / 2 / 2)", "Белый кабель, пульт Epson, рельефный круг «0»"),
        ("1695138157765.jpg", "2080x4624", "6 (2 / 2 / 2)", "Белый кабель, пульт Epson, лёгкий сдвиг"),
        ("1695138157776.jpg", "2080x4624", "6 (2 / 2 / 2)", "Белый кабель, фактурное дерево"),
        ("1695138157785.jpg", "2080x4624", "6 (2 / 2 / 2)", "Кабель и край синего коврика снизу слева"),
        ("1695138157794.jpg", "2080x4624", "6 (2 / 2 / 2)", "Край синего коврика (проверка отказа от цвета)"),
        ("1695138157805.jpg", "2080x4624", "3 (1 / 2 / 0)", "Три отдельные плитки на столе"),
        ("1725544579789.jpg", "960x1280",  "1 (0 / 1 / 0)", "Тетрадь в клетку, текст ручкой, камуфляж"),
    ]
    add_table(
        doc,
        ["Файл (уникальный)", "Размер, px", "Фигур (Кр/Кв/Ш)", "Особенности сцены"],
        ds_rows,
        widths_cm=[4.5, 2.5, 3.0, 7.2],
        caption="Таблица 1 - Состав 9 уникальных фото (44 фигуры: 11 кругов, 21 квадрат, 12 шестиугольников)",
        font_size=10.5,
        align_cols=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
    )

    add_p(doc, "Замеры по исходным файлам показали три факта:")
    add_bullet(doc, "Яркость фигур и стола совпадает. ", "В оттенках серого на кадре 1695138157794.jpg медиана яркости плиток равна 114.1, медиана дерева равна 121.6. Гистограммы перекрываются, поэтому порог Оцу сливает фигуры со столом.")
    add_bullet(doc, "Текстура разделяет их в 13.5 раза. ", "Пластик гладкий (медиана текстуры 0.10), а дерево, тетрадная сетка и камуфляж зернистые (на дереве 1.35).")
    add_bullet(doc, "Пересветы на реальных кадрах редкие. ", "В канале яркости Rec. 601 максимум составляет Y = 252.6 на 1695138157765.jpg (меньше 0.0001 % пикселей в полном размере и 0 px после сжатия до 1600 px). Мешает плавная неравномерность света. Чтобы проверить удаление жёстких бликов, мы провели отдельный тест с синтетической вспышкой (раздел 6.2).")

    add_figure(
        doc,
        os.path.join(RES, "report", "why_texture.png"),
        "Рисунок 1 - Кадр 1695138157794.jpg: порог HSV по синему захватывает коврик, "
        "Оцу по яркости сливает плитки с деревом, медианная текстура (без цвета) разделяет пластик и фон (13.5x)",
        width_cm=16.5,
    )

    avoid_rows = [
        ("cv2.approxPolyDP + счёт вершин", "Зависит от порога eps, ошибается на скруглённых и срезанных углах (выдаёт 5 вершин вместо 4). Оставлен как базовая линия для сравнения."),
        ("cv2.HoughCircles / matchShapes", "Готовые функции без контроля логики; чувствительны к наклону камеры и разрывам контура."),
        ("Порог по синему цвету (HSV)", "Нарушает запрет на цвет и ловит синий коврик в кадрах 785 и 794."),
        ("Нейросети (CNN / YOLO / SAM)", "Для 9 уникальных фото избыточны; обучение своей модели даст переобучение."),
    ]
    add_table(
        doc,
        ["Метод", "Почему не взяли в основной конвейер"],
        avoid_rows,
        widths_cm=[5.5, 11.7],
        caption="Таблица 2 - Стандартные методы, исключённые из распознавания",
        font_size=10.8,
        align_cols=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
    )

    # ==================== 3. ОПИСАНИЕ МЕТОДА ====================
    add_h1(doc, "3. Описание метода (АНСС)", page_break=True)
    add_p(doc,
          "Мы построили двухэтапный конвейер: генерация гипотез + проверка формой и текстурой, "
          "затем классификация по аффинно-нормированному спектру вращательной симметрии (АНСС). "
          "Условие о трёх классах работает дважды: отсеивает лишние пятна на этапе поиска и задаёт "
          "имена кластерам при распознавании. Внутри сошлись темы обоих семестров: ряд Фурье из "
          "первого семестра, ДПФ-фильтрация, морфология, watershed и моменты области из второго.")

    add_h2(doc, "3.1. Предобработка: яркость, пересветы и гомоморфный фильтр")
    add_p(doc,
          "Кадр сжимается по длинной стороне до 1600 px методом INTER_AREA (усреднение без алиасинга). "
          "Благодаря этому все радиусы и пороги работают на фото любого разрешения. Первым действием "
          "модуль preprocessing.py вычисляет яркость по Rec. 601:")
    add_formula(doc, "Y = 0.299 · R + 0.587 · G + 0.114 · B", "1")
    add_p(doc,
          "Цвет дальше не участвует. Исходный BGR хранится только для рисования подписей в конце. "
          "Насыщенные пиксели (Y ≥ 250) попадают в бинарную маску пересветов. Мы расширяем её ядром "
          "5x5, чтобы захватить ореол, и восстанавливаем яркость по окрестности методом Телеа "
          "(cv2.inpaint). После этого фильтр Гаусса (σ = 0.8) снимает мелкий шум матрицы.")
    add_p(doc,
          "Для выравнивания света (заметного на фото с тетрадью) работает гомоморфная фильтрация. "
          "Изображение представляется произведением освещённости и отражения f(x, y) = i(x, y) · r(x, y). "
          "Логарифм переводит произведение в сумму: ln(f) = ln(i) + ln(r). В частотной области 2D ДПФ "
          "спектр умножается на фильтр:")
    add_formula(
        doc,
        "H(u, v) = (γ_H − γ_L) · [ 1 − exp( −D²(u, v) / (2 · D₀²) ) ] + γ_L",
        "2",
        "Здесь γ_L = 0.3 ослабляет низкие частоты освещения, γ_H = 1.0 сохраняет детали, "
        "D₀ = 0.01 задаёт частоту среза. Зеркальное дополнение краёв (pad = L // 8) убирает звон ДПФ.",
    )

    add_h2(doc, "3.2. Текстурные признаки без цвета")
    add_p(doc,
          "Для каждого пикселя модуль features.py собирает вектор из 4 стандартизованных признаков "
          "(нулевое среднее, единичное СКО): сглаженная энергия высоких частот "
          "hp = |Y − Gauss(Y, σ=1.5)|; локальное СКО в окне 5x5; логарифмическая яркость после "
          "гомоморфного фильтра; медианная текстура (медиана hp в окне 15x15).")
    add_note_box(
        doc,
        "Почему медианная текстура:",
        "Внутри плиток нанесены цифры и рельефный узор. Это тонкие линии с сильным градиентом. "
        "Размытие Гаусса размазывает их и рвёт маску плитки. В окне 15x15 тонкая линия занимает "
        "меньше половины пикселей, поэтому медиана гасит её. Зерно дерева покрывает окно целиком "
        "и сохраняет высокое значение.",
    )

    add_h2(doc, "3.3. Генерация гипотез алгоритмом k-средних")
    add_p(doc,
          "Алгоритм Ллойда с инициализацией k-means++ написан в shapes/kmeans.py на чистом NumPy "
          "(без scikit-learn). Квадраты расстояний считаются через матричное умножение "
          "‖x − c‖² = ‖x‖² − 2 x·cᵀ + ‖c‖² порциями по 500 000 пикселей для экономии памяти.")
    add_p(doc,
          "Одна карта сегментации не справляется со всеми сценами сразу: рядом с ярким пультом "
          "при K = 2 плитки сливаются со столом, а на тетради разделяет яркость. Поэтому запускаются "
          "12 кластеризаций: 4 набора признаков ((3,), (3, 2), (0, 1), (0, 1, 2)) на K = 2, 3, 4. "
          "Центры обучаются на случайной подвыборке из 40 000 пикселей (seed = 0, результат "
          "воспроизводим). Каждый кластер проходит открытие и закрытие на нескольких радиусах. "
          "Замкнутые дыры от цифр «0» и «8» заливаются floodFill от краёв. Поскольку все три фигуры "
          "выпуклые, к невыпуклым компонентам добавляется их выпуклая оболочка. Итог прохода: "
          "431-785 уникальных гипотез на кадр. Области, касающиеся края кадра, пропускаем.")

    add_h2(doc, "3.4. Аффинное отбеливание и спектр симметрии")
    add_p(doc,
          "Наклон камеры превращает квадрат в параллелограмм, круг в эллипс, а шестиугольник "
          "сплющивает. Чтобы вернуть правильную форму, модуль symmetry.py считает центр масс μ "
          "и матрицу ковариации координат пикселей C = V Λ Vᵀ (вторые центральные моменты), "
          "затем строит преобразование отбеливания:")
    add_formula(
        doc,
        "W = (λ₁ · λ₂)^(1/4) · V · Λ^(−1/2) · Vᵀ,     det(W) = 1",
        "3",
        "У правильного n-угольника (n ≥ 3) и круга матрица моментов изотропна (C ∝ I). "
        "Матрица W возвращает аффинно искажённую фигуру к правильной без изменения площади. "
        "Отношение √(λ₁ / λ₂) измеряет исходную вытянутость: порог ≤ 1.4 допускает наклон до ~44°, "
        "но отсекает узкие прямоугольники (пульт, кабель, полоски внутри плитки).",
    )
    add_p(doc,
          "Класс определяется по порядку вращательной симметрии нормалей к границе. На отбеленной "
          "маске считаем градиент (g_x, g_y), его модуль w = √(g_x² + g_y²) и угол θ = atan2(g_y, g_x). "
          "Комплексная гармоника Фурье порядка m:")
    add_formula(
        doc,
        "Z_m = [ Σ w_k · exp( i · m · θ_k ) ] / Σ w_k,     S_m = |Z_m| ∈ [0, 1],     φ_m = arg(Z_m) / m",
        "4",
        "Модуль S_m не меняется при повороте (поворот на α умножает Z_m на e^(imα)) "
        "и при масштабировании (нормировка на Σ w_k). Аргумент φ_m даёт угол нормали первой стороны.",
    )
    add_p(doc, "Теоретические гармоники идеальных фигур:")
    add_bullet(doc, "Квадрат: ", "нормали θ ∈ {α, α+90°, α+180°, α+270°}. При m = 4 углы 4θ совпадают (кратны 360°), поэтому S₄ = 1. При m = 6 получаем 6·90° = 540° ≡ 180°: две пары противоположных векторов гасят друг друга, S₆ = 0.")
    add_bullet(doc, "Шестиугольник: ", "нормали через 60°. При m = 6: 6·60° = 360°, S₆ = 1. При m = 4: 4·60° = 240° ≡ −120°, две тройки векторов через 120° дают нулевую сумму, S₄ = 0.")
    add_bullet(doc, "Круг: ", "нормали равномерны на [0, 2π), интеграл от exp(imθ) равен нулю, S₄ = S₆ = 0.")
    add_note_box(
        doc,
        "Пиксельная «лесенка»:",
        "На сырой бинарной маске градиенты Собеля скапливаются у углов 0° и 90° и порождают "
        "ложную четвёртую гармонику даже у круга. Перед Собелем мы сглаживаем отбеленную маску "
        "Гауссом с σ = max(1.5, R / 40).",
    )
    add_p(doc,
          "По фазе φ₄ строим идеальный квадрат, по φ₆ строим шестиугольник (плюс круг) той же "
          "площади и считаем IoU каждого шаблона с отбеленной маской. Шаблон должен совпадать со "
          "спектром: у квадрата S₄ ≥ 0.45 и S₄ > S₆, у шестиугольника S₆ ≥ 0.45 и S₆ > S₄, у круга "
          "max(S₄, S₆) < 0.30 и коэффициент вариации радиуса контура ≤ 0.06.")

    add_figure(
        doc,
        os.path.join(RES, "whitening_synthetic.png"),
        "Рисунок 2 - Отбеливание C^(−1/2) на наклонённом шестиугольнике (сжатие 0.55): "
        "до отбеливания S₄ = 0.28, S₆ = 0.32; после S₄ = 0.03, S₆ = 0.86. "
        "Справа показаны шаблоны, повёрнутые по фазе гармоник",
        width_cm=16.0,
    )

    add_h2(doc, "3.5. Проверка объектности по двум каналам границ")
    add_p(doc,
          "Среди сотен гипотез попадаются округлые участки дерева, бумаги или закрашенные "
          "inpaint-ом блики. Модуль verification.py проверяет четыре условия без цвета (рис. 3):")
    add_bullet(doc, "Гладкость внутри: ", "медиана высокочастотной энергии внутри эродированной маски t_in ≤ 0.65 (в долях медианы кадра).")
    add_bullet(doc, "Контраст текстуры: ", "(t_out + 0.1) / (t_in + 0.1) ≥ 1.2 (окружение не глаже внутренней области).")
    add_bullet(doc, "Двухканальная поддержка границы: ", "не меньше 75 % точек контура лежат вблизи перепада, направленного поперёк контура (|cos(Δθ)| > 0.7), в канале градиента яркости ИЛИ градиента медианной текстуры. Второй канал выручает на освещённой стороне плиток, где тени нет и яркость совпадает с деревом.")
    add_bullet(doc, "Защита от бликов: ", "доля исходно пересвеченных пикселей (Y ≥ 250) внутри гипотезы over_frac ≤ 0.35. Метод Телеа (inpaint) заливает крупный блик на дереве гладким пятном, похожим на круг. Проверка по маске отсекает такие блики (over_frac = 0.982 в тесте 6.2) и пропускает плитки с частичными бликами (0.087-0.101).")
    add_p(doc,
          "Затем алгоритм удаляет вложенные детали (петли цифры «8» меньше 35 % площади фигуры), "
          "подавляет перекрытия (NMS по IoU) и уточняет контур маркерным watershed (до 3 шагов) "
          "в узкой полосе вокруг границы.")

    add_figure(
        doc,
        os.path.join(RES, "objectness.png"),
        "Рисунок 3 - Гипотезы, прошедшие фильтр формы (9 уникальных кадров): "
        "44 принятые фигуры (зелёные точки) и 260 отклонённых по объектности",
        width_cm=16.2,
    )

    add_h2(doc, "3.6. Второй проход (объяснение остатка) и деформируемый шаблон")
    add_p(doc,
          "Квадратная плитка с густым зелёным узором («робот») на кадрах 1695128011374.jpg и "
          "1695128011387.jpg распадается на 5-6 гладких кусков и снизу перекрывается с двумя "
          "соседями. Первый проход находит четырёх соседей. Во втором проходе их маски вычитаются "
          "из гладких карт (hypotheses.residual). Соседние остаточные куски собираются через "
          "union-find по зазору и замыкаются выпуклой оболочкой. Уже найденные фигуры исключаются "
          "из внешнего кольца фона при расчёте текстурного контраста.")
    add_p(doc,
          "После watershed модуль fitting.py подгоняет вершины идеального шаблона к перепадам "
          "яркости покоординатным спуском по сдвигу, масштабу и повороту:")
    add_formula(
        doc,
        "J(Δx, Δy, s, φ) = (1 / N) · Σ |∇I(p_k)| · |cos( θ(p_k) − ∠n_k )|",
        "5",
        "Гипотеза принимается, если не менее 75 % границы подогнанной модели лежит на перепаде яркости или текстуры.",
    )

    add_figure(
        doc,
        os.path.join(RES, "report", "robot_pass2.png"),
        "Рисунок 4 - Восстановление плитки «робот» (1695128011374.jpg): вычитание соседей "
        "первого прохода, объединение остаточных кусков оболочкой и подгонка модели (белый контур)",
        width_cm=16.5,
    )

    add_h2(doc, "3.7. Классификация k-средних с теоретическим стартом")
    add_p(doc,
          "Принятые области переносятся в плоскость (S₄, S₆) и делятся нашим алгоритмом k-средних "
          "(K = 3). Стартовые центры заданы геометрией: (0, 0) для круга, (1, 0) для квадрата, "
          "(0, 1) для шестиугольника. Обучающая разметка не нужна.")
    add_p(doc,
          "При сильном шуме или скруглении углов гармоники сжимаются к нулю, и один из якорных "
          "кластеров может опустеть. В этом случае classifier.py запускает резервный k-means++. "
          "Новое разбиение принимается только если оно снижает инерцию и три центра ложатся в "
          "канонические сектора: круг у нуля, квадрат смещён по S₄, шестиугольник по S₆. Это "
          "защищает от дробления неполной выборки (например, одиночного фото с шестью квадратами). "
          "Объект дальше 0.55 от центра кластера (или от якоря, если он один в кластере) получает "
          "метку «не фигура».")

    # ==================== 4. ПРОГРАММНАЯ РЕАЛИЗАЦИЯ ====================
    add_h1(doc, "4. Программная реализация и параметры", page_break=True)
    add_p(doc,
          "Код разбит на модули в папке Лаба_фигуры/. Внешние зависимости: numpy, "
          "opencv-python-headless (свёртки, морфология, watershed, контуры), matplotlib и Pillow "
          "(подписи на кириллице и графики). Библиотеки scikit-learn и scipy не используются.")

    mod_rows = [
        ("main.py", "CLI (--input, --output, --labels, --no-debug), кеш копий по MD5, сводка метрик."),
        ("shapes/config.py", "Все пороги и масштабно-инвариантные параметры в одном файле."),
        ("shapes/preprocessing.py", "Ресайз, яркость Y (Rec. 601), маска пересветов + inpaint, Гаусс, гомоморфный ДПФ."),
        ("shapes/features.py", "4 признака без цвета, градиенты яркости и медианной текстуры."),
        ("shapes/kmeans.py", "Собственный k-средних (Ллойд + k-means++) на NumPy."),
        ("shapes/region.py", "Хранение гипотезы как маски в bbox и быстрый подсчёт пересечений."),
        ("shapes/hypotheses.py", "1-й проход (12 карт k-means + морфология) и 2-й проход (остаток, union-find)."),
        ("shapes/symmetry.py", "Отбеливание C^(−1/2), гармоники Z₁..Z₁₂, шаблоны по фазе."),
        ("shapes/fitting.py", "Подгонка деформируемого шаблона покоординатным спуском."),
        ("shapes/verification.py", "Фильтр формы, 2-канальная поддержка границы, фильтр бликов, NMS, watershed."),
        ("shapes/classifier.py", "k-средних в (S₄, S₆) с якорным стартом и защитой неполных выборок."),
        ("shapes/baseline.py", "approxPolyDP (eps = 0.02·P) только для сравнения."),
        ("shapes/evaluation.py", "Сверка с labels.json, precision/recall, accuracy, матрица ошибок."),
        ("shapes/visualization.py", "Подписи на фото, удаление фона (results/no_bg/), 8-шаговые панели, графики."),
        ("tools/stress_test.py", "Синтетический стресс-тест (наклон, скругление, шум, размер)."),
    ]
    add_table(
        doc,
        ["Модуль", "Назначение"],
        mod_rows,
        widths_cm=[5.0, 12.2],
        caption="Таблица 3 - Модули проекта Лаба_фигуры/",
        font_size=10.2,
        align_cols=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
    )

    param_rows = [
        ("WORK_SIZE", "1600 px", "Длинная сторона рабочего кадра"),
        ("NOISE_SIGMA / OVEREXPOSED_LEVEL", "0.8 / 250", "Предварительный Гаусс и порог насыщения Y"),
        ("HOMO_D0_FRAC / γ_L / γ_H", "0.01 / 0.3 / 1.0", "Параметры гомоморфного ДПФ-фильтра"),
        ("MEDIAN_WINDOW", "15x15 px", "Окно медианной текстуры (гасит цифры)"),
        ("KMEANS_K / KMEANS_SAMPLES", "(2, 3, 4) / 40 000", "Числа кластеров и размер подвыборки"),
        ("SOLIDITY_MIN / ELONGATION_MAX", "0.85 / 1.4", "Выпуклость и макс. вытянутость (наклон ≤ 44°)"),
        ("TEMPLATE_IOU_MIN", "0.88", "Мин. IoU маски с идеальным шаблоном"),
        ("SPECTRUM_MIN / CIRCLE_MAX", "0.45 / 0.30", "Согласованность шаблона со спектром S₄, S₆"),
        ("INNER_TEXTURE_MAX / CONTRAST_MIN", "0.65 / 1.2", "Гладкость внутри и контраст текстуры с фоном"),
        ("EDGE_SUPPORT_MIN / MODEL_SUPPORT_MIN", "0.75 / 0.75", "Доля границы на перепаде яркости или текстуры"),
        ("OVEREXPOSED_FRAC_MAX", "0.35", "Макс. доля пересвеченных пикселей внутри гипотезы"),
        ("REJECT_DISTANCE", "0.55", "Порог отбраковки «не фигура» в (S₄, S₆)"),
    ]
    add_table(
        doc,
        ["Параметр", "Значение", "Назначение"],
        param_rows,
        widths_cm=[6.5, 3.3, 7.4],
        caption="Таблица 4 - Параметры алгоритма (shapes/config.py)",
        font_size=10.2,
        align_cols=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
    )

    # ==================== 5. РЕЗУЛЬТАТЫ НА ДАТАСЕТЕ ====================
    add_h1(doc, "5. Результаты на реальном датасете", page_break=True)
    add_p(doc,
          "Обработка всех 11 файлов (9 уникальных + 2 копии) занимает ~84 с на CPU: от 7.2 до 11.8 с "
          "на уникальный кадр вместе с сохранением подписанных фото, версий без фона (results/no_bg/) "
          "и 8-шаговых панелей. На рисунках 5 и 6 показан кадр с кабелем и пультом Epson.")

    add_figure(
        doc,
        os.path.join(RES, "debug", "1695138157752_этапы.png"),
        "Рисунок 5 - Восемь этапов на кадре 1695138157752.jpg: яркость Y, маска пересветов (Y ≥ 250), "
        "гомоморфный ДПФ, медианная текстура, карта k-средних (ч/б), отбор гипотез, кадр без фона и итог",
        width_cm=15.6,
    )
    add_figure(
        doc,
        os.path.join(RES, "debug", "1695138157752_спектры.png"),
        "Рисунок 6 - Спектры симметрии S₁...S₁₂ для 6 фигур кадра 1695138157752.jpg: "
        "квадраты дают пики на m = 4, 8, 12; шестиугольники на m = 6, 12; у кругов спектр плоский",
        width_cm=16.2,
    )

    add_p(doc,
          "На кадре 1725544579789.jpg плитка лежит на тетради в клетку с рукописным текстом на фоне "
          "камуфляжа и сильного перепада освещения (рис. 7). Квадрат найден в первом проходе "
          "(IoU = 0.987, S₄ = 0.86, S₆ = 0.02). Текст, клетки и ткань отсеялись.")
    add_figure(
        doc,
        os.path.join(RES, "debug", "1725544579789_этапы.png"),
        "Рисунок 7 - Восемь этапов на кадре 1725544579789.jpg (тетрадь в клетку, неравномерный свет, камуфляж)",
        width_cm=15.0,
    )

    stat_rows = []
    ru = {"circle": "Круг", "square": "Квадрат", "hexagon": "Шестиугольник"}
    for cls in ("circle", "square", "hexagon"):
        items = [it for fn in unique_names for it in results[fn] if it["cls"] == cls]
        s4 = [it["S4"] for it in items]
        s6 = [it["S6"] for it in items]
        iou = [it["template_iou"] for it in items]
        ms = [it["model_support"] for it in items]
        stat_rows.append((
            ru[cls], str(len(items)),
            f"{min(s4):.3f}-{max(s4):.3f} ({np.mean(s4):.3f})",
            f"{min(s6):.3f}-{max(s6):.3f} ({np.mean(s6):.3f})",
            f"{min(iou):.3f}-{max(iou):.3f}",
            f"{min(ms):.3f}-{max(ms):.3f}",
        ))
    add_table(
        doc,
        ["Класс", "Шт.", "S₄: мин-макс (ср.)", "S₆: мин-макс (ср.)", "IoU шаблона", "Поддержка модели"],
        stat_rows,
        widths_cm=[3.1, 1.4, 3.65, 3.65, 2.7, 2.7],
        caption="Таблица 5 - Разброс признаков по 44 реальным фигурам (9 уникальных кадров)",
        font_size=10.2,
    )

    add_p(doc,
          "Классы не перекрываются (табл. 5, рис. 8). Самый низкий S₄ у квадратов равен 0.565 "
          "(частично перекрытый «робот»), самый высокий S₄ у кругов и шестиугольников равен 0.104 "
          "(запас >5x). Центры k-средних сместились от (1, 0) и (0, 1) к (0.771, 0.072) и "
          "(0.054, 0.764) из-за скруглённых углов реальных плиток.")

    add_figure(
        doc,
        os.path.join(RES, "scatter.png"),
        "Рисунок 8 - Кластеры 44 фигур в плоскости (S₄, S₆): звёздочки показывают старт из теории, "
        "крестики показывают итоговые центры k-средних",
        width_cm=10.0,
    )

    add_figure(
        doc,
        os.path.join(RES, "report", "dataset_grid.png"),
        "Рисунок 9 - Подписанные изображения по всем 9 уникальным кадрам (папка results/): "
        "44/44 фигур, включая «робота» на обоих верхних кадрах, 0 ложных срабатываний",
        width_cm=15.0,
    )

    add_h2(doc, "5.1. Удаление фона (папка results/no_bg/)")
    add_p(doc,
          "Для каждого из 11 файлов программа сохраняет отдельную копию с обнулённым фоном по "
          "объединённой маске M найденных фигур: I_clean(x, y) = I(x, y) · M(x, y) "
          "(функция remove_background в shapes/visualization.py). Стол, кабель, пульт Epson, "
          "синий коврик, тетрадная сетка и камуфляж заменены чёрным цветом; остались только "
          "найденные фигуры с контурами, пунктирными моделями и подписями (рис. 10).")
    add_figure(
        doc,
        os.path.join(RES, "report", "no_bg_grid.png"),
        "Рисунок 10 - Кадры с удалённым фоном I_clean = I · M (файлы в results/no_bg/)",
        width_cm=13.5,
    )

    add_h2(doc, "5.2. Метрики качества и матрица ошибок")
    add_p(doc,
          "Мы сверили результаты с ручной разметкой labels.json. Фигура засчитывается найденной, "
          "если её размеченный центр попал внутрь маски обнаруженной области (табл. 6, 7).")
    m_rows = [
        ("Уникальные (9 фото)", "Наш метод (АНСС)", "44", "44", "0", "0", "1.000", "1.000", "1.000", "1.000"),
        ("Уникальные (9 фото)", "approxPolyDP*", "44", "44", "0", "0", "1.000", "1.000", "0.955", "0.955"),
        ("Все файлы (11 фото)", "Наш метод (АНСС)", "54", "54", "0", "0", "1.000", "1.000", "1.000", "1.000"),
        ("Все файлы (11 фото)", "approxPolyDP*", "54", "54", "0", "0", "1.000", "1.000", "0.926", "0.926"),
    ]
    add_table(
        doc,
        ["Набор", "Метод", "Всего", "Найд.", "Проп.", "Ложн.", "Prec.", "Rec.", "Acc.", "Итого"],
        m_rows,
        widths_cm=[4.0, 3.2, 1.15, 1.15, 1.15, 1.35, 1.25, 1.25, 1.35, 1.35],
        caption="Таблица 6 - Метрики обнаружения и классификации (*approxPolyDP оценён на масках нашего детектора)",
        font_size=9.1,
        align_cols=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT] + [WD_ALIGN_PARAGRAPH.CENTER] * 8,
    )

    cm_ours = [
        ("Круг", "11", "0", "0", "0", "0"),
        ("Квадрат", "0", "21", "0", "0", "0"),
        ("Шестиугольник", "0", "0", "12", "0", "0"),
        ("фон", "0", "0", "0", "0", "0"),
    ]
    add_table(
        doc,
        ["истина \\ ответ", "Круг", "Квадрат", "Шестиугольник", "не фигура", "пропущена"],
        cm_ours,
        widths_cm=[3.4, 2.4, 2.6, 3.4, 2.7, 2.7],
        caption="Таблица 7 - Матрица ошибок нашего метода на 9 уникальных кадрах (44 фигуры)",
        font_size=10.2,
        after_space=False,
    )

    # ==================== 6. СРАВНЕНИЕ, ПЕРЕСВЕТЫ И СТРЕСС-ТЕСТ ====================
    add_h1(doc, "6. Сравнение, тест пересветов и стресс-тест", page_break=True)
    add_h2(doc, "6.1. Сравнение с approxPolyDP")
    add_p(doc,
          "На готовых масках нашего детектора алгоритм Дугласа-Пекера (cv2.approxPolyDP, "
          "eps = 0.02·P) ошибся 2 раза на 9 уникальных кадрах (и 4 раза на 11 файлах с копиями). "
          "Обе ошибки пришлись на плитку «робот»: узор и перекрытие слегка срезали нижний правый "
          "угол, approxPolyDP насчитал 5 вершин и вернул «не фигура» (рис. 11). Спектр симметрии "
          "интегрирует направления по всему периметру, поэтому один скол не подавляет пик m = 4 "
          "(S₄ = 0.56 и 0.64 при S₆ = 0.17 и 0.23).")

    add_figure(
        doc,
        os.path.join(RES, "report", "baseline_errors.png"),
        "Рисунок 11 - Обе ошибки approxPolyDP (eps = 0.02·P) на плитке «робот»: "
        "5 вершин вместо 4 против пика m = 4 в спектре симметрии",
        width_cm=13.0,
    )

    add_h2(doc, "6.2. Сквозной тест удаления пересветов и бликов")
    add_p(doc,
          f"В исходных 11 файлах пикселей с Y ≥ 250 меньше 0.0001 %. Чтобы проверить обработку "
          f"пересветов на деле, мы взяли реальный кадр 1695138157794.jpg и добавили диагональный "
          f"градиент освещения (множитель от 1.28 до 0.78) плюс 4 белых блика: один крупный "
          f"круглый на столе и три частичных на фигурах ({ov_stats['overexposed_px']} насыщенных "
          f"пикселей, {ov_stats['overexposed_pct']:.2f} % рабочего кадра).")
    add_p(doc,
          "Первый запуск выявил побочный эффект. Функция cv2.inpaint (метод Телеа) залила блик "
          "на зернистом дереве гладким пятном. Без фильтра пересветов детектор принял это пятно "
          "за седьмую фигуру («Круг», рис. 12, панель 5): внутри гладко, граница круглая. "
          "После добавления порога over_frac ≤ 0.35 блик на столе (98.2 % пересвета) отсеялся, "
          "а все 6 настоящих фигур (включая три с бликами 8.7-10.1 %) определились верно "
          "(рис. 12, панель 6; табл. 8).")

    add_figure(
        doc,
        os.path.join(RES, "report", "overexposure_demo.png"),
        "Рисунок 12 - Сквозной тест пересветов: (1) фото с градиентом и 4 бликами; "
        "(2) маска Y ≥ 250; (3) inpaint (Телеа); (4) гомоморфный ДПФ; (5) без фильтра бликов "
        "(ложный «Круг» на столе); (6) полный метод без фона (6/6 фигур, 0 ложных)",
        width_cm=15.8,
    )

    ov_rows = []
    for it in sorted(ov_stats["without_filter"], key=lambda x: -x["over_frac"]):
        is_glare = it["over_frac"] > 0.35
        status = "Отброшен (блик > 35\u00a0%)" if is_glare else "Принята (верно)"
        ov_rows.append((
            "Блик на столе (фон)" if is_glare else ru[it["cls"]],
            f"({it['c'][0]}, {it['c'][1]})",
            f"{100 * it['over_frac']:.1f} %",
            ru[it["cls"]],
            status,
        ))
    add_table(
        doc,
        ["Объект на кадре", "Центр (px)", "Доля пересвета", "Без фильтра", "Полный метод"],
        ov_rows,
        widths_cm=[4.2, 2.7, 2.9, 3.0, 4.4],
        caption="Таблица 8 - Тест с синтетическими бликами (порог OVEREXPOSED_FRAC_MAX = 35 %)",
        font_size=10.0,
        align_cols=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
                    WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
    )

    add_h2(doc, "6.3. Синтетический стресс-тест")
    add_p(doc,
          "Скрипт tools/stress_test.py генерирует по 40 случайно повёрнутых масок каждого класса "
          "(120 штук на точку) и меняет четыре параметра: аффинный наклон, скругление углов, "
          "шум границы и радиус фигуры. Сравниваем полный АНСС, АНСС без отбеливания C^(−1/2) "
          "и approxPolyDP (рис. 13, табл. 9).")

    add_figure(
        doc,
        os.path.join(RES, "stress_test.png"),
        "Рисунок 13 - Точность классификации на синтетике (120 масок на точку, выше лучше)",
        width_cm=14.4,
    )

    st_summary = []
    for label, key, pick in [
        ("Наклон (сжатие по оси)", "Наклон камеры (сжатие по оси)", ("1.0", "0.7", "0.6", "0.5", "0.4")),
        ("Скругление углов (доля стороны)", "Скругление углов (доля стороны)", ("0.0", "0.1", "0.2", "0.3", "0.4")),
        ("Шум границы (СКО)", "Шум границы (СКО)", ("0.0", "0.4", "0.6", "0.8")),
        ("Радиус фигуры, px", "Радиус фигуры, px", ("80", "20", "12", "8")),
    ]:
        for row in stress.get(key, []):
            if row[0] in pick:
                st_summary.append((label, row[0], row[1], row[2], row[3]))
    add_table(
        doc,
        ["Фактор", "Значение", "АНСС (наш)", "Без отбеливания", "approxPolyDP"],
        st_summary,
        widths_cm=[6.2, 2.3, 2.9, 3.0, 2.8],
        caption="Таблица 9 - Точность классификации в стресс-тесте (выбранные точки)",
        font_size=9.0,
        align_cols=[WD_ALIGN_PARAGRAPH.LEFT] + [WD_ALIGN_PARAGRAPH.CENTER] * 4,
    )

    add_bullet(doc, "Эффект отбеливания: ", "при сжатии 0.6 (наклон ~53°) вариант без отбеливания падает до 0.425. Полный АНСС держит 1.000 до сжатия 0.4.")
    add_bullet(doc, "Скругление и малый размер: ", "при скруглении углов 0.2-0.4 стороны approxPolyDP падает до 0.650-0.342, при радиусе 12-20 px даёт 0.433-0.658. АНСС держит 1.000. При радиусе 8 px (диаметр 16 px) стороны шестиугольника (~8 px) размываются Гауссом в круг, и защитная проверка _valid_three_clusters отказывается делить сжатый кластер (0.333).")

    # ==================== 7. ОГРАНИЧЕНИЯ ====================
    add_h1(doc, "7. Ограничения метода")
    add_bullet(doc, "Гладкий фон той же яркости: ", "если гладкая фигура лежит на гладком однотонном фоне с тем же Y и отличается только оттенком, ни яркость, ни текстура их не разделят. Потребуется модуль цветового градиента (сила перепада без привязки к цвету).")
    add_bullet(doc, "Текстурированная фигура на гладком фоне: ", "пороги t_in ≤ 0.65 и contrast ≥ 1.2 рассчитаны на случай «фигура глаже фона». Для обратного случая нужен симметричный контраст max(t_out/t_in, t_in/t_out).")
    add_bullet(doc, "Перспектива и край кадра: ", "обрезанные краем объекты программа пропускает, потому что по фрагменту контура нельзя отличить квадрат от шестиугольника. Отбеливание компенсирует аффинный наклон, но не сильную перспективу вплотную к широкоугольному объективу.")
    add_bullet(doc, "Время работы: ", "12 прогонов k-средних и проверка сотен гипотез занимают 7-12 с на кадр. Ускорить можно распараллеливанием по кадрам или уменьшением WORK_SIZE.")

    # ==================== ЗАКЛЮЧЕНИЕ ====================
    add_h1(doc, "Заключение")
    add_p(doc,
          "Мы реализовали на Python метод поиска и классификации кругов, квадратов и "
          "шестиугольников без использования цвета, нейросетей и готовых детекторов формы. "
          "Алгоритм k-средних написан на NumPy и работает в двух местах: строит карты гипотез "
          "по текстуре и классифицирует фигуры в плоскости гармоник (S₄, S₆) от теоретических "
          "якорей без обучающей разметки.")
    add_p(doc,
          "На 9 уникальных кадрах датасета найдено 44/44 фигур, на всех 11 файлах с копиями "
          "54/54 фигур, 0 ложных срабатываний, точность классификации 100 %. Обе плитки с узором "
          "«робот» восстановлены вторым проходом и деформируемым шаблоном. Кабель, пульт Epson, "
          "синий коврик, текст на тетради и камуфляж не подписаны и удалены в results/no_bg/. "
          "В тесте с четырьмя синтетическими бликами и градиентом освещения фильтр over_frac ≤ 0.35 "
          "отбросил круглый блик на столе (98.2 % пересвета) и сохранил 6/6 фигур. На тех же масках "
          "approxPolyDP показал 95.5 % на уникальных фото (92.6 % на всех 11) и проиграл на "
          "синтетике по наклону, скруглению углов и малому размеру.")

    # ==================== ЛИТЕРАТУРА ====================
    add_h1(doc, "Список использованных источников")
    refs = [
        "1. Гонсалес Р., Вудс Р. Цифровая обработка изображений. 3-е изд., испр. и доп. М.: Техносфера, 2012. 1104 с.",
        "2. Старовойтов В. В., Голуб Ю. И. Получение и обработка изображений на ЭВМ. Минск: ОИПИ НАН Беларуси, 2018.",
        "3. Szeliski R. Computer Vision: Algorithms and Applications. 2nd ed. Springer, 2022.",
        "4. Айфичер Э., Джервис Б. Цифровая обработка сигналов: практический подход. 2-е изд. М.: Вильямс, 2008. 992 с.",
        "5. Перцев Д. Ю. Конспект лекций по дисциплине «Цифровая обработка сигналов и изображений» (лк. 1-8, 13). БГУИР, 2026.",
    ]
    for r in refs:
        add_p(doc, r, WD_ALIGN_PARAGRAPH.JUSTIFY, indent=0, before=1.5, after=2.5, line=1.14, size=12.0)

    doc.save(OUT_PATH)
    print(f"Сохранено: {OUT_PATH} ({os.path.getsize(OUT_PATH) / 1e6:.2f} МБ)")


if __name__ == "__main__":
    build()
