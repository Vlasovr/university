"""Генерация строго чёрно-белых схем по СТП 01-2024 (ГОСТ 19.701-90 и раздел 3.7).

Создаёт два растровых файла (300 DPI, шрифт Times New Roman, единая толщина линий):
  1. results/report/scheme_algorithm.png -- схема алгоритма метода АНСС (ГОСТ 19.701-90).
  2. results/report/scheme_modules.png   -- структурная схема взаимодействия модулей.
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results", "report")

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["mathtext.fontset"] = "stix"

LW = 1.25  # единая толщина линий контуров и потоков по п. 3.12.2 СТП 01-2024


def _arrow(ax, x0, y0, x1, y1, head: bool = True):
    """Рисует отрезок потока; открытая стрелка с углом развала 60 град при head=True."""
    if head:
        ax.annotate(
            "", xy=(x1, y1), xytext=(x0, y0),
            arrowprops=dict(arrowstyle="->,head_width=0.28,head_length=0.45",
                            color="black", lw=LW, shrinkA=0, shrinkB=0),
        )
    else:
        ax.plot([x0, x1], [y0, y1], color="black", lw=LW, solid_capstyle="butt")


def _terminator(ax, cx, cy, w, h, text, fs=10.5):
    """Символ «Пуск -- остановка» (терминатор) по ГОСТ 19.701-90."""
    r = h / 2.0
    box = FancyBboxPatch(
        (cx - w / 2 + r, cy - h / 2), w - 2 * r, h,
        boxstyle=f"round,pad=0,rounding_size={r}",
        facecolor="white", edgecolor="black", linewidth=LW,
    )
    ax.add_patch(box)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color="black")


def _process(ax, cx, cy, w, h, text, fs=9.5, predefined: bool = False):
    """Символ «Процесс» (или «Предопределённый процесс» с двойными боковыми линиями)."""
    rect = Rectangle((cx - w / 2, cy - h / 2), w, h, facecolor="white", edgecolor="black", linewidth=LW)
    ax.add_patch(rect)
    if predefined:
        dx = 0.24
        ax.plot([cx - w / 2 + dx, cx - w / 2 + dx], [cy - h / 2, cy + h / 2], color="black", lw=LW)
        ax.plot([cx + w / 2 - dx, cx + w / 2 - dx], [cy - h / 2, cy + h / 2], color="black", lw=LW)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color="black", linespacing=1.18)


def _data(ax, cx, cy, w, h, text, fs=9.5):
    """Символ «Данные» (параллелограмм) по ГОСТ 19.701-90."""
    sk = 0.35
    pts = [
        (cx - w / 2 + sk, cy + h / 2),
        (cx + w / 2 + sk, cy + h / 2),
        (cx + w / 2 - sk, cy - h / 2),
        (cx - w / 2 - sk, cy - h / 2),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor="white", edgecolor="black", linewidth=LW))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color="black", linespacing=1.16)


def _decision(ax, cx, cy, w, h, text, fs=9.2):
    """Символ «Решение» (ромб) по ГОСТ 19.701-90."""
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    ax.add_patch(Polygon(pts, closed=True, facecolor="white", edgecolor="black", linewidth=LW))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color="black", linespacing=1.12)


def _loop_start(ax, cx, cy, w, h, text, fs=9.5):
    """Верхняя граница цикла (таблица 3.22 СТП 01-2024)."""
    c = 0.26
    pts = [
        (cx - w / 2 + c, cy + h / 2),
        (cx + w / 2 - c, cy + h / 2),
        (cx + w / 2, cy + h / 2 - c),
        (cx + w / 2, cy - h / 2),
        (cx - w / 2, cy - h / 2),
        (cx - w / 2, cy + h / 2 - c),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor="white", edgecolor="black", linewidth=LW))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color="black", linespacing=1.15)


def _loop_end(ax, cx, cy, w, h, text, fs=9.5):
    """Нижняя граница цикла (таблица 3.22 СТП 01-2024)."""
    c = 0.26
    pts = [
        (cx - w / 2, cy + h / 2),
        (cx + w / 2, cy + h / 2),
        (cx + w / 2, cy - h / 2 + c),
        (cx + w / 2 - c, cy - h / 2),
        (cx - w / 2 + c, cy - h / 2),
        (cx - w / 2, cy - h / 2 + c),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor="white", edgecolor="black", linewidth=LW))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color="black", linespacing=1.15)


def make_algorithm_scheme():
    """Строит схему алгоритма работы двухпроходного конвейера АНСС по ГОСТ 19.701-90."""
    fig, ax = plt.subplots(figsize=(8.6, 11.4))
    ax.set_xlim(0, 10.6)
    ax.set_ylim(0, 15.2)
    ax.axis("off")

    cx = 4.25
    w_main = 6.2

    # Координаты центров и высоты основных блоков сверху вниз.
    _terminator(ax, cx, 14.70, 2.8, 0.52, "Начало")
    _arrow(ax, cx, 14.44, cx, 14.12, head=False)

    _data(ax, cx, 13.78, 5.4, 0.68, "Входные файлы изображений,\nфайл разметки labels.json")
    _arrow(ax, cx, 13.44, cx, 13.12, head=False)

    _loop_start(ax, cx, 12.82, 5.4, 0.60, "Цикл A: для каждого файла path\nВычисление хеша h = md5(path)")
    _arrow(ax, cx, 12.52, cx, 12.20, head=False)

    _decision(ax, cx, 11.74, 4.2, 0.92, "Хеш h найден\nв кеше by_hash?")
    ax.text(cx - 0.16, 11.14, "Нет", ha="right", va="center", fontsize=9.0)
    ax.text(cx + 2.24, 11.88, "Да", ha="left", va="center", fontsize=9.0)
    _arrow(ax, cx, 11.28, cx, 10.96, head=False)

    # Правая ветвь: повторное использование результата для MD5-дубликата.
    rx = 8.95
    _arrow(ax, cx + 2.1, 11.74, rx, 11.74, head=False)
    _arrow(ax, rx, 11.74, rx, 11.00, head=False)
    _process(ax, rx, 10.60, 2.55, 0.80, "dets[name] =\nby_hash[h]\n(копия файла)", fs=8.8)

    # Левая (основная) ветвь: полный двухпроходный detect().
    _process(
        ax, cx, 10.56, w_main, 0.80,
        "Предобработка (preprocessing.prepare):\nмасштабирование до 1600 пкс, Y (Rec. 601), inpaint, Гаусс, ДПФ",
        fs=8.9, predefined=True,
    )
    _arrow(ax, cx, 10.16, cx, 9.86, head=False)

    _process(
        ax, cx, 9.48, w_main, 0.76,
        "Признаки и границы (features.compute):\nстек из 4 Z-каналов, градиент яркости и медианной текстуры",
        fs=8.9, predefined=True,
    )
    _arrow(ax, cx, 9.10, cx, 8.80, head=False)

    _process(
        ax, cx, 8.42, w_main, 0.76,
        "Проход 1 (hypotheses.generate):\n12 карт k-средних, морфология, fill_holes, оболочки и пары/тройки",
        fs=8.9, predefined=True,
    )
    _arrow(ax, cx, 8.04, cx, 7.74, head=False)

    _process(
        ax, cx, 7.36, w_main, 0.76,
        "Верификация 1 (verification.select):\nотбеливание, спектр АНСС, объектность, NMS, watershed, snap",
        fs=8.9, predefined=True,
    )
    _arrow(ax, cx, 6.98, cx, 6.68, head=False)

    _process(
        ax, cx, 6.32, w_main, 0.72,
        "Построение и дилатация маски фигур 1-го прохода\nexplained_d (вычитание найденных соседей)",
        fs=8.9,
    )
    _arrow(ax, cx, 5.96, cx, 5.66, head=False)

    _process(
        ax, cx, 5.28, w_main, 0.76,
        "Проход 2 (hypotheses.residual):\nвычитание explained_d, группировка DSU, выпуклые оболочки",
        fs=8.9, predefined=True,
    )
    _arrow(ax, cx, 4.90, cx, 4.60, head=False)

    _process(
        ax, cx, 4.22, w_main, 0.76,
        "Верификация 2 (verification.select) и запись в кеш:\nисключение соседей из кольца фона, by_hash[h] = Detection",
        fs=8.9, predefined=True,
    )
    _arrow(ax, cx, 3.84, cx, 3.44, head=False)

    # Слияние правой ветви (дубликата) перед концом цикла.
    _arrow(ax, rx, 10.20, rx, 3.60, head=False)
    _arrow(ax, rx, 3.60, cx, 3.60, head=True)
    ax.plot(cx, 3.60, "ko", markersize=3.2)

    _loop_end(ax, cx, 3.16, 5.4, 0.56, "Конец цикла A\n(по всем входным файлам)")
    _arrow(ax, cx, 2.88, cx, 2.58, head=False)

    _process(
        ax, cx, 2.22, w_main, 0.72,
        "Классификация (classifier.classify): k-средних (K = 3)\nв плоскости (S4, S6) от якорей (0, 0), (1, 0), (0, 1)",
        fs=8.9, predefined=True,
    )
    _arrow(ax, cx, 1.86, cx, 1.56, head=False)

    # Справа -- пояснительная выноска-комментарий по ГОСТ 19.701-90 (табл. 3.22).
    ax.plot([cx + w_main / 2, 7.80], [2.22, 2.22], color="black", lw=LW, ls=(0, (5, 3)))
    ax.plot([7.95, 7.80, 7.80, 7.95], [2.56, 2.56, 1.88, 1.88], color="black", lw=LW)
    ax.text(
        8.02, 2.22,
        "При пустом кластере\nи N ≥ 6: резервный\nk-means++ с проверкой\nсекторов",
        ha="left", va="center", fontsize=8.3, linespacing=1.18,
    )

    _data(
        ax, cx, 1.22, 5.7, 0.68,
        "Выход: results/*.jpg, results/no_bg/*.jpg,\nresults/debug/*.png, results.json, metrics.md",
        fs=8.9,
    )
    _arrow(ax, cx, 0.88, cx, 0.60, head=False)

    _terminator(ax, cx, 0.34, 2.8, 0.52, "Конец")

    fig.tight_layout(pad=0.25)
    fig.savefig(os.path.join(OUT, "scheme_algorithm.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def make_modules_scheme():
    """Строит структурную схему взаимодействия модулей проекта (строго ортогональные связи, ч/б)."""
    fig, ax = plt.subplots(figsize=(10.6, 5.8))
    ax.set_xlim(0, 13.4)
    ax.set_ylim(0, 7.2)
    ax.axis("off")

    def box(cx, cy, w, h, title, sub, lw=LW):
        r = Rectangle((cx - w / 2, cy - h / 2), w, h, facecolor="white", edgecolor="black", linewidth=lw)
        ax.add_patch(r)
        ax.text(cx, cy + h * 0.17, title, ha="center", va="center", fontsize=9.1, fontweight="bold")
        ax.text(cx, cy - h * 0.19, sub, ha="center", va="center", fontsize=7.6, linespacing=1.15)

    def ortho(pts, head: bool = True):
        """Рисует ортогональную ломаную с открытой стрелкой на последнем сегменте."""
        for (x0, y0), (x1, y1) in zip(pts[:-2], pts[1:-1]):
            ax.plot([x0, x1], [y0, y1], color="black", lw=LW, solid_capstyle="butt")
        _arrow(ax, pts[-2][0], pts[-2][1], pts[-1][0], pts[-1][1], head=head)

    # Штрихпунктирная рамка пакета shapes/ (по п. 3.17 СТП 01-2024).
    pkg = mpatches.Rectangle(
        (0.25, 0.28), 12.9, 5.05, facecolor="none", edgecolor="black",
        linewidth=0.95, linestyle=(0, (6, 3, 1.5, 3)),
    )
    ax.add_patch(pkg)
    ax.text(0.45, 5.14, "Пакет shapes/", ha="left", va="center", fontsize=9.0, style="italic")

    # Верхний ряд: точка входа main.py и единый конфиг config.py.
    box(4.5, 6.35, 3.8, 0.88, "main.py", "CLI, кеш MD5, экспорт JPEG / JSON")
    box(10.5, 6.35, 3.2, 0.88, "shapes/config.py", "Пороги и константы C.*")
    ortho([(8.9, 6.35), (6.4, 6.35)], head=True)
    ax.text(7.65, 6.52, "параметры", ha="center", fontsize=7.7)
    ortho([(10.5, 5.91), (10.5, 5.33)], head=True)

    # Ряд 2 (уровень управления): 5 модулей, вызываемых напрямую из main.py.
    y2 = 4.35
    box(2.10, y2, 2.55, 0.84, "pipeline.py", "detect(): 1-й и 2-й проходы")
    box(5.05, y2, 2.30, 0.84, "classifier.py", "k-средних в (S4, S6)")
    box(7.55, y2, 1.95, 0.84, "baseline.py", "approxPolyDP")
    box(9.80, y2, 1.95, 0.84, "evaluation.py", "метрики, CM")
    box(12.00, y2, 1.95, 0.84, "visualization.py", "подписи, no_bg")

    # Общая горизонтальная шина от main.py к 5 модулям (y = 5.56).
    ax.plot([4.5, 4.5], [5.91, 5.56], color="black", lw=LW)
    ax.plot([2.10, 12.00], [5.56, 5.56], color="black", lw=LW)
    for tx in (2.10, 5.05, 7.55, 9.80, 12.00):
        ortho([(tx, 5.56), (tx, y2 + 0.42)], head=True)

    # Ряд 3 (этапы detect): строго слева направо.
    y3 = 2.65
    box(1.90, y3, 2.35, 0.84, "preprocessing.py", "Y, inpaint, Гаусс, ДПФ")
    box(4.80, y3, 2.35, 0.84, "features.py", "4 канала + 2 градиента")
    box(7.80, y3, 2.35, 0.84, "hypotheses.py", "12 карт, DSU-остаток")
    box(11.00, y3, 2.55, 0.84, "verification.py", "форма, NMS, watershed")

    # Шина управления от pipeline.py к 4 этапам (y = 3.50).
    ax.plot([2.10, 2.10], [y2 - 0.42, 3.50], color="black", lw=LW)
    ax.plot([1.90, 11.00], [3.50, 3.50], color="black", lw=LW)
    for tx in (1.90, 4.80, 7.80, 11.00):
        ortho([(tx, 3.50), (tx, y3 + 0.42)], head=True)

    # Поток данных между этапами конвейера слева направо.
    ortho([(3.075, y3), (3.625, y3)], head=True)
    ortho([(5.975, y3), (6.625, y3)], head=True)
    ortho([(8.975, y3), (9.725, y3)], head=True)

    # Ряд 4 (базовые вычислительные модули): 4 отдельных блока без объединения.
    y4 = 0.96
    box(2.15, y4, 2.70, 0.80, "kmeans.py", "Ллойд + k-means++ (NumPy)")
    box(5.55, y4, 2.50, 0.80, "region.py", "Region (bbox), overlap()")
    box(8.85, y4, 2.50, 0.80, "symmetry.py", "W = C^(-1/2), Z1..Z12")
    box(11.75, y4, 2.20, 0.80, "fitting.py", "snap(), densify()")

    # Ортогональные связи к нижнему ряду (без пересечения текстовых блоков!).
    # classifier.py -> kmeans.py (обход слева по свободному коридору x = 6.30 -> y = 1.92 -> x = 1.75)
    ortho([(5.05, y2 - 0.42), (5.05, 3.72), (6.28, 3.72), (6.28, 1.88), (1.75, 1.88), (1.75, y4 + 0.40)], head=True)
    # hypotheses.py -> kmeans.py (коридор y = 1.68)
    ortho([(7.30, y3 - 0.42), (7.30, 1.68), (2.55, 1.68), (2.55, y4 + 0.40)], head=True)
    # hypotheses.py -> region.py (коридор y = 1.88 справа от 6.28? берём y = 1.50)
    ortho([(8.25, y3 - 0.42), (8.25, 1.52), (5.20, 1.52), (5.20, y4 + 0.40)], head=True)
    # verification.py -> region.py (коридор y = 1.74)
    ortho([(10.15, y3 - 0.42), (10.15, 1.74), (5.95, 1.74), (5.95, y4 + 0.40)], head=True)
    # verification.py -> symmetry.py
    ortho([(10.85, y3 - 0.42), (10.85, 1.96), (8.85, 1.96), (8.85, y4 + 0.40)], head=True)
    # verification.py -> fitting.py
    ortho([(11.75, y3 - 0.42), (11.75, y4 + 0.40)], head=True)

    fig.tight_layout(pad=0.25)
    fig.savefig(os.path.join(OUT, "scheme_modules.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    make_algorithm_scheme()
    make_modules_scheme()
    print("Готово:", os.path.join(OUT, "scheme_algorithm.png"), os.path.join(OUT, "scheme_modules.png"))
