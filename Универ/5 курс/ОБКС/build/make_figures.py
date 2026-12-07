"""Генератор всех иллюстраций (рисунков) для пояснительной записки (250 dpi, стиль ГОСТ/СТП).

Создаёт 15 файлов в build/content/images/:
  * Реальные коллажи фото выбранного оборудования (а, б, в, г);
  * Векторные технические схемы (802.1Q, зона Френеля, VLSM, VLAN router-on-a-stick,
    инкапсуляция GRE/IPsec и MTU, потоки firewall, компоновка шкафов, T568B, короб 40×25);
  * Графики (сравнение комплектов, совокупная стоимость печати за 3 года, структура сметы);
  * Тепловая карта расчётного уровня сигнала Wi-Fi 5 ГГц для зданий 1 и 2.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle, Polygon
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import data as D  # noqa: E402

IMG_DIR = HERE / "content" / "images"
PHOTO_DIR = IMG_DIR / "photos"
IMG_DIR.mkdir(parents=True, exist_ok=True)

# Единая сдержанная академическая палитра
C_NAVY = "#1F3A5F"
C_BLUE = "#3A6EA5"
C_LBLUE = "#DDE9F6"
C_TEAL = "#2B7A78"
C_LTEAL = "#DCEFEE"
C_GREEN = "#2E7D32"
C_LGREEN = "#E3F2E5"
C_AMBER = "#B7791F"
C_LAMBER = "#FDF3DC"
C_RED = "#A62626"
C_LRED = "#FBE4E4"
C_GRAY = "#555555"
C_LGRAY = "#EFEFEF"
C_BORDER = "#222222"

plt.rcParams.update({
    "font.family": "DejaVu Serif",
    "font.size": 9.5,
    "axes.edgecolor": C_BORDER,
    "axes.linewidth": 0.8,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def _save(fig, name: str, dpi=240):
    p = IMG_DIR / name
    fig.savefig(p, dpi=dpi, bbox_inches="tight", pad_inches=0.12, facecolor="white")
    plt.close(fig)
    print(f"  saved {name} ({p.stat().st_size // 1024} KB)")


def _collage(items: list[tuple[str, str]], out_name: str, cols=3, cell_w=460, cell_h=340):
    """Аккуратный коллаж реальных фотографий оборудования в рамках с подписями а), б), в)..."""
    rows = math.ceil(len(items) / cols)
    pad = 24
    cap_h = 56
    W = cols * cell_w + (cols + 1) * pad
    H = rows * (cell_h + cap_h) + (rows + 1) * pad
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Times New Roman.ttf", 21)
    except Exception:
        font = ImageFont.load_default()

    for idx, (fname, label) in enumerate(items):
        r, c = divmod(idx, cols)
        # Центрируем неполную последнюю строку
        in_row = min(cols, len(items) - r * cols)
        row_offset = (cols - in_row) * (cell_w + pad) // 2
        x0 = pad + c * (cell_w + pad) + row_offset
        y0 = pad + r * (cell_h + cap_h + pad)
        draw.rectangle([x0, y0, x0 + cell_w, y0 + cell_h], outline=(160, 160, 160), width=2, fill=(255, 255, 255))
        fp = PHOTO_DIR / fname
        if fp.exists():
            im = Image.open(fp).convert("RGB")
            inner_w, inner_h = cell_w - 36, cell_h - 36
            im.thumbnail((inner_w, inner_h), Image.Resampling.LANCZOS)
            # Если картинка узкая (коммутатор 340x69), аккуратно увеличим без потери резкости
            scale = min(inner_w / im.width, inner_h / im.height)
            if scale > 1.05:
                scale = min(scale, 2.2)
                im = im.resize((int(im.width * scale), int(im.height * scale)), Image.Resampling.LANCZOS)
            px = x0 + (cell_w - im.width) // 2
            py = y0 + (cell_h - im.height) // 2
            canvas.paste(im, (px, py))
        # Подпись под рамкой (2 строки при наличии \n)
        lines = label.split("\n")
        for li, ln in enumerate(lines):
            tw = draw.textlength(ln, font=font)
            draw.text((x0 + (cell_w - tw) / 2, y0 + cell_h + 7 + li * 24), ln, fill=(20, 20, 20), font=font)

    p = IMG_DIR / out_name
    canvas.save(p, quality=95)
    print(f"  saved {out_name} ({p.stat().st_size // 1024} KB)")


def _box(ax, x, y, w, h, text, fc="white", ec=C_BORDER, lw=1.0, fs=8.5, bold=False, tc="#111111", radius=0.0):
    if radius > 0:
        patch = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
                               facecolor=fc, edgecolor=ec, linewidth=lw)
    else:
        patch = Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=lw)
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", color=tc)


# ------------------------------------------------------------------ 1.1: Кадр 802.1Q
def fig_1_1_vlan_frame():
    fig, ax = plt.subplots(figsize=(9.2, 2.7))
    ax.set_xlim(0, 100); ax.set_ylim(0, 30); ax.axis("off")

    # Верх: обычный кадр Ethernet II
    ax.text(1, 26.8, "а) Стандартный кадр Ethernet II (до 1518 байт)", fontsize=8.8, fontweight="bold")
    fields_std = [("Преамбула\n+ SFD\n8 Б", 11, C_LGRAY), ("MAC\nназнач.\n6 Б", 10, C_LBLUE),
                  ("MAC\nисточн.\n6 Б", 10, C_LBLUE), ("EtherType\n2 Б", 9, C_LAMBER),
                  ("Полезная нагрузка (Payload)\n46–1500 Б", 42, "#F8F9FA"), ("FCS\n4 Б", 8, C_LGRAY)]
    x = 2
    for lbl, w, fc in fields_std:
        _box(ax, x, 19.0, w, 6.2, lbl, fc=fc, fs=7.5)
        x += w

    # Низ: кадр с тегом 802.1Q
    ax.text(1, 15.2, "б) Тегированный кадр IEEE 802.1Q (до 1522 байт)", fontsize=8.8, fontweight="bold")
    fields_q = [("Преамбула\n+ SFD\n8 Б", 11, C_LGRAY), ("MAC\nназнач.\n6 Б", 10, C_LBLUE),
                ("MAC\nисточн.\n6 Б", 10, C_LBLUE), ("Тег 802.1Q\n4 Б", 12, "#FDE0C2"),
                ("EtherType\n2 Б", 9, C_LAMBER), ("Полезная нагрузка\n46–1500 Б", 36, "#F8F9FA"),
                ("FCS\n4 Б", 8, C_LGRAY)]
    x = 2
    tag_x = 0
    for lbl, w, fc in fields_q:
        if "802.1Q" in lbl:
            tag_x = x
            _box(ax, x, 7.6, w, 6.2, lbl, fc=fc, ec=C_AMBER, lw=1.4, fs=7.5, bold=True)
        else:
            _box(ax, x, 7.6, w, 6.2, lbl, fc=fc, fs=7.5)
        x += w

    # Выноска структуры 4-байтового тега
    ax.plot([tag_x, 22], [7.6, 4.8], color=C_AMBER, lw=0.9, ls="--")
    ax.plot([tag_x + 12, 78], [7.6, 4.8], color=C_AMBER, lw=0.9, ls="--")
    _box(ax, 22, 0.8, 18, 4.0, "TPID = 0x8100 (16 бит)", fc="#FDE0C2", ec=C_AMBER, fs=7.4, bold=True)
    _box(ax, 40, 0.8, 11, 4.0, "PCP (3 бит)\nприоритет", fc=C_LAMBER, ec=C_AMBER, fs=7.0)
    _box(ax, 51, 0.8, 7, 4.0, "DEI\n(1 бит)", fc=C_LAMBER, ec=C_AMBER, fs=6.9)
    _box(ax, 58, 0.8, 20, 4.0, "VID (12 бит): 1–4094\nв проекте: 10, 20, 30, 40, 99", fc="#FCE8D0", ec=C_AMBER, fs=7.0, bold=True)

    _save(fig, "fig_1_1_vlan_frame.png")


# ------------------------------------------------------------------ 1.2, 1.4, 1.5: Коллажи фото
def fig_photos():
    _collage([
        ("hex_refresh_hi.jpg", "а) Маршрутизатор\nMikroTik hEX refresh (E50UG)"),
        ("sg2016p.jpg", "б) Коммутатор\nTP-Link TL-SG2016P (8×PoE+)"),
        ("eap613.jpg", "в) Точка доступа\nTP-Link EAP613 (Wi-Fi 6)"),
    ], "fig_1_2_active_equip.png", cols=3, cell_w=430, cell_h=300)

    _collage([
        ("pc_tgpc.jpg", "а) Системный блок\nTGPC Office 93037 I-X"),
        ("monitor_lg.jpg", "б) Монитор 23,8\" IPS\nLG 24U411A-B"),
        ("mk120.jpg", "в) Клавиатура и мышь\nLogitech MK120"),
    ], "fig_1_4_arm_equip.png", cols=3, cell_w=430, cell_h=300)

    _collage([
        ("ds223j.jpg", "а) Сетевое хранилище\nSynology DS223j"),
        ("ironwolf.jpg", "б) Накопитель RAID 1\nSeagate IronWolf 4 ТБ"),
        ("cp1100dn.jpg", "в) Цветной принтер\nPantum CP1100DN"),
        ("ut850eg.jpg", "г) ИБП здания 1\nCyberPower UT850EG"),
        ("ippon650.jpg", "д) ИБП здания 2\nIPPON Back Basic 650 Euro"),
    ], "fig_1_5_server_prn_ups.png", cols=3, cell_w=400, cell_h=270)


# ------------------------------------------------------------------ 1.3: Сравнение комплектов активного
def fig_1_3_kits_cost():
    kits = ["Минимальный\n(hEX refresh +\nDGS-1100 + EAP225)",
            "Оптимальный (выбран)\n(hEX refresh +\nTL-SG2016P + EAP613)",
            "Избыточный\n(RB5009 +\nTL-SG2016P + U6+)"]
    rt = np.array([488.0, 488.0, 1796.8])
    sw = np.array([618.0, 1124.0, 1124.0])
    ap = np.array([465.8, 606.8, 940.0])

    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    x = np.arange(len(kits))
    w = 0.52
    ax.bar(x, rt, w, label="Маршрутизаторы (2 шт.)", color=C_NAVY)
    ax.bar(x, sw, w, bottom=rt, label="Коммутаторы (2 шт.)", color=C_BLUE)
    ax.bar(x, ap, w, bottom=rt + sw, label="Точки доступа (2 шт.)", color=C_TEAL)

    totals = rt + sw + ap
    notes = ["1 571,80 BYN\n(нет CLI, нет PoE)", "2 218,80 BYN\n(CLI, PoE+, Wi-Fi 6)", "3 860,80 BYN\n(переплата +74 %)"]
    for i, (t, nt) in enumerate(zip(totals, notes)):
        ax.text(i, t + 90, nt, ha="center", va="bottom", fontsize=8.3,
                fontweight="bold" if i == 1 else "normal")

    ax.set_xticks(x); ax.set_xticklabels(kits, fontsize=8.5)
    ax.set_ylabel("Стоимость, BYN", fontsize=9)
    ax.set_ylim(0, 4650)
    ax.grid(axis="y", ls="--", alpha=0.45)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", fontsize=8.3, frameon=True)
    _save(fig, "fig_1_3_kits_cost.png")


# ------------------------------------------------------------------ 1.6: TCO принтеров за 3 года
def fig_1_6_print_cost():
    years = np.array([0, 1, 2, 3])
    # 2 принтера: закупка + годовые расходники (200 ч/б + 100 цв. стр./мес на принтер)
    pantum = 2 * 1370 + years * 2 * 688.8
    hp = 2 * 1033 + years * 2 * 2154.0
    epson = 2 * 1291 + years * 2 * 50.4

    fig, ax = plt.subplots(figsize=(7.4, 3.5))
    ax.plot(years, hp, marker="s", lw=2.0, color=C_RED, label="HP Color Laser 150nw (2 шт.)")
    ax.plot(years, pantum, marker="o", lw=2.3, color=C_NAVY, label="Pantum CP1100DN (2 шт., выбран)")
    ax.plot(years, epson, marker="^", lw=1.8, ls="--", color=C_TEAL, label="Epson EcoTank L6490 (струйный, СНПЧ)")

    for yr in (0, 3):
        ax.annotate(f"{hp[yr]:,.0f}".replace(",", " "), (yr, hp[yr]), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8, color=C_RED)
        ax.annotate(f"{pantum[yr]:,.0f}".replace(",", " "), (yr, pantum[yr]), textcoords="offset points", xytext=(0, -14 if yr == 0 else 7), ha="center", fontsize=8, fontweight="bold", color=C_NAVY)
        ax.annotate(f"{epson[yr]:,.0f}".replace(",", " "), (yr, epson[yr]), textcoords="offset points", xytext=(0, 7 if yr == 3 else -14), ha="center", fontsize=8, color=C_TEAL)

    ax.set_xticks(years); ax.set_xticklabels(["Покупка", "1 год", "2 года", "3 года"])
    ax.set_ylabel("Совокупные затраты, BYN")
    ax.set_ylim(0, 17500)
    ax.grid(ls="--", alpha=0.45)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", fontsize=8.2)
    _save(fig, "fig_1_6_print_cost.png")


# ------------------------------------------------------------------ 2.1: Зона Френеля и VPN
def fig_2_1_fresnel_vpn():
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.6, 4.2), gridspec_kw={"height_ratios": [1.15, 0.9]})
    # а) Радиомост 5 ГГц, 5 км, R1 = 8.3 м
    d = np.linspace(0, 5, 200)
    r1 = 8.3 * np.sqrt(4 * (d / 5) * (1 - d / 5))
    r60 = 0.6 * r1
    h_mast = 14.0
    ax1.fill_between(d, h_mast - r1, h_mast + r1, color=C_LBLUE, alpha=0.7, label="1-я зона Френеля (R₁ = 8,3 м)")
    ax1.fill_between(d, h_mast - r60, h_mast + r60, color="#B9D3EE", alpha=0.8, label="Обязательный просвет 60 % (≥ 5,0 м)")
    ax1.plot([0, 5], [h_mast, h_mast], color=C_NAVY, lw=1.2, ls="--", label="Линия прямой видимости (5 км)")
    # Земля и препятствия (деревья / застройка)
    ax1.fill_between(d, 0, 1.5, color="#D8D8D8")
    ax1.add_patch(Rectangle((1.45, 1.5), 0.72, 9.0, fc="#C97A7A", ec=C_RED, lw=0.9))
    ax1.text(1.81, 5.8, "Застройка /\nдеревья", ha="center", va="center", fontsize=6.8, color="white", fontweight="bold")
    # Мачты и здания
    ax1.add_patch(Rectangle((-0.25, 1.5), 0.35, 5, fc=C_GRAY, ec="black"))
    ax1.plot([0, 0], [6.5, h_mast], color="black", lw=2.2)
    ax1.add_patch(Rectangle((4.9, 1.5), 0.35, 5, fc=C_GRAY, ec="black"))
    ax1.plot([5, 5], [6.5, h_mast], color="black", lw=2.2)
    ax1.text(0.05, 15.8, "Зд. 1\n(мачта)", fontsize=7.5, ha="left")
    ax1.text(4.95, 15.8, "Зд. 2\n(мачта)", fontsize=7.5, ha="right")
    ax1.annotate("", xy=(2.5, h_mast - 8.3), xytext=(2.5, h_mast), arrowprops=dict(arrowstyle="<->", color=C_NAVY, lw=1.0))
    ax1.text(2.58, h_mast - 4.3, "8,3 м", fontsize=7.5, color=C_NAVY, fontweight="bold")
    ax1.set_xlim(-0.35, 5.35); ax1.set_ylim(0, 24)
    ax1.set_xlabel("Расстояние по трассе, км", fontsize=8.5); ax1.set_ylabel("Высота, м", fontsize=8.5)
    ax1.set_title("а) Радиомост 5 ГГц: требуется прямая видимость, мачты и регистрация РЭС в БелГИЭ", fontsize=8.8, fontweight="bold")
    ax1.legend(loc="upper center", ncol=3, fontsize=7.2, frameon=True)
    ax1.spines["top"].set_visible(False); ax1.spines["right"].set_visible(False)

    # б) GRE/IPsec поверх Internet (выбран)
    ax2.set_xlim(0, 100); ax2.set_ylim(0, 24); ax2.axis("off")
    ax2.text(50, 22.0, "б) Выбранный вариант: туннель GRE поверх IPsec IKEv2 через сеть Internet (0 BYN сверх тарифа)",
             ha="center", fontsize=8.8, fontweight="bold")
    _box(ax2, 3, 3.8, 16, 11.5, "Здание 1\n10.1.0.0/24\n2001:db8:1100::/56\n+ FS1 (NAS)", fc=C_LGREEN, ec=C_GREEN, fs=7.3)
    _box(ax2, 22, 5.5, 13, 8, "RT1\nhEX refresh\n203.0.113.2", fc=C_LBLUE, ec=C_NAVY, fs=7.2, bold=True)
    _box(ax2, 43, 3.8, 14, 9.5, "Internet\n(Белтелеком,\n1 GbE)", fc=C_LGRAY, ec=C_GRAY, fs=7.3, radius=2.5)
    _box(ax2, 65, 5.5, 13, 8, "RT2\nhEX refresh\n198.51.100.2", fc=C_LBLUE, ec=C_NAVY, fs=7.2, bold=True)
    _box(ax2, 81, 3.8, 16, 11.5, "Здание 2\n10.2.0.0/24\n2001:db8:2200::/56\n(7 ПК, 11 смартф.)", fc=C_LGREEN, ec=C_GREEN, fs=7.3)
    ax2.plot([19, 22], [9.5, 9.5], color="black", lw=1.4)
    ax2.plot([35, 43], [9.5, 9.5], color="black", lw=1.4)
    ax2.plot([57, 65], [9.5, 9.5], color="black", lw=1.4)
    ax2.plot([78, 81], [9.5, 9.5], color="black", lw=1.4)
    # Труба туннеля над облаком Internet
    ax2.add_patch(FancyBboxPatch((34.5, 15.2), 31, 4.6, boxstyle="round,pad=0,rounding_size=1.2",
                                 fc="#E6F4EA", ec=C_GREEN, lw=1.4, ls="--"))
    ax2.text(50, 17.5, "gre-nio: AES-256-GCM (IPsec IKEv2)\n172.16.0.1/30 ↔ .2/30 | fd00:4e49:4f::/64",
             ha="center", va="center", fontsize=6.7, color=C_GREEN, fontweight="bold")
    ax2.plot([28.5, 28.5, 34.5], [13.5, 17.5, 17.5], color=C_GREEN, lw=1.2, ls="--")
    ax2.plot([71.5, 71.5, 65.5], [13.5, 17.5, 17.5], color=C_GREEN, lw=1.2, ls="--")
    fig.tight_layout(h_pad=1.0)
    _save(fig, "fig_2_1_fresnel_vpn.png")


# ------------------------------------------------------------------ 3.1: Карта VLSM
def fig_3_1_vlsm_map():
    fig, ax = plt.subplots(figsize=(9.0, 2.9))
    ax.set_xlim(0, 256); ax.set_ylim(0, 24); ax.axis("off")

    b1_blocks = [
        (0, 32, "V20 WIFI\n.0/27 (32)", C_LAMBER, C_AMBER),
        (32, 16, "V10\n.32/28", C_LBLUE, C_NAVY),
        (48, 8, "V99\n/29", C_LRED, C_RED),
        (56, 8, "V30\n/29", C_LTEAL, C_TEAL),
        (64, 8, "V40\n/29", C_LGREEN, C_GREEN),
        (72, 184, "Свободный резерв: 10.1.0.72 – 10.1.0.255 (184 адреса, 71,9 %)", C_LGRAY, C_GRAY),
    ]
    b2_blocks = [
        (0, 32, "V20 WIFI\n.0/27 (32)", C_LAMBER, C_AMBER),
        (32, 16, "V10\n.32/28", C_LBLUE, C_NAVY),
        (48, 8, "V99\n/29", C_LRED, C_RED),
        (56, 8, "V30\n/29", C_LTEAL, C_TEAL),
        (64, 192, "Свободный резерв: 10.2.0.64 – 10.2.0.255 (192 адреса, 75,0 %)", C_LGRAY, C_GRAY),
    ]

    for y0, title, blocks in [(13.5, "Здание 1: блок 10.1.0.0/24 (256 адресов, занято 72 — 28,1 %)", b1_blocks),
                              (3.0, "Здание 2: блок 10.2.0.0/24 (256 адресов, занято 64 — 25,0 %)", b2_blocks)]:
        ax.text(0, y0 + 6.8, title, fontsize=8.8, fontweight="bold")
        for s, ln, lbl, fc, ec in blocks:
            fs = 6.2 if ln == 8 else (7.0 if ln <= 32 else 8.0)
            _box(ax, s, y0, ln, 5.8, lbl, fc=fc, ec=ec, lw=1.0, fs=fs, bold=(ln <= 32))
            ax.text(s, y0 - 1.3, f".{s}", ha="center", fontsize=6.4, color=C_GRAY)
        ax.text(256, y0 - 1.3, ".255", ha="center", fontsize=6.4, color=C_GRAY)

    _save(fig, "fig_3_1_vlsm_map.png")


# ------------------------------------------------------------------ 3.2: VLAN router-on-a-stick
def fig_3_2_vlan_roas():
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    ax.set_xlim(0, 100); ax.set_ylim(0, 38); ax.axis("off")

    _box(ax, 33, 27, 34, 8.5, "Маршрутизатор RT1 (hEX refresh)\nПодинтерфейсы VLAN на ether2:\nvlan10 (.33) | vlan20 (.1) | vlan30 (.57)\nvlan40 (.65) | vlan99 (.49) + Firewall",
         fc=C_LBLUE, ec=C_NAVY, lw=1.3, fs=7.2, bold=True, radius=1.0)
    _box(ax, 35, 14.5, 30, 6.0, "Коммутатор SW1 (TL-SG2016P)\n802.1Q VLAN filtering | MGMT: .50",
         fc="#EDF2F7", ec=C_NAVY, lw=1.2, fs=7.4, bold=True, radius=0.8)

    # Trunk с разноцветными нитями VLAN
    colors_v = [(C_NAVY, "10"), (C_AMBER, "20"), (C_TEAL, "30"), (C_GREEN, "40"), (C_RED, "99")]
    for idx, (col, vid) in enumerate(colors_v):
        xx = 45 + idx * 2.5
        ax.plot([xx, xx], [20.5, 27], color=col, lw=1.8)
    ax.text(59, 23.7, "Trunk IEEE 802.1Q\nether2 ↔ G16\n(теги VLAN 10, 20, 30, 40, 99)", fontsize=7.1, va="center")

    # 5 сегментов внизу
    segs = [
        (3, 17, "VLAN 10 (PC)\nG2–G6 (access)\nPC1–PC5", C_LBLUE, C_NAVY),
        (22, 18, "VLAN 20 (WIFI)\nG1 (trunk, PoE+)\nAP1 → 11 смартф.", C_LAMBER, C_AMBER),
        (42, 16, "VLAN 30 (PRINT)\nG7 (access)\nПринтер PR1", C_LTEAL, C_TEAL),
        (60, 17, "VLAN 40 (SRV)\nG8 (access)\nNAS FS1 (зд. 1)", C_LGREEN, C_GREEN),
        (79, 18, "VLAN 99 (MGMT)\nSW1, AP1, RT1\nуправление", C_LRED, C_RED),
    ]
    for i, (x, w, txt, fc, ec) in enumerate(segs):
        _box(ax, x, 2.5, w, 7.8, txt, fc=fc, ec=ec, lw=1.1, fs=6.9, radius=0.8)
        sx = 39 + i * 5.5
        ax.plot([sx, sx, x + w / 2, x + w / 2], [14.5, 12.2, 12.2, 10.3], color=ec, lw=1.4)

    ax.text(50, 0.6, "Примечание: в здании 2 (RT2 + SW2) схема аналогична, без VLAN 40 (SRV); доступ к FS1 идёт через туннель gre-nio.",
            ha="center", fontsize=6.9, color=C_GRAY, style="italic")
    _save(fig, "fig_3_2_vlan_roas.png")


# ------------------------------------------------------------------ 3.3: Инкапсуляция GRE over IPsec + MTU
def fig_3_3_gre_ipsec():
    fig, ax = plt.subplots(figsize=(9.0, 2.7))
    ax.set_xlim(0, 100); ax.set_ylim(0, 26); ax.axis("off")

    ax.text(2, 22.8, "Инкапсуляция пакета в туннеле GRE поверх IPsec (транспортный режим, AES-256-GCM)",
            fontsize=8.8, fontweight="bold")
    parts = [
        ("Внешн.\nIPv4\n20 Б", 10, C_LGRAY, C_GRAY),
        ("ESP\nHeader\n8 Б", 8, C_LRED, C_RED),
        ("ESP IV\n(GCM)\n8 Б", 8, C_LRED, C_RED),
        ("GRE\n4 Б", 6, C_LAMBER, C_AMBER),
        ("Внутр. IP\n(v4: 20 Б /\nv6: 40 Б)", 13, C_LBLUE, C_NAVY),
        ("Полезная нагрузка (TCP/SMB и др.)\nMSS ≤ 1360 Б (IPv4) / 1340 Б (IPv6)", 34, C_LGREEN, C_GREEN),
        ("ESP Pad\n+ Tail\n2–18 Б", 8, C_LRED, C_RED),
        ("ESP ICV\n(GCM)\n16 Б", 9, C_LRED, C_RED),
    ]
    x = 2
    for lbl, w, fc, ec in parts:
        _box(ax, x, 11.5, w, 8.2, lbl, fc=fc, ec=ec, lw=1.0, fs=6.7, bold=("GRE" in lbl or "ESP" in lbl))
        x += w

    # Скобки шифрования и аутентификации
    ax.annotate("", xy=(20, 9.2), xytext=(89, 9.2), arrowprops=dict(arrowstyle="<->", color=C_RED, lw=1.2))
    ax.text(54.5, 7.1, "Зашифровано (AES-256-GCM)", ha="center", fontsize=7.4, color=C_RED, fontweight="bold")

    ax.annotate("", xy=(12, 4.6), xytext=(98, 4.6), arrowprops=dict(arrowstyle="<->", color=C_NAVY, lw=1.2))
    ax.text(55, 2.5, "Аутентифицировано ESP (итого накладных расходов ≈ 66–82 Б → MTU интерфейса gre-nio = 1400 Б < 1500 Б)",
            ha="center", fontsize=7.3, color=C_NAVY)
    _save(fig, "fig_3_3_gre_ipsec.png")


# ------------------------------------------------------------------ 3.4: Потоки firewall
def fig_3_4_firewall():
    fig, ax = plt.subplots(figsize=(8.8, 3.8))
    ax.set_xlim(0, 100); ax.set_ylim(0, 38); ax.axis("off")

    _box(ax, 3, 25, 21, 9, "VLAN 10 (PC)\nPC1–PC5 (зд. 1)\nPC6–PC12 (зд. 2)", fc=C_LBLUE, ec=C_NAVY, fs=7.5, bold=True, radius=1)
    _box(ax, 3, 13, 21, 8, "VLAN 20 (WIFI)\n22 личных смартфона\n(изоляция клиентов)", fc=C_LAMBER, ec=C_AMBER, fs=7.3, bold=True, radius=1)
    _box(ax, 3, 2.5, 21, 7, "ПК администратора\nPC1 (10.1.0.34)\nв VLAN 10", fc="#E8EAF6", ec="#3949AB", fs=7.2, bold=True, radius=1)

    _box(ax, 40, 4, 17, 30, "Межсетевой\nэкран\nRT1 / RT2\n\nstateful\nIPv4 + IPv6\n\nПолитика\nпо умолчанию:\nDROP ALL",
         fc="#F4F6F9", ec=C_NAVY, lw=1.5, fs=7.4, bold=True, radius=1.2)

    _box(ax, 74, 27, 23, 8, "Internet (WAN)\nTCP/80 (HTTP) — ДА\nTCP/443 (HTTPS) — НЕТ", fc=C_LGRAY, ec=C_GRAY, fs=7.1, bold=True, radius=1)
    _box(ax, 74, 18.5, 23, 6.2, "VLAN 40 (FS1 NAS)\nSMB TCP/445 (оба зд.)", fc=C_LGREEN, ec=C_GREEN, fs=7.1, bold=True, radius=1)
    _box(ax, 74, 10.5, 23, 6.0, "VLAN 30 (PR1 / PR2)\nTCP 9100, 631, 515", fc=C_LTEAL, ec=C_TEAL, fs=7.1, bold=True, radius=1)
    _box(ax, 74, 2.5, 23, 6.0, "VLAN 99 (MGMT)\nSSH 22, WinBox, HTTPS", fc=C_LRED, ec=C_RED, fs=7.1, bold=True, radius=1)

    def arr(p1, p2, col, txt="", ls="-", dy=1.2):
        ax.annotate("", xy=p2, xytext=p1, arrowprops=dict(arrowstyle="->", color=col, lw=1.4, ls=ls))
        if txt:
            ax.text((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2 + dy, txt, ha="center", va="center",
                    fontsize=6.4, color=col, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))

    # Левые входы в firewall
    arr((24, 29.5), (40, 29.5), C_NAVY, "весь трафик")
    arr((24, 17.0), (40, 17.0), C_AMBER, "только HTTP/DNS")
    arr((24, 6.0), (40, 6.0), "#3949AB", "адм. доступ")

    # Правые выходы
    arr((57, 32.2), (74, 32.2), C_GREEN, "TCP/80 (V10, V20)", dy=1.4)
    arr((57, 28.8), (74, 28.8), C_RED, "443 и пр. → DROP", ls="--", dy=-1.4)
    arr((57, 21.6), (74, 21.6), C_GREEN, "V10 → 445 (V20: DROP)", dy=1.3)
    arr((57, 13.5), (74, 13.5), C_TEAL, "V10 свой → печать", dy=1.3)
    arr((57, 5.5), (74, 5.5), "#3949AB, ".strip(", "), "только PC1 (10.1.0.34)", dy=1.3)

    _save(fig, "fig_3_4_firewall.png")


# ------------------------------------------------------------------ 4.1: Шкафы ШТ1 и ШТ2
def fig_4_1_racks():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.8, 4.1))
    specs = [
        (ax1, "Шкаф ШТ1 — Здание 1 (9U, 550×450×500 мм)", 9, [
            (1, 1, "1U: Патч-панель 24×RJ-45 (X1)", C_LGRAY),
            (2, 1, "2U: Органайзер ЦМО ГКО-1-9", "#E2E8F0"),
            (3, 1, "3U: Коммутатор TL-SG2016P (SW1)", C_LBLUE),
            (4, 1, "4U: Полка + MikroTik hEX refresh (RT1)", "#CCE0F5"),
            (5, 4, "5–8U: Полка + NAS Synology DS223j\n(FS1, высота 166 мм ≈ 3,7U)", C_LGREEN),
            (9, 1, "9U: Блок розеток PDU-19H807", C_LAMBER),
        ], "Под шкафом на полу:\nUPS1 CyberPower UT850EG (USB к FS1)"),
        (ax2, "Шкаф ШТ2 — Здание 2 (6U, 550×450×370 мм)", 6, [
            (1, 1, "1U: Патч-панель 24×RJ-45 (X2)", C_LGRAY),
            (2, 1, "2U: Органайзер ЦМО ГКО-1-9", "#E2E8F0"),
            (3, 1, "3U: Коммутатор TL-SG2016P (SW2)", C_LBLUE),
            (4, 1, "4U: Полка + MikroTik hEX refresh (RT2)", "#CCE0F5"),
            (5, 1, "5U: Блок розеток PDU-19H807", C_LAMBER),
            (6, 1, "6U: Свободный резерв (1U)", "white"),
        ], "Под шкафом на полу:\nUPS2 IPPON Back Basic 650 Euro"),
    ]
    for ax, title, total_u, units, ups_txt in specs:
        ax.set_xlim(0, 10); ax.set_ylim(-2.6, 10.2); ax.axis("off")
        ax.text(5, 9.6, title, ha="center", fontsize=8.4, fontweight="bold")
        top = 9.0
        # Корпус шкафа
        ax.add_patch(Rectangle((1.0, top - total_u * 0.95 - 0.25), 8.0, total_u * 0.95 + 0.5,
                               fc="#F8F9FA", ec=C_BORDER, lw=1.6))
        for start_u, span, lbl, fc in units:
            y_bot = top - (start_u - 1 + span) * 0.95
            h = span * 0.95 - 0.08
            _box(ax, 1.5, y_bot + 0.04, 7.0, h, lbl, fc=fc, ec=C_NAVY, lw=0.9, fs=7.3,
                 bold=("SW" in lbl or "RT" in lbl or "FS1" in lbl))
            for k in range(span):
                ax.text(1.25, top - (start_u - 1 + k + 0.5) * 0.95, str(start_u + k),
                        ha="center", va="center", fontsize=6.5, color=C_GRAY)
        # ИБП под шкафом
        uy = top - total_u * 0.95 - 2.0
        _box(ax, 2.2, uy, 5.6, 1.25, ups_txt, fc=C_LRED, ec=C_RED, lw=1.0, fs=6.9)
    fig.tight_layout()
    _save(fig, "fig_4_1_racks.png")


# ------------------------------------------------------------------ 4.2: Разводка T568B
def fig_4_2_t568b():
    fig, ax = plt.subplots(figsize=(8.0, 2.9))
    ax.set_xlim(0, 100); ax.set_ylim(0, 28); ax.axis("off")

    pins = [
        (1, "Б-Ор", "#F39C12", True, "Пара 2 (TX+/BI_DA+)"),
        (2, "Ор", "#E67E22", False, "Пара 2 (TX−/BI_DA−)"),
        (3, "Б-Зел", "#27AE60", True, "Пара 3 (RX+/BI_DB+)"),
        (4, "Син", "#2980B9", False, "Пара 1 (BI_DC+)"),
        (5, "Б-Син", "#3498DB", True, "Пара 1 (BI_DC−)"),
        (6, "Зел", "#1E8449", False, "Пара 3 (RX−/BI_DB−)"),
        (7, "Б-Кор", "#8D6E63", True, "Пара 4 (BI_DD+)"),
        (8, "Кор", "#5D4037", False, "Пара 4 (BI_DD−)"),
    ]
    # Коннектор RJ-45 сверху
    ax.add_patch(FancyBboxPatch((12, 14), 76, 10, boxstyle="round,pad=0,rounding_size=1.2",
                                fc="#F1F5F9", ec=C_BORDER, lw=1.3))
    ax.text(50, 25.5, "Разъём 8P8C (RJ-45), вид на контакты (защёлка снизу) — схема T568B",
            ha="center", fontsize=8.8, fontweight="bold")
    for idx, (num, cname, col, striped, role) in enumerate(pins):
        x = 16 + idx * 8.8
        # Позолоченный контакт
        ax.add_patch(Rectangle((x, 20.5), 5.4, 3.3, fc="#E5B84B", ec="#8A6D1B", lw=0.7))
        ax.text(x + 2.7, 22.15, str(num), ha="center", va="center", fontsize=8.0, fontweight="bold")
        # Жила
        ax.add_patch(Rectangle((x + 0.8, 5.5), 3.8, 15.0, fc="white" if striped else col, ec=col, lw=1.2))
        if striped:
            for yy in np.arange(6.0, 20.0, 2.2):
                ax.add_patch(Rectangle((x + 0.8, yy), 3.8, 1.0, fc=col, ec="none"))
        ax.text(x + 2.7, 3.8, cname, ha="center", va="center", fontsize=7.0, fontweight="bold")
        ax.text(x + 2.7, 1.5, f"П{role[5]}", ha="center", va="center", fontsize=6.5, color=C_GRAY)

    ax.text(50, 12.2, "Все 4 пары используются в 1000BASE-T (PAM-5) и PoE+ (IEEE 802.3at)",
            ha="center", fontsize=7.2, bbox=dict(fc="white", ec=C_GRAY, pad=2))
    _save(fig, "fig_4_2_t568b.png")


# ------------------------------------------------------------------ 4.3: Сечение короба 40×25
def fig_4_3_duct_fill():
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.set_xlim(-6, 48); ax.set_ylim(-5, 31); ax.set_aspect("equal"); ax.axis("off")

    W, H, t = 40.0, 25.0, 1.2
    # Наружный контур короба
    ax.add_patch(Rectangle((0, 0), W, H, fc="#E5E7EB", ec=C_BORDER, lw=1.4))
    # Внутреннее пространство
    ax.add_patch(Rectangle((t, t), W - 2 * t, H - t - 0.6, fc="white", ec=C_BORDER, lw=0.8))
    # Крышка сверху
    ax.plot([0, W], [H - 0.6, H - 0.6], color=C_BORDER, lw=0.7)

    # 11 кабелей Ø 5,2 мм (r = 2,6 мм) на дне короба (нижний ряд 7 шт., верхний 4 шт.)
    r = 2.6
    centers = [(t + 3.0 + i * 5.28, t + r + 0.2) for i in range(7)] + \
              [(t + 5.6 + i * 5.28, t + r + 0.2 + r * 1.78) for i in range(4)]
    for i, (cx, cy) in enumerate(centers, 1):
        ax.add_patch(Circle((cx, cy), r, fc=C_LBLUE, ec=C_NAVY, lw=1.0))
        ax.text(cx, cy, str(i), ha="center", va="center", fontsize=6.2, fontweight="bold", color=C_NAVY)

    # Уровень 40 % заполнения
    y40 = t + (H - t - 0.6) * 0.40
    ax.plot([t, W - t], [y40, y40], color=C_RED, lw=1.0, ls="--")
    ax.text(W - t - 0.5, y40 + 0.9, "Предел 40 %", ha="right", fontsize=7.0, color=C_RED)

    # Размеры
    ax.annotate("", xy=(0, -2.5), xytext=(W, -2.5), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(W / 2, -4.2, "40 мм (внутр. 37,6 мм)", ha="center", fontsize=7.5)
    ax.annotate("", xy=(-2.5, 0), xytext=(-2.5, H), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(-4.3, H / 2, "25 мм", ha="center", va="center", rotation=90, fontsize=7.5)

    ax.text(W / 2, H + 2.6, "11 кабелей U/UTP Cat.5e (Ø 5,2 мм): Sкаб = 234 мм², Sвн = 895 мм² → 26,1 %",
            ha="center", fontsize=7.7, fontweight="bold")
    _save(fig, "fig_4_3_duct_fill.png")


# ------------------------------------------------------------------ 4.4: Тепловая карта Wi-Fi 5 ГГц
def _seg_intersect(ax, ay, bx, by, cx, cy, dx, dy):
    def ccw(px, py, qx, qy, rx, ry):
        return (ry - py) * (qx - px) > (qy - py) * (rx - px)
    return (ccw(ax, ay, cx, cy, dx, dy) != ccw(bx, by, cx, cy, dx, dy) and
            ccw(ax, ay, bx, by, cx, cy) != ccw(ax, ay, bx, by, dx, dy))


def fig_4_4_wifi_heatmap():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 3.8), gridspec_kw={"width_ratios": [10, 12]})
    f_mhz = 5180.0
    eirp = 23.0  # 18 дБм + 5 дБи = 23 дБм
    body_loss = 3.0
    wall_loss = 6.0
    dh = D.CEILING_H - 1.2

    im_ref = None
    for ax, bnum in ((ax1, 1), (ax2, 2)):
        b = D.BUILDINGS[bnum]
        W, H = b.size
        apx, apy = b.ap
        xs = np.linspace(0.05, W - 0.05, 110)
        ys = np.linspace(0.05, H - 0.05, int(110 * H / W))
        XX, YY = np.meshgrid(xs, ys)
        ZZ = np.zeros_like(XX)
        for iy in range(YY.shape[0]):
            for ix in range(XX.shape[1]):
                px, py = XX[iy, ix], YY[iy, ix]
                dist = math.sqrt((px - apx) ** 2 + (py - apy) ** 2 + dh ** 2)
                fspl = 20 * math.log10(dist) + 20 * math.log10(f_mhz) - 27.55
                nw = sum(1 for (w1, w2) in b.partitions
                         if _seg_intersect(apx, apy, px, py, w1[0], w1[1], w2[0], w2[1]))
                ZZ[iy, ix] = eirp - (fspl + nw * wall_loss + body_loss)

        im_ref = ax.imshow(ZZ, extent=[0, W, H, 0], vmin=-70, vmax=-28, cmap="RdYlGn", aspect="equal")
        cs = ax.contour(XX, YY, ZZ, levels=[-60, -55, -50, -45, -40], colors="black", linewidths=0.55, alpha=0.65)
        ax.clabel(cs, fmt="%d", fontsize=6.5)

        # Стены и перегородки
        ax.add_patch(Rectangle((0, 0), W, H, fc="none", ec="black", lw=2.0))
        for (p1, p2) in b.partitions:
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="black", lw=1.6)

        # Точка доступа и контрольная точка
        ax.plot(apx, apy, "o", ms=8, mfc="white", mec="black", mew=1.8)
        ax.text(apx, apy + 0.55, f"AP{bnum}", ha="center", va="top", fontsize=7.5, fontweight="bold",
                bbox=dict(fc="white", ec="none", alpha=0.75, pad=0.8))

        wp = D.WIFI_CALC[bnum]["point"]
        prx_w = D.wifi_calc()[bnum]["prx"]
        ax.plot(wp[0], wp[1], "x", ms=8, color=C_NAVY, mew=2.0)
        ax.text(wp[0] - 0.25, wp[1] + 0.35, f"{prx_w:.1f} дБм".replace(".", ","),
                ha="right", va="top", fontsize=6.8, fontweight="bold", color=C_NAVY, zorder=12,
                bbox=dict(fc="white", ec=C_NAVY, alpha=0.95, pad=1.2))

        # Подписи помещений
        for rm in b.rooms:
            x0, y0, x1, y1 = rm.rect
            short = rm.name.replace("Служебное помещение (серверная)", "Серв.").replace("Служебное помещение", "Служ.").replace("Кабинет директора", "Каб. дир.")
            rx, ry = (x0 + x1) / 2, (y0 + y1) / 2 - (0.9 if rm.key == "lab" else 0)
            if rm.key == "hall":
                rx, ry = x0 + 1.0, y0 + 1.15
            ax.text(rx, ry, short, ha="center", va="center", fontsize=6.8, color="#111111", zorder=11,
                    bbox=dict(fc="white", ec="none", alpha=0.65, pad=0.6))

        ax.set_title(f"Здание {bnum} ({W:.0f}×{H:.0f} м), худшая точка: {prx_w:.1f} дБм".replace(".", ","),
                     fontsize=8.5, fontweight="bold")
        ax.set_xlabel("x, м", fontsize=8); ax.set_ylabel("y, м", fontsize=8)

    cbar = fig.colorbar(im_ref, ax=[ax1, ax2], fraction=0.025, pad=0.03)
    cbar.set_label("Уровень сигнала Prx, дБм (порог −67 дБм)", fontsize=8)
    _save(fig, "fig_4_4_wifi_heatmap.png")


# ------------------------------------------------------------------ 4.5: Структура сметы
def fig_4_5_budget():
    by_g, total = D.bom_totals()
    # Разделим оконечное на АРМ, принтеры, NAS+диски для наглядности (без ОС – как в типовых КП)
    items = [
        ("АРМ (12 ПК + мон. + кл./м.)", 12 * (1317.99 + 277.70 + 68.49), C_NAVY),
        ("Принтеры (2 шт.)", 2 * 1370.00, C_BLUE),
        ("Активное сетевое (RT/SW/AP)", by_g[D.GROUPS[0]], C_GREEN),
        ("Файловый сервер + 2 HDD", 757.00 + 2 * 730.18, C_TEAL),
        ("Кабель, короба, шкафы, СКС", by_g[D.GROUPS[3]] + by_g[D.GROUPS[4]], C_AMBER),
        ("Электропитание (ИБП + PDU)", by_g[D.GROUPS[2]], C_RED),
    ]
    labels = [x[0] for x in items][::-1]
    vals = [x[1] for x in items][::-1]
    cols = [x[2] for x in items][::-1]

    fig, ax = plt.subplots(figsize=(8.2, 3.3))
    bars = ax.barh(labels, vals, color=cols, height=0.60)
    for bar, v in zip(bars, vals):
        pct = v / total * 100
        ax.text(v + 300, bar.get_y() + bar.get_height() / 2,
                f"{v:,.2f} BYN ({pct:.1f} %)".replace(",", " ").replace(".", ","),
                va="center", fontsize=8.0)
    ax.set_xlim(0, 26800)
    ax.set_xlabel(
        f"Стоимость, BYN (итого {total:,.2f} BYN без учёта ОС)".replace(",", " ").replace(".", ","),
        fontsize=8.5,
    )
    ax.grid(axis="x", ls="--", alpha=0.45)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    _save(fig, "fig_4_5_budget.png")


def main():
    print("Generating figures...")
    fig_1_1_vlan_frame()
    fig_photos()
    fig_1_3_kits_cost()
    fig_1_6_print_cost()
    fig_2_1_fresnel_vpn()
    fig_3_1_vlsm_map()
    fig_3_2_vlan_roas()
    fig_3_3_gre_ipsec()
    fig_3_4_firewall()
    fig_4_1_racks()
    fig_4_2_t568b()
    fig_4_3_duct_fill()
    fig_4_4_wifi_heatmap()
    fig_4_5_budget()
    print("All 16 figures generated!")


if __name__ == "__main__":
    main()
