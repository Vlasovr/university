"""Сборщик пояснительной записки курсового проекта из build/content/*.md и build/data.py.

Создаёт:
  * Итоговый .docx на основе кафедрального шаблона (other/Вадима/Записка.docx) по СТП 01-2024 БГУИР;
  * Экспортирует в .pdf через LibreOffice headless и заполняет кеш живого поля TOC реальными
    номерами страниц (извлекаемыми через pymupdf);
  * Перегенерирует Ведомость документов (Д1) с точным количеством страниц ПЗ и пересобирает
    финальные .docx / .pdf.
"""
from __future__ import annotations

import copy
import io
import re
import subprocess
import sys
from pathlib import Path

import docx
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Mm, Pt
import latex2mathml.converter as l2m
from lxml import etree
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONTENT = HERE / "content"
DRAWINGS = ROOT / "Чертежи"
TEMPLATE = ROOT / "other" / "Вадима" / "Записка.docx"
TASK_DOC = ROOT / "Документы" / "250541_ЛЗ_Власов_Р.Е_вариант_4_ОбКС.docx"
OUT_DIR = ROOT / "Результат"
OUT_DOCX = OUT_DIR / "250541_Власов_РЕ_вариант_4_ОбКС_ПЗ.docx"
OUT_PDF = OUT_DIR / "250541_Власов_РЕ_вариант_4_ОбКС_ПЗ.pdf"
OUT_CFG_DOCX = OUT_DIR / "ГУИР.400201.004_Приложение_Г_Листинги_конфигураций.docx"
OUT_CFG_PDF = OUT_DIR / "ГУИР.400201.004_Приложение_Г_Листинги_конфигураций.pdf"
XSLT_PATH = Path("/Applications/Microsoft Word.app/Contents/Resources/mathml2omml.xsl")

sys.path.insert(0, str(HERE))
import data as D  # noqa: E402

MD_FILES = [
    "00_intro.md",
    "01_review_short.md",
    "01b_selection.md",
    "02_structural.md",
    "03a_ports.md",
    "03b_config.md",
    "04_scs.md",
    "05_conclusion.md",
]

# Карта приложений (в соответствии с СТП 01-2024: ПЭ перед Д1, Д1 – последний лист)
APPS = {
    "C1": "А",
    "C2": "Б",
    "C3": "В",
    "CFG": "Г",
    "PE": "Д",
    "D1": "Е",
}

_XSLT = etree.XSLT(etree.parse(str(XSLT_PATH)))


# --------------------------------------------------------------------------
# Вспомогательные XML-функции python-docx
# --------------------------------------------------------------------------
def set_outline_lvl(p, lvl: int):
    pPr = p._p.get_or_add_pPr()
    for el in pPr.findall(qn("w:outlineLvl")):
        pPr.remove(el)
    ol = OxmlElement("w:outlineLvl")
    ol.set(qn("w:val"), str(lvl))
    pPr.append(ol)


def remove_numpr(p):
    pPr = p._p.get_or_add_pPr()
    for el in pPr.findall(qn("w:numPr")):
        pPr.remove(el)


def set_cell_margins(cell, top=55, bottom=55, left=85, right=85):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(tbl, visible=True):
    tblPr = tbl._tbl.tblPr
    for el in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(el)
    if visible:
        b = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '</w:tblBorders>'
        )
    else:
        b = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
            '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            '</w:tblBorders>'
        )
    tblPr.append(b)


def set_row_props(row, is_header=False, cant_split=True):
    trPr = row._tr.get_or_add_trPr()
    if is_header:
        trPr.append(OxmlElement("w:tblHeader"))
    if cant_split:
        trPr.append(OxmlElement("w:cantSplit"))


def set_table_width_pct(tbl, pct=5000):
    tblPr = tbl._tbl.tblPr
    for el in tblPr.findall(qn("w:tblW")):
        tblPr.remove(el)
    w = OxmlElement("w:tblW")
    w.set(qn("w:w"), str(pct))
    w.set(qn("w:type"), "pct")
    tblPr.append(w)


def suppress_hyphenation(p):
    pPr = p._p.get_or_add_pPr()
    for el in pPr.findall(qn("w:suppressAutoHyphens")):
        pPr.remove(el)
    pPr.append(OxmlElement("w:suppressAutoHyphens"))


def set_exact_first_line_indent(p, first_line_twips=709, left_twips=0, hanging_twips=0):
    """Явно задаёт w:ind на уровне абзаца (перекрывает отступы numbering.xml в Word и LibreOffice).

    При hanging_twips > 0 первая строка начинается на (left_twips - hanging_twips),
    а перенесённые 2-я и последующие строки выравниваются по left_twips (под 1-й буквой заголовка,
    СТП 01-2024, п. 2.1.1, 2.2.5, прил. Л).
    """
    pPr = p._p.get_or_add_pPr()
    for el in pPr.findall(qn("w:ind")):
        pPr.remove(el)
    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), str(left_twips))
    if hanging_twips > 0:
        ind.set(qn("w:hanging"), str(hanging_twips))
    else:
        ind.set(qn("w:firstLine"), str(first_line_twips))
    pPr.append(ind)


def fix_numbering_and_styles(doc):
    """Приводит нумерацию заголовков шаблона (abstractNum 10) и стили к СТП 01-2024 БГУИР.

    В исходном шаблоне уровень ilvl=1 (Подраздел) имел left=425, hanging=425 (т.е. отступ 0 см!),
    а ilvl=0 и ilvl=2 не имели suff='space', из-за чего LibreOffice вставлял широкий таб.
    Задаём абзацный отступ 1,25 см (709 twips) для 1-й строки и выравнивание перенесённых строк
    под первой буквой текста заголовка (СТП 01-2024, п. 2.1.1, п. 2.2.5, прил. Л).
    """
    num_part = getattr(doc.part, "numbering_part", None)
    if num_part is not None:
        root = num_part.element
        lvl_texts = {"0": "%1", "1": "%1.%2", "2": "%1.%2.%3"}
        # TNR 14 pt bold: цифра ~140 dxa, точка ~70 dxa, пробел ~70 dxa
        lvl_indents = {
            "0": (919, 210),   # 709 + 210 ('1 ')
            "1": (1129, 420),  # 709 + 420 ('1.1 ')
            "2": (1339, 630),  # 709 + 630 ('1.1.1 ')
        }
        for an in root.findall(qn("w:abstractNum")):
            if an.get(qn("w:abstractNumId")) == "10":
                for lvl in an.findall(qn("w:lvl")):
                    ilvl = lvl.get(qn("w:ilvl"))
                    if ilvl not in lvl_texts:
                        continue
                    for el in lvl.findall(qn("w:suff")):
                        lvl.remove(el)
                    suff = OxmlElement("w:suff")
                    suff.set(qn("w:val"), "space")
                    lt = lvl.find(qn("w:lvlText"))
                    if lt is not None:
                        lt.set(qn("w:val"), lvl_texts[ilvl])
                        lvl.insert(list(lvl).index(lt), suff)
                    else:
                        lvl.append(suff)
                    pPr = lvl.find(qn("w:pPr"))
                    if pPr is None:
                        pPr = OxmlElement("w:pPr")
                        lvl.append(pPr)
                    for el in pPr.findall(qn("w:ind")):
                        pPr.remove(el)
                    lft, hng = lvl_indents[ilvl]
                    ind = OxmlElement("w:ind")
                    ind.set(qn("w:left"), str(lft))
                    ind.set(qn("w:hanging"), str(hng))
                    pPr.append(ind)

    # Приводим стиль Normal к точному СТП 01-2024: TNR 14 pt, отступ 1,25 см, интервал 1,0
    if "Normal" in doc.styles:
        st = doc.styles["Normal"]
        st.font.name = "Times New Roman"
        st.font.size = Pt(14)
        st.paragraph_format.first_line_indent = Cm(1.25)
        st.paragraph_format.left_indent = Cm(0)
        st.paragraph_format.line_spacing = 1.0
        st.paragraph_format.space_before = Pt(0)
        st.paragraph_format.space_after = Pt(0)

    for sname in ("Раздел", "Подраздел", "Пункт"):
        if sname in doc.styles:
            st = doc.styles[sname]
            st.font.name = "Times New Roman"
            st.font.size = Pt(14)
            st.font.bold = True
            st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            st.paragraph_format.line_spacing = 1.0

    for sname in ("toc 1", "toc 2", "toc 3"):
        if sname in doc.styles:
            st = doc.styles[sname]
            st.font.name = "Times New Roman"
            st.font.size = Pt(14)
            st.font.bold = False
            st.paragraph_format.line_spacing = 1.0
            st.paragraph_format.space_before = Pt(0)
            st.paragraph_format.space_after = Pt(0)

    if "Центр раз" in doc.styles:
        st = doc.styles["Центр раз"]
        st.font.name = "Times New Roman"
        st.font.size = Pt(14)
        st.font.bold = True
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        st.paragraph_format.left_indent = Cm(0)
        st.paragraph_format.first_line_indent = Cm(0)
        st.paragraph_format.line_spacing = 1.0


def add_page_number_footer(section):
    """Нумерация страниц арабскими цифрами в правом нижнем углу (СТП 01-2024, п. 2.2.8, прил. Л)."""
    section.different_first_page_header_footer = False
    section.footer_distance = Mm(10)
    ftr = section.footer
    ftr.is_linked_to_previous = False
    for p in list(ftr.paragraphs):
        p._element.getparent().remove(p._element)
    p = ftr.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.left_indent = Cm(0)
    p.paragraph_format.right_indent = Cm(0)
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r1 = p.add_run()
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(14)
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    r1._r.append(fld1)

    r2 = p.add_run()
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(14)
    ins = OxmlElement("w:instrText")
    ins.set(qn("xml:space"), "preserve")
    ins.text = " PAGE "
    r2._r.append(ins)

    r3 = p.add_run()
    r3.font.name = "Times New Roman"
    r3.font.size = Pt(14)
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "separate")
    r3._r.append(fld2)

    r4 = p.add_run()
    r4.font.name = "Times New Roman"
    r4.font.size = Pt(14)
    fld3 = OxmlElement("w:fldChar")
    fld3.set(qn("w:fldCharType"), "end")
    r4._r.append(fld3)


def clear_headers_footers(section):
    section.different_first_page_header_footer = False
    for hf in (section.header, section.footer):
        hf.is_linked_to_previous = False
        for p in list(hf.paragraphs):
            p._element.getparent().remove(p._element)
        hf.add_paragraph()


def add_toc_field(doc, toc_entries: list[tuple[int, str, int]] | None = None):
    """Вставляет живое поле TOC с заполненным кешем (стиль кафедры с точечным отточием)."""
    def _set_dot_tab(p, pos_twips=9345):
        pPr = p._p.get_or_add_pPr()
        for el in pPr.findall(qn("w:tabs")):
            pPr.remove(el)
        tabs = OxmlElement("w:tabs")
        tab = OxmlElement("w:tab")
        tab.set(qn("w:val"), "right")
        tab.set(qn("w:leader"), "dot")
        tab.set(qn("w:pos"), str(pos_twips))
        tabs.append(tab)
        pPr.append(tabs)

    if not toc_entries:
        toc_entries = [(1, "ВВЕДЕНИЕ", 4)]

    for idx, (lvl, title, page) in enumerate(toc_entries):
        font_pt = 14.0
        if lvl == 1:
            p = doc.add_paragraph(style="toc 1")
            p.paragraph_format.left_indent = Cm(0)
            p.paragraph_format.first_line_indent = Cm(0)
        elif lvl == 2:
            p = doc.add_paragraph(style="toc 2")
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.first_line_indent = Cm(0)
        else:
            p = doc.add_paragraph(style="toc 2")
            p.paragraph_format.left_indent = Cm(1.0)
            p.paragraph_format.first_line_indent = Cm(0)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        _set_dot_tab(p, 9345)

        if idx == 0:
            rb = p.add_run()
            fc1 = OxmlElement("w:fldChar")
            fc1.set(qn("w:fldCharType"), "begin")
            rb._r.append(fc1)
            ri = p.add_run()
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = ' TOC \\o "1-3" \\h \\z \\u '
            ri._r.append(it)
            rs = p.add_run()
            fc2 = OxmlElement("w:fldChar")
            fc2.set(qn("w:fldCharType"), "separate")
            rs._r.append(fc2)

        rt = p.add_run(title)
        rt.font.name = "Times New Roman"
        rt.font.size = Pt(font_pt)

        rtab = p.add_run()
        rtab._r.append(OxmlElement("w:tab"))

        rp = p.add_run(str(page))
        rp.font.name = "Times New Roman"
        rp.font.size = Pt(font_pt)

        if idx == len(toc_entries) - 1:
            re_run = p.add_run()
            fc3 = OxmlElement("w:fldChar")
            fc3.set(qn("w:fldCharType"), "end")
            re_run._r.append(fc3)


def latex_to_omml(tex: str):
    """Конвертирует LaTeX-формулу в нативный XML-элемент Word OMML (<m:oMath>)."""
    # latex2mathml не всегда любит русские \text{...} с запятыми – аккуратно прогоняем
    mml = l2m.convert(tex)
    omml_doc = _XSLT(etree.fromstring(mml.encode("utf-8")))
    root = omml_doc.getroot()
    # Создаём m:oMathPara обёртку или возвращаем m:oMath
    return parse_xml(etree.tostring(root, encoding="unicode"))


# --------------------------------------------------------------------------
# Генераторы таблиц ::gen из data.py
# --------------------------------------------------------------------------
def _fmt_num(x: float, dec=2) -> str:
    s = f"{x:,.{dec}f}".replace(",", "\u00a0").replace(".", ",")
    return s


def gen_table_data(name: str) -> tuple[str, list[str], list[list[str]]]:
    """Возвращает (название таблицы, шапка, строки) для ::gen <name>."""
    if name == "vlan_table":
        rows = []
        for v in D.VLANS:
            b1 = v.hosts_now.get(1, 0)
            b2 = v.hosts_now.get(2, 0)
            rows.append([str(v.vid), v.name, v.purpose, f"{b1} / {b2}", v.policy])
        return (
            "Виртуальные локальные сети (VLAN) и политика доступа",
            ["VLAN ID", "Имя", "Назначение", "Узлов (зд. 1 / зд. 2)", "Политика фильтрации"],
            rows,
        )
    if name == "vlsm_table":
        rows = []
        for r in D.vlsm_rows():
            rows.append([
                f"Здание {r['b']}",
                f"{r['vid']} ({r['name']})",
                str(r["now"]),
                str(r["need"]),
                f"/{r['prefix']} ({r['capacity']})",
                r["cidr"],
                f"{r['first']} – {r['last']}",
            ])
        return (
            "Расчёт и распределение подсетей IPv4 методом VLSM (запас 50 %)",
            ["Здание", "VLAN", "Узлов", "Треб.", "Префикс (ёмк.)", "Подсеть", "Диапазон адресов"],
            rows,
        )
    if name == "ipv6_table":
        rows = []
        for b in (1, 2):
            for vid in sorted(D.SUBNETS_V4[b]):
                v = D.VLAN_BY_ID[vid]
                if vid == 99:
                    rows.append([f"Здание {b}", f"{vid} ({v.name})", "–", "–", "Не назначается (только IPv4)"])
                else:
                    sub = D.v6_subnet(b, vid)
                    gw = sub.replace("::/64", "::1")
                    mode = "SLAAC (RA)" if vid in (10, 20) else "Статический"
                    rows.append([f"Здание {b}", f"{vid} ({v.name})", sub, gw, mode])
        return (
            "Распределение подсетей IPv6 по зданиям и VLAN (префиксы RFC 3849)",
            ["Здание", "VLAN", "Подсеть /64", "Адрес шлюза", "Способ назначения"],
            rows,
        )
    if name == "hosts_table":
        rows = []
        for d in D.DEVICES:
            v4 = f"{d.v4}/{D.prefix_len(d.b, d.vlan)}" if d.v4 and d.vlan else (d.v4 or "–")
            v6 = d.v6 or "–"
            rows.append([d.pos, d.model, f"Зд. {d.b}", str(d.vlan or "–"), v4, v6, d.addr_mode])
        for b in (1, 2):
            cnt = sum(D.MOBILE[b].values())
            rows.append([
                f"SM{b}-1…{cnt}", "Личные смартфоны", f"Зд. {b}", "20",
                f"DHCP {D.SUBNETS_V4[b][20]}", f"SLAAC {D.v6_subnet(b, 20)}", "DHCP / SLAAC",
            ])
        return (
            "Адресация узлов локальной компьютерной сети",
            ["Поз.", "Модель / тип", "Зд.", "VLAN", "Адрес IPv4", "Адрес IPv6", "Назначение"],
            rows,
        )
    if name == "router_ports":
        rows = []
        for b in (1, 2):
            pts = D.router_ports(b)
            i = 0
            while i < len(pts):
                port, mode, dest = pts[i]
                if mode == "резерв":
                    j = i
                    while j + 1 < len(pts) and pts[j + 1][1] == "резерв":
                        j += 1
                    lbl = f"{pts[i][0]}–{pts[j][0]}" if j > i else port
                    rows.append([f"RT{b}", lbl, "резерв", "отключены" if j > i else dest])
                    i = j + 1
                else:
                    rows.append([f"RT{b}", port, mode, dest])
                    i += 1
        return (
            "Распределение портов маршрутизаторов RT1 и RT2",
            ["Устр.", "Порт", "Режим", "Подключение / назначение"],
            rows,
        )
    if name in ("switch_ports_1", "switch_ports_2"):
        b = 1 if name.endswith("1") else 2
        pts = D.switch_ports(b)
        rows = []
        i = 0
        while i < len(pts):
            p, mode, vl, dev, sock = pts[i]
            if mode == "отключён":
                j = i
                while j + 1 < len(pts) and pts[j + 1][1] == "отключён":
                    j += 1
                cnt = j - i + 1
                lbl = f"G{pts[i][0]}–G{pts[j][0]}" if j > i else f"G{p}"
                rows.append([lbl, "отключён", "–", f"резерв ({cnt} порт.)", "shutdown"])
                i = j + 1
            else:
                rows.append([f"G{p}", mode, vl, dev, "–" if sock == "—" else sock])
                i += 1
        return (
            f"Распределение портов коммутатора SW{b} (здание {b})",
            ["Порт", "Режим", "VLAN", "Подключённое устройство", "Розетка / примечание"],
            rows,
        )
    if name in ("cable_lines_1", "cable_lines_2"):
        b = 1 if name.endswith("1") else 2
        cc = D.cable_calc()["buildings"][b]
        rows = []
        for idx, (sid, dev, m) in enumerate(cc["lines"], start=1):
            rows.append([
                sid, f"{b}-{idx:02d}", dev,
                _fmt_num(m["horiz"], 2), _fmt_num(m["vert"], 2), _fmt_num(m["total"], 2),
            ])
        rows.append(["Итого", "–", f"{cc['n']} линий", "–", "–", _fmt_num(cc["exact"], 1)])
        return (
            f"Длины горизонтальных линий СКС в здании {b}",
            ["Розетка", "Порт панели", "Устройство", "Гориз., м", "Верт., м", "Итого с запасом, м"],
            rows,
        )
    if name == "bom_summary":
        by_g, total = D.bom_totals()
        rows = []
        for g in D.GROUPS:
            val = by_g.get(g, 0.0)
            rows.append([g, _fmt_num(val, 2), _fmt_num(val / total * 100, 1)])
        rows.append(["Итого по проекту", _fmt_num(total, 2), "100,0"])
        return (
            "Сводная смета затрат на создание локальной компьютерной сети (цены РБ на 26.10.2026)",
            ["Группа оборудования и материалов", "Стоимость, BYN", "Доля, %"],
            rows,
        )
    if name == "bom_full":
        rows = []
        total = 0.0
        for it in D.bom():
            s = it.qty * it.price
            total += s
            q = str(int(it.qty)) if float(it.qty).is_integer() else _fmt_num(it.qty, 1)
            rows.append([
                it.pos or "–", it.name, q, it.unit,
                _fmt_num(it.price, 2), _fmt_num(s, 2),
            ])
        rows.append(["–", "ИТОГО", "–", "–", "–", _fmt_num(total, 2)])
        return (
            "Полная спецификация и смета оборудования, изделий и материалов (цены РБ на 26.10.2026)",
            ["Поз.", "Наименование", "Кол.", "Ед.", "Цена, BYN", "Сумма, BYN"],
            rows,
        )
    raise ValueError(f"Unknown ::gen target: {name}")


# --------------------------------------------------------------------------
# Загрузка компактной библиографии (refs_compact.txt, ~2 стр.) и маппинг ключей
# --------------------------------------------------------------------------
REF_ALIAS: dict[str, str] = {
    # Торговые площадки и прайсы РБ
    "21vek_bylectrica": "shopby_cat",
    "deal_rexant_pp": "shopby_cat",
    "lix_cmo9": "shopby_cat",
    # Провайдер и регулятор
    "bt_channels": "bt_internet",
    "bt_vpn": "bt_internet",
    "onliner_belgie": "mpt_rch",
    # Документация производителей (выбранные модели)
    "tplink_jetstream_cli": "tplink_sg2016p",
    "tplink_sg1016pe": "tplink_sg2016p",
    "tplink_eap225": "tplink_eap613",
    "tplink_eap613_ug": "tplink_eap613",
    "synology_dsm_doc": "synology_ds223j",
    # Альтернативные модели из таблиц сравнения -> сводный каталог
    "dlink_1100_16": "onliner_cat",
    "dlink_1210_16": "onliner_cat",
    "hp_150nw": "onliner_cat",
    "qnap_ts233": "onliner_cat",
    "ui_u6plus": "onliner_cat",
    "tplink_er605": "onliner_cat",
    "mikrotik_cap_ax": "onliner_cat",
    "mikrotik_css326": "onliner_cat",
    "mikrotik_rb5009": "onliner_cat",
    # Стандарты IEEE / ITU / TIA / учебная литература
    "fluke_cca": "tia5682e",
    "ieee8023bz": "ieee8023",
    "itu_p2040": "itur_p1238",
    "sut_fresnel": "olifer2020",
    # RFC -> базовые спецификации и учебник
    "rfc791": "olifer2020",
    "rfc2131": "olifer2020",
    "rfc5905": "olifer2020",
    "rfc9110": "olifer2020",
    "rfc3849": "rfc5737",
    "rfc4193": "rfc8200",
    "rfc4291": "rfc8200",
    "rfc4303": "rfc7296",
    "rfc4861": "rfc4862",
    "rfc8106": "rfc4862",
}


def resolve_ref_key(key: str) -> str:
    """Сводит детальные ключи цитирования к компактному списку refs_compact.txt."""
    if key in REF_ALIAS:
        return REF_ALIAS[key]
    if key.startswith(("onl_", "onliner_")):
        return "onliner_cat"
    if key.startswith(("shop_", "gigamarket_")):
        return "shopby_cat"
    if key.startswith(("mikrotik_", "ros7_")):
        return "mikrotik_hex_refresh"
    return key


def load_refs() -> dict[str, str]:
    refs: dict[str, str] = {}
    compact_path = CONTENT / "refs_compact.txt"
    for ln in compact_path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#") or "|" not in ln:
            continue
        k, desc = ln.split("|", 1)
        refs[k.strip().lstrip("@")] = desc.strip()
    return refs


def parse_md(text: str) -> list[dict]:
    """Разбирает наш упрощённый Markdown (см. CONTENT_GUIDE.md) в список блоков."""
    lines = text.splitlines()
    blocks: list[dict] = []
    i = 0
    n = len(lines)
    while i < n:
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        # Кодовый блок ```...```
        if s.startswith("```"):
            lang = s[3:].strip()
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            blocks.append({"type": "code", "lang": lang, "text": "\n".join(code_lines)})
            continue
        # Заголовки
        if s.startswith("#* "):
            blocks.append({"type": "h_unnum", "text": s[3:].strip()})
            i += 1
            continue
        if s.startswith("### "):
            blocks.append({"type": "h3", "text": s[4:].strip()})
            i += 1
            continue
        if s.startswith("## "):
            blocks.append({"type": "h2", "text": s[3:].strip()})
            i += 1
            continue
        if s.startswith("# "):
            blocks.append({"type": "h1", "text": s[2:].strip()})
            i += 1
            continue
        # ::gen
        if s.startswith("::gen "):
            blocks.append({"type": "gen", "name": s[6:].strip()})
            i += 1
            continue
        # Формула[label]: tex
        m = re.match(r"^Формула\[([^\]]+)\]:\s*(.+)$", s)
        if m:
            blocks.append({"type": "eq", "label": m.group(1).strip(), "tex": m.group(2).strip()})
            i += 1
            continue
        # Рисунок[label]: caption | path
        m = re.match(r"^Рисунок\[([^\]]+)\]:\s*(.+?)\s*\|\s*(.+)$", s)
        if m:
            blocks.append({"type": "fig", "label": m.group(1).strip(),
                           "caption": m.group(2).strip(), "path": m.group(3).strip()})
            i += 1
            continue
        # Таблица[label]: caption  (за ней идут строки |...|)
        m = re.match(r"^Таблица\[([^\]]+)\]:\s*(.+)$", s)
        if m:
            label, caption = m.group(1).strip(), m.group(2).strip()
            i += 1
            while i < n and not lines[i].strip():
                i += 1
            tlines = []
            while i < n and lines[i].strip().startswith("|"):
                tlines.append(lines[i].strip())
                i += 1
            headers, rows = _parse_md_table(tlines)
            blocks.append({"type": "table", "label": label, "caption": caption,
                           "headers": headers, "rows": rows})
            continue
        # Перечисление (список - ...)
        if s.startswith("- "):
            items = []
            while i < n and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append({"type": "list", "items": items})
            continue
        # Обычный абзац (может быть одна или несколько непустых строк подряд)
        para_lines = [s]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith(("#", "- ", "```", "::gen ", "|",
                                           "Таблица[", "Формула[", "Рисунок["))):
                break
            para_lines.append(nxt)
            i += 1
        blocks.append({"type": "para", "text": " ".join(para_lines)})
    return blocks


def _parse_md_table(tlines: list[str]) -> tuple[list[str], list[list[str]]]:
    def split_row(r: str) -> list[str]:
        r = r.strip()
        if r.startswith("|"):
            r = r[1:]
        if r.endswith("|"):
            r = r[:-1]
        return [c.strip() for c in r.split("|")]

    if not tlines:
        return [], []
    headers = split_row(tlines[0])
    rows = []
    for ln in tlines[1:]:
        cells = split_row(ln)
        if all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
            continue
        while len(cells) < len(headers):
            cells.append("")
        rows.append(cells[:len(headers)])
    return headers, rows


# --------------------------------------------------------------------------
# Проход 1: сбор номеров таблиц, рисунков, формул и источников
# --------------------------------------------------------------------------
class Registry:
    def __init__(self, ref_db: dict[str, str]):
        self.ref_db = ref_db
        self.tabs: dict[str, str] = {}
        self.figs: dict[str, str] = {}
        self.eqs: dict[str, str] = {}
        self.gen_tabs: dict[tuple[int, int], str] = {}
        self.cite_order: list[str] = []
        self.cite_num: dict[str, int] = {}
        self.missing_refs: set[str] = set()
        self.missing_labels: set[str] = set()

    def _scan_cites(self, text: str):
        for m in re.finditer(r"\[(@[^\]]+)\]", text):
            for raw_k in re.findall(r"@([a-zA-Z0-9_]+)", m.group(1)):
                k = resolve_ref_key(raw_k)
                if k not in self.cite_num:
                    self.cite_order.append(k)
                    self.cite_num[k] = len(self.cite_order)
                    if k not in self.ref_db:
                        self.missing_refs.add(k)

    def scan(self, all_blocks: list[list[dict]]):
        sec = 0
        t_cnt = f_cnt = e_cnt = 0
        for fi, blocks in enumerate(all_blocks):
            for bi, b in enumerate(blocks):
                tp = b["type"]
                if tp == "h1":
                    sec += 1
                    t_cnt = f_cnt = e_cnt = 0
                elif tp == "table":
                    t_cnt += 1
                    self.tabs[b["label"]] = f"{sec}.{t_cnt}"
                    self._scan_cites(b["caption"])
                    for r in [b["headers"]] + b["rows"]:
                        for c in r:
                            self._scan_cites(c)
                elif tp == "gen":
                    t_cnt += 1
                    num = f"{sec}.{t_cnt}"
                    self.gen_tabs[(fi, bi)] = num
                    # также регистрируем по имени gen на случай ссылки {tab:vlsm_table}
                    self.tabs[b["name"]] = num
                elif tp == "fig":
                    f_cnt += 1
                    self.figs[b["label"]] = f"{sec}.{f_cnt}"
                    self._scan_cites(b["caption"])
                elif tp == "eq":
                    e_cnt += 1
                    self.eqs[b["label"]] = f"{sec}.{e_cnt}"
                elif tp == "para":
                    self._scan_cites(b["text"])
                elif tp == "list":
                    for it in b["items"]:
                        self._scan_cites(it)

    def resolve(self, text: str) -> str:
        # 1. Ссылки [@k1; @k2] с неразрывным пробелом перед '[' (СТП 01-2024, п. 2.8.2)
        def _fmt_nums(nums: list[int]) -> str:
            # Сворачиваем >= 3 подряд идущих номера в диапазон [1–3]
            parts: list[str] = []
            i = 0
            while i < len(nums):
                j = i
                while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
                    j += 1
                if j - i >= 2:
                    parts.append(f"{nums[i]}–{nums[j]}")
                elif j - i == 1:
                    parts.append(f"{nums[i]}, {nums[j]}")
                else:
                    parts.append(str(nums[i]))
                i = j + 1
            return "[" + ", ".join(parts) + "]"

        def rep_cite(m):
            lead = "\u00a0" if m.group(1) else ""
            raw_keys = re.findall(r"@([a-zA-Z0-9_]+)", m.group(2))
            nums = sorted({self.cite_num[resolve_ref_key(k)] for k in raw_keys if resolve_ref_key(k) in self.cite_num})
            if not nums:
                return m.group(0)
            return lead + _fmt_nums(nums)

        text = re.sub(r"( +)?\[(@[^\]]+)\]", rep_cite, text)

        # 2. {tab:x}, {fig:x}, {eq:x}, {app:x}
        def rep_ref(m):
            kind, key = m.group(1), m.group(2)
            if kind == "tab":
                if key in self.tabs:
                    return self.tabs[key]
            elif kind == "fig":
                if key in self.figs:
                    return self.figs[key]
            elif kind == "eq":
                if key in self.eqs:
                    return self.eqs[key]
            elif kind == "app":
                if key in APPS:
                    return APPS[key]
            self.missing_labels.add(f"{kind}:{key}")
            return f"??{kind}:{key}??"

        text = re.sub(r"\{(tab|fig|eq|app):([a-zA-Z0-9_]+)\}", rep_ref, text)
        # Убираем случайную markdown-разметку **жирный** / *курсив* / `код`
        text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
        text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", text)
        text = re.sub(r"`([^`]+)`", r"\1", text)
        return text


# --------------------------------------------------------------------------
# Вставка элементов в python-docx
# --------------------------------------------------------------------------
def _choose_table_font_pt(headers: list[str], rows: list[list[str]], font_pt: float | None) -> float:
    """Кегль таблиц по СТП 01-2024: строго 14 пт для 2–4 столбцов, 12 пт для 5–7 столбцов."""
    if font_pt is not None:
        return max(12.0, float(font_pt))
    return 14.0 if len(headers) <= 4 else 12.0


def _set_table_borders_custom(tbl, bottom_visible=True):
    tblPr = tbl._tbl.tblPr
    for el in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(el)
    bot = '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>' if bottom_visible else '<w:bottom w:val="none"/>'
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'{bot}'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '</w:tblBorders>'
    ))


def _set_cell_bottom_none(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    for el in tcPr.findall(qn("w:tcBorders")):
        tcPr.remove(el)
    tcPr.append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}><w:bottom w:val="none"/></w:tcBorders>'
    ))


def _set_cell_w(cell, cw: int):
    tcPr = cell._tc.get_or_add_tcPr()
    for el in tcPr.findall(qn("w:tcW")):
        tcPr.remove(el)
    tcW = OxmlElement("w:tcW")
    tcW.set(qn("w:w"), str(cw))
    tcW.set(qn("w:type"), "dxa")
    tcPr.append(tcW)


def add_styled_table(
    doc,
    tbl_num: str,
    title: str,
    headers: list[str],
    rows: list[list[str]],
    font_pt: float | None = None,
    note: str | None = None,
    split_at: list[int] | None = None,
    trailing_spacer: bool = True,
):
    """Вставляет таблицу по СТП 01-2024 (14/12 пт, «Продолжение таблицы X.Y», строка примечания)."""
    eff_pt = _choose_table_font_pt(headers, rows, font_pt)
    ncols = len(headers)
    is_compact_page = (len(rows) >= 22)
    hpad = 32 if (is_compact_page and ncols >= 7) else (36 if ncols >= 6 else (48 if ncols == 5 else 54))
    vpad_hdr = 20 if is_compact_page else (40 if eff_pt <= 12.0 else 44)
    vpad_row = 10 if is_compact_page else (30 if eff_pt <= 12.0 else 36)

    # Расчёт пропорциональных ширин столбцов (ширина текстового поля = 16,5 см = 9355 dxa)
    total_dxa = 9355
    weights = []
    mins = []
    for j in range(ncols):
        col_texts = [headers[j]] + [r[j] for r in rows if j < len(r)]
        lens = sorted(len(t.strip()) for t in col_texts)
        p85 = lens[int(0.85 * (len(lens) - 1))] if lens else 4
        hdr_words = re.findall(r"\S+", headers[j])
        min_chars = max([len(w) for w in hdr_words] + [3])
        # Не раздуваем узкие служебные столбцы (Зд., Поз., Кол., Ед., VLAN)
        cap_min = 1280 if ncols >= 6 else (1420 if ncols == 5 else 1600)
        min_dxa = max(500, min(cap_min, int(min_chars * eff_pt * 9.0) + 2 * hpad + 40))
        mins.append(min_dxa)
        weights.append(max(3.5, float(p85) ** 0.82))

    if sum(mins) >= total_dxa:
        scale = total_dxa / sum(mins)
        col_widths = [int(m * scale) for m in mins]
    else:
        rem = total_dxa - sum(mins)
        wsum = sum(weights)
        col_widths = [m + int(rem * (w / wsum)) for m, w in zip(mins, weights)]
    col_widths[-1] += total_dxa - sum(col_widths)

    # Разбиение строк на части по split_at (для «Продолжение таблицы X.Y», п. 2.6.4, рис. 2.2)
    # Специальное значение [-1] переносит всю короткую таблицу на следующую страницу целиком
    # (чтобы не оставлять «висячую» 1 строку на границе страницы).
    raw_splits = list(split_at or [])
    force_new_page = (-1 in raw_splits)
    cuts = sorted({c for c in raw_splits if 0 < c < len(rows)})
    bounds = [0] + cuts + [len(rows)]
    parts = [rows[bounds[i]:bounds[i + 1]] for i in range(len(bounds) - 1)]

    def _nbsp_short(s: str) -> str:
        return re.sub(
            r"\b(варианта|RAID|VLAN|здания|Зд\.)\s+(\d+)",
            lambda m: m.group(1) + "\u00a0" + m.group(2),
            s,
        )

    title_fmt = _nbsp_short(title.rstrip("."))

    for pi, part_rows in enumerate(parts):
        is_first = (pi == 0)
        is_last = (pi == len(parts) - 1)
        has_note = is_last and bool(note)

        cp = doc.add_paragraph()
        cp.style = doc.styles["Normal"]
        cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cp.paragraph_format.left_indent = Cm(0)
        cp.paragraph_format.first_line_indent = Cm(0)
        cp.paragraph_format.page_break_before = (force_new_page if is_first else True)
        cp.paragraph_format.space_before = Pt(0 if (not is_first or force_new_page) else 14)
        cp.paragraph_format.space_after = Pt(0)
        cp.paragraph_format.line_spacing = 1.0
        cp.paragraph_format.keep_with_next = True
        cap_text = f"Таблица {tbl_num} – {title_fmt}" if is_first else f"Продолжение таблицы {tbl_num}"
        rc = cp.add_run(cap_text)
        rc.font.name = "Times New Roman"
        rc.font.size = Pt(14)

        tbl = doc.add_table(rows=1 + len(part_rows) + (1 if has_note else 0), cols=ncols)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        _set_table_borders_custom(tbl, bottom_visible=is_last)

        tblPr = tbl._tbl.tblPr
        for el in tblPr.findall(qn("w:tblW")):
            tblPr.remove(el)
        tw = OxmlElement("w:tblW")
        tw.set(qn("w:w"), str(total_dxa))
        tw.set(qn("w:type"), "dxa")
        tblPr.append(tw)
        for el in tblPr.findall(qn("w:tblLayout")):
            tblPr.remove(el)
        tl = OxmlElement("w:tblLayout")
        tl.set(qn("w:type"), "fixed")
        tblPr.append(tl)

        tblGrid = tbl._tbl.tblGrid
        if tblGrid is None:
            tblGrid = OxmlElement("w:tblGrid")
            tbl._tbl.insert(1, tblGrid)
        for el in list(tblGrid):
            tblGrid.remove(el)
        for cw in col_widths:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(cw))
            tblGrid.append(gc)

        keep_whole = (not cuts) and (len(part_rows) <= 14 or is_compact_page)

        # Определяем единообразное выравнивание (СТП 01-2024: без разнобоя внутри строки/графы)
        _CENTER_WORDS = {
            "да", "нет", "есть", "отсутствует", "бюджетный", "средний", "высокий",
            "выбран", "отклонён", "выбран (ups1)", "выбран (ups2)", "пассивное",
            "лазерная", "медь", "cca", "pvc", "lszh", "шт.", "м", "л.", "с.",
            "бухта", "компл.", "не закупается", "разрешить", "отбросить",
            "ipv4", "ipv6", "ipv4, ipv6", "wan", "lan", "poe", "access",
            "trunk", "резерв", "статический", "отключены", "текстовый файл",
            "бинарный файл", "бытовой класс",
        }

        def _is_center_val(s: str) -> bool:
            st = s.strip()
            if not st or st in ("–", "—", "-"):
                return True
            if st.lower() in _CENTER_WORDS:
                return True
            # Числа, диапазоны, дроби, проценты, арифметические выражения («6 + 3 = 9», «550 × 450 × 500»)
            if re.match(r"^[\d\s\u00a0,\.−–+=/%±×·<>≤≥≈~():-]+$", st) and len(st) <= 26:
                return True
            # Короткие коды (G1, XS10, RT1, 1U, 1-01, 2-11, PC1…PC12, /27 (30))
            if re.match(r"^(?:[A-ZА-Я]{1,3}\d+[A-ZА-Я]?|\d+[–-]\d+U?|\d+U|\d+–\d+U\s*/\s*\d+U|\d+-\d+|Зд\.\s*\d+|Здание\s*\d+|/\d+\s*\(\d+\))$", st):
                return True
            # Короткое число с единицей («3 года», «24–36 мес», «до 128», «до 4 096», «18 / 18 стр./мин»)
            if re.match(r"^(?:до\s+|около\s+)?[\d\s\u00a0,\.−–/+]+(?:года|лет|мес\.?|гб|тб|мб|вт|ва|ггц|мгц|дб|дбм|дби|мм|м|стр\.?/мин|гбит/с|мбит/с)$", st.lower()):
                return True
            return False

        is_matrix = bool(headers) and headers[0].strip() in ("Критерий", "Параметр") and ncols >= 3
        col_center: list[bool] = [False] * ncols
        if not is_matrix:
            for j in range(ncols):
                vals = [
                    r[j].strip() for r in rows
                    if j < len(r) and r[j].strip() and r[j].strip() not in ("–", "—", "-")
                    and not (j == 0 and r[j].strip().startswith(("Итого", "ИТОГО")))
                ]
                if vals:
                    ratio = sum(1 for v in vals if _is_center_val(v)) / len(vals)
                    # Узкие/числовые/кодовые столбцы выравниваем по центру целиком
                    col_center[j] = (ratio >= 0.7) and (max(len(v) for v in vals) <= 26)
        else:
            # Для таблиц «Параметр | Здание 1 | Здание 2» с преимущественно числовыми графами (напр., табл. 4.9)
            for j in range(1, ncols):
                vals = [r[j].strip() for r in rows if j < len(r) and r[j].strip()]
                if vals and sum(1 for v in vals if _is_center_val(v)) / len(vals) >= 0.75 and max(len(v) for v in vals) <= 28:
                    col_center[j] = True

        # Шапка (по СТП 01-2024 – по центру, обычное начертание)
        set_row_props(tbl.rows[0], is_header=True, cant_split=True)
        for j, htxt in enumerate(headers):
            cell = tbl.rows[0].cells[j]
            _set_cell_w(cell, col_widths[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=vpad_hdr, bottom=vpad_hdr, left=hpad, right=hpad)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            if keep_whole and part_rows:
                p.paragraph_format.keep_with_next = True
            run = p.add_run(_nbsp_short(htxt))
            run.bold = False
            run.font.name = "Times New Roman"
            run.font.size = Pt(eff_pt)

        # Данные (СТП 01-2024: пустые ячейки недопустимы – ставим прочерк «–»)
        for i, rdata in enumerate(part_rows):
            row = tbl.rows[i + 1]
            set_row_props(row, is_header=False, cant_split=True)
            is_total = bool(rdata and any(t.startswith(("Итого", "ИТОГО")) for t in rdata[:3]))
            is_bottom_open = (not is_last) and (i == len(part_rows) - 1)
            row_keep = keep_whole and (i < len(part_rows) - 1 or has_note)
            # В матричных таблицах сравнения вся строка значений (j >= 1) выравнивается единообразно
            matrix_row_center = False
            if is_matrix:
                vcells = [rdata[k].strip() for k in range(1, min(ncols, len(rdata)))]
                non_dash = [v for v in vcells if v and v not in ("–", "—", "-")]
                if non_dash:
                    all_short = max(len(v) for v in non_dash) <= 22
                    frac = sum(1 for v in non_dash if _is_center_val(v)) / len(non_dash)
                    matrix_row_center = all_short and (frac >= 0.5 or max(len(v) for v in non_dash) <= 15)
            for j, raw_txt in enumerate(rdata):
                ctxt = raw_txt.strip()
                if not ctxt or ctxt in ("—", "-"):
                    ctxt = "–"
                cell = row.cells[j]
                _set_cell_w(cell, col_widths[j])
                if is_bottom_open:
                    _set_cell_bottom_none(cell)
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                set_cell_margins(cell, top=vpad_row, bottom=vpad_row, left=hpad, right=hpad)
                p = cell.paragraphs[0]
                if ctxt == "–":
                    align_c = True
                elif j == 0 and ctxt.startswith(("Итого", "ИТОГО")):
                    align_c = False
                elif is_matrix and j >= 1:
                    align_c = matrix_row_center or col_center[j]
                else:
                    align_c = col_center[j]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if align_c else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                if row_keep:
                    p.paragraph_format.keep_with_next = True
                run = p.add_run(ctxt)
                run.bold = is_total
                run.font.name = "Times New Roman"
                run.font.size = Pt(eff_pt)

        # Строка примечания внутри таблицы (СТП 01-2024, п. 2.6.7, рис. 2.4)
        if has_note and note:
            nrow = tbl.rows[-1]
            set_row_props(nrow, is_header=False, cant_split=True)
            merged = nrow.cells[0]
            for j in range(1, ncols):
                merged = merged.merge(nrow.cells[j])
            _set_cell_w(merged, total_dxa)
            merged.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(merged, top=42, bottom=42, left=65, right=65)
            pn = merged.paragraphs[0]
            pn.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pn.paragraph_format.first_line_indent = Cm(0)
            pn.paragraph_format.space_before = Pt(0)
            pn.paragraph_format.space_after = Pt(0)
            pn.paragraph_format.line_spacing = 1.0
            rn = pn.add_run(f"Примечание – {note}")
            rn.font.name = "Times New Roman"
            rn.font.size = Pt(12.0)

    # Пустая строка (отбивка ~14 пт) после последней части таблицы по СТП 01-2024
    # (не добавляем в самом конце раздела перед разрывом страницы, чтобы избежать пустого листа)
    if trailing_spacer:
        sp = doc.add_paragraph()
        sp.paragraph_format.first_line_indent = Cm(0)
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(12)
        sp.paragraph_format.line_spacing = 1.0
        sr = sp.add_run("")
        sr.font.size = Pt(2)


def add_equation(doc, tex: str, eq_num: str, punct: str = "."):
    """Вставляет формулу OMML с номером по правому краю и знаком препинания (СТП 01-2024, п. 2.4.7)."""
    tbl = doc.add_table(rows=1, cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl, visible=False)
    set_row_props(tbl.rows[0], is_header=False, cant_split=True)
    widths = [Mm(18), Mm(129), Mm(18)]
    for j, w in enumerate(widths):
        cell = tbl.rows[0].cells[j]
        cell.width = w
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell, top=95, bottom=95, left=20, right=20)
        p = cell.paragraphs[0]
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        if punct == ",":
            p.paragraph_format.keep_with_next = True

    p_mid = tbl.rows[0].cells[1].paragraphs[0]
    p_mid.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tex_clean = tex.strip().rstrip(".,;")
    tex_with_punct = f"{tex_clean}\\,{punct}" if punct else tex_clean
    try:
        omml = latex_to_omml(tex_with_punct)
        p_mid._p.append(omml)
    except Exception as e:
        print(f"[WARN] OMML failed for {tex_with_punct!r}: {e}", file=sys.stderr)
        r = p_mid.add_run(tex_clean + punct)
        r.font.name = "Times New Roman"
        r.font.size = Pt(14)

    p_num = tbl.rows[0].cells[2].paragraphs[0]
    p_num.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rn = p_num.add_run(f"({eq_num})")
    rn.font.name = "Times New Roman"
    rn.font.size = Pt(14)


def add_code_block(doc, code_text: str, font_pt=12.0, line_spacing=1.0):
    """Выводит фрагмент конфигурации как обычные абзацы Courier New 12 пт без рамки."""
    raw_lines = code_text.splitlines()
    # Убираем ведущие/хвостовые пустые строки; внутренние пустые строки превращаем в отступ 6 пт
    entries: list[tuple[str, bool]] = []
    for ln in raw_lines:
        if ln.strip() == "":
            if entries:
                prev_ln, _ = entries[-1]
                entries[-1] = (prev_ln, True)
        else:
            entries.append((ln, False))

    for idx, (ln, has_gap_after) in enumerate(entries):
        is_first = (idx == 0)
        is_last = (idx == len(entries) - 1)
        p = doc.add_paragraph(style="Normal")
        suppress_hyphenation(p)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(1.25)
        p.paragraph_format.right_indent = Cm(0)
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(2 if is_first else 0)
        p.paragraph_format.space_after = Pt(8 if is_last else (5 if has_gap_after else 0))
        p.paragraph_format.line_spacing = line_spacing
        # Не отрываем строку-комментарий, начало секции и перенос '\' от следующей команды
        st = ln.lstrip()
        if not is_last and (st.startswith(("#", "!")) or ln.rstrip().endswith("\\") or (st.startswith("/") and " " not in st.strip())):
            p.paragraph_format.keep_with_next = True
        run = p.add_run(ln)
        run.font.name = "Courier New"
        run.font.size = Pt(font_pt)
        rPr = run._element.get_or_add_rPr()
        for old_rf in rPr.findall(qn("w:rFonts")):
            rPr.remove(old_rf)
        rPr.append(parse_xml(
            f'<w:rFonts {nsdecls("w")} w:ascii="Courier New" w:hAnsi="Courier New" '
            'w:eastAsia="Courier New" w:cs="Courier New"/>'
        ))


def add_figure(doc, img_path: Path, caption: str, max_w_cm=15.8, max_h_cm=10.8):
    with Image.open(img_path) as im:
        iw, ih = im.size
    aspect = iw / ih if ih else 1.6
    w_cm = max_w_cm
    h_cm = w_cm / aspect
    if h_cm > max_h_cm:
        h_cm = max_h_cm
        w_cm = h_cm * aspect

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.left_indent = Cm(0)
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(14)
    p_img.paragraph_format.space_after = Pt(8)
    p_img.paragraph_format.line_spacing = 1.0
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Cm(w_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.left_indent = Cm(0)
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(14)
    p_cap.paragraph_format.line_spacing = 1.0
    r = p_cap.add_run(caption.rstrip("."))
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)


# --------------------------------------------------------------------------
# Титульный лист и Лист задания
# --------------------------------------------------------------------------
def prepare_title_page(doc):
    """Оставляет титульный лист из шаблона (параграфы 0..42) и подставляет данные варианта 4."""
    body = doc.element.body
    # Удаляем всё после абзаца 'Минск 2026' (перед СОДЕРЖАНИЕ)
    cut_idx = None
    for i, el in enumerate(list(body)):
        if el.tag == qn("w:p"):
            txt = docx.text.paragraph.Paragraph(el, doc).text.strip()
            if txt == "СОДЕРЖАНИЕ":
                cut_idx = i
                break
    assert cut_idx is not None, "Не найден абзац СОДЕРЖАНИЕ в шаблоне"
    for el in list(body)[cut_idx:]:
        if el.tag != qn("w:sectPr"):
            body.remove(el)

    # Обновляем текст титульного листа, сохраняя форматирование runs
    replacements = [
        ("ПРОЕКТИРОВАНИЕ ЛОКАЛЬНОЙ КОМПЬЮТЕРНОЙ СЕТИ", "ЛОКАЛЬНАЯ КОМПЬЮТЕРНАЯ СЕТЬ\n(Вариант 4)"),
        ("БГУИР КП 1–40 02 01 005 ПЗ", "БГУИР КП 1–40 02 01 004 ПЗ"),
        ("150541", "250541"),
        ("В.Г. Дулинец", "Р. Е. Власов"),
        ("Ю.В. Смирнов", "Ю. В. Смирнов"),
    ]
    for p in doc.paragraphs:
        full = p.text
        for old, new in replacements:
            if old in full:
                # Сохраняем стиль первого непустого run
                fmt_run = next((r for r in p.runs if r.text.strip()), p.runs[0] if p.runs else None)
                bold = fmt_run.bold if fmt_run else None
                size = fmt_run.font.size if fmt_run else Pt(14)
                fname = (fmt_run.font.name if fmt_run else None) or "Times New Roman"
                new_txt = full.replace(old, new).rstrip(" ")
                for r in p.runs:
                    r.text = ""
                if p.runs:
                    p.runs[0].text = new_txt
                    p.runs[0].bold = bold
                    p.runs[0].font.size = size
                    p.runs[0].font.name = fname
                full = new_txt

    # Убираем лишний пустой абзац, если добавили перенос строки на теме, чтобы 'Минск 2026' не уехал на 2-ю стр.
    empties = [p for p in doc.paragraphs[10:17] if not p.text.strip()]
    if empties:
        empties[0]._element.getparent().remove(empties[0]._element)


def append_task_sheet(doc):
    """Вставляет Лист задания из Документы/250541_ЛЗ_... в отдельную секцию без номера страницы."""
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    sec.orientation = WD_ORIENT.PORTRAIT
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(1.5)
    sec.top_margin = Cm(1.5)
    sec.bottom_margin = Cm(1.5)
    clear_headers_footers(sec)

    if TASK_DOC.exists():
        lz = docx.Document(str(TASK_DOC))
    else:
        raw_lz = subprocess.check_output(
            ["git", "show", f"HEAD:./Документы/{TASK_DOC.name}"],
            cwd=str(ROOT),
        )
        lz = docx.Document(io.BytesIO(raw_lz))
    for p in lz.paragraphs:
        np = doc.add_paragraph()
        np.alignment = p.alignment
        pf = np.paragraph_format
        pf.left_indent = p.paragraph_format.left_indent
        pf.right_indent = p.paragraph_format.right_indent
        pf.first_line_indent = p.paragraph_format.first_line_indent or Cm(0)
        pf.space_before = p.paragraph_format.space_before or Pt(0)
        pf.space_after = p.paragraph_format.space_after or Pt(0)
        pf.line_spacing = p.paragraph_format.line_spacing or 1.0
        for r in p.runs:
            nr = np.add_run(r.text)
            nr.bold = r.bold
            nr.italic = r.italic
            nr.underline = r.underline
            nr.font.name = r.font.name or "Times New Roman"
            nr.font.size = r.font.size or Pt(12)


# --------------------------------------------------------------------------
# Приложения: пустые страницы-разделители в ПЗ (СТП 01-2024, п. 2.7.3)
# и отдельный документ Приложения Г (ГУИР.400201.004 Д2)
# --------------------------------------------------------------------------
APPENDIX_LIST = [
    (APPS["C1"], D.DOCS["C1"]["title"]),
    (APPS["C2"], D.DOCS["C2"]["title"]),
    (APPS["C3"], D.DOCS["C3"]["title"]),
    (APPS["CFG"], "Листинги конфигураций сетевых устройств"),
    (APPS["PE"], "Перечень оборудования, изделий и материалов"),
    (APPS["D1"], "Ведомость документов"),
]


def add_appendix_heading(doc, letter: str, title: str, first_in_section=False, blank_separator=True):
    p = doc.add_paragraph(f"ПРИЛОЖЕНИЕ {letter}", style="Центр раз")
    set_outline_lvl(p, 0)
    suppress_hyphenation(p)
    p.paragraph_format.page_break_before = not first_in_section
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_with_next = True

    p_ob = doc.add_paragraph("(обязательное)")
    p_ob.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ob.paragraph_format.left_indent = Cm(0)
    p_ob.paragraph_format.first_line_indent = Cm(0)
    p_ob.paragraph_format.space_before = Pt(0)
    p_ob.paragraph_format.space_after = Pt(2)
    p_ob.paragraph_format.line_spacing = 1.0
    p_ob.paragraph_format.keep_with_next = True
    r1 = p_ob.runs[0]
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(14)

    p_t = doc.add_paragraph(title)
    p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    suppress_hyphenation(p_t)
    p_t.paragraph_format.left_indent = Cm(0)
    p_t.paragraph_format.first_line_indent = Cm(0)
    p_t.paragraph_format.space_before = Pt(0)
    p_t.paragraph_format.space_after = Pt(0 if blank_separator else 6)
    p_t.paragraph_format.line_spacing = 1.0
    p_t.paragraph_format.keep_with_next = not blank_separator
    r2 = p_t.runs[0]
    r2.bold = True
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(14)


def new_section(doc, landscape=False, margins_cm=(3.0, 1.5, 2.0, 2.0), page_start: int | None = None):
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    if landscape:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width = Cm(29.7)
        sec.page_height = Cm(21.0)
    else:
        sec.orientation = WD_ORIENT.PORTRAIT
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
    sec.left_margin = Cm(margins_cm[0])
    sec.right_margin = Cm(margins_cm[1])
    sec.top_margin = Cm(margins_cm[2])
    sec.bottom_margin = Cm(margins_cm[3])
    if page_start is not None:
        sectPr = sec._sectPr
        for el in sectPr.findall(qn("w:pgNumType")):
            sectPr.remove(el)
        pgnt = OxmlElement("w:pgNumType")
        pgnt.set(qn("w:start"), str(page_start))
        # Вставляем после pgMar по схеме OOXML (совместимо с Word и LibreOffice)
        pgmar = sectPr.find(qn("w:pgMar"))
        if pgmar is not None:
            sectPr.insert(list(sectPr).index(pgmar) + 1, pgnt)
        else:
            sectPr.append(pgnt)
    add_page_number_footer(sec)
    return sec


def append_appendices(doc):
    """Вставляет все приложения А–Е как пустые страницы-разделители А4 (для вшивки оригиналов)."""
    for letter, title in APPENDIX_LIST:
        add_appendix_heading(doc, letter, title, first_in_section=False, blank_separator=True)


def _set_clean_doc_props(document: docx.Document, title: str):
    """Задаёт корректные метаданные DOCX (без автора шаблона и python-docx)."""
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).replace(microsecond=0)
    cp = document.core_properties
    cp.author = "Власов Р. Е."
    cp.last_modified_by = "Власов Р. Е."
    cp.title = title
    cp.subject = ""
    cp.keywords = ""
    cp.comments = ""
    cp.category = ""
    cp.revision = 1
    cp.created = now
    cp.modified = now
    cp.last_printed = None


def build_configs_doc(export_pdf: bool = True) -> int:
    """Создаёт отдельный документ Приложения Г (ГУИР.400201.004 Д2) с листингами конфигураций."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cdoc = docx.Document()
    _set_clean_doc_props(cdoc, "ГУИР.400201.004 Д2 — Листинги конфигураций сетевых устройств")
    sec = cdoc.sections[0]
    sec.orientation = WD_ORIENT.PORTRAIT
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(1.5)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    add_page_number_footer(sec)

    normal = cdoc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)
    normal.paragraph_format.line_spacing = 1.0
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)

    for txt, is_bold, sz, sa in (
        (f"ПРИЛОЖЕНИЕ {APPS['CFG']}", True, 14, 2),
        ("(обязательное)", False, 14, 2),
        ("Листинги конфигураций сетевых устройств", True, 14, 4),
        (f"{D.PROJECT['doc_prefix']} Д2", False, 12, 10),
    ):
        p = cdoc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.left_indent = Cm(0)
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(sa)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = True
        r = p.add_run(txt)
        r.bold = is_bold
        r.font.name = "Times New Roman"
        r.font.size = Pt(sz)

    cfg_files = [
        ("Г.1 Конфигурация маршрутизатора RT1 (MikroTik hEX refresh, RouterOS 7)", CONTENT / "configs" / "RT1.rsc"),
        ("Г.2 Конфигурация маршрутизатора RT2 (MikroTik hEX refresh, RouterOS 7)", CONTENT / "configs" / "RT2.rsc"),
        ("Г.3 Конфигурация коммутатора SW1 (TP-Link TL-SG2016P)", CONTENT / "configs" / "SW1.cfg"),
        ("Г.4 Конфигурация коммутатора SW2 (TP-Link TL-SG2016P)", CONTENT / "configs" / "SW2.cfg"),
    ]
    for ci, (title, path) in enumerate(cfg_files):
        ph = cdoc.add_paragraph()
        ph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        ph.paragraph_format.page_break_before = False
        ph.paragraph_format.left_indent = Cm(0)
        ph.paragraph_format.first_line_indent = Cm(0)
        ph.paragraph_format.space_before = Pt(6 if ci == 0 else 14)
        ph.paragraph_format.space_after = Pt(6)
        ph.paragraph_format.line_spacing = 1.0
        ph.paragraph_format.keep_with_next = True
        rh = ph.add_run(title)
        rh.bold = True
        rh.font.name = "Times New Roman"
        rh.font.size = Pt(14)

        raw_cfg_lines = path.read_text(encoding="utf-8").strip().splitlines()
        # Собираем строки, превращая пустые строки в компактный интервал 4 пт после предыдущей
        cfg_entries: list[tuple[str, bool]] = []
        for ln in raw_cfg_lines:
            if ln.strip() == "":
                if cfg_entries:
                    prev_ln, _ = cfg_entries[-1]
                    cfg_entries[-1] = (prev_ln, True)
            else:
                # Укорачиваем декоративные полосы «# ======...» / «! ======...» до 62 символов,
                # чтобы они не переносились на вторую строку при Courier New 12 пт (ширина поля 16,5 см)
                m_bar = re.match(r"^([#!]\s*)(=+)$", ln)
                if m_bar and len(ln) > 62:
                    ln = m_bar.group(1) + "=" * (62 - len(m_bar.group(1)))
                cfg_entries.append((ln, False))

        for idx, (ln, has_gap_after) in enumerate(cfg_entries):
            is_last_ln = (idx == len(cfg_entries) - 1)
            pc = cdoc.add_paragraph()
            pc.alignment = WD_ALIGN_PARAGRAPH.LEFT
            # Первая строка от левого поля (0 см), автоперенос длинных строк с аккуратным отступом 0,8 см
            pc.paragraph_format.left_indent = Cm(0.8)
            pc.paragraph_format.first_line_indent = Cm(-0.8)
            pc.paragraph_format.right_indent = Cm(0)
            pc.paragraph_format.space_before = Pt(0)
            pc.paragraph_format.space_after = Pt(0 if is_last_ln else (4 if has_gap_after else 0))
            pc.paragraph_format.line_spacing = 1.0
            suppress_hyphenation(pc)
            st = ln.lstrip()
            if not is_last_ln and (st.startswith(("#", "!", "/")) or ln.rstrip().endswith("\\")):
                pc.paragraph_format.keep_with_next = True
            rc = pc.add_run(ln)
            rc.font.name = "Courier New"
            rc.font.size = Pt(12)
            rPr = rc._element.get_or_add_rPr()
            for old_rf in rPr.findall(qn("w:rFonts")):
                rPr.remove(old_rf)
            rPr.append(parse_xml(
                f'<w:rFonts {nsdecls("w")} w:ascii="Courier New" w:hAnsi="Courier New" '
                'w:eastAsia="Courier New" w:cs="Courier New"/>'
            ))

    cdoc.save(str(OUT_CFG_DOCX))
    print(f"Saved standalone Appendix G DOCX: {OUT_CFG_DOCX}")
    if export_pdf:
        export_pdf_via_libreoffice(OUT_CFG_DOCX, OUT_CFG_PDF)
        import pymupdf
        n_cfg = pymupdf.open(str(OUT_CFG_PDF)).page_count
        print(f"Standalone Appendix G PDF pages: {n_cfg}")
        return n_cfg
    return 0


# --------------------------------------------------------------------------
# Основная сборка
# --------------------------------------------------------------------------
_SUB_PAT = re.compile(r"(?<![A-Za-zА-Яа-я0-9])([A-Za-zА-Яа-я])_([A-Za-zА-Яа-я0-9]+(?:,[A-Za-zА-Яа-я0-9]+)*)")


def _append_rich_runs(p, text: str):
    """Добавляет runs с автоматическим форматированием одиночных подстрочных индексов (K_т, l_г,i, P_K)."""
    pos = 0
    for m in _SUB_PAT.finditer(text):
        if m.start() > pos:
            p.add_run(text[pos:m.start()])
        p.add_run(m.group(1))
        r_sub = p.add_run(m.group(2))
        r_sub.font.subscript = True
        pos = m.end()
    if pos < len(text):
        p.add_run(text[pos:])


def add_rich_paragraph(doc, text: str, style="Normal", first_indent_zero=False):
    p = doc.add_paragraph(style=style)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if first_indent_zero:
        p.paragraph_format.first_line_indent = Cm(0)
    _append_rich_runs(p, text)
    return p


def _split_semicolons(text: str) -> list[str]:
    """Разбивает расшифровку «где ...» по '; ' вне круглых скобок."""
    items: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")" and depth > 0:
            depth -= 1
        if ch == ";" and depth == 0:
            s = "".join(buf).strip()
            if s:
                items.append(s)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        items.append(tail)
    return items


def add_where_block(doc, text: str):
    """Оформляет расшифровку символов формулы «где» в столбик (СТП 01-2024, п. 2.4.7, прил. Л)."""
    body = text[4:].strip()  # после 'где '
    items = _split_semicolons(body)
    if not items:
        add_rich_paragraph(doc, text, style="Normal", first_indent_zero=True)
        return
    tab_twips = 567  # 1,00 см: сразу после слова 'где ' при TNR 14 пт
    for idx, item in enumerate(items):
        clean = item.rstrip(".;")
        end = ";" if idx < len(items) - 1 else "."
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = (idx < len(items) - 1)
        if idx == 0:
            set_exact_first_line_indent(p, left_twips=tab_twips, hanging_twips=tab_twips)
            pPr = p._p.get_or_add_pPr()
            for el in pPr.findall(qn("w:tabs")):
                pPr.remove(el)
            tabs = OxmlElement("w:tabs")
            tab = OxmlElement("w:tab")
            tab.set(qn("w:val"), "left")
            tab.set(qn("w:pos"), str(tab_twips))
            tabs.append(tab)
            pPr.append(tabs)
            p.add_run("где")
            rt = p.add_run()
            rt._r.append(OxmlElement("w:tab"))
        else:
            set_exact_first_line_indent(p, first_line_twips=0, left_twips=tab_twips)
        _append_rich_runs(p, clean + end)


def build_docx(
    toc_entries: list[tuple[int, str, int]] | None = None,
    split_map: dict[str, list[int]] | None = None,
) -> tuple[Registry, list[tuple[int, str, str]], list[dict]]:
    """Собирает DOCX и возвращает (Registry, заголовки для TOC, метаданные таблиц)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ref_db = load_refs()
    all_blocks = [parse_md((CONTENT / fn).read_text(encoding="utf-8")) for fn in MD_FILES]
    split_map = split_map or {}

    reg = Registry(ref_db)
    reg.scan(all_blocks)

    # Сначала собираем список всех заголовков документа для TOC (СТП 01-2024, п. 2.2.7)
    headings: list[tuple[int, str, str]] = []
    sec = sub = pt = 0
    for blocks in all_blocks:
        for b in blocks:
            tp = b["type"]
            if tp == "h_unnum":
                t = b["text"].upper()
                headings.append((1, t, t))
            elif tp == "h1":
                sec += 1
                sub = pt = 0
                t = b["text"].upper()
                headings.append((1, f"{sec} {t}", t))
            elif tp == "h2":
                sub += 1
                pt = 0
                headings.append((2, f"{sec}.{sub} {b['text']}", b["text"]))
            elif tp == "h3":
                pt += 1
                headings.append((3, f"{sec}.{sub}.{pt} {b['text']}", b["text"]))
    headings.append((1, "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ"))
    for let, atitle in APPENDIX_LIST:
        headings.append((1, f"Приложение {let} (обязательное) {atitle}", f"ПРИЛОЖЕНИЕ {let}"))

    if toc_entries is None:
        # Черновой TOC той же длины (чтобы сразу занять реальные 2 страницы оглавления при 14 пт!)
        toc_entries = [(lvl, lbl, 0) for lvl, lbl, _ in headings]

    doc = docx.Document(str(TEMPLATE))
    _set_clean_doc_props(doc, "БГУИР КП 1-40 02 01 004 ПЗ — Локальная компьютерная сеть")
    fix_numbering_and_styles(doc)
    prepare_title_page(doc)
    append_task_sheet(doc)

    # Основная книжная секция (нумерация начинается со стр. 2 на СОДЕРЖАНИИ; титульник = 1 без номера, ЛЗ без нумерации)
    new_section(doc, landscape=False, margins_cm=(3.0, 1.5, 2.0, 2.0), page_start=2)

    # Содержание (без outlineLvl!)
    p_toc = doc.add_paragraph("СОДЕРЖАНИЕ", style="Центр раз")
    p_toc.paragraph_format.page_break_before = False
    p_toc.paragraph_format.space_before = Pt(0)
    p_toc.paragraph_format.space_after = Pt(14)
    add_toc_field(doc, toc_entries)

    # Текст разделов
    table_meta: list[dict] = []
    prev_tp: str | None = None
    h_sec = h_sub = h_pt = 0
    for fi, blocks in enumerate(all_blocks):
        for bi, b in enumerate(blocks):
            tp = b["type"]
            if tp == "h_unnum":
                p = doc.add_paragraph(b["text"].rstrip(".").upper(), style="Центр раз")
                set_outline_lvl(p, 0)
                suppress_hyphenation(p)
                p.paragraph_format.page_break_before = True
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(14)
                p.paragraph_format.keep_with_next = True
            elif tp == "h1":
                h_sec += 1
                h_sub = h_pt = 0
                p = doc.add_paragraph(b["text"].rstrip(".").upper(), style="Раздел")
                set_outline_lvl(p, 0)
                suppress_hyphenation(p)
                hng = 210 + (140 if h_sec >= 10 else 0)
                set_exact_first_line_indent(p, left_twips=709 + hng, hanging_twips=hng)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.page_break_before = True
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(14)
                p.paragraph_format.keep_with_next = True
                for r in p.runs:
                    r.bold = True
            elif tp == "h2":
                h_sub += 1
                h_pt = 0
                p = doc.add_paragraph(b["text"].rstrip("."), style="Подраздел")
                set_outline_lvl(p, 1)
                suppress_hyphenation(p)
                hng = 420 + (140 if h_sec >= 10 else 0) + (140 if h_sub >= 10 else 0)
                set_exact_first_line_indent(p, left_twips=709 + hng, hanging_twips=hng)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(0 if prev_tp in ("h1", "table", "gen", "fig") else 14)
                p.paragraph_format.space_after = Pt(14)
                if b["text"].strip() == "Сводная смета проекта":
                    p.paragraph_format.page_break_before = True
                    p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.keep_with_next = True
                for r in p.runs:
                    r.bold = True
            elif tp == "h3":
                h_pt += 1
                p = doc.add_paragraph(b["text"].rstrip("."), style="Пункт")
                set_outline_lvl(p, 2)
                suppress_hyphenation(p)
                hng = 630 + (140 if h_sec >= 10 else 0) + (140 if h_sub >= 10 else 0) + (140 if h_pt >= 10 else 0)
                set_exact_first_line_indent(p, left_twips=709 + hng, hanging_twips=hng)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(0 if prev_tp in ("h2", "table", "gen", "fig") else 14)
                p.paragraph_format.space_after = Pt(12)
                p.paragraph_format.keep_with_next = True
                for r in p.runs:
                    r.bold = True
            elif tp == "para":
                txt = reg.resolve(b["text"])
                if txt.startswith("где "):
                    add_where_block(doc, txt)
                else:
                    p_obj = add_rich_paragraph(doc, txt, style="Normal")
                    nxt = blocks[bi + 1] if bi + 1 < len(blocks) else None
                    if nxt is not None and nxt["type"] == "code":
                        p_obj.paragraph_format.keep_with_next = True
            elif tp == "list":
                for it in b["items"]:
                    txt = "–\u00a0" + reg.resolve(it)
                    add_rich_paragraph(doc, txt, style="Normal")
            elif tp == "table":
                num = reg.tabs[b["label"]]
                title = reg.resolve(b["caption"])
                headers = [reg.resolve(h) for h in b["headers"]]
                rows = [[reg.resolve(c) for c in r] for r in b["rows"]]
                nxt = blocks[bi + 1] if bi + 1 < len(blocks) else None
                need_sp = not (nxt is None or nxt["type"] in ("h1", "h_unnum"))
                add_styled_table(doc, num, title, headers, rows, split_at=split_map.get(num), trailing_spacer=need_sp)
                table_meta.append({"num": num, "nrows": len(rows), "has_note": False})
            elif tp == "gen":
                num = reg.gen_tabs[(fi, bi)]
                title, headers, rows = gen_table_data(b["name"])
                note = None
                sp_for_gen = split_map.get(num)
                if b["name"] == "bom_full":
                    sp_for_gen = sorted(set([-1] + list(sp_for_gen or [])))
                nxt = blocks[bi + 1] if bi + 1 < len(blocks) else None
                need_sp = not (nxt is None or nxt["type"] in ("h1", "h_unnum"))
                add_styled_table(doc, num, title, headers, rows, note=note, split_at=sp_for_gen, trailing_spacer=need_sp)
                table_meta.append({"num": num, "nrows": len(rows), "has_note": bool(note)})
            elif tp == "eq":
                num = reg.eqs[b["label"]]
                nxt = blocks[bi + 1] if bi + 1 < len(blocks) else None
                has_where = bool(nxt and nxt["type"] == "para" and nxt["text"].lstrip().startswith("где "))
                add_equation(doc, b["tex"], num, punct="," if has_where else ".")
            elif tp == "fig":
                num = reg.figs[b["label"]]
                img = (CONTENT / b["path"]).resolve()
                add_figure(doc, img, f"Рисунок {num} – {reg.resolve(b['caption'])}")
            elif tp == "code":
                add_code_block(doc, b["text"])
            prev_tp = tp

    # Список использованных источников (СТП 01-2024: нумерация [1], [2], ..., абзацный отступ 1,25 см)
    p_ref = doc.add_paragraph("СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", style="Центр раз")
    set_outline_lvl(p_ref, 0)
    suppress_hyphenation(p_ref)
    p_ref.paragraph_format.page_break_before = True
    p_ref.paragraph_format.space_before = Pt(0)
    p_ref.paragraph_format.space_after = Pt(14)
    p_ref.paragraph_format.keep_with_next = True
    for idx, key in enumerate(reg.cite_order, start=1):
        desc = ref_db.get(key, f"[НЕТ ОПИСАНИЯ ДЛЯ @{key}]")
        desc = re.sub(
            r"(\d+)\s+([cpс]\.)",
            lambda m: m.group(1) + "\u00a0" + m.group(2),
            desc,
        )
        p = doc.add_paragraph(f"[{idx}]\u00a0{desc}", style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(0)
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0

    # Приложения (пустые листы-разделители А–Е)
    append_appendices(doc)

    doc.save(str(OUT_DOCX))
    print(f"Saved DOCX: {OUT_DOCX}")
    print(f"Citations: {len(reg.cite_order)}, Tables: {len(reg.tabs)}, Eqs: {len(reg.eqs)}, Figs: {len(reg.figs)}")
    if reg.missing_refs:
        print("MISSING REFS:", sorted(reg.missing_refs), file=sys.stderr)
    if reg.missing_labels:
        print("MISSING LABELS:", sorted(reg.missing_labels), file=sys.stderr)
    return reg, headings, table_meta


def export_pdf_via_libreoffice(docx_path: Path, pdf_path: Path):
    """Конвертирует DOCX в PDF через LibreOffice headless (с реальными системными шрифтами macOS)."""
    import os
    import tempfile

    soffice = Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    if not soffice.exists():
        raise FileNotFoundError(f"LibreOffice not found at {soffice}")
    cmd = [str(soffice), "--headless", "--convert-to", "pdf", "--outdir", str(pdf_path.parent), str(docx_path)]
    env = dict(os.environ)
    supp_fonts = Path("/System/Library/Fonts/Supplemental")
    if supp_fonts.is_dir() and "FONTCONFIG_FILE" not in env:
        with tempfile.TemporaryDirectory(prefix="lo_fc_") as fc_dir:
            fc_conf = Path(fc_dir) / "fonts.conf"
            fc_conf.write_text(
                '<?xml version="1.0"?>\n'
                '<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">\n'
                '<fontconfig>\n'
                '  <dir>/System/Library/Fonts/Supplemental</dir>\n'
                '  <dir>/System/Library/Fonts</dir>\n'
                '  <dir>/Library/Fonts</dir>\n'
                f'  <cachedir>{fc_dir}/cache</cachedir>\n'
                '</fontconfig>\n',
                encoding="utf-8",
            )
            env["FONTCONFIG_FILE"] = str(fc_conf)
            subprocess.run(cmd, check=True, env=env)
    else:
        subprocess.run(cmd, check=True, env=env)
    generated = pdf_path.parent / (docx_path.stem + ".pdf")
    if generated != pdf_path:
        generated.replace(pdf_path)
    # Очищаем XMP и выставляем корректного автора в /Info
    from datetime import datetime
    import pymupdf
    stamp = datetime.now().strftime("D:%Y%m%d%H%M%S+03'00'")
    tmp_pdf = pdf_path.with_suffix(".clean.tmp.pdf")
    with pymupdf.open(str(pdf_path)) as pd:
        pd.del_xml_metadata()
        pd.set_metadata({
            "author": "Власов Р. Е.",
            "title": docx_path.stem.replace("_", " "),
            "subject": "",
            "keywords": "",
            "creator": "",
            "producer": "",
            "creationDate": stamp,
            "modDate": stamp,
        })
        pd.save(str(tmp_pdf), garbage=3, deflate=True)
    tmp_pdf.replace(pdf_path)
    print(f"Exported PDF via LibreOffice: {pdf_path}")


def _find_intro_page_idx(pages_txt: list[str]) -> int:
    """Возвращает 0-based индекс страницы, на которой начинается реальный раздел ВВЕДЕНИЕ."""
    toc_idx = 0
    for i, txt in enumerate(pages_txt):
        if "СОДЕРЖАНИЕ" in txt:
            toc_idx = i
            break
    for i in range(toc_idx + 1, min(len(pages_txt), toc_idx + 6)):
        t = pages_txt[i]
        if "ВВЕДЕНИЕ" in t and "СОДЕРЖАНИЕ" not in t and "ОБЗОР ЛИТЕРАТУРЫ" not in t and "...." not in t:
            return i
    return toc_idx + 1


def extract_toc_pages(
    pdf_path: Path,
    headings: list[tuple[int, str, str]],
    toc_start_num: int = 2,
) -> tuple[list[tuple[int, str, int]], int]:
    """Находит отображаемые номера страниц для всех заголовков в PDF после блока СОДЕРЖАНИЕ.

    СОДЕРЖАНИЕ начинается с номера toc_start_num (2); ненумерованные страницы Листа задания
    между титульным листом (1) и СОДЕРЖАНИЕМ в счёт номеров страниц не входят.
    Возвращает (список записей TOC, последний отображаемый номер страницы ПЗ).
    """
    import pymupdf
    pdf = pymupdf.open(str(pdf_path))
    pages_txt = [re.sub(r"\s+", " ", p.get_text()) for p in pdf]
    toc_idx = next((i for i, t in enumerate(pages_txt) if "СОДЕРЖАНИЕ" in t), 1)
    offset = (toc_idx + 1) - toc_start_num  # напр., физ. стр. 4 -> печатный номер 2 (offset=2)
    start_idx = _find_intro_page_idx(pages_txt)

    toc_entries: list[tuple[int, str, int]] = []
    cur = start_idx
    for lvl, lbl, key in headings:
        norm_key = re.sub(r"\s+", " ", key)
        found = None
        for pno in range(cur, len(pages_txt)):
            if norm_key in pages_txt[pno]:
                found = (pno + 1) - offset
                cur = pno
                break
        if found is None:
            low_key = norm_key.lower()
            for pno in range(cur, len(pages_txt)):
                if low_key in pages_txt[pno].lower():
                    found = (pno + 1) - offset
                    cur = pno
                    break
        if found is None:
            print(f"[WARN] TOC heading not found in PDF: {lbl!r}", file=sys.stderr)
            found = (cur + 1) - offset
        toc_entries.append((lvl, lbl, found))
    return toc_entries, pdf.page_count - offset


def detect_table_splits(
    pdf_path: Path,
    table_meta: list[dict],
    prev_splits: dict[str, list[int]] | None = None,
) -> dict[str, list[int]]:
    """Находит таблицы, разорванные LibreOffice по границе страницы, и возвращает индексы строк разрыва."""
    import pymupdf
    prev_splits = {k: list(v) for k, v in (prev_splits or {}).items()}
    pdf = pymupdf.open(str(pdf_path))
    pages_txt = [re.sub(r"\s+", " ", p.get_text()) for p in pdf]
    start_idx = _find_intro_page_idx(pages_txt)

    # Кешируем найденные grid-таблицы постранично (сортировка сверху вниз по y0)
    page_tables_cache: dict[int, list] = {}

    def _grid_tables(pidx: int):
        if pidx not in page_tables_cache:
            tf = pdf[pidx].find_tables(strategy="lines_strict")
            tbls = sorted(
                [t for t in tf.tables if t.col_count >= 2 and t.row_count >= 2],
                key=lambda t: t.bbox[1],
            )
            page_tables_cache[pidx] = tbls
        return page_tables_cache[pidx]

    def _find_caption_rect(pidx: int, pattern: str):
        hits = pdf[pidx].search_for(pattern)
        if hits:
            return sorted(hits, key=lambda r: r.y0)[0]
        return None

    new_splits: dict[str, list[int]] = {}
    search_from = start_idx

    for tm in table_meta:
        num = tm["num"]
        nrows = tm["nrows"]
        has_note = tm["has_note"]
        expected_total = nrows + (1 if has_note else 0)
        existing = prev_splits.get(num, [])
        had_force = (-1 in existing)
        old_cuts = sorted({c for c in existing if 0 < c < nrows})

        # Находим страницу с заголовком «Таблица X.Y –»
        p0 = None
        cap_rect = None
        for pidx in range(search_from, pdf.page_count):
            for dash in ("–", "-"):
                r = _find_caption_rect(pidx, f"Таблица {num} {dash}")
                if r is not None:
                    p0 = pidx
                    cap_rect = r
                    break
            if p0 is not None:
                break
        if p0 is None:
            if existing:
                new_splits[num] = existing
            continue
        search_from = p0

        bounds = [0] + old_cuts + [nrows]
        updated_cuts: list[int] = []
        force_whole = had_force
        resplit_from_here = False

        cur_page = p0
        for pi in range(len(bounds) - 1):
            part_start = bounds[pi]
            part_end = bounds[pi + 1]
            part_data_n = part_end - part_start
            part_is_last = (pi == len(bounds) - 2)
            part_expect = part_data_n + (1 if (part_is_last and has_note) else 0)

            if pi == 0:
                ref_y = cap_rect.y1 - 2
            else:
                found_cont = None
                cont_rect = None
                for pidx in range(cur_page, min(pdf.page_count, cur_page + 4)):
                    cr = _find_caption_rect(pidx, f"Продолжение таблицы {num}")
                    if cr is not None:
                        found_cont = pidx
                        cont_rect = cr
                        break
                if found_cont is None:
                    break
                cur_page = found_cont
                ref_y = cont_rect.y1 - 2

            below = [t for t in _grid_tables(cur_page) if t.bbox[1] >= ref_y - 4]
            if not below:
                if pi > 0:
                    updated_cuts.append(part_start)
                continue
            t0 = below[0]
            data_on_first = max(0, t0.row_count - 1)  # минус строка шапки

            if pi > 0:
                updated_cuts.append(part_start)

            if data_on_first >= part_expect:
                cur_page += 1
                continue

            # Часть таблицы сама разорвалась по границе страницы.
            # Отбрасываем устаревшие последующие разрезы, чтобы не плодить 1-строчные фрагменты!
            if pi == 0 and data_on_first <= 1 and nrows <= 10 and not had_force:
                force_whole = True
                updated_cuts = []
                resplit_from_here = True
                break

            cut_pos = part_start + data_on_first
            if data_on_first >= part_data_n and part_is_last and has_note:
                cut_pos = part_start + max(1, part_data_n - 1)
            elif 0 < nrows - cut_pos == 1 and cut_pos >= 3:
                # Избегаем 1 одиночной строки на странице продолжения
                cut_pos -= 1
            elif pi == 0 and cut_pos == 1 and nrows <= 12 and not had_force:
                force_whole = True
                updated_cuts = []
                resplit_from_here = True
                break

            if 0 < cut_pos < nrows:
                updated_cuts.append(cut_pos)
            resplit_from_here = True
            break

        # Если таблица не переразбивалась, проверяем, не осталась ли висячая 1 строка
        if not resplit_from_here and updated_cuts:
            clean_tmp = sorted({c for c in updated_cuts if 0 < c < nrows})
            if clean_tmp and nrows - clean_tmp[-1] == 1 and (clean_tmp[-1] - (clean_tmp[-2] if len(clean_tmp) > 1 else 0)) >= 3:
                clean_tmp[-1] -= 1
            updated_cuts = clean_tmp

        clean_cuts = sorted({c for c in updated_cuts if 0 < c < nrows})
        if force_whole:
            new_splits[num] = [-1] + clean_cuts
        elif clean_cuts:
            new_splits[num] = clean_cuts

    return new_splits


if __name__ == "__main__":
    do_pdf = "--pdf" in sys.argv
    do_sync = "--sync-d1" in sys.argv
    cfg_pages = build_configs_doc(export_pdf=do_pdf) if (do_pdf or "--configs" in sys.argv) else 0

    reg, headings, table_meta = build_docx()
    if do_pdf:
        export_pdf_via_libreoffice(OUT_DOCX, OUT_PDF)
        toc_entries, n_pages = extract_toc_pages(OUT_PDF, headings)
        split_map = detect_table_splits(OUT_PDF, table_meta)
        print(f"Pass 1 PDF pages: {n_pages}, detected table splits: {split_map}")
        if do_sync:
            # Итеративно стабилизируем разрывы таблиц («Продолжение таблицы») и номера страниц TOC
            for it in range(7):
                reg, headings, table_meta = build_docx(toc_entries=toc_entries, split_map=split_map)
                export_pdf_via_libreoffice(OUT_DOCX, OUT_PDF)
                new_toc, new_pages = extract_toc_pages(OUT_PDF, headings)
                new_splits = detect_table_splits(OUT_PDF, table_meta, prev_splits=split_map)
                print(f"Pass {it + 2} PDF pages: {new_pages}, splits: {new_splits}")
                if new_pages == n_pages and new_toc == toc_entries and new_splits == split_map:
                    break
                toc_entries, n_pages, split_map = new_toc, new_pages, new_splits
            # Синхронизируем Ведомость документов (Д1) с итоговыми объёмами ПЗ и Д2
            subprocess.run(
                [sys.executable, str(HERE / "drawings" / "pe_d1.py"), str(n_pages), str(cfg_pages)],
                check=True,
            )
