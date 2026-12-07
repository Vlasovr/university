"""Текстовые конструкторские документы на формате А4 (ГОСТ 2.104 формы 2 и 2а):
  * ПЭ – Перечень оборудования, изделий и материалов;
  * Д1 – Ведомость документов.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import data as D  # noqa: E402
from gost import S_MAIN, S_THIN, Canvas, fit_font_h, sheet, title_form2, title_form2a  # noqa: E402

OUT = HERE.parent.parent / "Чертежи"
ROW_H = 8.0


def _draw_table_grid(c: Canvas, x0, y0, y_end, cols, headers, vert_headers=()):
    """Сетка текстового документа ГОСТ 2.701 с шапкой 15 мм и строками 8 мм."""
    xs = [x0]
    for cw in cols:
        xs.append(xs[-1] + cw)
    head_h = 15.0
    c.line(x0, y0 + head_h, xs[-1], y0 + head_h, S_MAIN)
    for xx in xs[1:-1]:
        c.line(xx, y0, xx, y_end, S_MAIN)
    for i, hd in enumerate(headers):
        cx = xs[i] + cols[i] / 2
        if i in vert_headers:
            c.text(cx, y0 + head_h / 2, hd, 3.0, anchor="middle", rot=-90, vcenter=True)
        else:
            lines = hd.split("\n")
            if len(lines) == 1:
                c.text_fit(cx, y0 + head_h / 2, hd, 3.0, cols[i] - 1.2, anchor="middle")
            else:
                hh = fit_font_h(lines, 2.7, cols[i] - 1.2)
                c.text(cx, y0 + head_h / 2 - 2.3, lines[0], hh, anchor="middle", vcenter=True)
                c.text(cx, y0 + head_h / 2 + 2.3, lines[1], hh, anchor="middle", vcenter=True)
    y = y0 + head_h + ROW_H
    while y < y_end - 0.5:
        c.line(x0, y, xs[-1], y, S_THIN)
        y += ROW_H
    return xs, y0 + head_h


def draw_pe():
    cols = [20.0, 110.0, 10.0, 45.0]
    headers = ["Поз.\nобознач.", "Наименование", "Кол.", "Примечание"]
    # Собираем плоский список строк: (kind, pos, name, qty, note)
    # kind: 'blank' | 'group' | 'item' | 'cont'
    tmp_c = Canvas(210, 297)
    rows: list[tuple] = []
    by_group: dict[str, list[D.Item]] = {}
    for it in D.bom():
        if not it.in_pe:
            continue
        by_group.setdefault(it.group, []).append(it)

    for g_idx, g in enumerate(D.GROUPS):
        items = by_group.get(g, [])
        if not items:
            continue
        if g_idx > 0:
            rows.append(("blank", "", "", "", ""))
        rows.append(("group", "", g, "", ""))
        for it in items:
            wrapped = tmp_c.wrap(it.name, 3.0, cols[1] - 4.0)
            q = str(int(it.qty)) if float(it.qty).is_integer() else str(it.qty)
            note = it.maker if it.maker != "—" else ""
            if it.unit not in ("шт.",):
                note = (f"{it.unit}; " + note).rstrip("; ")
            rows.append(("item", it.pos, wrapped[0], q, note))
            for cont in wrapped[1:]:
                rows.append(("cont", "", cont, "", ""))
        if g == D.GROUPS[1]:
            # Личные смартфоны сотрудников (не закупаются)
            rows.append(("item", "", "Личные смартфоны сотрудников", "22", "Не закупаются"))

    # Разбиение на листы: лист 1 вмещает 29 строк (y=20..252), последующие – 32 строки (y=20..277)
    pages: list[list[tuple]] = []
    idx = 0
    while idx < len(rows):
        cap = 29 if len(pages) == 0 else 32
        while idx < len(rows) and rows[idx][0] == "blank" and len(pages) > 0:
            idx += 1
        end = min(len(rows), idx + cap)
        # Не разрываем многострочную позицию между листами
        while end < len(rows) and end > idx and rows[end][0] == "cont":
            end -= 1
        # Не оставляем одиночный заголовок группы внизу листа
        while end > idx and rows[end - 1][0] in ("group", "blank"):
            end -= 1
        pages.append(rows[idx:end])
        idx = end

    total = len(pages)
    desig = D.doc_id("PE")
    for pno, chunk in enumerate(pages, start=1):
        c = sheet("А4")
        y_end = 252.0 if pno == 1 else 277.0
        xs, y_start = _draw_table_grid(c, 20.0, 5.0, y_end, cols, headers, vert_headers=(2,))
        for r_i, (kind, pos, name, qty, note) in enumerate(chunk):
            cy = y_start + r_i * ROW_H + ROW_H / 2
            if kind == "group":
                c.text(xs[1] + cols[1] / 2, cy, name, 3.2, anchor="middle", vcenter=True, underline=True)
            elif kind in ("item", "cont"):
                if pos:
                    c.text_fit(xs[0] + cols[0] / 2, cy, pos, 2.9, cols[0] - 2.0, anchor="middle")
                c.text_fit(xs[1] + 2.0, cy, name, 3.0, cols[1] - 3.5)
                if qty:
                    c.text(xs[2] + cols[2] / 2, cy, qty, 3.0, anchor="middle", vcenter=True)
                if note:
                    c.text_fit(xs[3] + 2.0, cy, note, 2.7, cols[3] - 3.0)
        if pno == 1:
            title_form2(c, desig, ["Локальная компьютерная сеть.", "Перечень оборудования,",
                                   "изделий и материалов"], sheet_no=1, sheets=total)
        else:
            title_form2a(c, desig, sheet_no=pno)
        c.save(OUT / f"{desig.replace(' ', '_')}_лист{pno}")
    return total


def draw_d1(pz_pages: int = 72, pe_sheets: int = 2, cfg_pages: int | None = None):
    """Ведомость документов строго по СТП 01-2024 БГУИР (Приложение Д):
    3 столбца – Обозначение (55 мм), Наименование (90 мм), Дополнительные сведения (40 мм),
    разделы «Текстовые документы» и «Графические документы»."""
    cols = [55.0, 90.0, 40.0]
    headers = ["Обозначение", "Наименование", "Дополнитель-\nные сведения"]
    desig = D.doc_id("D1")
    text_docs = [
        (D.PROJECT["pz_code"], "Локальная компьютерная сеть. Пояснительная записка", f"{pz_pages} с."),
    ]
    if cfg_pages:
        text_docs.append(
            (f"{D.PROJECT['doc_prefix']} Д2",
             "Локальная компьютерная сеть. Листинги конфигураций сетевых устройств",
             f"Формат А4 ({cfg_pages} с.)")
        )
    text_docs.extend([
        (D.doc_id("PE"), "Локальная компьютерная сеть. Перечень оборудования, изделий и материалов",
         f"Формат А4 ({pe_sheets} л.)"),
        (D.doc_id("D1"), "Локальная компьютерная сеть. Ведомость документов", "Формат А4 (1 л.)"),
    ])
    gfx_docs = [
        (D.doc_id("C1"), "Локальная компьютерная сеть. Схема СКС структурная", "Формат А3 (1 л.)"),
        (D.doc_id("C2"), "Локальная компьютерная сеть. Схема СКС функциональная", "Формат А3 (1 л.)"),
        (D.doc_id("C3"), "Локальная компьютерная сеть. План здания", "Формат А3 (2 л.)"),
    ]
    tmp_c = Canvas(210, 297)
    c = sheet("А4")
    xs, y_start = _draw_table_grid(c, 20.0, 5.0, 252.0, cols, headers)
    r_i = 1

    def _put_group(gtitle, entries):
        nonlocal r_i
        cy = y_start + r_i * ROW_H + ROW_H / 2
        c.text(xs[1] + cols[1] / 2, cy, gtitle, 3.2, anchor="middle", vcenter=True, underline=True)
        r_i += 2
        for code, title, info in entries:
            lines = tmp_c.wrap(title, 3.0, cols[1] - 4.0)
            for li, ln in enumerate(lines):
                cy = y_start + r_i * ROW_H + ROW_H / 2
                if li == 0:
                    c.text_fit(xs[0] + 2.0, cy, code, 2.8, cols[0] - 3.5)
                    c.text_fit(xs[2] + cols[2] / 2, cy, info, 2.8, cols[2] - 3.0, anchor="middle")
                c.text_fit(xs[1] + 2.0, cy, ln, 3.0, cols[1] - 3.5)
                r_i += 1
            r_i += 1

    _put_group("Текстовые документы", text_docs)
    _put_group("Графические документы", gfx_docs)

    title_form2(c, desig, ["Локальная компьютерная сеть.", "Ведомость документов"], sheet_no=1, sheets=1)
    c.save(OUT / f"{desig.replace(' ', '_')}")


if __name__ == "__main__":
    pz_p = int(sys.argv[1]) if len(sys.argv) > 1 else 72
    cfg_p = int(sys.argv[2]) if len(sys.argv) > 2 else None
    n_pe = draw_pe()
    draw_d1(pz_pages=pz_p, pe_sheets=n_pe, cfg_pages=cfg_p)
    print(f"ok: PE sheets={n_pe}, D1 pz_pages={pz_p}, cfg_pages={cfg_p}")
