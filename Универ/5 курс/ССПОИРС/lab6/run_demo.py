#!/usr/bin/env python3
"""Автоматическая сквозная проверка ЛР 6 (Broadcast + Multicast одноранговый чат)."""

from __future__ import annotations

import json
import socket
import sys
import time
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from net_ifaces import list_ipv4_interfaces, select_interface
from peer import ChatPeer
from protocol import MessageType, TransportMode


def _pick_free_udp_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def _wait_until(predicate, timeout: float = 3.0, step: float = 0.002) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(step)
    return predicate()


def run_verification(save_json: bool = True) -> dict:
    ifaces = list_ipv4_interfaces()
    active_iface = select_interface()
    bcast_port = _pick_free_udp_port()
    mcast_port = _pick_free_udp_port()
    while mcast_port == bcast_port:
        mcast_port = _pick_free_udp_port()
    mcast_group = "239.255.42.106"

    # Для локальной демонстрации 3 узлов на одном хосте задаём различимые логические IP участников
    # при использовании реальных сокетов SO_BROADCAST и IP_ADD_MEMBERSHIP на выбранном интерфейсе.
    alice = ChatPeer(
        name="alice",
        mode=TransportMode.BOTH,
        iface_name=active_iface.name,
        broadcast_port=bcast_port,
        multicast_group=mcast_group,
        multicast_port=mcast_port,
        advertised_ip=active_iface.ip,
    )
    bob = ChatPeer(
        name="bob",
        mode=TransportMode.BOTH,
        iface_name=active_iface.name,
        broadcast_port=bcast_port,
        multicast_group=mcast_group,
        multicast_port=mcast_port,
        advertised_ip="10.250.6.2",
    )
    charlie = ChatPeer(
        name="charlie",
        mode=TransportMode.BOTH,
        iface_name=active_iface.name,
        broadcast_port=bcast_port,
        multicast_group=mcast_group,
        multicast_port=mcast_port,
        advertised_ip="10.250.6.3",
    )

    peers = (alice, bob, charlie)
    try:
        for p in peers:
            p.start()
        time.sleep(0.25)
        for p in peers:
            p.send_discovery(MessageType.HELLO)

        discovered_ok = _wait_until(
            lambda: all(len(p.get_peers()) >= 2 for p in peers),
            timeout=3.0,
        )
        if not discovered_ok:
            raise AssertionError("Узлы не обнаружили друг друга через HELLO/HERE")

        discovered_snapshot = {
            p.name: [e.to_dict() for e in p.get_peers()] for p in peers
        }

        # 1. Broadcast
        t0 = time.perf_counter()
        alice.send_chat("hello_broadcast", channel=TransportMode.BROADCAST)
        bcast_ok = _wait_until(
            lambda: any(m["text"] == "hello_broadcast" and m["channel"] == "broadcast" for m in bob.received_messages)
            and any(m["text"] == "hello_broadcast" and m["channel"] == "broadcast" for m in charlie.received_messages),
            timeout=2.5,
        )
        bcast_ms = (time.perf_counter() - t0) * 1000.0
        if not bcast_ok:
            raise AssertionError("Broadcast-сообщение не доставлено всем участникам")

        # 2. Multicast
        t0 = time.perf_counter()
        bob.send_chat("hello_multicast", channel=TransportMode.MULTICAST)
        mcast_ok = _wait_until(
            lambda: any(m["text"] == "hello_multicast" and m["channel"] == "multicast" for m in alice.received_messages)
            and any(m["text"] == "hello_multicast" and m["channel"] == "multicast" for m in charlie.received_messages),
            timeout=2.5,
        )
        mcast_ms = (time.perf_counter() - t0) * 1000.0
        if not mcast_ok:
            raise AssertionError("Multicast-сообщение не доставлено всем участникам")

        # 3. Самостоятельный выход из multicast-группы (charlie)
        assert charlie.leave_multicast(), "charlie не смог выйти из multicast-группы"
        time.sleep(0.2)
        bob.send_chat("mcast_while_charlie_out", channel=TransportMode.MULTICAST)
        alice_got_after_leave = _wait_until(
            lambda: any(m["text"] == "mcast_while_charlie_out" for m in alice.received_messages),
            timeout=2.0,
        )
        time.sleep(0.3)
        charlie_missed_as_expected = not any(
            m["text"] == "mcast_while_charlie_out" for m in charlie.received_messages
        )
        if not (alice_got_after_leave and charlie_missed_as_expected):
            raise AssertionError("Проверка выхода из multicast-группы не пройдена")

        # Возврат charlie в multicast-группу
        assert charlie.join_multicast(), "charlie не смог вернуться в multicast-группу"
        time.sleep(0.2)
        bob.send_chat("mcast_after_rejoin", channel=TransportMode.MULTICAST)
        rejoin_ok = _wait_until(
            lambda: any(m["text"] == "mcast_after_rejoin" for m in charlie.received_messages),
            timeout=2.0,
        )
        if not rejoin_ok:
            raise AssertionError("После повторного /join charlie не получил multicast-сообщение")

        # 4. Принудительное игнорирование хоста (alice -> propagate -> bob тоже игнорирует charlie)
        alice.ignore_host(charlie.advertised_ip, propagate=True)
        propagate_ok = _wait_until(
            lambda: charlie.advertised_ip in bob.get_ignored_hosts(),
            timeout=2.0,
        )
        if not propagate_ok:
            raise AssertionError("Команда принудительного игнорирования не применилась на других узлах")

        charlie.send_chat("blocked_from_charlie", channel=TransportMode.MULTICAST)
        dropped_ok = _wait_until(
            lambda: any(m["text"] == "blocked_from_charlie" for m in alice.dropped_ignored)
            and any(m["text"] == "blocked_from_charlie" for m in bob.dropped_ignored),
            timeout=2.0,
        )
        if not dropped_ok:
            raise AssertionError("Сообщение от игнорируемого хоста не было отброшено")
        if any(m["text"] == "blocked_from_charlie" for m in alice.received_messages + bob.received_messages):
            raise AssertionError("Сообщение от игнорируемого хоста попало в принятые")

        # 5. Снятие игнорирования
        alice.unignore_host(charlie.advertised_ip, propagate=True)
        unignore_ok = _wait_until(
            lambda: charlie.advertised_ip not in bob.get_ignored_hosts(),
            timeout=2.0,
        )
        if not unignore_ok:
            raise AssertionError("Снятие игнорирования не применилось на других узлах")

        charlie.send_chat("unblocked_from_charlie", channel=TransportMode.MULTICAST)
        resumed_ok = _wait_until(
            lambda: any(m["text"] == "unblocked_from_charlie" for m in alice.received_messages)
            and any(m["text"] == "unblocked_from_charlie" for m in bob.received_messages),
            timeout=2.0,
        )
        if not resumed_ok:
            raise AssertionError("После снятия игнорирования сообщения charlie не доставляются")

        result = {
            "lab": "lab6",
            "ok": True,
            "interface": active_iface.to_dict(),
            "all_interfaces": [i.to_dict() for i in ifaces],
            "broadcast_port": bcast_port,
            "multicast_group": mcast_group,
            "multicast_port": mcast_port,
            "discovered_peers": discovered_snapshot,
            "checks": {
                "auto_interface_discovery": True,
                "peer_discovery_3_nodes": discovered_ok,
                "broadcast_delivery": bcast_ok,
                "broadcast_latency_ms": round(bcast_ms, 2),
                "multicast_delivery": mcast_ok,
                "multicast_latency_ms": round(mcast_ms, 2),
                "multicast_self_leave": alice_got_after_leave and charlie_missed_as_expected,
                "multicast_rejoin": rejoin_ok,
                "forced_ignore_propagated": propagate_ok and dropped_ok,
                "forced_unignore_restored": unignore_ok and resumed_ok,
            },
            "stats": {
                "alice_received": len(alice.received_messages),
                "bob_received": len(bob.received_messages),
                "charlie_received": len(charlie.received_messages),
                "alice_dropped_ignored": len(alice.dropped_ignored),
                "bob_dropped_ignored": len(bob.dropped_ignored),
            },
        }
    finally:
        for p in peers:
            p.stop()

    if save_json:
        out_dir = LAB_DIR / "results"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "demo_results.json"
        out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    return result


if __name__ == "__main__":
    res = run_verification(save_json=True)
    print(json.dumps(res, ensure_ascii=False, indent=2))
