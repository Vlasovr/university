"""Общие компоненты генерации отчётов СТП 01-2024 (БГУИР) для ЛР 1–9 ССПОиРС."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.shared import Pt
from pypdf import PdfReader

from stp_docx import (
    LINE_PT,
    StpDoc,
    _apply_fixed_grid,
    _set_cell_margins,
    _set_cell_width,
    fmt_ru,
    set_borders_none,
    style_run,
    suppress_hyphens,
)

ROOT = Path(__file__).resolve().parents[1]
SOFFICE = shutil.which("soffice") or "/opt/homebrew/bin/soffice"


def load_json(rel_path: str) -> dict:
    path = ROOT / rel_path
    if not path.exists():
        raise FileNotFoundError(f"Не найден файл замеров: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def fmt_num(val: float | int | None, digits: int = 2) -> str:
    if val is None:
        return "–"
    if isinstance(val, int):
        return str(val)
    return fmt_ru(float(val), digits)


def build_title_page(doc: StpDoc, lab_num: int, theme_upper: str) -> None:
    """Титульный лист по Приложению В СТП 01-2024 (ч/б, Times New Roman 14 пт, без номера)."""
    C = WD_ALIGN_PARAGRAPH.CENTER
    L = WD_ALIGN_PARAGRAPH.LEFT
    R = WD_ALIGN_PARAGRAPH.RIGHT

    doc.add_p("Министерство образования Республики Беларусь", align=C, indent=0, no_hyphen=True)
    doc.add_p("Учреждение образования", align=C, indent=0, no_hyphen=True)
    doc.add_p("БЕЛОРУССКИЙ ГОСУДАРСТВЕННЫЙ УНИВЕРСИТЕТ", align=C, indent=0, no_hyphen=True)
    doc.add_p("ИНФОРМАТИКИ И РАДИОЭЛЕКТРОНИКИ", align=C, indent=0, no_hyphen=True)
    doc.add_p("", indent=0, line_pt=18.0)

    t_hdr = doc.doc.add_table(rows=3, cols=2)
    t_hdr.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_hdr.autofit = False
    set_borders_none(t_hdr)
    tw_h = _apply_fixed_grid(t_hdr, [3.2, 13.3])
    for ri, (k, v) in enumerate(
        [
            ("Факультет", "компьютерных систем и сетей"),
            ("Кафедра", "электронных вычислительных машин"),
            ("Дисциплина", "«Сетевое системное программное обеспечение и распределённые системы»"),
        ]
    ):
        for ci, val in enumerate((k, v)):
            cell = t_hdr.rows[ri].cells[ci]
            _set_cell_width(cell, tw_h[ci])
            _set_cell_margins(cell, top=28, bottom=28, left=0, right=40)
            p = cell.paragraphs[0]
            p.alignment = L
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
            p.paragraph_format.line_spacing = Pt(LINE_PT)
            suppress_hyphens(p)
            style_run(p.add_run(val), size=14.0)

    for _ in range(4):
        doc.add_p("", indent=0, line_pt=18.0)

    doc.add_p("ОТЧЁТ", align=C, indent=0, size=14.0, no_hyphen=True)
    doc.add_p(f"по лабораторной работе №\u00a0{lab_num}", align=C, indent=0, size=14.0, no_hyphen=True)
    doc.add_p("на тему", align=C, indent=0, size=14.0, no_hyphen=True)
    doc.add_p("", indent=0, line_pt=12.0)
    doc.add_p(
        theme_upper,
        align=C,
        indent=0,
        size=14.0,
        line_pt=20.0,
        bold=True,
        no_hyphen=True,
        formatted=False,
    )

    for _ in range(5):
        doc.add_p("", indent=0, line_pt=18.0)

    sign = doc.doc.add_table(rows=4, cols=3)
    sign.alignment = WD_TABLE_ALIGNMENT.CENTER
    sign.autofit = False
    set_borders_none(sign)
    tw_s = _apply_fixed_grid(sign, [7.6, 4.4, 4.5])
    for ri, rvals in enumerate(
        [
            ("Выполнил:", "", ""),
            ("студент группы 250541", "________________", "Р.\u00a0Е.\u00a0Власов"),
            ("Проверил:", "", ""),
            ("преподаватель", "________________", "А.\u00a0И.\u00a0Демидчук"),
        ]
    ):
        sign.rows[ri]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        top_p = 140 if ri == 2 else 18
        for ci, (val, al) in enumerate(zip(rvals, (L, C, R))):
            cell = sign.rows[ri].cells[ci]
            _set_cell_width(cell, tw_s[ci])
            _set_cell_margins(cell, top=top_p, bottom=18, left=0, right=0)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.BOTTOM
            p = cell.paragraphs[0]
            p.alignment = al
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
            p.paragraph_format.line_spacing = Pt(LINE_PT)
            suppress_hyphens(p)
            style_run(p.add_run(val), size=14.0)

    for _ in range(4):
        doc.add_p("", indent=0, line_pt=18.0)
    doc.add_p("Минск 2026", align=C, indent=0, size=14.0, no_hyphen=True)


def add_references(doc: StpDoc, refs: list[str]) -> None:
    doc.add_h_unnum("СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", page_break=True)
    for idx, item in enumerate(refs, start=1):
        doc.add_num_item(idx, item)


def export_pdf(docx_path: Path, out_dir: Path) -> Path:
    subprocess.run(
        [SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(docx_path)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return out_dir / (docx_path.stem + ".pdf")


def extract_page_map(pdf_path: Path, toc_entries: list[tuple[str, int, str]]) -> tuple[dict[str, int], int, list[int]]:
    reader = PdfReader(str(pdf_path))
    n_pages = len(reader.pages)
    norm_pages = []
    empty_pages = []
    for i, page in enumerate(reader.pages, 1):
        raw = page.extract_text() or ""
        if len(raw.strip()) <= 4:
            empty_pages.append(i)
        norm_pages.append(re.sub(r"\s+", " ", raw).strip())

    page_map: dict[str, int] = {}
    cur = 2
    for _, _, marker in toc_entries:
        found = None
        for p_idx in range(cur, n_pages):
            if marker in norm_pages[p_idx]:
                found = p_idx + 1
                cur = p_idx
                break
        if found is None:
            for p_idx in range(2, n_pages):
                if marker in norm_pages[p_idx]:
                    found = p_idx + 1
                    break
        if found is None:
            raise RuntimeError(f"Не найден заголовок в PDF {pdf_path.name}: {marker!r}")
        page_map[marker] = found
    return page_map, n_pages, empty_pages


def run_normcontrol(docx_path: Path, expected_refs_count: int) -> dict:
    d = Document(str(docx_path))
    sec = d.sections[0]
    margins = (
        round(sec.left_margin.cm, 2),
        round(sec.right_margin.cm, 2),
        round(sec.top_margin.cm, 2),
        round(sec.bottom_margin.cm, 2),
    )
    assert margins == (3.0, 1.5, 2.0, 2.0), f"Неверные поля: {margins}"
    assert round(sec.footer_distance.cm, 2) == 1.0, f"Неверный footer_distance: {sec.footer_distance.cm}"

    bad_sub = set("₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₔₕₖₗₘₙₚₛₜᵢⱼᵣᵤᵥ¹²³⁴⁵⁶⁷⁸⁹⁰ᵀ")
    found_sub = set()
    fonts_used = set()
    tbl_sizes = set()

    for p in d.paragraphs:
        for r in p.runs:
            if r.text:
                fonts_used.add(r.font.name)
                found_sub.update(ch for ch in r.text if ch in bad_sub)
    for t in d.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for r in p.runs:
                        if r.text:
                            fonts_used.add(r.font.name)
                            if r.font.size:
                                tbl_sizes.add(r.font.size.pt)
                            found_sub.update(ch for ch in r.text if ch in bad_sub)

    prose = "\n".join(p.text for p in d.paragraphs)
    before_refs = prose.split("СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ")[0]
    seen_refs: list[int] = []
    for m in re.finditer(r"(?<![A-Za-z0-9_])\[(\d+)\]", before_refs):
        num = int(m.group(1))
        if num not in seen_refs:
            seen_refs.append(num)

    assert not found_sub, f"{docx_path.name}: юникодные индексы {sorted(found_sub)}"
    assert tbl_sizes == {14.0}, f"{docx_path.name}: шрифт таблиц не 14 pt: {sorted(tbl_sizes)}"
    assert seen_refs == list(range(1, expected_refs_count + 1)), (
        f"{docx_path.name}: неверный порядок ссылок {seen_refs} != 1..{expected_refs_count}"
    )
    assert prose.count("\u2014") == 0, f"{docx_path.name}: найдено длинное тире em-dash"
    assert prose.count("•") == 0, f"{docx_path.name}: найдены маркеры •"
    assert prose.count("->") == 0, f"{docx_path.name}: найдены стрелки -> в тексте"
    bad_abbr = re.findall(r"\b(?:рис|табл)\.", prose, flags=re.I)
    assert not bad_abbr, f"{docx_path.name}: сокращения {bad_abbr}"
    bad_we = re.findall(r"\bмы\s+[а-яё]+", prose, flags=re.I)
    assert not bad_we, f"{docx_path.name}: личная форма {bad_we}"

    return {
        "margins": margins,
        "fonts": sorted(x for x in fonts_used if x),
        "table_sizes": sorted(tbl_sizes),
        "refs": seen_refs,
    }


def build_multipass_report(
    lab_num: int,
    toc_entries: list[tuple[str, int, str]],
    refs_count: int,
    builder_fn: Callable[[dict[str, int] | None], StpDoc],
) -> dict:
    lab_dir = ROOT / f"lab{lab_num}"
    docx_path = lab_dir / f"250541_Власов_РЕ_Отчёт_Л{lab_num}.docx"
    pdf_out = lab_dir / f"250541_Власов_РЕ_Отчёт_Л{lab_num}.pdf"

    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        page_map = None
        n_pages = 0
        empty_pages: list[int] = []
        pdf_tmp = None

        for attempt in range(1, 5):
            doc = builder_fn(page_map)
            doc.save(str(docx_path))
            pdf_tmp = export_pdf(docx_path, tmp_dir)
            new_map, n_pages, empty_pages = extract_page_map(pdf_tmp, toc_entries)
            if new_map == page_map:
                break
            page_map = new_map

        assert pdf_tmp is not None and pdf_tmp.exists()
        shutil.copy2(pdf_tmp, pdf_out)

    nc = run_normcontrol(docx_path, refs_count)
    assert not empty_pages, f"{docx_path.name}: пустые страницы {empty_pages}"
    print(
        f"[OK] ЛР {lab_num}: {docx_path.name} + PDF ({n_pages} стр., пустых=0, ссылки={nc['refs']}, поля={nc['margins']})"
    )
    return {
        "lab": f"lab{lab_num}",
        "docx": str(docx_path.relative_to(ROOT)),
        "pdf": str(pdf_out.relative_to(ROOT)),
        "pages": n_pages,
        "empty_pages": empty_pages,
        "normcontrol": nc,
    }
