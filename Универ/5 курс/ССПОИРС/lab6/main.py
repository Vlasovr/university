#!/usr/bin/env python3
"""Интерактивный CLI однорангового UDP-чата (Broadcast + Multicast, ЛР 6)."""

from __future__ import annotations

import argparse
import sys

from net_ifaces import list_ipv4_interfaces
from peer import (
    ChatPeer,
    DEFAULT_BROADCAST_PORT,
    DEFAULT_MULTICAST_GROUP,
    DEFAULT_MULTICAST_PORT,
)
from protocol import TransportMode


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ЛР 6: одноранговый UDP-чат (Broadcast + Multicast)")
    parser.add_argument("--name", default=None, help="Имя участника в чате")
    parser.add_argument(
        "--mode",
        choices=[TransportMode.BROADCAST, TransportMode.MULTICAST, TransportMode.BOTH],
        default=TransportMode.BOTH,
        help="Режим передачи по умолчанию",
    )
    parser.add_argument("--iface", default=None, help="Имя или IP сетевого интерфейса")
    parser.add_argument("--bcast-port", type=int, default=DEFAULT_BROADCAST_PORT)
    parser.add_argument("--mcast-group", default=DEFAULT_MULTICAST_GROUP)
    parser.add_argument("--mcast-port", type=int, default=DEFAULT_MULTICAST_PORT)
    parser.add_argument("--list-ifaces", action="store_true", help="Показать сетевые интерфейсы и выйти")
    return parser.parse_args()


def print_interfaces() -> None:
    print("Найденные IPv4-интерфейсы:")
    for item in list_ipv4_interfaces():
        kind = "loopback" if item.is_loopback else "lan"
        print(f"  {item.name:<10} IP={item.ip:<15} MASK={item.netmask:<15} BCAST={item.broadcast:<15} ({kind})")


def format_event(kind: str, payload: dict) -> None:
    if kind == "chat":
        print(f"\r[{payload['channel']}] {payload['name']} ({payload['ip']}): {payload['text']}")
    elif kind == "system":
        print(f"\r[info] {payload['message']}")
    elif kind == "force_ignore":
        print(f"\r[ignore] {payload['by']} активировал игнорирование {payload['target_ip']}")
    elif kind == "force_unignore":
        print(f"\r[ignore] {payload['by']} снял игнорирование {payload['target_ip']}")
    elif kind == "peer_left":
        print(f"\r[leave] {payload['name']} ({payload['ip']}) вышел из чата")
    print("> ", end="", flush=True)


def handle_command(peer: ChatPeer, line: str) -> bool:
    parts = line.split(maxsplit=2)
    cmd = parts[0].lower()
    if cmd in ("/quit", "/exit"):
        return False
    if cmd == "/help":
        print("Команды: /peers, /ifaces, /join, /leave, /mode <broadcast|multicast|both>, /ignore <ip> [local], /unignore <ip> [local], /quit")
    elif cmd == "/peers":
        peers = peer.get_peers()
        print(f"Активные участники ({len(peers)}):")
        for entry in peers:
            print(f"  - {entry.name} | IP={entry.ip} | каналы={','.join(sorted(entry.channels))}")
    elif cmd == "/ifaces":
        print_interfaces()
    elif cmd == "/join":
        print("Вход в multicast выполнен." if peer.join_multicast() else "Уже в multicast-группе.")
    elif cmd == "/leave":
        print("Выход из multicast выполнен." if peer.leave_multicast() else "Узел уже вне группы.")
    elif cmd == "/mode" and len(parts) >= 2 and parts[1] in (TransportMode.BROADCAST, TransportMode.MULTICAST, TransportMode.BOTH):
        peer.mode = parts[1]
        print(f"Активный режим отправки: {peer.mode}")
    elif cmd == "/ignore" and len(parts) >= 2:
        propagate = not (len(parts) >= 3 and parts[2].lower() == "local")
        peer.ignore_host(parts[1], propagate=propagate)
        print(f"Игнорирование {parts[1]} включено ({'для всех' if propagate else 'локально'}).")
    elif cmd == "/unignore" and len(parts) >= 2:
        propagate = not (len(parts) >= 3 and parts[2].lower() == "local")
        peer.unignore_host(parts[1], propagate=propagate)
        print(f"Игнорирование {parts[1]} снято.")
    elif cmd == "/ignored":
        print("Список игнорируемых:", ", ".join(peer.get_ignored_hosts()) or "пусто")
    else:
        print("Неизвестная команда. Введите /help.")
    return True


def main() -> int:
    args = parse_args()
    if args.list_ifaces:
        print_interfaces()
        return 0

    peer = ChatPeer(
        name=args.name,
        mode=args.mode,
        iface_name=args.iface,
        broadcast_port=args.bcast_port,
        multicast_group=args.mcast_group,
        multicast_port=args.mcast_port,
        on_event=format_event,
    )
    peer.start()
    print(
        f"Запущен узел '{peer.name}' | интерфейс={peer.iface.name} "
        f"IP={peer.iface.ip} MASK={peer.iface.netmask} BCAST={peer.iface.broadcast} | "
        f"MCAST={peer.multicast_group}:{peer.multicast_port} | режим={peer.mode}"
    )
    print("Введите сообщение или /help для списка команд.")
    try:
        while True:
            line = input("> ").strip()
            if not line:
                continue
            if line.startswith("/"):
                if not handle_command(peer, line):
                    break
            else:
                try:
                    peer.send_chat(line)
                except RuntimeError as exc:
                    print(f"[ошибка] {exc}")
    except (KeyboardInterrupt, EOFError):
        print("")
    finally:
        peer.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
