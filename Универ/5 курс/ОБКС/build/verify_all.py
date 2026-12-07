"""Автоматическая проверка собранного курсового проекта (СТП 01-2024 БГУИР)."""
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
OUT_CFG_DOCX = ROOT / "Результат" / "ГУИР.400201.004_Приложение_Г_Листинги_конфигураций.docx"
OUT_CFG_PDF = ROOT / "Результат" / "ГУИР.400201.004_Приложение_Г_Листинги_конфигураций.pdf"

sys.path.insert(0, str(HERE))
import data as D  # noqa: E402
import build_pz as B  # noqa: E402


def check_sources():
    errors = []
    ref_db = B.load_refs()
    all_blocks = [B.parse_md((CONTENT / fn).read_text(encoding="utf-8")) for fn in B.MD_FILES]
    reg = B.Registry(ref_db)
    reg.scan(all_blocks)

    max_code_len = 0
    long_code_lines = []
    for fi, fn in enumerate(B.MD_FILES):
        raw = (CONTENT / fn).read_text(encoding="utf-8")
        in_code = False
        for lno, line in enumerate(raw.splitlines(), 1):
            s = line.strip()
            if s.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                max_code_len = max(max_code_len, len(line))
                if len(line) > 58:
                    long_code_lines.append((fn, lno, len(line), line))
                if "—" in line:
                    errors.append(f"Длинное тире '—' в коде {fn}:{lno}")
                continue
            if "—" in line:
                errors.append(f"Длинное тире '—' в {fn}:{lno}")
            if not s.startswith(("|", "Таблица[", "Формула[")) and re.search(r"−\d", line):
                errors.append(f"Знак '−' перед числом в тексте {fn}:{lno} (нужно слово «минус»)")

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

    if long_code_lines:
        errors.append(
            f"Строки кода длиннее 58 символов (риск переноса в Courier New 12 пт, макс. {max_code_len}): "
            f"{[(f, l, n) for f, l, n, _ in long_code_lines[:6]]}"
        )

    # Проверка пробелов перед двоеточием в библиографии (СТП 01-2024, п. 2.8.6 примеч. 4)
    refs_raw = (CONTENT / "refs_compact.txt").read_text(encoding="utf-8")
    if "Режим доступа:" in refs_raw or "Дата доступа:" in refs_raw:
        errors.append("В refs_compact.txt отсутствует пробел перед ':' в «Режим/Дата доступа :»")

    # Проверяем, что точные суммы в BYN/руб. не встречаются в разделах обоснования (только в смете 4.9 и Заключении)
    for fn in B.MD_FILES:
        if fn == "05_conclusion.md":
            continue
        raw = (CONTENT / fn).read_text(encoding="utf-8")
        if fn == "04_scs.md":
            raw = raw.split("## Сводная смета проекта")[0]
        raw_nc = re.sub(r"```.*?```", "", raw, flags=re.S)
        cur_hits = re.findall(r"\b(?:BYN|руб\.?)\b|предложени[йяю]|переплат\w*", raw_nc, re.I)
        if cur_hits:
            errors.append(f"Упоминание цен/магазинов в обосновании {fn}: {cur_hits[:6]}")

    if reg.missing_refs:
        errors.append(f"Отсутствуют описания источников: {sorted(reg.missing_refs)}")
    if reg.missing_labels:
        errors.append(f"Битые перекрёстные ссылки: {sorted(reg.missing_labels)}")
    if len(reg.figs) != 14:
        errors.append(f"Ожидалось 14 рисунков, найдено: {len(reg.figs)}")
    if len(reg.eqs) != 13:
        errors.append(f"Ожидалось 13 формул, найдено: {len(reg.eqs)}")
    if len(reg.tabs) != 36:
        errors.append(f"Ожидалось 36 таблиц, найдено: {len(reg.tabs)}")
    if len(reg.cite_order) > 33:
        errors.append(f"Слишком много источников ({len(reg.cite_order)} > 33)")

    _, total = D.bom_totals()
    if abs(total - 29805.94) > 0.01:
        errors.append(f"Неожиданный итог сметы в data.py: {total:.2f} != 29805.94")

    for blocks in all_blocks:
        for b in blocks:
            if b["type"] == "fig":
                ip = (CONTENT / b["path"]).resolve()
                if not ip.exists() or ip.stat().st_size < 1000:
                    errors.append(f"Нет файла рисунка: {ip}")

    _, bom_hdr, _ = B.gen_table_data("bom_full")
    if any(h.strip() in ("№", "№ п/п") for h in bom_hdr):
        errors.append(f"Запрещённая графа № в bom_full: {bom_hdr}")

    for fn in ("RT1.rsc", "RT2.rsc", "SW1.cfg", "SW2.cfg"):
        p = CONTENT / "configs" / fn
        if not p.exists() or p.stat().st_size < 500:
            errors.append(f"Конфиг отсутствует или слишком короткий: {p}")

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


def check_docx_typography():
    errors = []
    if not OUT_DOCX.exists():
        return ["Нет итогового DOCX"]
    doc = docx.Document(str(OUT_DOCX))

    # Проверяем кегль таблиц: 14 пт для 2–4 столбцов (кроме строки «Примечание –»), >= 12 пт для 5–7 столбцов
    small_tbl_runs = []
    small_narrow_runs = []
    for ti, tbl in enumerate(doc.tables):
        ncols = len(tbl.columns)
        if ncols == 1 and len(tbl.rows) == 1:
            errors.append(f"Обнаружена устаревшая таблица-рамка 1×1 для кода (индекс {ti})")
            continue
        if ncols == 3 and len(tbl.rows) == 1:
            continue  # формула
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    is_note = p.text.lstrip().startswith("Примечание")
                    for r in p.runs:
                        if r.text.strip() and r.font.size is not None:
                            pt = r.font.size.pt
                            if pt < 11.9:
                                small_tbl_runs.append((ti, pt, r.text[:25]))
                            elif ncols <= 4 and not is_note and pt < 13.9:
                                small_narrow_runs.append((ti, ncols, pt, r.text[:25]))
    if small_tbl_runs:
        errors.append(f"Найдены ячейки таблиц с кеглем < 12 пт ({len(small_tbl_runs)} шт.), примеры: {small_tbl_runs[:5]}")
    if small_narrow_runs:
        errors.append(f"В таблицах 2–4 столбцов найден кегль < 14 пт ({len(small_narrow_runs)} шт.), примеры: {small_narrow_runs[:5]}")

    # Проверяем кегль TOC (строго 14 пт)
    bad_toc_pts = []
    for p in doc.paragraphs:
        if p.style and p.style.name in ("toc 1", "toc 2", "toc 3"):
            for r in p.runs:
                if r.text.strip() and r.font.size is not None and abs(r.font.size.pt - 14.0) > 0.1:
                    bad_toc_pts.append((r.font.size.pt, r.text[:30]))
    if bad_toc_pts:
        errors.append(f"В СОДЕРЖАНИИ найден кегль != 14 пт: {bad_toc_pts[:5]}")

    # Проверяем, что встроенные листинги кода оформлены Courier New 12 пт (без рамок)
    bad_code_pts = []
    code_para_count = 0
    prose_chars = 0
    code_chars = 0
    for p in doc.paragraphs:
        is_code = bool(p.runs) and all(
            (r.font.name == "Courier New" or not r.text.strip()) for r in p.runs
        ) and any(r.font.name == "Courier New" and r.text.strip() for r in p.runs)
        if is_code:
            code_para_count += 1
            code_chars += len(p.text)
            for r in p.runs:
                if r.text.strip() and r.font.size is not None and abs(r.font.size.pt - 12.0) > 0.1:
                    bad_code_pts.append((r.font.size.pt, r.text[:25]))
        else:
            prose_chars += len(p.text)
    if code_para_count == 0:
        errors.append("Не найдено ни одного абзаца кода Courier New 12 пт в теле ПЗ")
    if bad_code_pts:
        errors.append(f"В абзацах кода найден кегль != 12 пт: {bad_code_pts[:5]}")
    print(f"DOCX paragraphs: prose={prose_chars} chars, inline CLI={code_para_count} lines ({code_chars} chars)")

    return errors


def check_outputs():
    errors = []
    if not OUT_DOCX.exists():
        errors.append("Нет итогового DOCX")
        return errors, {}
    if not OUT_PDF.exists():
        errors.append("Нет итогового PDF")
        return errors, {}
    if not OUT_CFG_DOCX.exists() or OUT_CFG_DOCX.stat().st_size < 10000:
        errors.append(f"Отсутствует отдельный DOCX Приложения Г: {OUT_CFG_DOCX}")
    if not OUT_CFG_PDF.exists() or OUT_CFG_PDF.stat().st_size < 10000:
        errors.append(f"Отсутствует отдельный PDF Приложения Г: {OUT_CFG_PDF}")
        return errors, {}

    pdf = pymupdf.open(str(OUT_PDF))
    cfg_pdf = pymupdf.open(str(OUT_CFG_PDF))
    full_txt = "\n".join(p.get_text() for p in pdf)
    bad = re.findall(r"\?\?[a-z]+:[a-zA-Z0-9_]+\?\?|\[НЕТ ОПИСАНИЯ|\[@[a-zA-Z0-9_]+|Обновите оглавление|Error!|Ошибка!|\*[A-Za-zА-Яа-я]", full_txt)
    if bad:
        errors.append(f"Найдены неразрешённые маркеры/ошибки в PDF: {bad[:10]}")

    vadim_leaks = re.findall(r"Дулинец|150541|юридической компани|Chateau|LTE6|Antex|Blackview|Zpas|005 ПЗ|250541\.004", full_txt, re.I)
    if vadim_leaks:
        errors.append(f"Утечка из шаблона Вадима / старого шифра: {set(vadim_leaks)}")

    banned_phrases = re.findall(
        r"пояснениям\s+руководител|межздан|31[\s\u00a0]605,94|Windows\s+11|Примечание\s*[–-]\s*Цены\s+приведены",
        full_txt,
        re.I,
    )
    if banned_phrases:
        errors.append(f"Найдены запрещённые формулировки в PDF: {sorted(set(banned_phrases))[:10]}")

    for needle in ("29\u00a0805,94", "ГУИР.400201.004", "MikroTik hEX refresh", "TL-SG2016P", "EAP613", "DS223j", "CP1100DN"):
        alt = needle.replace("\u00a0", " ")
        if needle not in full_txt and alt not in full_txt:
            errors.append(f"В PDF не найдено обязательное значение: {alt}")

    # Проверка отсутствия непредусмотренных пустых страниц (страницы-разделители А–Е содержат текст «ПРИЛОЖЕНИЕ X»)
    blank_pages = []
    for i, page in enumerate(pdf, start=1):
        txt_clean = re.sub(r"\s+", "", page.get_text())
        if len(txt_clean) <= 4 and len(page.get_image_info()) == 0:
            blank_pages.append(i)
    if blank_pages:
        errors.append(f"Обнаружены пустые страницы в ПЗ PDF: {blank_pages}")

    cfg_blank = []
    for i, page in enumerate(cfg_pdf, start=1):
        txt_clean = re.sub(r"\s+", "", page.get_text())
        if len(txt_clean) <= 4:
            cfg_blank.append(i)
    if cfg_blank:
        errors.append(f"Обнаружены пустые страницы в PDF Приложения Г (Д2): {cfg_blank}")

    # Проверка оформления Д2: Courier New 12 пт и отсутствие левой вертикальной полосы (w:pBdr)
    cdoc = docx.Document(str(OUT_CFG_DOCX))
    cfg_bad_pt = []
    cfg_borders = 0
    for cp in cdoc.paragraphs:
        if cp._p.xpath(".//*[local-name()='pBdr']"):
            cfg_borders += 1
        for cr in cp.runs:
            if cr.font.name == "Courier New" and cr.text.strip():
                if cr.font.size is None or abs(cr.font.size.pt - 12.0) > 0.1:
                    cfg_bad_pt.append((cr.font.size.pt if cr.font.size else None, cr.text[:20]))
    if cfg_borders:
        errors.append(f"В Д2 найдены вертикальные/абзацные рамки pBdr ({cfg_borders} шт.)")
    if cfg_bad_pt:
        errors.append(f"В Д2 найден кегль Courier New != 12 пт: {cfg_bad_pt[:5]}")

    # Проверка объёма СОДЕРЖАНИЯ (1–2 стр. при кегле 14 пт)
    pages_norm = [re.sub(r"\s+", " ", p.get_text()) for p in pdf]
    toc_start = next((i + 1 for i, t in enumerate(pages_norm[:6]) if "СОДЕРЖАНИЕ" in t), None)
    intro_page = B._find_intro_page_idx(pages_norm) + 1
    toc_span = (intro_page - toc_start) if toc_start else None
    if toc_span is None or toc_span < 1 or toc_span > 2:
        errors.append(f"СОДЕРЖАНИЕ занимает {toc_span} стр. (стр. {toc_start}..{intro_page - 1}), требуется 1–2 стр.")

    toc_pages_txt = "\n".join(pdf[i].get_text() for i in range((toc_start or 1) - 1, intro_page - 1))
    for req_tok in ("ОБЗОР ЛИТЕРАТУРЫ", "ЗАКЛЮЧЕНИЕ", "Приложение А (обязательное)", "Приложение Е (обязательное)"):
        if req_tok not in toc_pages_txt:
            errors.append(f"В СОДЕРЖАНИИ не найдено: {req_tok!r}")

    # Проверка совпадения номеров страниц в СОДЕРЖАНИИ с фактическими страницами PDF
    all_blocks = [B.parse_md((CONTENT / fn).read_text(encoding="utf-8")) for fn in B.MD_FILES]
    headings = []
    sec = sub = pt = 0
    for blocks in all_blocks:
        for b in blocks:
            tp = b["type"]
            if tp == "h_unnum":
                t = b["text"].upper()
                headings.append((1, t, t))
            elif tp == "h1":
                sec += 1; sub = pt = 0
                t = b["text"].upper()
                headings.append((1, f"{sec} {t}", t))
            elif tp == "h2":
                sub += 1; pt = 0
                headings.append((2, f"{sec}.{sub} {b['text']}", b["text"]))
            elif tp == "h3":
                pt += 1
                headings.append((3, f"{sec}.{sub}.{pt} {b['text']}", b["text"]))
    headings.append((1, "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ"))
    for let, atitle in B.APPENDIX_LIST:
        headings.append((1, f"Приложение {let} (обязательное) {atitle}", f"ПРИЛОЖЕНИЕ {let}"))

    actual_toc, _ = B.extract_toc_pages(OUT_PDF, headings)
    toc_flat = re.sub(r"\s+", " ", toc_pages_txt)
    toc_mismatches = []
    for _, lbl, real_p in actual_toc:
        # Ищем конец заголовка (последние 22 символа) + точки + число
        tail = re.escape(lbl[-22:].strip())
        m = re.search(tail + r"[\s\.·…]+(\d+)\b", toc_flat)
        if m:
            shown = int(m.group(1))
            if shown != real_p:
                toc_mismatches.append((lbl, shown, real_p))
    if toc_mismatches:
        errors.append(f"Расхождение номеров страниц в TOC: {toc_mismatches[:8]}")

    # Проверка объёма списка использованных источников (<= 2 стр.)
    bib_start = next((i + 1 for i in range(intro_page - 1, pdf.page_count)
                      if "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ" in pages_norm[i]), None)
    app_a = next((i + 1 for i in range(intro_page - 1, pdf.page_count)
                  if "ПРИЛОЖЕНИЕ А" in pages_norm[i]), None)
    bib_pages = (app_a - bib_start) if (bib_start and app_a) else None
    if bib_pages is None or bib_pages > 2:
        errors.append(f"Список источников занимает {bib_pages} стр. (стр. {bib_start}–{(app_a or 1)-1}), требуется <= 2 стр.")

    # Проверка, что все 6 приложений А–Е – отдельные пустые книжные страницы-разделители
    app_pages = {}
    for let, _ in B.APPENDIX_LIST:
        hits = [i + 1 for i in range(intro_page - 1, pdf.page_count) if f"ПРИЛОЖЕНИЕ {let}" in pages_norm[i]]
        if len(hits) != 1:
            errors.append(f"ПРИЛОЖЕНИЕ {let} найдено на страницах {hits} (ожидалась ровно 1)")
        else:
            pno = hits[0]
            app_pages[let] = pno
            pg = pdf[pno - 1]
            if pg.rect.width > pg.rect.height:
                errors.append(f"ПРИЛОЖЕНИЕ {let} (стр. {pno}) имеет альбомную ориентацию вместо книжной А4")
            if len(pg.get_image_info()) > 0:
                errors.append(f"ПРИЛОЖЕНИЕ {let} (стр. {pno}) содержит изображение (должен быть пустой разделитель)")
    if len(app_pages) == 6 and app_a is not None and (pdf.page_count - app_a + 1) != 6:
        errors.append(f"После ПРИЛОЖЕНИЯ А (стр. {app_a}) всего {pdf.page_count - app_a + 1} стр., ожидалось ровно 6")

    # Проверка «Продолжение таблицы» (нет 1-строчных «хвостов» и нет безымянных разрывов таблиц)
    cont_hits = re.findall(r"Продолжение таблицы \d+\.\d+", full_txt)
    orphan_conts = []
    unlabelled_splits = []
    for pidx in range(intro_page - 1, (bib_start or pdf.page_count) - 1):
        pg = pdf[pidx]
        tf = pg.find_tables(strategy="lines_strict")
        tbls = sorted(
            [t for t in tf.tables if t.col_count >= 2 and t.row_count >= 2],
            key=lambda t: t.bbox[1],
        )
        if not tbls:
            continue
        top_t = tbls[0]
        if top_t.bbox[1] < 95:
            above_txt = pg.get_text(clip=pymupdf.Rect(0, 0, pg.rect.width, top_t.bbox[1] + 2))
            if "Таблица " not in above_txt and "Продолжение таблицы " not in above_txt:
                unlabelled_splits.append((pidx + 1, top_t.row_count))
            elif "Продолжение таблицы " in above_txt and top_t.row_count <= 2:
                orphan_conts.append((pidx + 1, above_txt.strip()))
    if unlabelled_splits:
        errors.append(f"Таблицы, перенесённые на новую стр. без «Продолжение таблицы»: {unlabelled_splits}")
    if orphan_conts:
        errors.append(f"Однострочные продолжения таблиц: {orphan_conts}")

    # Проверка заполненности последней страницы каждого крупного раздела (>= 50 % высоты поля)
    sec_starts = []
    sec_markers = (
        "ВВЕДЕНИЕ", "1 ОБЗОР ЛИТЕРАТУРЫ", "2 СТРУКТУРНОЕ ПРОЕКТИРОВАНИЕ",
        "3 ФУНКЦИОНАЛЬНОЕ ПРОЕКТИРОВАНИЕ", "4 ПРОЕКТИРОВАНИЕ СТРУКТУРИРОВАННОЙ",
        "ЗАКЛЮЧЕНИЕ", "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", "ПРИЛОЖЕНИЕ А",
    )
    for pidx in range(intro_page - 1, pdf.page_count):
        t = pages_norm[pidx].strip()
        for mk in sec_markers:
            if t.startswith(mk) or re.match(r"^\d+\s+" + re.escape(mk), t):
                sec_starts.append((pidx, mk))
                break
    low_sec_ends = []
    for si in range(len(sec_starts) - 1):
        _, mk = sec_starts[si]
        end_i = sec_starts[si + 1][0] - 1
        epg = pdf[end_i]
        blks = [b for b in epg.get_text("blocks") if b[4].strip() and b[1] < 780]
        imgs = epg.get_image_info(xrefs=False)
        max_y = max([b[3] for b in blks] + [im["bbox"][3] for im in imgs] + [57])
        fill_pct = max(0.0, min(100.0, (max_y - 57.0) / (785.0 - 57.0) * 100.0))
        if fill_pct < 50.0:
            low_sec_ends.append((mk[:22], end_i + 1 - ((toc_start or 4) - 2), round(fill_pct, 1)))
    if low_sec_ends:
        errors.append(f"Последняя страница раздела заполнена < 50 %: {low_sec_ends}")

    # Проверка печатной нумерации: титульник и Лист задания без номеров, СОДЕРЖАНИЕ начинается с «2»
    toc_idx0 = (toc_start or 4) - 1
    page_offset = (toc_idx0 + 1) - 2
    numbered_pages = pdf.page_count - page_offset

    def _footer_num(pg) -> str:
        r = pymupdf.Rect(pg.rect.width * 0.7, pg.rect.height - 55, pg.rect.width, pg.rect.height)
        return re.sub(r"\s+", "", pg.get_text(clip=r))

    for pre_i in range(toc_idx0):
        fn_txt = _footer_num(pdf[pre_i])
        if re.fullmatch(r"\d+", fn_txt):
            errors.append(f"На ненумеруемой стр. PDF {pre_i + 1} напечатан номер: {fn_txt!r}")
    for check_i, exp_num in ((toc_idx0, "2"), (toc_idx0 + 1, "3"), (intro_page - 1, str(intro_page - page_offset)), (pdf.page_count - 1, str(numbered_pages))):
        got_num = _footer_num(pdf[check_i])
        if got_num != exp_num:
            errors.append(f"Неверный номер в колонтитуле физ. стр. {check_i + 1}: получено {got_num!r}, ожидалось {exp_num!r}")

    # Проверка синхронизации Ведомости документов Д1 с ПЗ (печатное число стр.) и Д2
    d1_pdf_path = DRAWINGS / f"{D.doc_id('D1').replace(' ', '_')}.pdf"
    if d1_pdf_path.exists():
        d1_txt = re.sub(r"\s+", " ", "\n".join(p.get_text() for p in pymupdf.open(str(d1_pdf_path))))
        if f"{numbered_pages} с." not in d1_txt:
            errors.append(f"В Д1 не найдено актуальное число страниц ПЗ: «{numbered_pages} с.»")
        if f"{cfg_pdf.page_count} с." not in d1_txt:
            errors.append(f"В Д1 не найдено актуальное число страниц Д2: «{cfg_pdf.page_count} с.»")
        if "ГУИР.400201.004 Д2" not in d1_txt:
            errors.append("В Д1 отсутствует запись «ГУИР.400201.004 Д2»")

    # Проверка центрирования столбца «Кол.» в ПЭ PDF (x=155 мм = 439.37 пт) и отсутствия склеек TJ в чертежах
    for pe_idx in (1, 2):
        pe_pdf_path = DRAWINGS / f"{D.doc_id('PE').replace(' ', '_')}_лист{pe_idx}.pdf"
        if pe_pdf_path.exists():
            pe_pg = pymupdf.open(str(pe_pdf_path))[0]
            cxs = []
            for w in pe_pg.get_text("words"):
                x0, y0, x1, y1, txt = w[:5]
                if 423 < x0 and x1 < 456 and 55 < y0 < 700 and re.fullmatch(r"\d+(?:[.,]\d+)?", txt):
                    cx = (x0 + x1) / 2.0
                    cxs.append((txt, round(cx, 2)))
                    if abs(cx - 439.37) > 1.2:
                        errors.append(f"В ПЭ лист {pe_idx} смещено значение «Кол.» {txt!r}: cx={cx:.2f} пт (ожидалось 439.37)")
            if cxs and (max(v for _, v in cxs) - min(v for _, v in cxs)) > 1.2:
                errors.append(f"В ПЭ лист {pe_idx} разброс центров «Кол.» > 1.2 пт: {min(cxs, key=lambda t: t[1])}..{max(cxs, key=lambda t: t[1])}")

    for drw_pdf in sorted(DRAWINGS.glob("*.pdf")):
        d_pg = pymupdf.open(str(drw_pdf))[0]
        raw_stream = d_pg.read_contents().decode("latin1", errors="replace")
        big_jumps = re.findall(r"-\d{4,}(?:\(|<)", raw_stream)
        if big_jumps:
            errors.append(f"В {drw_pdf.name} обнаружены склеенные Cairo TJ-переходы ({len(big_jumps)} шт.)")
        # Единый кегль строк наименования документа в основной надписи (первые листы форм 1 и 2)
        if not drw_pdf.name.endswith("_лист2.pdf") or "_С3_" in drw_pdf.name:
            # Графа 1 (наименование): 70×25 мм, от правого края листа x ∈ [w-125, w-55] мм, y ∈ [h-45, h-20] мм (форма 1) или [h-30, h-5] мм (форма 2)
            mm = 72.0 / 25.4
            is_f1 = d_pg.rect.width > 800  # А3
            rx0 = d_pg.rect.width - (5 + 120) * mm + 1
            rx1 = d_pg.rect.width - (5 + 50) * mm - 1
            ry0 = d_pg.rect.height - (5 + (40 if is_f1 else 25)) * mm + 1
            ry1 = d_pg.rect.height - (5 + (15 if is_f1 else 0)) * mm - 1
            t_sizes = []
            for blk in d_pg.get_text("dict", clip=pymupdf.Rect(rx0, ry0, rx1, ry1))["blocks"]:
                for ln in blk.get("lines", []):
                    for sp in ln.get("spans", []):
                        if sp["text"].strip():
                            t_sizes.append(round(sp["size"], 2))
            if len(t_sizes) >= 2 and (max(t_sizes) - min(t_sizes)) > 0.25:
                errors.append(f"В основной надписи {drw_pdf.name} разный кегль строк наименования: {t_sizes}")

    info = {
        "pdf_pages": pdf.page_count,
        "numbered_pages": numbered_pages,
        "cfg_pages": cfg_pdf.page_count,
        "chars": len(full_txt),
        "toc_start": toc_start,
        "toc_span": toc_span,
        "intro_page": intro_page,
        "bib_start": bib_start,
        "bib_pages": bib_pages,
        "app_pages": {k: v - page_offset for k, v in app_pages.items()},
        "cont_tables": cont_hits,
    }
    return errors, info


if __name__ == "__main__":
    e1, reg = check_sources()
    e2 = check_docx_typography()
    e3, info = check_outputs()
    print(f"Cited refs: {len(reg.cite_order)}, tables: {len(reg.tabs)}, eqs: {len(reg.eqs)}, figs: {len(reg.figs)}")
    if info:
        print(
            f"PDF sheets: {info['pdf_pages']} (numbered: {info['numbered_pages']} с., text Введение–Заключение: {(info['bib_start'] or 1) - (info['intro_page'] or 1)} p., "
            f"Д2 configs: {info['cfg_pages']} p.), "
            f"chars: {info['chars']}, TOC: start #2 ({info['toc_span']} p.) -> Intro #{info['intro_page'] - ((info['toc_start'] or 4) - 2)}, "
            f"Bib: {info['bib_pages']} p. (from #{info['bib_start'] - ((info['toc_start'] or 4) - 2)})"
        )
        print(f"Appendices: {info['app_pages']}")
        print(f"Продолжение таблицы ({len(info['cont_tables'])}): {info['cont_tables']}")
    all_err = e1 + e2 + e3
    if all_err:
        print("ERRORS:")
        for e in all_err:
            print(" -", e)
        sys.exit(1)
    print("ALL CHECKS PASSED!")
