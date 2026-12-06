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


def set_exact_first_line_indent(p, first_line_twips=709, left_twips=0):
    """Явно задаёт w:ind на уровне абзаца (перекрывает отступы numbering.xml в Word и LibreOffice)."""
    pPr = p._p.get_or_add_pPr()
    for el in pPr.findall(qn("w:ind")):
        pPr.remove(el)
    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), str(left_twips))
    ind.set(qn("w:firstLine"), str(first_line_twips))
    pPr.append(ind)


def fix_numbering_and_styles(doc):
    """Приводит нумерацию заголовков шаблона (abstractNum 10) и стили к СТП 01-2024 БГУИР.

    В исходном шаблоне уровень ilvl=1 (Подраздел) имел left=425, hanging=425 (т.е. отступ 0 см!),
    а ilvl=0 и ilvl=2 не имели suff='space', из-за чего LibreOffice вставлял широкий таб.
    """
    num_part = getattr(doc.part, "numbering_part", None)
    if num_part is not None:
        root = num_part.element
        lvl_texts = {"0": "%1", "1": "%1.%2", "2": "%1.%2.%3"}
        for an in root.findall(qn("w:abstractNum")):
            if an.get(qn("w:abstractNumId")) == "10":
                for lvl in an.findall(qn("w:lvl")):
                    ilvl = lvl.get(qn("w:ilvl"))
                    if ilvl not in lvl_texts:
                        continue
                    # Одиночный пробел между номером и заголовком (без табуляции и двойного пробела)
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
                    # Абзацный отступ 1,25 см (709 twips), без висячего отступа
                    pPr = lvl.find(qn("w:pPr"))
                    if pPr is None:
                        pPr = OxmlElement("w:pPr")
                        lvl.append(pPr)
                    for el in pPr.findall(qn("w:ind")):
                        pPr.remove(el)
                    ind = OxmlElement("w:ind")
                    ind.set(qn("w:left"), "0")
                    ind.set(qn("w:firstLine"), "709")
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
            st.paragraph_format.left_indent = Cm(0)
            st.paragraph_format.first_line_indent = Cm(1.25)
            st.paragraph_format.line_spacing = 1.0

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
        if lvl == 1:
            p = doc.add_paragraph(style="toc 1")
            font_pt = 11.5
            p.paragraph_format.left_indent = Cm(0)
            p.paragraph_format.first_line_indent = Cm(0)
        elif lvl == 2:
            p = doc.add_paragraph(style="toc 2")
            font_pt = 10.5
            p.paragraph_format.left_indent = Cm(0.55)
            p.paragraph_format.first_line_indent = Cm(0)
        else:
            p = doc.add_paragraph(style="toc 2")
            font_pt = 10.0
            p.paragraph_format.left_indent = Cm(1.1)
            p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0.5 if lvl == 1 else 0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 0.96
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
                    rows.append([f"Здание {b}", f"{vid} ({v.name})", "—", "—", "Не назначается (только IPv4)"])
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
            v4 = f"{d.v4}/{D.prefix_len(d.b, d.vlan)}" if d.v4 and d.vlan else (d.v4 or "—")
            v6 = d.v6 or "—"
            rows.append([d.pos, d.model, f"Зд. {d.b}", str(d.vlan or "—"), v4, v6, d.addr_mode])
        for b in (1, 2):
            cnt = sum(D.MOBILE[b].values())
            rows.append([
                f"SM{b}-1…{cnt}", "Личные смартфоны", f"Зд. {b}", "20",
                f"DHCP ({D.SUBNETS_V4[b][20]})", f"SLAAC ({D.v6_subnet(b, 20)})", "DHCP / SLAAC",
            ])
        return (
            "Таблица адресации узлов локальной компьютерной сети",
            ["Поз.", "Модель / тип", "Зд.", "VLAN", "Адрес IPv4", "Адрес IPv6", "Назначение"],
            rows,
        )
    if name == "router_ports":
        rows = []
        for b in (1, 2):
            for port, mode, dest in D.router_ports(b):
                rows.append([f"RT{b}", port, mode, dest])
        return (
            "Распределение портов маршрутизаторов RT1 и RT2",
            ["Устр.", "Порт", "Режим", "Подключение / назначение"],
            rows,
        )
    if name in ("switch_ports_1", "switch_ports_2"):
        b = 1 if name.endswith("1") else 2
        rows = [[f"G{p}", mode, vl, dev, sock] for p, mode, vl, dev, sock in D.switch_ports(b)]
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
        rows.append(["Итого", "—", f"{cc['n']} линий", "—", "—", _fmt_num(cc["exact"], 1)])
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
        rows.append(["Итого по проекту (с ОС Windows 11 Pro)", _fmt_num(total, 2), "100,0"])
        no_os = total - 12 * 150.0
        rows.append(["Итого по проекту (без лицензий ОС)", _fmt_num(no_os, 2), _fmt_num(no_os / total * 100, 1)])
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
        # Убираем случайную markdown-разметку **жирный** / `код`
        text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
        text = re.sub(r"`([^`]+)`", r"\1", text)
        return text


# --------------------------------------------------------------------------
# Вставка элементов в python-docx
# --------------------------------------------------------------------------
def add_styled_table(doc, caption: str, headers: list[str], rows: list[list[str]], font_pt=11.0):
    cp = doc.add_paragraph()
    cp.style = doc.styles["Normal"]
    cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    cp.paragraph_format.left_indent = Cm(0)
    cp.paragraph_format.first_line_indent = Cm(0)
    cp.paragraph_format.space_before = Pt(14)
    cp.paragraph_format.space_after = Pt(0)
    cp.paragraph_format.line_spacing = 1.0
    cp.paragraph_format.keep_with_next = True
    r = cp.add_run(caption.rstrip("."))
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)

    ncols = len(headers)
    # Автоподбор кегля для широких таблиц (допускается 10–12 пт по СТП 01-2024)
    if ncols >= 7:
        font_pt = min(font_pt, 10.0)
    elif ncols >= 6:
        font_pt = min(font_pt, 10.5)

    tbl = doc.add_table(rows=1 + len(rows), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl, visible=True)

    # Расчёт пропорциональных ширин столбцов (ширина текстового поля = 16,5 см = 9355 dxa)
    total_dxa = 9355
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

    weights = []
    mins = []
    for j in range(ncols):
        col_texts = [headers[j]] + [r[j] for r in rows if j < len(r)]
        lens = sorted(len(t.strip()) for t in col_texts)
        p85 = lens[int(0.85 * (len(lens) - 1))] if lens else 4
        # Учитываем самое длинное неразрывное слово в шапке (или в коротких значениях)
        hdr_words = re.findall(r"\S+", headers[j])
        min_chars = max([len(w) for w in hdr_words] + [3])
        min_dxa = max(560, min(1550, int(min_chars * font_pt * 10.5) + 180))
        mins.append(min_dxa)
        weights.append(max(4.0, float(p85) ** 0.78))

    if sum(mins) >= total_dxa:
        scale = total_dxa / sum(mins)
        col_widths = [int(m * scale) for m in mins]
    else:
        rem = total_dxa - sum(mins)
        wsum = sum(weights)
        col_widths = [m + int(rem * (w / wsum)) for m, w in zip(mins, weights)]
    col_widths[-1] += total_dxa - sum(col_widths)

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

    def _set_cell_w(cell, cw):
        tcPr = cell._tc.get_or_add_tcPr()
        for el in tcPr.findall(qn("w:tcW")):
            tcPr.remove(el)
        tcW = OxmlElement("w:tcW")
        tcW.set(qn("w:w"), str(cw))
        tcW.set(qn("w:type"), "dxa")
        tcPr.append(tcW)

    # Шапка (по СТП 01-2024 – по центру, обычное начертание)
    set_row_props(tbl.rows[0], is_header=True, cant_split=True)
    for j, htxt in enumerate(headers):
        cell = tbl.rows[0].cells[j]
        _set_cell_w(cell, col_widths[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell, top=48, bottom=48, left=65, right=65)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(htxt)
        run.bold = False
        run.font.name = "Times New Roman"
        run.font.size = Pt(font_pt)

    # Данные (СТП 01-2024: пустые ячейки недопустимы – ставим прочерк «–»)
    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        set_row_props(row, is_header=False, cant_split=True)
        is_total = bool(rdata and any(t.startswith(("Итого", "ИТОГО")) for t in rdata[:3]))
        for j, raw_txt in enumerate(rdata):
            ctxt = raw_txt.strip()
            if not ctxt or ctxt in ("—", "-"):
                ctxt = "–"
            cell = row.cells[j]
            _set_cell_w(cell, col_widths[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=38, bottom=38, left=65, right=65)
            p = cell.paragraphs[0]
            # Короткие числа и прочерки – по центру, длинный текст – по левому краю
            is_num = bool(re.match(r"^[\d\s,\.−–/%±-]+$", ctxt)) and len(ctxt) <= 16
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_num or len(ctxt) <= 4) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            run = p.add_run(ctxt)
            run.bold = is_total
            run.font.name = "Times New Roman"
            run.font.size = Pt(font_pt)

    # Пустая строка (отбивка ~14 пт) после таблицы по СТП 01-2024
    sp = doc.add_paragraph()
    sp.paragraph_format.first_line_indent = Cm(0)
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(12)
    sp.paragraph_format.line_spacing = 1.0
    sr = sp.add_run("")
    sr.font.size = Pt(2)


def add_equation(doc, tex: str, eq_num: str):
    tbl = doc.add_table(rows=1, cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl, visible=False)
    set_row_props(tbl.rows[0], is_header=False, cant_split=True)
    widths = [Mm(18), Mm(129), Mm(18)]
    for j, w in enumerate(widths):
        cell = tbl.rows[0].cells[j]
        cell.width = w
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell, top=110, bottom=110, left=20, right=20)
        p = cell.paragraphs[0]
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)

    p_mid = tbl.rows[0].cells[1].paragraphs[0]
    p_mid.alignment = WD_ALIGN_PARAGRAPH.CENTER
    try:
        omml = latex_to_omml(tex)
        p_mid._p.append(omml)
    except Exception as e:
        print(f"[WARN] OMML failed for {tex!r}: {e}", file=sys.stderr)
        r = p_mid.add_run(tex)
        r.font.name = "Times New Roman"
        r.font.size = Pt(14)

    p_num = tbl.rows[0].cells[2].paragraphs[0]
    p_num.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rn = p_num.add_run(f"({eq_num})")
    rn.font.name = "Times New Roman"
    rn.font.size = Pt(14)


def add_code_block(doc, code_text: str, font_pt=9.0, line_spacing=0.98):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_width_pct(tbl, 5000)
    # Тонкая серая рамка для листинга
    tblPr = tbl._tbl.tblPr
    for el in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(el)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="BBBBBB"/>'
        '<w:left w:val="single" w:sz="12" w:space="0" w:color="888888"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="BBBBBB"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="BBBBBB"/>'
        '</w:tblBorders>'
    ))
    cell = tbl.rows[0].cells[0]
    set_cell_margins(cell, top=50, bottom=50, left=90, right=70)
    lines = code_text.splitlines()
    for idx, ln in enumerate(lines):
        p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = line_spacing
        run = p.add_run(ln)
        run.font.name = "Courier New"
        run.font.size = Pt(font_pt)

    sp = doc.add_paragraph()
    sp.paragraph_format.first_line_indent = Cm(0)
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(8)
    sp.add_run("").font.size = Pt(2)


def add_figure(doc, img_path: Path, caption: str, max_w_cm=15.8, max_h_cm=11.5):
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
    p_img.paragraph_format.space_after = Pt(10)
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

    lz = docx.Document(str(TASK_DOC))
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
# Приложения (чертежи и листинги)
# --------------------------------------------------------------------------
def add_appendix_heading(doc, letter: str, title: str, first_in_section=False):
    p = doc.add_paragraph(f"ПРИЛОЖЕНИЕ {letter}", style="Центр раз")
    set_outline_lvl(p, 0)
    if first_in_section:
        p.paragraph_format.page_break_before = False
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True

    p_ob = doc.add_paragraph("(обязательное)")
    p_ob.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ob.paragraph_format.first_line_indent = Cm(0)
    p_ob.paragraph_format.space_before = Pt(0)
    p_ob.paragraph_format.space_after = Pt(2)
    p_ob.paragraph_format.keep_with_next = True
    r1 = p_ob.runs[0]
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(14)

    p_t = doc.add_paragraph(title)
    p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t.paragraph_format.first_line_indent = Cm(0)
    p_t.paragraph_format.space_before = Pt(0)
    p_t.paragraph_format.space_after = Pt(6)
    p_t.paragraph_format.keep_with_next = True
    r2 = p_t.runs[0]
    r2.bold = True
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(14)


def new_section(doc, landscape=False, margins_cm=(3.0, 1.5, 2.0, 2.0)):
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
    add_page_number_footer(sec)
    return sec


def append_appendices(doc):
    # Альбомная секция для чертежей С1, С2, С3
    new_section(doc, landscape=True, margins_cm=(2.0, 1.0, 1.2, 1.2))

    def _add_landscape_sheet(letter, title, img_paths, first=False):
        add_appendix_heading(doc, letter, title, first_in_section=first)
        for idx, img in enumerate(img_paths):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            if idx > 0:
                p.paragraph_format.page_break_before = True
            h_cm = 14.8 if idx == 0 else 16.4
            p.add_run().add_picture(str(img), height=Cm(h_cm))

    _add_landscape_sheet(APPS["C1"], D.DOCS["C1"]["title"],
                         [DRAWINGS / f"{D.doc_id('C1').replace(' ', '_')}.png"], first=True)
    _add_landscape_sheet(APPS["C2"], D.DOCS["C2"]["title"],
                         [DRAWINGS / f"{D.doc_id('C2').replace(' ', '_')}.png"])
    _add_landscape_sheet(APPS["C3"], D.DOCS["C3"]["title"],
                         [DRAWINGS / f"{D.doc_id('C3').replace(' ', '_')}_лист1.png",
                          DRAWINGS / f"{D.doc_id('C3').replace(' ', '_')}_лист2.png"])

    # Книжная секция для Приложения Г (Листинги конфигураций)
    new_section(doc, landscape=False, margins_cm=(3.0, 1.5, 2.0, 2.0))
    add_appendix_heading(doc, APPS["CFG"], "Листинги конфигураций сетевых устройств", first_in_section=True)

    cfg_files = [
        ("Г.1 Конфигурация маршрутизатора RT1 (MikroTik hEX refresh, RouterOS 7)", CONTENT / "configs" / "RT1.rsc"),
        ("Г.2 Конфигурация маршрутизатора RT2 (MikroTik hEX refresh, RouterOS 7)", CONTENT / "configs" / "RT2.rsc"),
        ("Г.3 Конфигурация коммутатора SW1 (TP-Link TL-SG2016P)", CONTENT / "configs" / "SW1.cfg"),
        ("Г.4 Конфигурация коммутатора SW2 (TP-Link TL-SG2016P)", CONTENT / "configs" / "SW2.cfg"),
    ]
    for title, path in cfg_files:
        p = doc.add_paragraph(title)
        p.paragraph_format.left_indent = Cm(0)
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        r = p.runs[0]
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)
        add_code_block(doc, path.read_text(encoding="utf-8").strip(), font_pt=7.2, line_spacing=0.92)

    # Приложения Д (ПЭ) и Е (Д1) – книжная секция с малыми полями (рамки уже на самих листах А4!)
    new_section(doc, landscape=False, margins_cm=(1.0, 0.8, 1.0, 1.2))
    add_appendix_heading(doc, APPS["PE"], "Перечень оборудования, изделий и материалов", first_in_section=True)
    for idx, pno in enumerate((1, 2)):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        if idx > 0:
            p.paragraph_format.page_break_before = True
        h_cm = 23.6 if idx == 0 else 25.0
        p.add_run().add_picture(str(DRAWINGS / f"{D.doc_id('PE').replace(' ', '_')}_лист{pno}.png"), height=Cm(h_cm))

    add_appendix_heading(doc, APPS["D1"], "Ведомость документов", first_in_section=False)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(str(DRAWINGS / f"{D.doc_id('D1').replace(' ', '_')}.png"), height=Cm(23.6))


# --------------------------------------------------------------------------
# Основная сборка
# --------------------------------------------------------------------------
def add_rich_paragraph(doc, text: str, style="Normal", first_indent_zero=False):
    """Создаёт абзац с автоматическим форматированием одиночных подстрочных индексов (K_т, l_г,i, G_ТД)."""
    p = doc.add_paragraph(style=style)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if first_indent_zero:
        p.paragraph_format.first_line_indent = Cm(0)
    pat = re.compile(r"(?<![A-Za-zА-Яа-я0-9])([A-Za-zА-Яа-я])_([A-Za-zА-Яа-я0-9,]+)")
    pos = 0
    for m in pat.finditer(text):
        if m.start() > pos:
            p.add_run(text[pos:m.start()])
        p.add_run(m.group(1))
        r_sub = p.add_run(m.group(2))
        r_sub.font.subscript = True
        pos = m.end()
    if pos < len(text):
        p.add_run(text[pos:])
    return p


def build_docx(toc_entries: list[tuple[int, str, int]] | None = None) -> tuple[Registry, list[tuple[int, str, str]]]:
    """Собирает DOCX и возвращает (Registry, список заголовков [(lvl, toc_label, search_text)])."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ref_db = load_refs()
    all_blocks = [parse_md((CONTENT / fn).read_text(encoding="utf-8")) for fn in MD_FILES]

    reg = Registry(ref_db)
    reg.scan(all_blocks)

    # Сначала собираем список всех заголовков документа для TOC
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
    app_titles = [
        (APPS["C1"], D.DOCS["C1"]["title"]),
        (APPS["C2"], D.DOCS["C2"]["title"]),
        (APPS["C3"], D.DOCS["C3"]["title"]),
        (APPS["CFG"], "Листинги конфигураций сетевых устройств"),
        (APPS["PE"], "Перечень оборудования, изделий и материалов"),
        (APPS["D1"], "Ведомость документов"),
    ]
    for let, atitle in app_titles:
        headings.append((1, f"ПРИЛОЖЕНИЕ {let} {atitle}", f"ПРИЛОЖЕНИЕ {let}"))

    if toc_entries is None:
        # Черновой TOC той же длины (чтобы сразу занять реальное число страниц оглавления!)
        toc_entries = [(lvl, lbl, 0) for lvl, lbl, _ in headings]

    doc = docx.Document(str(TEMPLATE))
    fix_numbering_and_styles(doc)
    prepare_title_page(doc)
    append_task_sheet(doc)

    # Основная книжная секция (Содержание + Введение + Разделы 1..4 + Заключение + Источники)
    new_section(doc, landscape=False, margins_cm=(3.0, 1.5, 2.0, 2.0))

    # Содержание (без outlineLvl!)
    p_toc = doc.add_paragraph("СОДЕРЖАНИЕ", style="Центр раз")
    p_toc.paragraph_format.page_break_before = False
    p_toc.paragraph_format.space_before = Pt(0)
    p_toc.paragraph_format.space_after = Pt(10)
    add_toc_field(doc, toc_entries)

    # Текст разделов
    prev_tp: str | None = None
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
                p = doc.add_paragraph(b["text"].rstrip(".").upper(), style="Раздел")
                set_outline_lvl(p, 0)
                suppress_hyphenation(p)
                set_exact_first_line_indent(p, first_line_twips=709, left_twips=0)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.page_break_before = True
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(14)
                p.paragraph_format.keep_with_next = True
                for r in p.runs:
                    r.bold = True
            elif tp == "h2":
                p = doc.add_paragraph(b["text"].rstrip("."), style="Подраздел")
                set_outline_lvl(p, 1)
                suppress_hyphenation(p)
                set_exact_first_line_indent(p, first_line_twips=709, left_twips=0)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                # В LibreOffice space_after + space_before не всегда схлопываются: избегаем двойного разрыва
                p.paragraph_format.space_before = Pt(0 if prev_tp in ("h1", "table", "gen", "fig") else 14)
                p.paragraph_format.space_after = Pt(14)
                p.paragraph_format.keep_with_next = True
                for r in p.runs:
                    r.bold = True
            elif tp == "h3":
                p = doc.add_paragraph(b["text"].rstrip("."), style="Пункт")
                set_outline_lvl(p, 2)
                suppress_hyphenation(p)
                set_exact_first_line_indent(p, first_line_twips=709, left_twips=0)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(0 if prev_tp in ("h2", "table", "gen", "fig") else 14)
                p.paragraph_format.space_after = Pt(12)
                p.paragraph_format.keep_with_next = True
                for r in p.runs:
                    r.bold = True
            elif tp == "para":
                txt = reg.resolve(b["text"])
                add_rich_paragraph(doc, txt, style="Normal", first_indent_zero=txt.startswith("где "))
            elif tp == "list":
                for it in b["items"]:
                    txt = "–\u00a0" + reg.resolve(it)
                    add_rich_paragraph(doc, txt, style="Normal")
            elif tp == "table":
                num = reg.tabs[b["label"]]
                cap = f"Таблица {num} – {reg.resolve(b['caption'])}"
                headers = [reg.resolve(h) for h in b["headers"]]
                rows = [[reg.resolve(c) for c in r] for r in b["rows"]]
                add_styled_table(doc, cap, headers, rows)
            elif tp == "gen":
                num = reg.gen_tabs[(fi, bi)]
                title, headers, rows = gen_table_data(b["name"])
                add_styled_table(doc, f"Таблица {num} – {title}", headers, rows)
            elif tp == "eq":
                num = reg.eqs[b["label"]]
                add_equation(doc, b["tex"], num)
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
        p = doc.add_paragraph(f"[{idx}]\u00a0{desc}", style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(0)
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0

    # Приложения
    append_appendices(doc)

    doc.save(str(OUT_DOCX))
    print(f"Saved DOCX: {OUT_DOCX}")
    print(f"Citations: {len(reg.cite_order)}, Tables: {len(reg.tabs)}, Eqs: {len(reg.eqs)}, Figs: {len(reg.figs)}")
    if reg.missing_refs:
        print("MISSING REFS:", sorted(reg.missing_refs), file=sys.stderr)
    if reg.missing_labels:
        print("MISSING LABELS:", sorted(reg.missing_labels), file=sys.stderr)
    return reg, headings


def export_pdf_via_libreoffice(docx_path: Path, pdf_path: Path):
    """Конвертирует DOCX в PDF через LibreOffice headless."""
    soffice = Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    if not soffice.exists():
        raise FileNotFoundError(f"LibreOffice not found at {soffice}")
    cmd = [str(soffice), "--headless", "--convert-to", "pdf", "--outdir", str(pdf_path.parent), str(docx_path)]
    subprocess.run(cmd, check=True)
    generated = pdf_path.parent / (docx_path.stem + ".pdf")
    if generated != pdf_path:
        generated.replace(pdf_path)
    print(f"Exported PDF via LibreOffice: {pdf_path}")


def extract_toc_pages(pdf_path: Path, headings: list[tuple[int, str, str]]) -> tuple[list[tuple[int, str, int]], int]:
    """Находит реальные номера страниц (1-based) для всех заголовков в PDF после блока СОДЕРЖАНИЕ."""
    import pymupdf
    pdf = pymupdf.open(str(pdf_path))
    pages_txt = [re.sub(r"\s+", " ", p.get_text()) for p in pdf]

    # Находим первую страницу, на которой стоит настоящий раздел ВВЕДЕНИЕ (после СОДЕРЖАНИЕ)
    start_idx = 0
    for i, txt in enumerate(pages_txt):
        if "СОДЕРЖАНИЕ" in txt:
            start_idx = i + 1
            break
    # Пропускаем 2-ю страницу оглавления, если она есть (на странице ВВЕДЕНИЕ есть слово "Целью" или "ВВЕДЕНИЕ" без точек)
    for i in range(start_idx, min(len(pages_txt), start_idx + 4)):
        if "ВВЕДЕНИЕ" in pages_txt[i] and "СОДЕРЖАНИЕ" not in pages_txt[i] and "ОБЗОР ЛИТЕРАТУРЫ" not in pages_txt[i]:
            start_idx = i
            break

    toc_entries: list[tuple[int, str, int]] = []
    cur = start_idx
    for lvl, lbl, key in headings:
        norm_key = re.sub(r"\s+", " ", key)
        found = None
        for pno in range(cur, len(pages_txt)):
            if norm_key in pages_txt[pno]:
                found = pno + 1
                cur = pno
                break
        if found is None:
            # fallback: без учёта регистра
            low_key = norm_key.lower()
            for pno in range(cur, len(pages_txt)):
                if low_key in pages_txt[pno].lower():
                    found = pno + 1
                    cur = pno
                    break
        if found is None:
            print(f"[WARN] TOC heading not found in PDF: {lbl!r}", file=sys.stderr)
            found = cur + 1
        toc_entries.append((lvl, lbl, found))
    return toc_entries, pdf.page_count


if __name__ == "__main__":
    reg, headings = build_docx()
    if "--pdf" in sys.argv:
        export_fn = export_pdf_via_libreoffice
        export_fn(OUT_DOCX, OUT_PDF)
        toc_entries, n_pages = extract_toc_pages(OUT_PDF, headings)
        print(f"Pass 1 PDF pages: {n_pages}")
        if "--sync-d1" in sys.argv:
            # Итеративно синхронизируем оглавление и Д1 до стабилизации числа страниц
            for it in range(2):
                subprocess.run([sys.executable, str(HERE / "drawings" / "pe_d1.py"), str(n_pages)], check=True)
                reg, headings = build_docx(toc_entries=toc_entries)
                export_fn(OUT_DOCX, OUT_PDF)
                new_toc, new_pages = extract_toc_pages(OUT_PDF, headings)
                print(f"Pass {it + 2} PDF pages: {new_pages}")
                if new_pages == n_pages and new_toc == toc_entries:
                    break
                toc_entries, n_pages = new_toc, new_pages
