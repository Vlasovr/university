"""Генерация составных иллюстраций и графиков (300 DPI) для отчётов ЛР № 5, ЛР № 6 и презентации."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

JR = Path("/Users/roman/Documents/university/Универ/5 курс/ЖРЦПО")
SHOTS = JR / "screenshots"
FIGS = JR / "tools" / "generated_figures"
FIGS.mkdir(parents=True, exist_ok=True)


def _load_font(size: int):
    for candidate in (
        "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
        "/Library/Fonts/Times New Roman.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def make_plate(items: list[tuple[str, str]], out_name: str, target_h: int = 1100, gap: int = 60, pad: int = 44):
    """Собирает 2- или 3-панельную иллюстрацию с аккуратными рамками и подписями а), б), в)."""
    font = _load_font(38)
    resized = []
    for fname, caption in items:
        im = Image.open(SHOTS / fname).convert("RGB")
        scale = target_h / im.height
        new_w = int(round(im.width * scale))
        im_r = im.resize((new_w, target_h), Image.Resampling.LANCZOS)
        resized.append((im_r, caption))

    total_w = pad * 2 + sum(im.width for im, _ in resized) + gap * (len(resized) - 1)
    caption_h = 84
    total_h = pad * 2 + target_h + caption_h

    canvas = Image.new("RGB", (total_w, total_h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    x = pad
    for im_r, caption in resized:
        # Thin neutral border around each screenshot
        draw.rectangle([x - 2, pad - 2, x + im_r.width + 1, pad + im_r.height + 1], outline=(80, 80, 80), width=2)
        canvas.paste(im_r, (x, pad))
        bbox = draw.textbbox((0, 0), caption, font=font)
        tw = bbox[2] - bbox[0]
        tx = x + (im_r.width - tw) // 2
        ty = pad + target_h + 22
        draw.text((tx, ty), caption, fill=(0, 0, 0), font=font)
        x += im_r.width + gap

    out_path = FIGS / out_name
    canvas.save(out_path, dpi=(300, 300))
    print(f"Saved {out_path.name}: {canvas.size}")


def make_test_charts():
    plt.rcParams["font.family"] = "Times New Roman"
    plt.rcParams["font.size"] = 11
    plt.rcParams["axes.edgecolor"] = "#222222"
    plt.rcParams["axes.linewidth"] = 0.8

    # Chart 1: Suite outcomes (Pass / Fail / Blocked) across 7 manual/E2E suites
    suites = [
        "Smoke (6)",
        "Functional FR (55)",
        "Use Case E2E (6)",
        "Non-Functional (24)",
        "Regression (5)",
        "Edge & Resil. (22)",
        "UX / UI (10)",
    ]
    passed = np.array([5, 34, 4, 16, 3, 11, 5])
    failed = np.array([0, 3, 0, 1, 0, 1, 3])
    blocked = np.array([1, 18, 2, 7, 2, 10, 2])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4), dpi=300)
    y = np.arange(len(suites))
    h = 0.62

    ax1.barh(y, passed, height=h, color="#2B6CB0", edgecolor="#1A365D", linewidth=0.6, label="Pass (78)")
    ax1.barh(y, failed, left=passed, height=h, color="#C53030", edgecolor="#742A2A", linewidth=0.6, label="Fail (8)")
    ax1.barh(y, blocked, left=passed + failed, height=h, color="#CBD5E0", edgecolor="#4A5568", linewidth=0.6, hatch="///", label="Blocked (42)")

    ax1.set_yticks(y)
    ax1.set_yticklabels(suites)
    ax1.invert_yaxis()
    ax1.set_xlabel("Количество тест-кейсов")
    ax1.set_title("а) Итоги прогона каталога (128 кейсов)")
    ax1.set_xlim(0, 62)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    ax1.legend(loc="lower right", frameon=True, fontsize=9.5)
    for idx in range(len(suites)):
        tot = passed[idx] + failed[idx] + blocked[idx]
        ax1.text(tot + 0.8, y[idx], f"{passed[idx]}/{failed[idx]}/{blocked[idx]}", va="center", fontsize=9)

    # Chart 2: Performance PR-001..PR-004 (SLA vs Measured, log scale)
    metrics = ["PR-001\n(переходы, p95)", "PR-002\n(открытие, p90)", "PR-003\n(индикатор)", "PR-004\n(preflight)"]
    sla = np.array([200.0, 1000.0, 150.0, 100.0])
    measured = np.array([1.44, 0.15, 0.09, 3.97])

    x = np.arange(len(metrics))
    w = 0.36
    b1 = ax2.bar(x - w / 2, sla, width=w, color="#CBD5E0", edgecolor="#2D3748", linewidth=0.7, label="Допуск SRS (SLA), мс")
    b2 = ax2.bar(x + w / 2, measured, width=w, color="#2B6CB0", edgecolor="#1A365D", linewidth=0.7, label="Факт (iPhone 17 Pro), мс")

    ax2.set_yscale("log")
    ax2.set_ylim(0.03, 3500)
    ax2.set_xticks(x)
    ax2.set_xticklabels(metrics, fontsize=9.5)
    ax2.set_ylabel("Задержка, мс (лог. шкала)")
    ax2.set_title("б) Замеры производительности PR-001–PR-004")
    ax2.grid(axis="y", which="major", linestyle="--", alpha=0.4)
    ax2.legend(loc="upper right", frameon=True, fontsize=9.5)

    for bar, val in zip(b1, sla):
        ax2.text(bar.get_x() + bar.get_width() / 2, val * 1.18, f"{int(val)}", ha="center", va="bottom", fontsize=8.5)
    for bar, val in zip(b2, measured):
        lbl = f"{val:.2f}".replace(".", ",")
        ax2.text(bar.get_x() + bar.get_width() / 2, val * 1.22, lbl, ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    plt.tight_layout(pad=1.4)
    out = FIGS / "fig_l6_test_summary.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print(f"Saved {out.name}")


if __name__ == "__main__":
    make_plate([
        ("02c_iphone17pro_home_ru_with_history.png", "а) Главный экран (Home)"),
        ("07_tools_screen.png", "б) Инструменты (Tools)"),
        ("08_files_history_populated.png", "в) История файлов (Files)"),
    ], "fig_l5_screens_core.png")

    make_plate([
        ("10_selection_idle.png", "а) Выбор файла (Selection)"),
        ("10b_selection_converted.png", "б) Результат операции"),
        ("03b_iphone17pro_home_ru_explicit_dark.png", "в) Тёмная тема (Home)"),
    ], "fig_l5_screens_flow.png")

    make_plate([
        ("05_iphonese3_home_ru_light.png", "а) iPhone SE 3 (RU)"),
        ("02_iphone17pro_home_en_light.png", "б) iPhone 17 Pro (EN)"),
        ("06_ipadpro13_home_en_light.png", "в) iPad Pro 13\" M5 (EN)"),
    ], "fig_l6_multidevice.png")

    make_plate([
        ("04_iphone17pro_home_ru_largetext.png", "а) Dynamic Type (DEF-001)"),
        ("09_settings_light.png", "б) Settings RU (DEF-001)"),
        ("09b_settings_dark.png", "в) Settings Dark (Тёмная)"),
    ], "fig_l6_defects.png")

    make_test_charts()
