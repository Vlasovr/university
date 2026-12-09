"""Вспомогательный модуль форматирования Word-документов строго по СТП 01-2024 (БГУИР).

Реализованные требования раздела 2 и приложений В, Л, М, Н, П стандарта СТП 01-2024:
  - формат листа A4 (210 x 297 мм), поля: левое 30 мм, правое 15 мм, верхнее и нижнее 20 мм;
  - ширина текстовой полосы 165 мм (16,5 см);
  - нумерация страниц арабскими цифрами в правом нижнем углу, 10 мм от нижнего края листа,
    на титульном листе (стр. 1) номер не ставится;
  - единый шрифт Times New Roman, строго чёрный цвет (#000000): 14 пт в основном тексте,
    заголовках, подписях рисунков и названиях таблиц; 12 пт в теле таблиц; межстрочный
    интервал основного текста 1,0 (точно 18 пт), абзацный отступ 1,25 см, выравнивание по ширине;
  - настоящие подстрочные и надстрочные индексы (subscript/superscript) и курсив латинских
    переменных вместо юникодных подменных глифов (исключает fallback на посторонние шрифты);
  - автоматические переносы в основном тексте и их запрет в заголовках, таблицах и подписях;
  - встроенные стили Word Heading 1 и Heading 2 (Заголовок 1 / Заголовок 2) для разделов и
    подразделов (прописными / с первой прописной, полужирные, без точки после номера и в конце,
    выравнивание перенесённой строки по первой букве названия);
  - содержание в виде поля Word TOC с отточием, смещением подразделов на ~2 знака (0,55 см)
    и кэшированными точными номерами страниц;
  - формулы OMML (m:oMath) по центру страницы с номером (X.Y) справа и неразрывным блоком
    расшифровки «где» (никогда не отрывается от формулы на следующую страницу);
  - таблицы без заливок, чёрные рамки 0,5 пт, фиксированная сетка w:tblGrid, заголовок сверху
    по левому краю прямым шрифтом 14 пт без точки и без пробельной строки до таблицы, открытая
    нижняя граница при переносе (п. 2.6.4, рис. 2.2) и строка «Примечание – ...» над нижней чертой;
  - рисунки по центру, прямой шрифт подписи 14 пт, пробельная строка 18 пт до рисунка,
    между рисунком и подписью и после подписи;
  - отсутствие двойных пробельных строк (36 пт) на стыке соседних блоков (флаг _gap_after).
"""
import re
from xml.sax.saxutils import escape as xml_escape

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import (
    WD_ALIGN_PARAGRAPH,
    WD_LINE_SPACING,
    WD_TAB_ALIGNMENT,
    WD_TAB_LEADER,
)
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

BLACK = RGBColor(0x00, 0x00, 0x00)
TEXT_WIDTH_CM = 16.5          # 21.0 - 3.0 (левое) - 1.5 (правое)
LINE_PT = 18.0                # один межстрочный интервал по п. 2.1.1 СТП 01-2024
INDENT_CM = 1.25              # абзацный отступ 12,5 мм по Приложению Л
FONT_MAIN = "Times New Roman"
FONT_CODE = "Courier New"

# Инлайн-разметка для настоящего курсива, нижних и верхних индексов Times New Roman:
#   <i>текст</i> -> курсив;  <b>текст</b> -> полужирный;
#   _{текст} -> subscript;   ^{текст} -> superscript.
_FMT_TOKEN_RE = re.compile(r"(<i>.*?</i>|<b>.*?</b>|_\{[^{}]+\}|\^\{[^{}]+\})", re.DOTALL)


def fmt_ru(val: float, digits: int = 3) -> str:
    """Форматирует вещественное число с десятичной запятой по ГОСТ/СТП 01-2024."""
    return f"{val:.{digits}f}".replace(".", ",")


def suppress_hyphens(p):
    """Запрещает автоматические переносы слов в данном абзаце (п. 2.1.1)."""
    pPr = p._p.get_or_add_pPr()
    if pPr.find(qn("w:suppressAutoHyphens")) is None:
        pPr.append(OxmlElement("w:suppressAutoHyphens"))


def set_outline_level(p, level: int | None):
    """Задаёт (или снимает, если None) уровень структуры документа для навигации Word."""
    pPr = p._p.get_or_add_pPr()
    old = pPr.find(qn("w:outlineLvl"))
    if old is not None:
        pPr.remove(old)
    if level is not None:
        el = OxmlElement("w:outlineLvl")
        el.set(qn("w:val"), str(level))
        pPr.append(el)


def _set_rfonts(rPr, font_name: str):
    """Явно назначает семейство шрифта всем скриптам Word (ascii, hAnsi, cs, eastAsia)."""
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:csTheme", "w:eastAsiaTheme"):
        if qn(attr) in rFonts.attrib:
            del rFonts.attrib[qn(attr)]
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font_name)


def style_run(run, size: float = 14.0, bold: bool = False, italic: bool = False,
              font_name: str = FONT_MAIN, subscript: bool = False, superscript: bool = False):
    """Применяет строго чёрный шрифт заданного начертания и вертикального положения ко всем скриптам."""
    run.font.name = font_name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = BLACK
    if subscript:
        run.font.subscript = True
    if superscript:
        run.font.superscript = True
    rPr = run._r.get_or_add_rPr()
    _set_rfonts(rPr, font_name)
    return run


def append_formatted(paragraph, text: str, *, size: float = 14.0, bold: bool = False,
                     italic: bool = False, font_name: str = FONT_MAIN,
                     subscript: bool = False, superscript: bool = False):
    """Добавляет текст с поддержкой <i>...</i>, <b>...</b>, _{sub}, ^{sup} строго в Times New Roman."""
    if not text:
        return
    parts = _FMT_TOKEN_RE.split(str(text))
    for part in parts:
        if not part:
            continue
        if part.startswith("<i>") and part.endswith("</i>"):
            append_formatted(
                paragraph, part[3:-4], size=size, bold=bold, italic=True,
                font_name=font_name, subscript=subscript, superscript=superscript,
            )
        elif part.startswith("<b>") and part.endswith("</b>"):
            append_formatted(
                paragraph, part[3:-4], size=size, bold=True, italic=italic,
                font_name=font_name, subscript=subscript, superscript=superscript,
            )
        elif part.startswith("_{") and part.endswith("}"):
            append_formatted(
                paragraph, part[2:-1], size=size, bold=bold, italic=italic,
                font_name=font_name, subscript=True, superscript=False,
            )
        elif part.startswith("^{") and part.endswith("}"):
            append_formatted(
                paragraph, part[2:-1], size=size, bold=bold, italic=italic,
                font_name=font_name, subscript=False, superscript=True,
            )
        else:
            style_run(
                paragraph.add_run(part), size=size, bold=bold, italic=italic,
                font_name=font_name, subscript=subscript, superscript=superscript,
            )


def add_page_number_field(run):
    """Вставляет динамическое поле Word PAGE для автоматической нумерации страниц."""
    fld_begin = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instr = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fld_sep = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fld_end = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.extend([fld_begin, instr, fld_sep, fld_end])


def _set_cell_margins(cell, top=34, bottom=34, left=65, right=65):
    """Задаёт внутренние отступы ячейки таблицы в twips (1 пт = 20 twips)."""
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcMar"))
    if old is not None:
        tcPr.remove(old)
    tcPr.append(parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        '</w:tcMar>'
    ))


def _set_cell_width(cell, twips: int):
    """Явно записывает ширину ячейки w:tcW в twips (для точного совпадения в Word и LibreOffice)."""
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcW"))
    if old is not None:
        tcPr.remove(old)
    tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{twips}" w:type="dxa"/>'))


def _set_cell_bottom_none(cell):
    """Убирает нижнюю границу ячейки (для незавершённой части таблицы по п. 2.6.4 СТП)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    old = tcBorders.find(qn("w:bottom"))
    if old is not None:
        tcBorders.remove(old)
    tcBorders.append(parse_xml(f'<w:bottom {nsdecls("w")} w:val="none"/>'))


def _apply_fixed_grid(tbl, widths_cm: list[float]):
    """Фиксирует общую ширину таблицы и сетку столбцов w:tblGrid."""
    twips = [int(round(w * 566.929)) for w in widths_cm]
    tblPr = tbl._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout", "w:tblInd"):
        old = tblPr.find(qn(tag))
        if old is not None:
            tblPr.remove(old)
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{sum(twips)}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblInd {nsdecls("w")} w:w="0" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    old_grid = tbl._tbl.find(qn("w:tblGrid"))
    if old_grid is not None:
        tbl._tbl.remove(old_grid)
    cols_xml = "".join(f'<w:gridCol w:w="{tw}"/>' for tw in twips)
    tblPr.addnext(parse_xml(f'<w:tblGrid {nsdecls("w")}>{cols_xml}</w:tblGrid>'))
    return twips


def set_borders_none(tbl):
    """Полностью убирает все границы таблицы (для формул и подписей на титульном листе)."""
    tblPr = tbl._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none"/><w:left w:val="none"/>'
        '<w:bottom w:val="none"/><w:right w:val="none"/>'
        '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    ))


def set_borders_gost(tbl, sz: int = 4):
    """Задаёт строгие чёрные сплошные границы таблицы (sz=4 -> 0,5 пт) без заливки."""
    tblPr = tbl._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        '</w:tblBorders>'
    ))


# ==================== OMML-конструкторы формул (п. 2.4 СТП 01-2024) ====================

def _rpr_font(size_half_pt: int = 28, italic: bool = False) -> str:
    """XML-блок w:rPr для шрифта Times New Roman внутри OMML-формулы (28 = 14 пт)."""
    it_tag = "<w:i/>" if italic else ""
    return (
        "<w:rPr>"
        f'<w:rFonts w:ascii="{FONT_MAIN}" w:hAnsi="{FONT_MAIN}" w:cs="{FONT_MAIN}" w:eastAsia="{FONT_MAIN}"/>'
        f'{it_tag}<w:color w:val="000000"/>'
        f'<w:sz w:val="{size_half_pt}"/><w:szCs w:val="{size_half_pt}"/>'
        "</w:rPr>"
    )


def mr(text: str, nor: bool = False, size_pt: float = 14.0) -> str:
    """OMML-сегмент текста: nor=False -> курсив (латинские переменные), nor=True -> прямой шрифт."""
    mrpr = "<m:rPr><m:nor/></m:rPr>" if nor else '<m:rPr><m:sty m:val="i"/></m:rPr>'
    sz = int(round(size_pt * 2))
    return f'<m:r>{mrpr}{_rpr_font(sz, italic=not nor)}<m:t xml:space="preserve">{xml_escape(text)}</m:t></m:r>'


def mn(text: str) -> str:
    """Прямой OMML-текст (цифры, знаки операций, греческие буквы, русские индексы, функции)."""
    return mr(text, nor=True)


def mv(text: str) -> str:
    """Курсивная латинская переменная OMML (п. 2.4.2 СТП 01-2024)."""
    return mr(text, nor=False)


def mfrac(num: str, den: str) -> str:
    """OMML-дробь с горизонтальной чертой."""
    return f"<m:f><m:num>{num}</m:num><m:den>{den}</m:den></m:f>"


def msup(base: str, sup: str) -> str:
    """OMML-выражение с верхним индексом (степенью)."""
    return f"<m:sSup><m:e>{base}</m:e><m:sup>{sup}</m:sup></m:sSup>"


def msub(base: str, sub: str) -> str:
    """OMML-выражение с нижним индексом."""
    return f"<m:sSub><m:e>{base}</m:e><m:sub>{sub}</m:sub></m:sSub>"


def msubsup(base: str, sub: str, sup: str) -> str:
    """OMML-выражение с нижним и верхним индексами одновременно."""
    return f"<m:sSubSup><m:e>{base}</m:e><m:sub>{sub}</m:sub><m:sup>{sup}</m:sup></m:sSubSup>"


def mrad(expr: str) -> str:
    """OMML-квадратный корень без показателя степени."""
    return f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>{expr}</m:e></m:rad>'


def mdel(expr: str, beg: str = "(", end: str = ")") -> str:
    """OMML-скобки (растягиваются автоматически по высоте дроби/суммы)."""
    return (
        f'<m:d><m:dPr><m:begChr m:val="{xml_escape(beg)}"/>'
        f'<m:endChr m:val="{xml_escape(end)}"/></m:dPr><m:e>{expr}</m:e></m:d>'
    )


def mnary(expr: str, sub: str = "", sup: str = "", char: str = "∑") -> str:
    """OMML-оператор суммирования/произведения с пределами."""
    sub_hide = "" if sub else '<m:subHide m:val="1"/>'
    sup_hide = "" if sup else '<m:supHide m:val="1"/>'
    return (
        f'<m:nary><m:naryPr><m:chr m:val="{xml_escape(char)}"/>'
        f'<m:limLoc m:val="undOvr"/>{sub_hide}{sup_hide}</m:naryPr>'
        f"<m:sub>{sub}</m:sub><m:sup>{sup}</m:sup><m:e>{expr}</m:e></m:nary>"
    )


def _append_omath(paragraph, inner_xml: str):
    """Встраивает OMML-элемент <m:oMath> в абзац python-docx."""
    omath = parse_xml(f'<m:oMath xmlns:m="{M_NS}" xmlns:w="{W_NS}">{inner_xml}</m:oMath>')
    paragraph._p.append(omath)


# ==================== Фабрика и высокоуровневый построитель СТП ====================

class StpDoc:
    """Обёртка над python-docx Document с автоматическим соблюдением правил СТП 01-2024."""

    def __init__(self):
        self.doc = Document()
        self._gap_after = False       # предотвращает двойную пробельную строку (18 + 18 = 36 пт)
        self._setup_page()
        self._setup_styles_and_settings()

    def _setup_page(self):
        sec = self.doc.sections[0]
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.left_margin = Cm(3.0)     # СТП 01-2024 п. 2.1.1: левое поле 30 мм
        sec.right_margin = Cm(1.5)    # правое поле 15 мм
        sec.top_margin = Cm(2.0)      # верхнее поле 20 мм
        sec.bottom_margin = Cm(2.0)   # нижнее поле 20 мм
        sec.header_distance = Cm(1.0)
        sec.footer_distance = Cm(1.0) # Приложение Л: номер страницы 10 мм от нижнего края листа
        sec.different_first_page_header_footer = True  # титульный лист без номера (п. 2.2.8)

        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT        # п. 2.2.8: правый нижний угол
        fp.paragraph_format.space_before = Pt(0)
        fp.paragraph_format.space_after = Pt(0)
        fp.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        fp.paragraph_format.line_spacing = Pt(LINE_PT)
        r = fp.add_run()
        style_run(r, size=14.0)
        add_page_number_field(r)

    def _configure_style(self, style_name: str, *, size: float = 14.0, bold: bool = False,
                         align=WD_ALIGN_PARAGRAPH.JUSTIFY, outline_lvl: int | None = None,
                         keep_next: bool = False, no_hyphen: bool = False):
        st = self.doc.styles[style_name]
        st.font.name = FONT_MAIN
        st.font.size = Pt(size)
        st.font.bold = bold
        st.font.italic = False
        st.font.color.rgb = BLACK
        rPr = st.element.get_or_add_rPr()
        _set_rfonts(rPr, FONT_MAIN)
        old_color = rPr.find(qn("w:color"))
        if old_color is not None:
            rPr.remove(old_color)
        rPr.append(parse_xml(f'<w:color {nsdecls("w")} w:val="000000"/>'))
        old_lang = rPr.find(qn("w:lang"))
        if old_lang is not None:
            rPr.remove(old_lang)
        rPr.append(parse_xml(f'<w:lang {nsdecls("w")} w:val="ru-RU"/>'))

        pf = st.paragraph_format
        pf.alignment = align
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.left_indent = Cm(0)
        pf.first_line_indent = Cm(0)
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = Pt(LINE_PT)
        pf.keep_with_next = keep_next
        pPr = st.element.get_or_add_pPr()
        old_out = pPr.find(qn("w:outlineLvl"))
        if old_out is not None:
            pPr.remove(old_out)
        if outline_lvl is not None:
            el = OxmlElement("w:outlineLvl")
            el.set(qn("w:val"), str(outline_lvl))
            pPr.append(el)
        if no_hyphen and pPr.find(qn("w:suppressAutoHyphens")) is None:
            pPr.append(OxmlElement("w:suppressAutoHyphens"))

    def _setup_styles_and_settings(self):
        # Единый шрифт Times New Roman 14 пт в Normal и встроенных стилях заголовков.
        self._configure_style("Normal", size=14.0, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
        self._configure_style(
            "Heading 1", size=14.0, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
            outline_lvl=0, keep_next=True, no_hyphen=True,
        )
        self._configure_style(
            "Heading 2", size=14.0, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
            outline_lvl=1, keep_next=True, no_hyphen=True,
        )
        # По умолчанию Times New Roman в docDefaults (защита от Calibri/Liberation Fallback в Word).
        styles_el = self.doc.styles.element
        doc_def = styles_el.find(qn("w:docDefaults"))
        if doc_def is not None:
            rpr_def = doc_def.find(qn("w:rPrDefault"))
            if rpr_def is not None:
                rpr = rpr_def.find(qn("w:rPr"))
                if rpr is None:
                    rpr = OxmlElement("w:rPr")
                    rpr_def.append(rpr)
                _set_rfonts(rpr, FONT_MAIN)

        # Автоматические переносы в основном тексте (п. 2.1.1 СТП 01-2024).
        settings = self.doc.settings.element
        if settings.find(qn("w:autoHyphenation")) is None:
            el = OxmlElement("w:autoHyphenation")
            el.set(qn("w:val"), "1")
            settings.append(el)
        if settings.find(qn("w:hyphenationZone")) is None:
            hz = OxmlElement("w:hyphenationZone")
            hz.set(qn("w:val"), "360")
            settings.append(hz)

    def _before(self, want_gap: bool) -> float:
        """Возвращает 18 пт перед блоком, только если предыдущий блок уже не дал 18 пт снизу."""
        return LINE_PT if (want_gap and not self._gap_after) else 0.0

    def add_p(self, text: str = "", *, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
              indent: float = INDENT_CM, left: float = 0.0,
              gap_before: bool = False, gap_after: bool = False,
              before_pt: float | None = None, after_pt: float | None = None,
              size: float = 14.0, line_pt: float = LINE_PT,
              bold: bool = False, italic: bool = False,
              keep_next: bool = False, no_hyphen: bool = False,
              page_break: bool = False, font_name: str = FONT_MAIN,
              style: str | None = None, formatted: bool = True):
        """Добавляет абзац с точным интервалом 18 пт и поддержкой <i>, <b>, _{}, ^{}."""
        p = self.doc.add_paragraph(style=style) if style else self.doc.add_paragraph()
        p.alignment = align
        pf = p.paragraph_format
        pf.left_indent = Cm(left)
        pf.first_line_indent = Cm(indent)
        sb = before_pt if before_pt is not None else (0.0 if page_break else self._before(gap_before))
        sa = after_pt if after_pt is not None else (LINE_PT if gap_after else 0.0)
        pf.space_before = Pt(sb)
        pf.space_after = Pt(sa)
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = Pt(line_pt)
        pf.keep_with_next = keep_next
        pf.widow_control = True
        if page_break:
            pf.page_break_before = True
        if no_hyphen:
            suppress_hyphens(p)
        if text:
            if formatted:
                append_formatted(p, text, size=size, bold=bold, italic=italic, font_name=font_name)
            else:
                style_run(p.add_run(text), size=size, bold=bold, italic=italic, font_name=font_name)
        self._gap_after = sa >= LINE_PT - 0.1
        return p

    # --- Заголовки (пп. 2.1.1, 2.2.1–2.2.7, Приложение Л) ---

    def add_h_unnum(self, title: str, *, page_break: bool = True, in_toc: bool = True):
        """Ненумерованный заголовок: ПРОПИСНЫМИ, полужирный, по центру, с новой страницы."""
        p = self.add_p(
            title.upper(),
            align=WD_ALIGN_PARAGRAPH.CENTER, indent=0.0, left=0.0,
            before_pt=0.0, after_pt=LINE_PT,
            size=14.0, bold=True, keep_next=True, no_hyphen=True,
            page_break=page_break, style="Heading 1" if in_toc else "Normal",
            formatted=False,
        )
        set_outline_level(p, 0 if in_toc else None)
        return p

    def add_h1(self, num: str, title: str, *, page_break: bool = True):
        """Заголовок раздела (стиль Heading 1): ПРОПИСНЫМИ, полужирный, с отступа 1,25 см."""
        # Компактный висячий отступ по Приложению Л: номер на 1,25 см, текст и перенос на 1,67 см.
        text_start = INDENT_CM + 0.42
        p = self.add_p(
            "", align=WD_ALIGN_PARAGRAPH.LEFT,
            left=text_start, indent=INDENT_CM - text_start,
            before_pt=0.0 if page_break else self._before(True), after_pt=LINE_PT,
            size=14.0, bold=True, keep_next=True, no_hyphen=True,
            page_break=page_break, style="Heading 1",
        )
        p.paragraph_format.tab_stops.add_tab_stop(Cm(text_start), WD_TAB_ALIGNMENT.LEFT)
        style_run(p.add_run(f"{num}\t{title.upper()}"), size=14.0, bold=True)
        set_outline_level(p, 0)
        return p

    def add_h2(self, num: str, title: str):
        """Заголовок подраздела (стиль Heading 2): с первой прописной, полужирный, с 1,25 см."""
        num_w = 0.98 if len(num) >= 4 else 0.78
        text_start = INDENT_CM + num_w
        p = self.add_p(
            "", align=WD_ALIGN_PARAGRAPH.LEFT,
            left=text_start, indent=INDENT_CM - text_start,
            gap_before=True, gap_after=True,
            size=14.0, bold=True, keep_next=True, no_hyphen=True,
            style="Heading 2",
        )
        p.paragraph_format.tab_stops.add_tab_stop(Cm(text_start), WD_TAB_ALIGNMENT.LEFT)
        style_run(p.add_run(f"{num}\t{title}"), size=14.0, bold=True)
        set_outline_level(p, 1)
        return p

    def add_appendix_header(self, letter: str, status: str, title: str, *, page_break: bool = True):
        """Оформление начала приложения строго по п. 2.7.3 и Приложению П СТП 01-2024."""
        p1 = self.add_p(
            f"ПРИЛОЖЕНИЕ {letter}",
            align=WD_ALIGN_PARAGRAPH.CENTER, indent=0.0,
            before_pt=0.0, after_pt=0.0,
            size=14.0, bold=True, keep_next=True, no_hyphen=True,
            page_break=page_break, style="Heading 1", formatted=False,
        )
        set_outline_level(p1, 0)
        self.add_p(
            f"({status})",
            align=WD_ALIGN_PARAGRAPH.CENTER, indent=0.0,
            before_pt=0.0, after_pt=0.0,
            size=14.0, bold=True, keep_next=True, no_hyphen=True, formatted=False,
        )
        self.add_p(
            title,
            align=WD_ALIGN_PARAGRAPH.CENTER, indent=0.0,
            before_pt=0.0, after_pt=LINE_PT,
            size=14.0, bold=True, keep_next=True, no_hyphen=True, formatted=False,
        )

    # --- Содержание с отточием и полем Word TOC (п. 2.2.7 СТП 01-2024) ---

    def add_toc_line(self, label: str, page_str: str, level: int = 0):
        """Строка СОДЕРЖАНИЯ с правым табулятором-отточием и смещением подразделов вправо."""
        left = 0.0 if level == 0 else 0.55            # смещение подраздела на ~2 знака вправо
        p = self.add_p(
            "", align=WD_ALIGN_PARAGRAPH.LEFT, left=left, indent=0.0,
            before_pt=0.0, after_pt=0.0, size=14.0, line_pt=LINE_PT, no_hyphen=True,
        )
        p.paragraph_format.tab_stops.add_tab_stop(
            Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS,
        )
        style_run(p.add_run(f"{label}\u00a0\t\u00a0{page_str}"), size=14.0, bold=False)
        return p

    def add_toc(self, entries: list[tuple[str, int, str]], page_map: dict[str, int] | None):
        """Формирует страницу СОДЕРЖАНИЕ с отточием (обёрнутую в обновляемое поле Word TOC)."""
        self.add_h_unnum("СОДЕРЖАНИЕ", page_break=True, in_toc=False)
        if not entries:
            return
        for idx, (label, lvl, key) in enumerate(entries):
            pg = str(page_map[key]) if (page_map and key in page_map) else "00"
            left = 0.0 if lvl == 0 else 0.55
            p = self.add_p(
                "", align=WD_ALIGN_PARAGRAPH.LEFT, left=left, indent=0.0,
                before_pt=0.0, after_pt=0.0, size=14.0, line_pt=LINE_PT, no_hyphen=True,
            )
            p.paragraph_format.tab_stops.add_tab_stop(
                Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS,
            )
            if idx == 0:
                r_open = p.add_run()
                style_run(r_open, size=14.0)
                r_open._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>'))
                r_open._r.append(parse_xml(
                    f'<w:instrText {nsdecls("w")} xml:space="preserve"> TOC \\o "1-2" \\h \\z \\u </w:instrText>'
                ))
                r_open._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>'))
            append_formatted(p, f"{label}\u00a0\t\u00a0{pg}", size=14.0, bold=False)
            if idx == len(entries) - 1:
                r_close = p.add_run()
                style_run(r_close, size=14.0)
                r_close._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>'))

    # --- Перечисления и примечания (пп. 2.3.5, 2.3.7, 2.3.8, 2.9.3) ---

    def add_dash(self, text: str, *, last: bool = False, keep_next: bool = False):
        """Простое перечисление со знаком тире (en-dash), без круглых маркеров (п. 2.3.5)."""
        end = "." if last else ";"
        body = text.rstrip(".;") + end
        return self.add_p(
            f"–\u00a0{body}", indent=INDENT_CM,
            gap_before=False, gap_after=False, keep_next=keep_next,
        )

    def add_num_item(self, num: int, text: str):
        """Сложное перечисление из нескольких предложений: цифра без точки/скобки (п. 2.3.7)."""
        body = text if text.endswith(".") else text + "."
        return self.add_p(f"{num}\u00a0{body}", indent=INDENT_CM, gap_before=False, gap_after=False)

    def add_letter_item(self, letter: str, text: str, *, last: bool = False):
        """Буквенное перечисление для ссылок в тексте (п. 2.3.8)."""
        end = "." if last else ";"
        body = text.rstrip(".;") + end
        return self.add_p(f"{letter})\u00a0{body}", indent=INDENT_CM, gap_before=False, gap_after=False)

    def add_note(self, text: str):
        """Примечание по п. 2.9.3 СТП 01-2024 (без цветных врезок)."""
        body = text if text.endswith(".") else text + "."
        return self.add_p(f"Примечание – {body}", indent=INDENT_CM, gap_before=True, gap_after=True)

    # --- Формулы OMML (п. 2.4, Приложения Л, М) ---

    def add_formula(self, omath_xml: str, num: str, punct: str = ".",
                    where: list[tuple[str, str]] | None = None,
                    tall: bool = False, keep_next: bool = False):
        """Вставляет формулу OMML по центру с номером (X.Y) справа и неразрывным блоком «где».

        Блок «где ...» размещается в объединяемых нижних строках той же невидимой таблицы
        с флагом keep_with_next, поэтому ни Word, ни LibreOffice не отрывают расшифровку
        от формулы при переходе на новую страницу.
        """
        if not self._gap_after:
            self.add_p("", indent=0.0, before_pt=0.0, after_pt=0.0, size=14.0,
                       line_pt=12.0 if not tall else 14.0, keep_next=True, formatted=False)

        n_where = len(where) if where else 0
        tbl = self.doc.add_table(rows=1 + n_where, cols=3)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        set_borders_none(tbl)
        twips = _apply_fixed_grid(tbl, [1.8, 12.9, 1.8])

        tr0_pr = tbl.rows[0]._tr.get_or_add_trPr()
        tr0_pr.append(OxmlElement("w:cantSplit"))

        pad_v = 60 if tall else 30
        c0, c1, c2 = tbl.rows[0].cells
        hold_row0 = bool(where) or keep_next
        for cell, tw in zip((c0, c1, c2), twips):
            _set_cell_width(cell, tw)
            _set_cell_margins(cell, top=pad_v, bottom=pad_v, left=0, right=0)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_before = Pt(0)
        p0.paragraph_format.space_after = Pt(0)
        p0.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        p0.paragraph_format.keep_with_next = hold_row0

        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p1.paragraph_format.space_before = Pt(0)
        p1.paragraph_format.space_after = Pt(0)
        p1.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        p1.paragraph_format.keep_with_next = hold_row0
        suppress_hyphens(p1)
        full_math = omath_xml + (mn(f"\u2009{punct}") if punct else "")
        _append_omath(p1, full_math)

        p2 = c2.paragraphs[0]
        p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p2.paragraph_format.space_before = Pt(0)
        p2.paragraph_format.space_after = Pt(0)
        p2.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        p2.paragraph_format.keep_with_next = hold_row0
        suppress_hyphens(p2)
        if num:
            style_run(p2.add_run(f"({num})"), size=14.0)

        if where:
            col_x = 1.15
            for idx, (sym, desc) in enumerate(where):
                is_first = idx == 0
                is_last = idx == n_where - 1
                end = "." if is_last else ";"
                clean_desc = desc.rstrip(".;") + end
                row_w = tbl.rows[1 + idx]
                row_w._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
                merged = row_w.cells[0].merge(row_w.cells[2])
                _set_cell_width(merged, sum(twips))
                _set_cell_margins(merged, top=180 if is_first else 0, bottom=0, left=0, right=0)
                p = merged.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                pf = p.paragraph_format
                pf.left_indent = Cm(col_x)
                pf.first_line_indent = Cm(-col_x if is_first else 0.0)
                pf.space_before = Pt(0)
                pf.space_after = Pt(0)
                pf.line_spacing_rule = WD_LINE_SPACING.AT_LEAST
                pf.line_spacing = Pt(LINE_PT)
                pf.keep_with_next = (not is_last) or keep_next
                if is_first:
                    pf.tab_stops.add_tab_stop(Cm(col_x), WD_TAB_ALIGNMENT.LEFT)
                    style_run(p.add_run("где\t"), size=14.0)
                if "<m:" in sym:
                    _append_omath(p, sym)
                else:
                    style_run(p.add_run(sym), size=14.0, italic=True)
                append_formatted(p, f" – {clean_desc}", size=14.0)
            self.add_p("", indent=0.0, before_pt=0.0, after_pt=0.0, size=14.0,
                       line_pt=10.0, formatted=False)
            self._gap_after = False
        else:
            self.add_p("", indent=0.0, before_pt=0.0, after_pt=0.0, size=14.0,
                       line_pt=12.0, keep_next=keep_next, formatted=False)
            self._gap_after = True

    # --- Таблицы по СТП 01-2024 (п. 2.6, Приложение Л стр. 161–162) ---

    def add_table(self, headers: list, rows: list, widths_cm: list[float], *,
                  caption: str | None = None, cont_caption: str | None = None,
                  font_size: float = 14.0, header_size: float | None = None,
                  align_cols: list | None = None,
                  note: str | None = None,
                  top_bottom_pad: int = 24,
                  lr_pad: int = 36,
                  group_headers: list[tuple[str, int]] | None = None,
                  gap_after: bool = True,
                  keep_together: bool = False,
                  open_bottom: bool = False,
                  page_break_before: bool = False,
                  line_mult: float = 1.15):
        """Строит таблицу по СТП 01-2024: Times New Roman 14 пт, чёрные рамки 0,5 пт, без заливки."""
        if caption:
            clean_cap = caption.rstrip(".")
            p_cap = self.add_p(
                "", align=WD_ALIGN_PARAGRAPH.LEFT, indent=0.0, left=0.0,
                before_pt=0.0 if page_break_before else self._before(True),
                after_pt=0.0,
                size=14.0, line_pt=LINE_PT, keep_next=True, no_hyphen=True,
                page_break=page_break_before,
            )
            append_formatted(p_cap, clean_cap, size=14.0)
        elif cont_caption:
            p_cont = self.add_p(
                "", align=WD_ALIGN_PARAGRAPH.LEFT, indent=0.0, left=0.0,
                before_pt=0.0, after_pt=0.0,
                size=14.0, line_pt=LINE_PT, keep_next=True, no_hyphen=True,
                page_break=page_break_before,
            )
            append_formatted(p_cont, cont_caption.rstrip("."), size=14.0)

        n_cols = len(headers)
        n_hdr_rows = 2 if group_headers else 1
        n_note_rows = 1 if note else 0
        tbl = self.doc.add_table(rows=n_hdr_rows + len(rows) + n_note_rows, cols=n_cols)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        set_borders_gost(tbl, sz=4)
        twips = _apply_fixed_grid(tbl, widths_cm)

        h_sz = header_size if header_size is not None else font_size
        h_line = round(h_sz * line_mult, 1)
        b_line = round(font_size * line_mult, 1)

        for r_idx, row in enumerate(tbl.rows):
            trPr = row._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:cantSplit"))
            if r_idx < n_hdr_rows:
                trPr.append(OxmlElement("w:tblHeader"))

        def fill_cell(cell, text, sz, ln, align, tw, bold=False, pad=top_bottom_pad, keep_n=False):
            _set_cell_width(cell, tw)
            _set_cell_margins(cell, top=pad, bottom=pad, left=lr_pad, right=lr_pad)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = align
            pf = p.paragraph_format
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            pf.first_line_indent = Cm(0)
            pf.left_indent = Cm(0)
            pf.line_spacing_rule = WD_LINE_SPACING.AT_LEAST
            pf.line_spacing = Pt(ln)
            pf.keep_with_next = keep_n
            suppress_hyphens(p)
            append_formatted(p, str(text), size=sz, bold=bold)

        if group_headers:
            col = 0
            for label, span in group_headers:
                if span == 1 and label == "":
                    top_c = tbl.rows[0].cells[col]
                    bot_c = tbl.rows[1].cells[col]
                    top_c.merge(bot_c)
                    fill_cell(top_c, headers[col], h_sz, h_line, WD_ALIGN_PARAGRAPH.CENTER,
                              twips[col], pad=top_bottom_pad + 6, keep_n=True)
                else:
                    left_c = tbl.rows[0].cells[col]
                    if span > 1:
                        left_c.merge(tbl.rows[0].cells[col + span - 1])
                    fill_cell(left_c, label, h_sz, h_line, WD_ALIGN_PARAGRAPH.CENTER,
                              sum(twips[col:col + span]), pad=top_bottom_pad + 4, keep_n=True)
                    for k in range(span):
                        fill_cell(tbl.rows[1].cells[col + k], headers[col + k], h_sz, h_line,
                                  WD_ALIGN_PARAGRAPH.CENTER, twips[col + k], pad=top_bottom_pad + 4, keep_n=True)
                col += span
        else:
            for j, h in enumerate(headers):
                fill_cell(tbl.rows[0].cells[j], h, h_sz, h_line, WD_ALIGN_PARAGRAPH.CENTER,
                          twips[j], pad=top_bottom_pad + 6, keep_n=True)

        total_body = len(rows)
        for i, rdata in enumerate(rows):
            is_last_row = (i == total_body - 1) and (not note)
            kn = keep_together and (not is_last_row)
            for j, val in enumerate(rdata):
                al = align_cols[j] if align_cols else WD_ALIGN_PARAGRAPH.CENTER
                fill_cell(tbl.rows[n_hdr_rows + i].cells[j], val, font_size, b_line, al,
                          twips[j], keep_n=kn)

        if note:
            row_n = tbl.rows[n_hdr_rows + len(rows)]
            merged = row_n.cells[0].merge(row_n.cells[n_cols - 1])
            _set_cell_width(merged, sum(twips))
            _set_cell_margins(merged, top=36, bottom=36, left=65, right=65)
            merged.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = merged.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pf = p.paragraph_format
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            pf.first_line_indent = Cm(1.0)
            pf.line_spacing_rule = WD_LINE_SPACING.AT_LEAST
            pf.line_spacing = Pt(round(font_size * 1.15, 1))
            suppress_hyphens(p)
            clean_note = note if note.startswith("Примечание") else f"Примечание – {note}"
            append_formatted(p, clean_note.rstrip("."), size=font_size)

        if open_bottom:
            for cell in tbl.rows[-1].cells:
                _set_cell_bottom_none(cell)

        if gap_after:
            self.add_p("", indent=0.0, before_pt=0.0, after_pt=0.0, size=14.0,
                       line_pt=LINE_PT, formatted=False)
            self._gap_after = True
        else:
            self._gap_after = False
        return tbl

    # --- Рисунки по СТП 01-2024 (п. 2.5, Приложение Л стр. 160) ---

    def add_figure(self, img_path: str, num: str, title: str, *,
                   width_cm: float = 15.8, max_height_cm: float | None = None,
                   gap_after: bool = True):
        """Вставляет рисунок по центру с пробельной строкой до, между картинкой и подписью и после."""
        p_img = self.doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p_img.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.left_indent = Cm(0)
        pf.space_before = Pt(self._before(True))
        pf.space_after = Pt(LINE_PT)          # Приложение Л стр. 160
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
        pf.keep_with_next = True
        suppress_hyphens(p_img)
        if max_height_cm is not None:
            from PIL import Image
            with Image.open(img_path) as im:
                iw, ih = im.size
            if width_cm * ih / iw > max_height_cm:
                width_cm = max_height_cm * iw / ih
        p_img.add_run().add_picture(img_path, width=Cm(min(width_cm, TEXT_WIDTH_CM)))

        self.add_p(
            f"Рисунок {num} – {title.rstrip('.')}",
            align=WD_ALIGN_PARAGRAPH.CENTER, indent=0.0, left=0.0,
            before_pt=0.0, after_pt=LINE_PT if gap_after else 0.0,
            size=14.0, line_pt=LINE_PT, italic=False, no_hyphen=True,
        )

    def save(self, path: str):
        """Сохраняет документ .docx на диск."""
        self.doc.save(path)
