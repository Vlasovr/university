#!/usr/bin/env python3
"""Единый CLI для ЛР 5: параллельный ping (MSG_PEEK), traceroute (TTL) и аудит ICMP/IPv4."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from inspector import analyze_pcap_with_tshark, inspect_os_icmp_hardening
from ping_tool import run_parallel_ping
from traceroute_tool import run_parallel_traceroute


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ЛР 5: параллельный ping, traceroute и анализ ICMP/IPv4")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ping = sub.add_parser("ping", help="Параллельный ICMP ping нескольких хостов (MSG_PEEK)")
    p_ping.add_argument("hosts", nargs="+", help="Список хостов/IP для параллельного пинга")
    p_ping.add_argument("--count", type=int, default=4)
    p_ping.add_argument("--timeout", type=float, default=1.5)
    p_ping.add_argument("--interval", type=float, default=0.15)
    p_ping.add_argument("--json", dest="json_out", default=None)

    p_tr = sub.add_parser("traceroute", help="Определение маршрута до хостов через модификацию TTL")
    p_tr.add_argument("hosts", nargs="+", help="Список целевых хостов/IP")
    p_tr.add_argument("--max-hops", type=int, default=12)
    p_tr.add_argument("--probes", type=int, default=2)
    p_tr.add_argument("--timeout", type=float, default=1.2)
    p_tr.add_argument("--json", dest="json_out", default=None)

    p_audit = sub.add_parser("audit", help="Защитный аудит ОС и разбор .pcap дампа через tshark")
    p_audit.add_argument("--pcap", default=None, help="Путь к .pcap файлу для разбора IPv4/ICMP")
    p_audit.add_argument("--json", dest="json_out", default=None)

    return parser.parse_args()


def _print_ping(res: dict) -> None:
    print(f"Параллельный ping ({res['hosts_count']} хостов, время {res['elapsed_s']} с):")
    for item in res["hosts"]:
        if not item.get("ok"):
            print(f"  [FAIL] {item['host']}: {item.get('error', 'нет ответа')}")
            continue
        print(
            f"  [OK] {item['host']} ({item['ip']}) | id=0x{item['icmp_id']:04x} | "
            f"rx={item['received']}/{item['transmitted']} (loss {item['loss_pct']}%) | "
            f"RTT avg={item['rtt_avg_ms']} мс | delay=(t_rx-t_tx)/2={item['one_way_avg_ms']} мс | "
            f"MSG_PEEK={item['total_msg_peek_calls']}"
        )


def _print_traceroute(res: dict) -> None:
    print(f"Traceroute ({res['hosts_count']} маршрутов, время {res['elapsed_s']} с):")
    for route in res["routes"]:
        print(f"  Маршрут до {route['host']} ({route.get('target_ip', '?')}):")
        for hop in route.get("hops", []):
            rtts = [f"{p['rtt_ms']} мс" if p.get("rtt_ms") is not None else "*" for p in hop["probes"]]
            ip_str = hop["responder_ip"] or "*"
            print(f"    TTL={hop['ttl']:<2}  {ip_str:<16}  [{hop['status']:<16}]  {', '.join(rtts)}")


def main() -> int:
    args = parse_args()
    try:
        if args.command == "ping":
            res = run_parallel_ping(args.hosts, count=args.count, timeout=args.timeout, interval=args.interval)
            _print_ping(res)
        elif args.command == "traceroute":
            res = run_parallel_traceroute(
                args.hosts, max_hops=args.max_hops, probes_per_hop=args.probes, timeout=args.timeout
            )
            _print_traceroute(res)
        else:
            res = {"hardening": inspect_os_icmp_hardening()}
            if args.pcap:
                res["pcap_analysis"] = analyze_pcap_with_tshark(args.pcap)
            print(json.dumps(res, ensure_ascii=False, indent=2))
    except PermissionError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    if getattr(args, "json_out", None):
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    return 0 if res.get("ok", True) else 1


if __name__ == "__main__":
    sys.exit(main())
