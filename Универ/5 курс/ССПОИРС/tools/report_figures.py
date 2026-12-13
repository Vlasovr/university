#!/usr/bin/env python3
"""Генерация строго чёрно-белых графиков по реальным замерам ЛР 1–9 (СТП 01-2024, 300 DPI)."""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["font.size"] = 10
plt.rcParams["axes.linewidth"] = 1.0


def _load(rel_path: str) -> dict | None:
    p = ROOT / rel_path
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def _save(fig, lab: str, name: str) -> Path:
    out_dir = ROOT / lab / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / name
    fig.savefig(path, dpi=300, bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)
    return path


def _style_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, linestyle=":", linewidth=0.6, color="#777777", alpha=0.8)
    ax.set_axisbelow(True)


def chart_lab1() -> Path | None:
    data = _load("lab1/results/metrics.json")
    if not data:
        return None
    rows = data["size_scaling"]
    sizes = [r["size_mb"] for r in rows]
    up = [r["upload_mb_s"] for r in rows]
    dn = [r["download_mb_s"] for r in rows]

    oob_tx = data["oob"]["tx_oob_marks"]
    oob_rx = data["oob"]["rx_oob_marks"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.5, 2.85), dpi=300)
    x = np.arange(len(sizes))
    w = 0.36
    ax1.bar(x - w / 2, up, w, label="UPLOAD", facecolor="white", edgecolor="black", linewidth=1.1, hatch="///")
    ax1.bar(x + w / 2, dn, w, label="DOWNLOAD", facecolor="#D0D0D0", edgecolor="black", linewidth=1.1)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{s:g} МБ" for s in sizes])
    ax1.set_ylabel("Скорость, МБ/с")
    ax1.set_title("а) Скорость TCP-передачи от размера")
    ax1.legend(frameon=True, edgecolor="black", fontsize=8.5)
    _style_ax(ax1)

    marks = [m["mark_pct"] for m in oob_tx]
    tx_kb = [m["normal_bytes_sent"] / 1024.0 for m in oob_tx]
    rx_kb = [m["normal_bytes_received"] / 1024.0 for m in oob_rx[: len(marks)]]
    ax2.plot(marks, tx_kb, "o-", color="black", lw=1.3, ms=4.5, label="Отправлено (TX)")
    ax2.plot(marks[: len(rx_kb)], rx_kb, "s--", color="black", lw=1.3, ms=4.5, mfc="white", label="Принято при OOB (RX)")
    ax2.set_xlabel("Срочная метка MSG_OOB, %")
    ax2.set_ylabel("Полезные байты, КБ")
    ax2.set_title("б) Поток данных и срочные метки OOB")
    ax2.legend(frameon=True, edgecolor="black", fontsize=8.5)
    _style_ax(ax2)

    fig.tight_layout(w_pad=1.6)
    return _save(fig, "lab1", "chart_lab1.png")


def chart_lab2() -> Path | None:
    data = _load("lab2/results/metrics.json")
    if not data:
        return None
    rows = data["payload_sweep"]
    payloads = [r["payload_bytes"] for r in rows]
    up = [r["udp_upload_mb_s"] for r in rows]
    dn = [r["udp_download_mb_s"] for r in rows]
    ov = [r["overhead_pct"] for r in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.5, 2.9), dpi=300)
    ax1.plot(payloads, dn, "o-", color="black", lw=1.4, ms=5, label="UDP DOWNLOAD")
    ax1.plot(payloads, up, "s--", color="black", lw=1.3, ms=5, mfc="white", label="UDP UPLOAD")
    ax1.axhline(2.65, color="#444444", linestyle=":", lw=1.2, label="TCP база (ЛР 1: 2,65 МБ/с)")
    ax1.set_xlabel("Полезная нагрузка пакета, байт")
    ax1.set_ylabel("Скорость, МБ/с")
    ax1.set_title("а) Пропускная способность UDP")
    ax1.legend(frameon=True, edgecolor="black", fontsize=8.0)
    _style_ax(ax1)

    ax2.plot(payloads, ov, "D-", color="black", lw=1.4, ms=4.8, mfc="white", label="Оверхед сессии, %")
    ax2.axhline(4.0, color="#444444", linestyle="--", lw=1.1, label="Порог ЭРУД (4 %)")
    ax2.set_xlabel("Полезная нагрузка пакета, байт")
    ax2.set_ylabel("Доля служебных данных, %")
    ax2.set_title("б) Накладные расходы (overhead)")
    ax2.legend(frameon=True, edgecolor="black", fontsize=8.2)
    _style_ax(ax2)

    fig.tight_layout(w_pad=1.6)
    return _save(fig, "lab2", "chart_lab2.png")


def chart_lab3() -> Path | None:
    data = _load("lab3/results/metrics.json")
    if not data:
        return None
    rows = data["concurrency_latency"]
    bg = [r["background_uploads"] for r in rows]
    med = [r["median_latency_ms"] for r in rows]
    mx = [r["max_latency_ms"] for r in rows]

    fig, ax = plt.subplots(figsize=(5.6, 2.85), dpi=300)
    x = np.arange(len(bg))
    w = 0.35
    ax.bar(x - w / 2, med, w, label="Медианная задержка", facecolor="#CFCFCF", edgecolor="black", lw=1.1)
    ax.bar(x + w / 2, mx, w, label="Максимальная задержка", facecolor="white", edgecolor="black", lw=1.1, hatch="///")
    for xi, m_val, x_val in zip(x, med, mx):
        ax.text(xi - w / 2, m_val + 0.08, f"{m_val:.2f}".replace(".", ","), ha="center", va="bottom", fontsize=8.2)
        ax.text(xi + w / 2, x_val + 0.08, f"{x_val:.2f}".replace(".", ","), ha="center", va="bottom", fontsize=8.2)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{n} фонов." for n in bg])
    ax.set_ylabel("Отклик интерактивного ECHO, мс")
    ax.set_xlabel("Число параллельных фоновых загрузок файлов")
    ax.set_ylim(0, max(mx) * 1.25)
    ax.legend(frameon=True, edgecolor="black", fontsize=8.5)
    _style_ax(ax)
    fig.tight_layout()
    return _save(fig, "lab3", "chart_lab3.png")


def chart_lab4() -> Path | None:
    data = _load("lab4/results/metrics.json")
    if not data:
        return None
    rows = data["parallel_udp_scaling"]
    clients = [r["clients"] for r in rows]
    total_s = [r["total_time_s"] for r in rows]
    med_ms = [r["median_rtt_ms"] for r in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.4, 2.8), dpi=300)
    x = np.arange(len(clients))
    ax1.bar(x, total_s, 0.5, facecolor="#D0D0D0", edgecolor="black", lw=1.1)
    for xi, val in zip(x, total_s):
        ax1.text(xi, val + 0.15, f"{val:.2f} с".replace(".", ","), ha="center", va="bottom", fontsize=8.5)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{c} кл.\n({c*10} запр.)" for c in clients])
    ax1.set_ylabel("Суммарное время, с")
    ax1.set_ylim(0, max(total_s) * 1.2)
    ax1.set_title("а) Общее время параллельных сессий")
    _style_ax(ax1)

    ax2.plot(clients, med_ms, "o-", color="black", lw=1.4, ms=5.5, mfc="white")
    for c, val in zip(clients, med_ms):
        ax2.annotate(f"{val:.0f} мс", (c, val), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8.5)
    ax2.set_xticks(clients)
    ax2.set_xlabel("Число одновременных UDP-клиентов")
    ax2.set_ylabel("Медианное время команды, мс")
    ax2.set_ylim(0, max(med_ms) * 1.25)
    ax2.set_title("б) Медианный отклик под MSG_PEEK")
    _style_ax(ax2)

    fig.tight_layout(w_pad=1.6)
    return _save(fig, "lab4", "chart_lab4.png")


def chart_lab5() -> Path | None:
    data = _load("lab5/results/metrics.json")
    if not data:
        return None
    hosts = data["parallel_ping"]["hosts"]
    labels = [h["ip"] for h in hosts]
    rtts = [h["rtt_avg_ms"] or 0.0 for h in hosts]
    delays = [h["one_way_avg_ms"] or 0.0 for h in hosts]
    peeks = [h["total_msg_peek_calls"] for h in hosts]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.5, 2.85), dpi=300)
    x = np.arange(len(labels))
    w = 0.35
    ax1.bar(x - w / 2, rtts, w, label="RTT (средн.)", facecolor="#CCCCCC", edgecolor="black", lw=1.1)
    ax1.bar(x + w / 2, delays, w, label="Задержка (t_rx-t_tx)/2", facecolor="white", edgecolor="black", lw=1.1, hatch="///")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.5)
    ax1.set_ylabel("Время, мс")
    ax1.set_ylim(0, max(rtts) * 1.48)
    ax1.set_title("а) Параллельный ICMP ping")
    ax1.legend(frameon=True, edgecolor="black", fontsize=8.0)
    _style_ax(ax1)

    ax2.bar(x, peeks, 0.45, facecolor="white", edgecolor="black", lw=1.1, hatch="...")
    for xi, val in zip(x, peeks):
        ax2.text(xi, val + 0.3, str(val), ha="center", va="bottom", fontsize=8.8)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8.5)
    ax2.set_ylabel("Число вызовов MSG_PEEK")
    ax2.set_ylim(0, max(peeks) * 1.25 + 1)
    ax2.set_title("б) Активность демультиплексора MSG_PEEK")
    _style_ax(ax2)

    fig.tight_layout(w_pad=1.6)
    return _save(fig, "lab5", "chart_lab5.png")


def chart_lab6() -> Path | None:
    data = _load("lab6/results/demo_results.json")
    if not data:
        return None
    checks = data["checks"]
    stats = data["stats"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.4, 2.8), dpi=300)
    modes = ["Broadcast\n(192.168.1.255)", "Multicast\n(239.255.42.106)"]
    lats = [checks["broadcast_latency_ms"], checks["multicast_latency_ms"]]
    ax1.bar([0, 1], lats, 0.48, facecolor=["white", "#CFCFCF"], edgecolor="black", lw=1.1, hatch=["///", ""])
    for xi, val in enumerate(lats):
        ax1.text(xi, val + 0.1, f"{val:.2f} мс".replace(".", ","), ha="center", va="bottom", fontsize=8.8)
    ax1.set_xticks([0, 1])
    ax1.set_xticklabels(modes, fontsize=8.8)
    ax1.set_ylabel("Задержка доставки, мс")
    ax1.set_ylim(0, max(lats) * 1.35)
    ax1.set_title("а) Задержка доставки сообщений")
    _style_ax(ax1)

    peers = ["alice", "bob", "charlie"]
    rx_cnt = [stats["alice_received"], stats["bob_received"], stats["charlie_received"]]
    drop_cnt = [stats["alice_dropped_ignored"], stats["bob_dropped_ignored"], 0]
    x = np.arange(len(peers))
    w = 0.35
    ax2.bar(x - w / 2, rx_cnt, w, label="Принято", facecolor="#CCCCCC", edgecolor="black", lw=1.1)
    ax2.bar(x + w / 2, drop_cnt, w, label="Отброшено (/ignore)", facecolor="white", edgecolor="black", lw=1.1, hatch="xxx")
    ax2.set_xticks(x)
    ax2.set_xticklabels(peers)
    ax2.set_ylabel("Количество сообщений")
    ax2.set_ylim(0, max(rx_cnt) + 1.5)
    ax2.set_title("б) Приём и фильтрация по узлам")
    ax2.legend(frameon=True, edgecolor="black", fontsize=8.2)
    _style_ax(ax2)

    fig.tight_layout(w_pad=1.6)
    return _save(fig, "lab6", "chart_lab6.png")


def chart_lab7() -> Path | None:
    data = _load("lab7/results/metrics.json")
    if not data:
        return None
    sz = data["size_sweep"]
    ps = data["proc_sweep"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.5, 2.9), dpi=300)
    ns = [r["matrix_size"] for r in sz]
    tb = [r["blocking_avg_s"] * 1000.0 for r in sz]
    tn = [r["nonblocking_avg_s"] * 1000.0 for r in sz]
    x = np.arange(len(ns))
    w = 0.36
    ax1.bar(x - w / 2, tb, w, label="Blocking (Send/Recv)", facecolor="white", edgecolor="black", lw=1.1, hatch="///")
    ax1.bar(x + w / 2, tn, w, label="Non-blocking (Isend/Irecv)", facecolor="#C8C8C8", edgecolor="black", lw=1.1)
    for xi, b_v, n_v, item in zip(x, tb, tn, sz):
        ax1.text(xi, max(b_v, n_v) + 2.5, f"{item['speedup_nonblocking_vs_blocking']:.2f}x".replace(".", ","), ha="center", fontsize=8.3, weight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{n}x{n}" for n in ns])
    ax1.set_ylabel("Время расчёта, мс")
    ax1.set_ylim(0, max(tb) * 1.25)
    ax1.set_title("а) Время от размера матрицы (P=4)")
    ax1.legend(frameon=True, edgecolor="black", fontsize=7.8)
    _style_ax(ax1)

    procs = [r["processes"] for r in ps]
    sp = [r["speedup_nonblocking_vs_blocking"] for r in ps]
    ax2.plot(procs, sp, "o-", color="black", lw=1.5, ms=5.5, mfc="white")
    ax2.axhline(1.0, color="#555555", linestyle="--", lw=1.0)
    for p_v, s_v in zip(procs, sp):
        ax2.annotate(f"{s_v:.2f}x".replace(".", ","), (p_v, s_v), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8.5)
    ax2.set_xticks(procs)
    ax2.set_xlim(min(procs) - 0.6, max(procs) + 0.6)
    ax2.set_xlabel("Число процессов MPI (P)")
    ax2.set_ylabel("Ускорение T_block / T_nonblock")
    ax2.set_ylim(0.85, max(sp) * 1.2)
    ax2.set_title("б) Выигрыш неблокирующего режима (N=1280)")
    _style_ax(ax2)

    fig.tight_layout(w_pad=1.6)
    return _save(fig, "lab7", "chart_lab7.png")


def chart_lab8() -> Path | None:
    data = _load("lab8/results/metrics.json")
    if not data:
        return None
    comp = data["comparison_with_lab7"]
    multi = data["multi_group_runs"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.5, 2.9), dpi=300)
    ns = [r["matrix_size"] for r in comp]
    x = np.arange(len(ns))
    w = 0.26
    ax1.bar(x - w, [r["p2p_blocking_s"] * 1000 for r in comp], w, label="P2P blocking", facecolor="white", edgecolor="black", lw=1.0, hatch="///")
    ax1.bar(x, [r["p2p_nonblocking_s"] * 1000 for r in comp], w, label="P2P non-block", facecolor="#D8D8D8", edgecolor="black", lw=1.0)
    ax1.bar(x + w, [r["collective_s"] * 1000 for r in comp], w, label="Collective (ЛР 8)", facecolor="#777777", edgecolor="black", lw=1.0)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{n}x{n}" for n in ns])
    ax1.set_ylabel("Время, мс")
    ax1.set_ylim(0, max(r["p2p_blocking_s"] * 1000 for r in comp) * 1.35)
    ax1.set_title("а) Сравнение с парными (P=4)")
    ax1.legend(loc="upper left", frameon=True, edgecolor="black", fontsize=7.6)
    _style_ax(ax1)

    labels = []
    vals = []
    for run in multi:
        for g in run["groups"]:
            labels.append(f"N={run['matrix_size']}\nG{g['group_id']}(p={g['group_size']})")
            vals.append(g["elapsed_s"] * 1000.0)
    gx = np.arange(len(labels))
    ax2.bar(gx, vals, 0.56, facecolor="#CCCCCC", edgecolor="black", lw=1.0)
    ax2.set_xticks(gx)
    ax2.set_xticklabels(labels, fontsize=7.2)
    ax2.set_ylabel("Время группы, мс")
    ax2.set_title("б) Независимые MPI-группы (P=6)")
    _style_ax(ax2)

    fig.tight_layout(w_pad=1.6)
    return _save(fig, "lab8", "chart_lab8.png")


def chart_lab9() -> Path | None:
    data = _load("lab9/results/metrics.json")
    if not data:
        return None
    runs = data["runs"]

    labels = []
    read_ms = []
    comp_ms = []
    write_ms = []
    for run in runs:
        for g in run["groups"]:
            labels.append(f"N={run['matrix_size']}\nG{g['group_id']}(p={g['group_size']})")
            read_ms.append(g["read_s"] * 1000.0)
            comp_ms.append(g["compute_s"] * 1000.0)
            write_ms.append(g["write_s"] * 1000.0)

    fig, ax = plt.subplots(figsize=(6.4, 3.0), dpi=300)
    x = np.arange(len(labels))
    r_arr = np.array(read_ms)
    c_arr = np.array(comp_ms)
    w_arr = np.array(write_ms)
    ax.bar(x, r_arr, 0.55, label="MPI.File Read_at_all", facecolor="white", edgecolor="black", lw=1.0, hatch="///")
    ax.bar(x, c_arr, 0.55, bottom=r_arr, label="Вычисление A_local @ B", facecolor="#C8C8C8", edgecolor="black", lw=1.0)
    ax.bar(x, w_arr, 0.55, bottom=r_arr + c_arr, label="MPI.File Write_at_all", facecolor="#666666", edgecolor="black", lw=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7.6)
    ax.set_ylabel("Время выполнения, мс")
    ax.set_title("Разложение времени MPI-IO по фазам (чтение / счёт / запись)")
    ax.legend(frameon=True, edgecolor="black", fontsize=8.3)
    _style_ax(ax)
    fig.tight_layout()
    return _save(fig, "lab9", "chart_lab9.png")


def build_all() -> list[Path]:
    builders = [
        chart_lab1,
        chart_lab2,
        chart_lab3,
        chart_lab4,
        chart_lab5,
        chart_lab6,
        chart_lab7,
        chart_lab8,
        chart_lab9,
    ]
    out = []
    for fn in builders:
        p = fn()
        if p:
            print("Generated chart:", p.relative_to(ROOT))
            out.append(p)
    return out


if __name__ == "__main__":
    build_all()
