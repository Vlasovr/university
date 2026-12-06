"""Автоматическая проверка собранного курсового проекта."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import docx
import pymupdf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONTENT = HERE / "content"
DRAWINGS = ROOT / "Чертежи"
OUT_DOCX = ROOT / "Результат" / "250541_Власов_РЕ_вариант_4_ОбКС_ПЗ.docx"
OUT_PDF = ROOT / "Результат" / "250541_Власов_РЕ_вариант_4_ОбКС_ПЗ.pdf"

sys.path.insert(0, str(HERE))
import data as D  # noqa: E402
import build_pz as B  # noqa: E402


def check_sources():
    errors = []
    ref_db = B.load_refs()
    # Проверяем все .md на неразрешённые ключи, дубликаты меток и запрещённую разметку
    all_blocks = [B.parse_md((CONTENT / fn).read_text(encoding="utf-8")) for fn in B.MD_FILES]
    reg = B.Registry(ref_db)
    reg.scan(all_blocks)

    for fi, fn in enumerate(B.MD_FILES):
        raw = (CONTENT / fn).read_text(encoding="utf-8")
        # проверка резолвинга
        for b in all_blocks[fi]:
            if b["type"] == "para":
                reg.resolve(b["text"])
            elif b["type"] == "list":
                for it in b["items"]:
                    reg.resolve(it)
            elif b["type"] == "table":
                reg.resolve(b["caption"])
                for r in [b["headers"]] + b["rows"]:
                    for c in r:
                        reg.resolve(c)

    if reg.missing_refs:
        errors.append(f"Отсутствуют описания источников: {sorted(reg.missing_refs)}")
    if reg.missing_labels:
        errors.append(f"Битые перекрёстные ссылки: {sorted(reg.missing_labels)}")
    if len(reg.figs) != 16:
        errors.append(f"Ожидалось 16 рисунков, найдено: {len(reg.figs)}")
    if len(reg.cite_order) > 33:
        errors.append(f"Слишком много источников ({len(reg.cite_order)} > 33)")

    # Проверяем, что все файлы рисунков существуют
    for blocks in all_blocks:
        for b in blocks:
            if b["type"] == "fig":
                ip = (CONTENT / b["path"]).resolve()
                if not ip.exists() or ip.stat().st_size < 1000:
                    errors.append(f"Нет файла рисунка: {ip}")

    # Проверяем, что в bom_full нет запрещённой графы «№» (СТП 01-2024)
    _, bom_hdr, _ = B.gen_table_data("bom_full")
    if any(h.strip() in ("№", "№ п/п") for h in bom_hdr):
        errors.append(f"Запрещённая графа № в bom_full: {bom_hdr}")

    # Проверяем наличие конфигов
    for fn in ("RT1.rsc", "RT2.rsc", "SW1.cfg", "SW2.cfg"):
        p = CONTENT / "configs" / fn
        if not p.exists() or p.stat().st_size < 500:
            errors.append(f"Конфиг отсутствует или слишком короткий: {p}")

    # Проверяем все чертежи (svg, pdf, png)
    expected_drawings = [
        f"{D.doc_id('C1').replace(' ', '_')}",
        f"{D.doc_id('C2').replace(' ', '_')}",
        f"{D.doc_id('C3').replace(' ', '_')}_лист1",
        f"{D.doc_id('C3').replace(' ', '_')}_лист2",
        f"{D.doc_id('PE').replace(' ', '_')}_лист1",
        f"{D.doc_id('PE').replace(' ', '_')}_лист2",
        f"{D.doc_id('D1').replace(' ', '_')}",
    ]
    for base in expected_drawings:
        for ext in (".svg", ".pdf", ".png"):
            fp = DRAWINGS / (base + ext)
            if not fp.exists() or fp.stat().st_size < 1000:
                errors.append(f"Нет чертежа: {fp}")

    return errors, reg


def check_outputs():
    errors = []
    if not OUT_DOCX.exists():
        errors.append("Нет итогового DOCX")
        return errors, {}
    if not OUT_PDF.exists():
        errors.append("Нет итогового PDF")
        return errors, {}

    pdf = pymupdf.open(str(OUT_PDF))
    full_txt = "\n".join(p.get_text() for p in pdf)
    bad = re.findall(r"\?\?[a-z]+:[a-zA-Z0-9_]+\?\?|\[НЕТ ОПИСАНИЯ|\[@[a-zA-Z0-9_]+|Обновите оглавление|Error!|Ошибка!", full_txt)
    if bad:
        errors.append(f"Найдены неразрешённые маркеры/ошибки в PDF: {bad[:10]}")

    # Проверка отсутствия артефактов из шаблона Вадима и старого шифра
    vadim_leaks = re.findall(r"Дулинец|150541|юридической компани|Chateau|LTE6|Antex|Blackview|Zpas|005 ПЗ|250541\.004", full_txt, re.I)
    if vadim_leaks:
        errors.append(f"Утечка из шаблона Вадима / старого шифра: {set(vadim_leaks)}")

    # Проверка ключевых цифр проекта
    for needle in ("31\u00a0605,94", "ГУИР.400201.004", "MikroTik hEX refresh", "TL-SG2016P", "EAP613", "DS223j", "CP1100DN"):
        alt = needle.replace("\u00a0", " ")
        if needle not in full_txt and alt not in full_txt:
            errors.append(f"В PDF не найдено обязательное значение: {alt}")

    # Проверка отсутствия пустых страниц (get_image_info учитывает только реально нарисованные на странице XObject)
    blank_pages = []
    for i, page in enumerate(pdf, start=1):
        txt_clean = re.sub(r"\s+", "", page.get_text())
        if len(txt_clean) <= 4 and len(page.get_image_info()) == 0:
            blank_pages.append(i)
    if blank_pages:
        errors.append(f"Обнаружены пустые страницы в PDF: {blank_pages}")

    # Проверка, что содержание на 1 странице и содержит разделы
    toc_pages = [i + 1 for i, p in enumerate(pdf[:6]) if "СОДЕРЖАНИЕ" in p.get_text()]
    intro_pages = [i + 1 for i, p in enumerate(pdf[:8]) if "ВВЕДЕНИЕ" in p.get_text() and "СОДЕРЖАНИЕ" not in p.get_text() and "ОБЗОР ЛИТЕРАТУРЫ" not in p.get_text()]
    if toc_pages and intro_pages and intro_pages[0] - toc_pages[0] > 1:
        errors.append(f"СОДЕРЖАНИЕ занимает > 1 страницы (стр. {toc_pages[0]}..{intro_pages[0]-1})")
    toc_pages_txt = "\n".join(pdf[i].get_text() for i in range(min(6, pdf.page_count)))
    if "ОБЗОР ЛИТЕРАТУРЫ" not in toc_pages_txt or "ЗАКЛЮЧЕНИЕ" not in toc_pages_txt:
        errors.append("Оглавление в первых 6 страницах PDF не содержит разделов")

    # Проверка объёма списка использованных источников (цель – 2 страницы)
    bib_start = next((i + 1 for i, p in enumerate(pdf) if "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ" in p.get_text() and "СОДЕРЖАНИЕ" not in p.get_text()), None)
    app_a = next((i + 1 for i, p in enumerate(pdf) if "ПРИЛОЖЕНИЕ А" in p.get_text() and "СОДЕРЖАНИЕ" not in p.get_text()), None)
    bib_pages = (app_a - bib_start) if (bib_start and app_a) else None
    if bib_pages is not None and bib_pages > 2:
        errors.append(f"Список источников занимает {bib_pages} стр. (стр. {bib_start}–{app_a-1}), требуется <= 2 стр.")

    info = {
        "pdf_pages": pdf.page_count,
        "chars": len(full_txt),
        "bib_start": bib_start,
        "bib_pages": bib_pages,
        "toc_page": toc_pages[0] if toc_pages else None,
        "intro_page": intro_pages[0] if intro_pages else None,
        "toc_preview": toc_pages_txt[:1200],
    }
    return errors, info


if __name__ == "__main__":
    e1, reg = check_sources()
    e2, info = check_outputs()
    print(f"Cited refs: {len(reg.cite_order)}, tables: {len(reg.tabs)}, eqs: {len(reg.eqs)}, figs: {len(reg.figs)}")
    if info:
        print(f"PDF pages: {info['pdf_pages']}, chars: {info['chars']}, TOC p.{info['toc_page']} -> Intro p.{info['intro_page']}, Bib: {info['bib_pages']} p. (from p.{info['bib_start']})")
    all_err = e1 + e2
    if all_err:
        print("ERRORS:")
        for e in all_err:
            print(" -", e)
        sys.exit(1)
    print("ALL CHECKS PASSED!")
