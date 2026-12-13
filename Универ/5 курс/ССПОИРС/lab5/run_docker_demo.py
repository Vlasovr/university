#!/usr/bin/env python3
"""Сквозная проверка ЛР 5 в изолированной 4-узловой Linux Docker-сети с захватом .pcap."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
COMPOSE_FILE = LAB_DIR / "docker" / "docker-compose.yml"
RESULTS_DIR = LAB_DIR / "results"


def _run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, text=True, capture_output=True, check=check)


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    compose = ["docker", "compose", "-f", str(COMPOSE_FILE)]
    print("[lab5] Building and starting 4-node Linux topology (probe -> router -> target1/target2)...")
    _run(compose + ["up", "-d", "--build"])
    time.sleep(2.0)

    pcap_in_container = "/tmp/lab5_icmp.pcap"
    pcap_host = RESULTS_DIR / "icmp_capture.pcap"

    try:
        # Запускаем tcpdump на маршрутизаторе (-U: построчная запись каждого пакета, PID сохраняем для мягкого SIGINT)
        _run(
            compose
            + [
                "exec",
                "-d",
                "router",
                "sh",
                "-c",
                f"tcpdump -U -i any -w {pcap_in_container} icmp & echo $! > /tmp/tcpdump.pid; wait",
            ]
        )
        time.sleep(0.5)

        # 1. Параллельный ping сразу 3 узлов (router + target1 + target2) с MSG_PEEK
        print("[lab5] Running parallel ping (3 hosts concurrently)...")
        ping_proc = _run(
            compose
            + [
                "exec",
                "-T",
                "probe",
                "python3",
                "/app/main.py",
                "ping",
                "172.30.1.2",
                "172.30.2.20",
                "172.30.2.21",
                "--count",
                "5",
                "--interval",
                "0.1",
                "--json",
                "/tmp/ping.json",
            ]
        )
        print(ping_proc.stdout)

        # 2. Traceroute до 2 целевых узлов (через router -> Time Exceeded + Echo Reply)
        #    и до несуществующего узла в подсети net_b (172.30.2.99 -> Host Unreachable)
        print("[lab5] Running traceroute (multi-hop + unreachable)...")
        tr_proc = _run(
            compose
            + [
                "exec",
                "-T",
                "probe",
                "python3",
                "/app/main.py",
                "traceroute",
                "172.30.2.20",
                "172.30.2.21",
                "172.30.2.99",
                "--max-hops",
                "4",
                "--probes",
                "2",
                "--timeout",
                "1.5",
                "--json",
                "/tmp/traceroute.json",
            ],
            check=False,
        )
        print(tr_proc.stdout)

        time.sleep(0.6)
        _run(
            compose
            + [
                "exec",
                "-T",
                "router",
                "sh",
                "-c",
                "kill -INT $(cat /tmp/tcpdump.pid) 2>/dev/null || true",
            ],
            check=False,
        )
        time.sleep(0.6)

        # 3. Копируем JSON и .pcap на хост + запускаем защитный audit через tshark
        ping_json = json.loads(_run(compose + ["exec", "-T", "probe", "cat", "/tmp/ping.json"]).stdout)
        tr_json = json.loads(_run(compose + ["exec", "-T", "probe", "cat", "/tmp/traceroute.json"]).stdout)

        router_cid = _run(compose + ["ps", "-q", "router"]).stdout.strip()
        _run(["docker", "cp", f"{router_cid}:{pcap_in_container}", str(pcap_host)])

        audit_proc = _run(
            compose
            + [
                "exec",
                "-T",
                "router",
                "python3",
                "/app/main.py",
                "audit",
                "--pcap",
                pcap_in_container,
                "--json",
                "/tmp/audit.json",
            ]
        )
        audit_json = json.loads(_run(compose + ["exec", "-T", "router", "cat", "/tmp/audit.json"]).stdout)

        # Проверяем критерии приёмки
        assert ping_json["ok"], "Parallel ping failed"
        assert all(h["received"] == 5 for h in ping_json["hosts"]), "Expected 5/5 ping replies per host"

        route_t1 = tr_json["routes"][0]
        assert route_t1["reached"], "Traceroute did not reach target1"
        statuses_t1 = [h["status"] for h in route_t1["hops"]]
        assert "time_exceeded" in statuses_t1 and "echo_reply" in statuses_t1, f"Unexpected hops: {statuses_t1}"

        route_unreach = tr_json["routes"][2]
        statuses_u = [h["status"] for h in route_unreach["hops"]]
        assert "time_exceeded" in statuses_u, f"Expected router hop on unreachable route: {statuses_u}"

        assert audit_json["pcap_analysis"]["ok"], "tshark pcap analysis failed"
        assert audit_json["pcap_analysis"]["icmp_packets_total"] >= 20

        combined = {
            "lab": "lab5",
            "ok": True,
            "topology": {
                "probe": "172.30.1.10 (net_a)",
                "router": "172.30.1.2 (net_a) <-> 172.30.2.2 (net_b)",
                "target1": "172.30.2.20 (net_b)",
                "target2": "172.30.2.21 (net_b)",
                "unreachable_probe": "172.30.2.99 (net_b, no host)",
            },
            "parallel_ping": ping_json,
            "traceroute": tr_json,
            "defensive_audit": audit_json,
        }
        out_file = RESULTS_DIR / "metrics.json"
        out_file.write_text(json.dumps(combined, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[lab5] Verification PASSED! Saved {out_file} and {pcap_host}")
        return 0
    finally:
        _run(compose + ["down", "-v"], check=False)


if __name__ == "__main__":
    sys.exit(main())
