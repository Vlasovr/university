#!/usr/bin/env python3
"""Генерация строго чёрно-белых схем по СТП 01-2024 (ГОСТ 19.701-90) для ЛР 1–9.

Все рисунки сохраняются в labN/results/scheme_labN.png (300 DPI, Times New Roman, LW=1.25).
Функция _fit_text автоматически подбирает кегль так, чтобы текст никогда не выходил за границы блока.
"""

from __future__ import annotations

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle

ROOT = Path(__file__).resolve().parents[1]

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["mathtext.fontset"] = "stix"
LW = 1.25


def _new_canvas(w: float, h: float, xlim: tuple[float, float], ylim: tuple[float, float]):
    fig, ax = plt.subplots(figsize=(w, h), dpi=300)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("white")
    return fig, ax


def _save(fig, lab: str, name: str) -> Path:
    out_dir = ROOT / lab / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / name
    fig.savefig(path, dpi=300, bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)
    return path


def _fit_text(ax, cx: float, cy: float, max_w: float, max_h: float, text: str, fs: float = 9.0, linespacing: float = 1.15):
    """Размещает текст по центру и автоматически уменьшает кегль до гарантированного вписывания в блок."""
    fig = ax.figure
    t = ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color="black", linespacing=linespacing)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    p0 = ax.transData.transform((cx - max_w / 2, cy - max_h / 2))
    p1 = ax.transData.transform((cx + max_w / 2, cy + max_h / 2))
    box_w = max(1.0, p1[0] - p0[0])
    box_h = max(1.0, p1[1] - p0[1])

    cur_fs = fs
    for _ in range(16):
        bb = t.get_window_extent(renderer=renderer)
        if bb.width <= box_w * 0.88 and bb.height <= box_h * 0.86:
            break
        scale = min((box_w * 0.86) / max(bb.width, 1.0), (box_h * 0.84) / max(bb.height, 1.0))
        cur_fs = max(5.8, cur_fs * max(0.72, min(0.94, scale)))
        t.set_fontsize(cur_fs)
        fig.canvas.draw()
    return t


def _arrow(ax, x0: float, y0: float, x1: float, y1: float, dashed: bool = False):
    ls = "--" if dashed else "-"
    ax.annotate(
        "",
        xy=(x1, y1),
        xytext=(x0, y0),
        arrowprops=dict(
            arrowstyle="->,head_width=0.22,head_length=0.38",
            color="black",
            lw=LW,
            ls=ls,
            shrinkA=0,
            shrinkB=0,
        ),
    )


def _line(ax, x0: float, y0: float, x1: float, y1: float, dashed: bool = False):
    ax.plot([x0, x1], [y0, y1], color="black", lw=LW, ls="--" if dashed else "-", solid_capstyle="butt")


def _terminator(ax, cx: float, cy: float, w: float, h: float, text: str, fs: float = 9.5):
    r = h / 2.0
    box = FancyBboxPatch(
        (cx - w / 2 + r, cy - h / 2),
        w - 2 * r,
        h,
        boxstyle=f"round,pad=0,rounding_size={r}",
        facecolor="white",
        edgecolor="black",
        linewidth=LW,
    )
    ax.add_patch(box)
    _fit_text(ax, cx, cy, w - r, h, text, fs=fs)


def _process(ax, cx: float, cy: float, w: float, h: float, text: str, fs: float = 8.8, predefined: bool = False):
    rect = Rectangle((cx - w / 2, cy - h / 2), w, h, facecolor="white", edgecolor="black", linewidth=LW)
    ax.add_patch(rect)
    inner_w = w
    if predefined:
        dx = 0.24
        ax.plot([cx - w / 2 + dx, cx - w / 2 + dx], [cy - h / 2, cy + h / 2], color="black", lw=LW)
        ax.plot([cx + w / 2 - dx, cx + w / 2 - dx], [cy - h / 2, cy + h / 2], color="black", lw=LW)
        inner_w = w - 2 * dx
    _fit_text(ax, cx, cy, inner_w, h, text, fs=fs)


def _decision(ax, cx: float, cy: float, w: float, h: float, text: str, fs: float = 8.4):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    ax.add_patch(Polygon(pts, closed=True, facecolor="white", edgecolor="black", linewidth=LW))
    _fit_text(ax, cx, cy, w * 0.62, h * 0.58, text, fs=fs, linespacing=1.1)


def _data(ax, cx: float, cy: float, w: float, h: float, text: str, fs: float = 8.6):
    skew = 0.28
    pts = [
        (cx - w / 2 + skew, cy + h / 2),
        (cx + w / 2 + skew, cy + h / 2),
        (cx + w / 2 - skew, cy - h / 2),
        (cx - w / 2 - skew, cy - h / 2),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor="white", edgecolor="black", linewidth=LW))
    _fit_text(ax, cx, cy, w - 2 * skew, h, text, fs=fs)


def scheme_lab1() -> Path:
    """Схема алгоритма последовательного TCP-сервера с докачкой и MSG_OOB (ЛР 1)."""
    fig, ax = _new_canvas(6.4, 7.6, (0, 13.4), (0, 15.2))
    cx = 5.4
    _terminator(ax, cx, 14.5, 4.6, 0.78, "Начало (server.py)")
    _arrow(ax, cx, 14.11, cx, 13.5)
    _process(ax, cx, 12.9, 6.4, 1.15, "socket(AF_INET, SOCK_STREAM)\nSO_REUSEADDR, bind(), listen()")
    _arrow(ax, cx, 12.32, cx, 11.7)
    _process(ax, cx, 11.1, 6.4, 1.15, "accept() -> conn, addr\nSO_KEEPALIVE (30/10/3), settimeout(30)")
    _arrow(ax, cx, 10.52, cx, 9.9)
    _process(ax, cx, 9.3, 6.4, 1.15, "prepare_new_client(ip)\nПроверка совпадения IP для докачки")
    _arrow(ax, cx, 8.72, cx, 8.1)
    _data(ax, cx, 7.55, 5.8, 1.05, "Отправка «OK»\nЧтение команды до «\\n»")
    _arrow(ax, cx, 7.02, cx, 6.35)
    _decision(ax, cx, 5.45, 5.4, 1.8, "UPLOAD / DOWNLOAD\n(или *_OOB)?")

    # Ветвь Нет -> ECHO/TIME/CLOSE справа с чистым зазором
    _line(ax, cx + 2.7, 5.45, 11.1, 5.45)
    ax.text(9.3, 5.65, "Нет", fontsize=8.5, ha="center")
    _arrow(ax, 11.1, 5.45, 11.1, 4.15)
    _process(ax, 11.1, 3.4, 3.6, 1.45, "ECHO / TIME /\nCLOSE -> ответ")
    _line(ax, 11.1, 2.67, 11.1, 0.35)
    _line(ax, 11.1, 0.35, 1.35, 0.35)

    # Ветвь Да -> файловый обмен + докачка + OOB
    ax.text(cx - 0.3, 4.3, "Да", fontsize=8.5, ha="right")
    _arrow(ax, cx, 4.55, cx, 3.95)
    _process(
        ax,
        cx,
        3.15,
        6.4,
        1.55,
        "Согласование chunk_size, file_size, offset\nПриём/передача через select(rlist, xlist)\nMSG_OOB (прогресс %) + запись offset",
        predefined=True,
    )
    _arrow(ax, cx, 2.37, cx, 1.82)
    _process(ax, cx, 1.35, 6.0, 0.9, "Финализация файла, расчёт битрейта, ответ")
    _line(ax, cx, 0.9, cx, 0.35)

    # Возврат в цикл команд (снизу от y=0.35 — никого не пересекает!)
    _line(ax, 1.35, 0.35, 1.35, 7.55)
    _arrow(ax, 1.35, 7.55, 2.78, 7.55)

    # Петля обрыва -> accept
    _line(ax, 1.35, 7.55, 0.6, 7.55, dashed=True)
    _line(ax, 0.6, 7.55, 0.6, 11.1, dashed=True)
    _arrow(ax, 0.6, 11.1, 2.2, 11.1, dashed=True)
    ax.text(0.45, 9.3, "CLOSE / обрыв", fontsize=8.0, rotation=90, va="center", ha="right")
    return _save(fig, "lab1", "scheme_lab1.png")


def scheme_lab2() -> Path:
    """Схема скользящего окна Selective Repeat + SACK поверх UDP (ЛР 2)."""
    fig, ax = _new_canvas(6.4, 5.6, (0, 12.8), (0, 10.6))
    ax.text(6.4, 10.2, "Формат UDP-пакета данных (HEADER = 12 Б, PAYLOAD = 900 Б)", ha="center", fontsize=9.3, weight="bold")
    fields = [("session_id\n4 Б", 2.4), ("CRC32\n4 Б", 2.4), ("seq\n4 Б", 2.4), ("payload (до 900 Б)", 4.8)]
    x = 0.4
    for label, w in fields:
        _process(ax, x + w / 2, 9.25, w, 1.0, label)
        x += w

    ax.text(6.4, 8.22, "Формат пакета SACK (ACK_SIZE = 20 Б, каждые 64 пакета)", ha="center", fontsize=9.3, weight="bold")
    afields = [("session_id\n4 Б", 2.5), ("max_seq\n4 Б", 2.5), ("SACK битовая маска\n8 Б (64 бита)", 4.5), ("CRC32\n4 Б", 2.5)]
    x = 0.4
    for label, w in afields:
        _process(ax, x + w / 2, 7.25, w, 1.0, label)
        x += w

    _process(ax, 2.5, 5.65, 4.2, 0.88, "Отправитель (окно W = 256)")
    _process(ax, 10.3, 5.65, 4.2, 0.88, "Приёмник (буфер W = 256)")
    _line(ax, 2.5, 5.21, 2.5, 0.45)
    _line(ax, 10.3, 5.21, 10.3, 0.45)

    steps = [
        (4.65, True, "Пакеты seq = 0 .. 63 (без ожидания на каждый)"),
        (3.85, False, "SACK(max_seq=63, mask) по ACK_DELAY=64"),
        (3.05, True, "Пакеты seq = 64 .. 127 (пакет seq=70 потерян)"),
        (2.25, False, "SACK(max_seq=69, mask: приняты 71..127)"),
        (1.45, True, "Выборочный повтор (Retransmit) только seq=70"),
        (0.75, False, "Финальный SACK(final_seq, 0)"),
    ]
    for y, lr, label in steps:
        if lr:
            _arrow(ax, 2.5, y, 10.3, y - 0.14)
        else:
            _arrow(ax, 10.3, y, 2.5, y - 0.14, dashed=True)
        ax.text(6.4, y + 0.12, label, ha="center", va="bottom", fontsize=8.0)
    return _save(fig, "lab2", "scheme_lab2.png")


def scheme_lab3() -> Path:
    """Схема однопоточного мультиплексирования TCP-сервера на select() (ЛР 3)."""
    fig, ax = _new_canvas(6.4, 6.2, (0, 12.8), (0, 11.8))
    cx = 6.4
    _terminator(ax, cx, 11.2, 5.0, 0.75, "Цикл одного потока (select)")
    _arrow(ax, cx, 10.82, cx, 10.22)
    _process(ax, cx, 9.62, 8.2, 1.15, "select.select(inputs, outputs, [], 0.1)\ninputs = [tcp_sock, client_1, ..., client_k]")
    _arrow(ax, cx, 9.04, cx, 8.3)

    _line(ax, 2.35, 8.3, 10.45, 8.3)
    for x in (2.35, 6.4, 10.45):
        _arrow(ax, x, 8.3, x, 7.65)

    _process(ax, 2.35, 6.65, 3.7, 1.95, "s == tcp_sock\naccept() -> new_conn\nsetblocking(False)\nSO_KEEPALIVE\ninputs.append(new_conn)")
    _process(ax, 6.4, 6.65, 3.8, 1.95, "s in readable\nНет сессии UPLOAD:\n  команда (ECHO/TIME)\nИначе:\n  приём 1 порции (64 КБ)")
    _process(ax, 10.45, 6.65, 3.7, 1.95, "s in writable\nАктивна DownloadSession:\n  отправка 1 порции (64 КБ)\n  обновление offset\n  при завершении -> ответ")

    for x in (2.35, 6.4, 10.45):
        _line(ax, x, 5.67, x, 4.9)
    _line(ax, 2.35, 4.9, 10.45, 4.9)
    _arrow(ax, cx, 4.9, cx, 4.28)
    _process(ax, cx, 3.65, 8.6, 1.2, "Проверка таймаута (30 с) и очистка закрытых сокетов\n(с сохранением состояния сессии для докачки)")
    _arrow(ax, cx, 3.05, cx, 2.42)
    _process(ax, cx, 1.85, 8.6, 1.08, "Ограничение порции 64 КБ гарантирует отклик\nна интерактивные команды t <= ping * 10 (факт ~2–3 мс)")

    _line(ax, 2.1, 1.85, 0.3, 1.85)
    _line(ax, 0.3, 1.85, 0.3, 9.62)
    _arrow(ax, 0.3, 9.62, 2.3, 9.62)
    return _save(fig, "lab3", "scheme_lab3.png")


def scheme_lab4() -> Path:
    """Схема параллельного UDP-сервера с потоками по запросу и MSG_PEEK (ЛР 4, вариант 4)."""
    fig, ax = _new_canvas(6.4, 6.4, (0, 13.0), (0, 12.4))
    cx = 7.3
    _process(ax, cx, 11.65, 8.6, 0.98, "Общий UDP-сокет сервера (bind host:port, SO_REUSEADDR)")
    _arrow(ax, cx, 11.16, cx, 10.52)
    _process(ax, cx, 9.85, 8.6, 1.25, "Главный поток: recvfrom(TOTAL_SIZE, MSG_PEEK)\nОпределение addr отправителя без удаления дейтаграммы")
    _arrow(ax, cx, 9.22, cx, 8.55)
    _decision(ax, cx, 7.65, 5.2, 1.75, "addr уже в\nactive_sessions?")

    # Левая ветвь «Да» с чистым зазором от центрального блока
    _line(ax, cx - 2.6, 7.65, 1.85, 7.65)
    ax.text(3.25, 7.85, "Да", fontsize=8.5, ha="center")
    _arrow(ax, 1.85, 7.65, 1.85, 6.55)
    _process(ax, 1.85, 5.75, 2.7, 1.5, "Ожидание 1 мс\n(пакет заберёт\nпоток клиента)")
    _line(ax, 0.5, 5.75, 0.25, 5.75)
    _line(ax, 0.25, 5.75, 0.25, 9.85)
    _arrow(ax, 0.25, 9.85, 3.0, 9.85)

    # Центральная ветвь «Нет»
    ax.text(cx + 0.3, 6.48, "Нет", fontsize=8.5, ha="left")
    _arrow(ax, cx, 6.77, cx, 6.1)
    _process(ax, cx, 5.45, 7.2, 1.25, "active_sessions[addr] = Thread(handle_client_session)\nЗапуск ведомого потока под active_sessions_lock")
    _arrow(ax, cx, 4.82, cx, 4.15)

    _line(ax, 3.3, 4.15, 9.7, 4.15)
    for x, lbl in (
        (3.3, "Поток клиента A\nUdpConnection(sock, addr_A)\nMSG_PEEK: addr == A\nECHO / TIME / UPLOAD / DOWNLOAD"),
        (9.7, "Поток клиента B\nUdpConnection(sock, addr_B)\nMSG_PEEK: addr == B\nИзолированный FileServer (докачка)"),
    ):
        _arrow(ax, x, 4.15, x, 3.55)
        _process(ax, x, 2.25, 5.8, 2.5, lbl, predefined=True)
    return _save(fig, "lab4", "scheme_lab4.png")


def scheme_lab5() -> Path:
    """Схема параллельного ping (MSG_PEEK), traceroute (TTL) и 4-узлового стенда (ЛР 5)."""
    fig, ax = _new_canvas(6.4, 6.2, (0, 12.8), (0, 12.0))
    ax.text(6.4, 11.6, "Изолированная 4-узловая Linux-топология и демультиплексирование MSG_PEEK", ha="center", fontsize=9.1, weight="bold")

    _process(ax, 2.05, 9.95, 3.2, 1.45, "probe (клиент)\n172.30.1.10\nnet_a")
    _process(ax, 6.4, 9.95, 3.4, 1.55, "router (ip_forward=1)\n172.30.1.2 (net_a)\n172.30.2.2 (net_b)\ntcpdump -> .pcap")
    _process(ax, 10.85, 10.55, 3.1, 1.0, "target1: 172.30.2.20")
    _process(ax, 10.85, 9.25, 3.1, 1.0, "target2: 172.30.2.21")

    _arrow(ax, 3.65, 10.2, 4.7, 10.2)
    _arrow(ax, 4.7, 9.7, 3.65, 9.7, dashed=True)
    ax.text(4.18, 10.35, "TTL=1,2", fontsize=7.5, ha="center")
    ax.text(4.18, 9.32, "Type 11/0", fontsize=7.5, ha="center")

    _arrow(ax, 8.1, 10.2, 9.3, 10.55)
    _arrow(ax, 8.1, 9.65, 9.3, 9.25)

    _process(ax, 6.4, 7.6, 11.6, 1.1, "Общий RAW-сокет: socket(AF_INET, SOCK_RAW, IPPROTO_ICMP)\nPayload: magic «SPOIRS5!» + метка времени отправки (float64) + seq")

    for x, lbl in ((2.4, "Поток 1 (id_1)\nping / traceroute"), (6.4, "Поток 2 (id_2)\nping / traceroute"), (10.4, "Поток 3 (id_3)\nping / traceroute")):
        _arrow(ax, x, 7.05, x, 6.35)
        _process(ax, x, 5.8, 3.4, 1.05, lbl)
        _arrow(ax, x, 5.27, x, 4.65)

    _process(ax, 6.4, 3.95, 11.6, 1.35, "recvfrom(MSG_PEEK) под блокировкой: сверка owner_id\n(ICMP ID для Echo Reply или вложенный ICMP ID для ошибок)\nСовпал -> повторный recvfrom() без MSG_PEEK и delay = (t_rx - t_tx) / 2")
    _line(ax, 2.3, 2.78, 10.5, 2.78)
    _arrow(ax, 6.4, 3.27, 6.4, 2.78)
    for x, lbl in (
        (2.3, "ICMP Type 0\nEcho Reply\n(узел достигнут)"),
        (6.4, "ICMP Type 11\nTime Exceeded\n(промежуточный hop)"),
        (10.5, "ICMP Type 3\nHost/Net Unreachable\n(ошибка маршрута)"),
    ):
        _arrow(ax, x, 2.78, x, 2.25)
        _process(ax, x, 1.45, 3.7, 1.55, lbl)
    return _save(fig, "lab5", "scheme_lab5.png")


def scheme_lab6() -> Path:
    """Схема однорангового Broadcast/Multicast чата и управления группой (ЛР 6)."""
    fig, ax = _new_canvas(6.4, 5.8, (0, 12.8), (0, 11.2))
    _process(ax, 6.4, 10.3, 10.8, 1.12, "net_ifaces.py (ctypes getifaddrs)\nАвтоопределение интерфейса: IP, маска подсети, broadcast-адрес")
    _arrow(ax, 6.4, 9.74, 6.4, 9.1)
    _line(ax, 3.2, 9.1, 9.6, 9.1)
    _arrow(ax, 3.2, 9.1, 3.2, 8.48)
    _arrow(ax, 9.6, 9.1, 9.6, 8.48)

    _process(ax, 3.2, 7.62, 5.7, 1.65, "Broadcast-сокет (UDP)\nSO_BROADCAST, SO_REUSEPORT\nНазначение: <iface.broadcast>:port\nОбласть: локальный сегмент L2")
    _process(ax, 9.6, 7.62, 5.7, 1.65, "Multicast-сокет (UDP)\nIP_ADD_MEMBERSHIP / DROP_MEMBERSHIP\nГруппа: 239.255.42.x:port, TTL = 2\nПоддержка /leave и /join")

    _arrow(ax, 3.2, 6.8, 3.2, 6.08)
    _arrow(ax, 9.6, 6.8, 9.6, 6.08)
    _process(ax, 6.4, 5.35, 11.8, 1.4, "Диспетчер входящих пакетов ChatPeer (select по 2 сокетам)\nJSON-пакеты: HELLO / HERE / BYE (список IP) | CHAT | IGNORE / UNIGNORE")

    _arrow(ax, 6.4, 4.65, 6.4, 4.02)
    _line(ax, 2.35, 4.02, 10.45, 4.02)
    for x, lbl in (
        (2.35, "Узел A (alice)\nIP = 192.168.1.2\nИнициатор /ignore C"),
        (6.4, "Узел B (bob)\nПолучает IGNORE(C)\nОтбрасывает пакеты C"),
        (10.45, "Узел C (charlie)\n/leave -> вне multicast\n/join -> возврат"),
    ):
        _arrow(ax, x, 4.02, x, 3.4)
        _process(ax, x, 2.35, 3.7, 2.0, lbl)
    return _save(fig, "lab6", "scheme_lab6.png")


def scheme_lab7() -> Path:
    """Схема перекрытия вычислений и коммуникаций MPI Isend/Irecv vs Send/Recv (ЛР 7)."""
    fig, ax = _new_canvas(6.4, 5.6, (0, 12.6), (0, 10.6))
    ax.text(6.3, 10.15, "Сравнение временных диаграмм парных операций MPI (ЛР 7)", ha="center", fontsize=9.4, weight="bold")

    ax.text(0.4, 9.35, "1. Блокирующий режим (Send / Recv — последовательное ожидание):", fontsize=8.6, weight="bold")
    _process(ax, 1.35, 8.35, 1.9, 0.9, "Rank 0")
    _process(ax, 1.35, 7.25, 1.9, 0.9, "Rank 1..P-1")
    bars_b0 = [(2.5, 2.0, "Send B, A1"), (4.5, 2.2, "Ожидание\nRecv C1"), (6.7, 1.9, "Send B, A2"), (8.6, 1.8, "Recv C2"), (10.4, 1.8, "A0 @ B")]
    for x, w, t in bars_b0:
        _process(ax, x + w / 2, 8.35, w, 0.9, t, fs=8.0)
    bars_b1 = [(2.5, 2.0, "Recv B, A1"), (4.5, 2.2, "A1 @ B\nSend C1"), (6.7, 1.9, "Простой"), (8.6, 1.8, "A2 @ B"), (10.4, 1.8, "Простой")]
    for x, w, t in bars_b1:
        _process(ax, x + w / 2, 7.25, w, 0.9, t, fs=8.0)

    ax.text(0.4, 5.75, "2. Неблокирующий конвейер (Isend / Irecv / Waitall — перекрытие обмена и счёта):", fontsize=8.6, weight="bold")
    _process(ax, 1.35, 4.65, 1.9, 0.9, "Rank 0")
    _process(ax, 1.35, 3.55, 1.9, 0.9, "Rank 1..P-1\n(связь)")
    _process(ax, 1.35, 2.45, 1.9, 0.9, "Rank 1..P-1\n(счёт)")

    bars_n0 = [(2.5, 1.8, "Isend B,\nA_tiles"), (4.3, 1.5, "Irecv\nC_tiles"), (5.8, 2.8, "Счёт A0 @ B\n(параллельно)"), (8.6, 1.5, "Waitall")]
    for x, w, t in bars_n0:
        _process(ax, x + w / 2, 4.65, w, 0.9, t, fs=8.0)
    bars_n1 = [(2.5, 1.8, "Irecv B,\ntile 0"), (4.3, 1.8, "Irecv tile 1\n+ Isend C0"), (6.1, 1.8, "Irecv tile 2\n+ Isend C1"), (7.9, 2.2, "Isend C2, C3\nWaitall")]
    for x, w, t in bars_n1:
        _process(ax, x + w / 2, 3.55, w, 0.9, t, fs=7.8)
    bars_n2 = [(4.3, 1.45, "tile 0 @ B"), (5.75, 1.45, "tile 1 @ B"), (7.2, 1.45, "tile 2 @ B"), (8.65, 1.45, "tile 3 @ B")]
    for x, w, t in bars_n2:
        _process(ax, x + w / 2, 2.45, w, 0.9, t, fs=7.8)

    _arrow(ax, 2.5, 1.4, 11.9, 1.4)
    ax.text(11.9, 1.02, "Время t (сокращение за счёт перекрытия)", ha="right", fontsize=8.4)
    return _save(fig, "lab7", "scheme_lab7.png")


def scheme_lab8() -> Path:
    """Схема разбиения MPI_COMM_WORLD на случайные группы и коллективных операций (ЛР 8)."""
    fig, ax = _new_canvas(6.4, 6.0, (0, 12.8), (0, 11.5))
    _process(ax, 6.4, 10.65, 9.8, 1.08, "MPI_COMM_WORLD (P процессов, ранги 0 .. P-1)\nГенерация G случайных непустых групп -> bcast(groups)")
    _arrow(ax, 6.4, 10.11, 6.4, 9.45)
    _process(ax, 6.4, 8.85, 9.8, 1.12, "world_group.Incl(members) -> world.Create_group(sub_group)\nИзолированный коммуникатор group_comm для каждой группы")

    _line(ax, 2.35, 7.72, 10.45, 7.72)
    _arrow(ax, 6.4, 8.29, 6.4, 7.72)
    for x, title in ((2.35, "Группа 0\n(случайные ранги)"), (6.4, "Группа 1\n(случайные ранги)"), (10.45, "Группа G-1\n(случайные ранги)")):
        _arrow(ax, x, 7.72, x, 7.15)
        _process(ax, x, 6.5, 3.6, 1.2, title)
        _arrow(ax, x, 5.9, x, 5.35)
        _process(ax, x, 4.18, 3.6, 2.25, "1. Bcast(B, root=0)\n2. Scatterv(A -> A_i)\n3. C_i = A_i @ B\n4. Gatherv(C_i -> C)\n5. Замер MPI.Wtime()", predefined=True)
        _line(ax, x, 3.05, x, 2.45)

    _line(ax, 2.35, 2.45, 10.45, 2.45)
    _arrow(ax, 6.4, 2.45, 6.4, 1.9)
    _process(ax, 6.4, 1.22, 10.2, 1.2, "Сбор статистики на world rank 0 (world.gather)\nСверка точности max|C - A@B| и сравнение с парными операциями ЛР 7")
    return _save(fig, "lab8", "scheme_lab8.png")


def scheme_lab9() -> Path:
    """Схема параллельного чтения и записи матриц через MPI-IO по группам (ЛР 9)."""
    fig, ax = _new_canvas(6.4, 6.0, (0, 12.8), (0, 11.5))
    _data(ax, 3.3, 10.5, 4.8, 1.12, "Входной файл matrix_A.bin\n(N x N float64, 8*N^2 Б)")
    _data(ax, 9.5, 10.5, 4.8, 1.12, "Входной файл matrix_B.bin\n(N x N float64, 8*N^2 Б)")

    _arrow(ax, 3.3, 9.94, 3.3, 9.02)
    _arrow(ax, 9.5, 9.94, 9.5, 9.02)
    _process(ax, 6.4, 8.25, 11.6, 1.45, "MPI.File.Open(group_comm, ..., MODE_RDONLY)\nКаждый процесс r группы читает свою полосу строк A: offset = row_start(r) * N * 8\nRead_at_all(offset, A_local)  и  Read_at_all(0, B_full)")

    _arrow(ax, 6.4, 7.52, 6.4, 6.88)
    _line(ax, 3.3, 6.88, 9.5, 6.88)
    for x, lbl in (
        (3.3, "Группа 0 (ранги r_0..r_k)\nC_local = A_local @ B_full"),
        (9.5, "Группа g (ранги r_0..r_m)\nC_local = A_local @ B_full"),
    ):
        _arrow(ax, x, 6.88, x, 6.32)
        _process(ax, x, 5.58, 5.4, 1.4, lbl, predefined=True)
        _arrow(ax, x, 4.88, x, 4.22)

    _process(ax, 3.3, 3.48, 5.4, 1.42, "MPI.File.Open(MODE_WRONLY|CREATE)\nWrite_at_all(offset_r, C_local)\nSync() -> Close()")
    _process(ax, 9.5, 3.48, 5.4, 1.42, "MPI.File.Open(MODE_WRONLY|CREATE)\nWrite_at_all(offset_r, C_local)\nSync() -> Close()")

    _arrow(ax, 3.3, 2.77, 3.3, 2.15)
    _arrow(ax, 9.5, 2.77, 9.5, 2.15)
    _data(ax, 3.3, 1.48, 4.9, 1.12, "result_group_0.bin\n(записан параллельно)")
    _data(ax, 9.5, 1.48, 4.9, 1.12, "result_group_g.bin\n(записан параллельно)")
    return _save(fig, "lab9", "scheme_lab9.png")


def build_all() -> list[Path]:
    builders = [
        scheme_lab1,
        scheme_lab2,
        scheme_lab3,
        scheme_lab4,
        scheme_lab5,
        scheme_lab6,
        scheme_lab7,
        scheme_lab8,
        scheme_lab9,
    ]
    paths = [fn() for fn in builders]
    for p in paths:
        print("Generated diagram:", p.relative_to(ROOT))
    return paths


if __name__ == "__main__":
    build_all()
