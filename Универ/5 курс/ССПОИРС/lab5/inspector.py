"""Защитный анализатор заголовков IPv4/ICMP, дампов tshark/pcap и защиты от Smurf (ЛР 5)."""

from __future__ import annotations

import ipaddress
import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import List


def inspect_os_icmp_hardening() -> dict:
    """Проверяет системные параметры ОС, защищающие от широковещательных ICMP-атак (Smurf)."""
    system = platform.system()
    params = {}
    if system == "Linux":
        checks = {
            "icmp_echo_ignore_broadcasts": "/proc/sys/net/ipv4/icmp_echo_ignore_broadcasts",
            "rp_filter_all": "/proc/sys/net/ipv4/conf/all/rp_filter",
            "rp_filter_default": "/proc/sys/net/ipv4/conf/default/rp_filter",
            "ip_forward": "/proc/sys/net/ipv4/ip_forward",
        }
        for key, path in checks.items():
            if os.path.exists(path):
                params[key] = Path(path).read_text(encoding="utf-8").strip()
    elif system == "Darwin":
        for sysctl_key in ("net.inet.icmp.bmcastecho", "net.inet.ip.forwarding"):
            try:
                val = subprocess.check_output(["sysctl", "-n", sysctl_key], text=True, stderr=subprocess.DEVNULL).strip()
                params[sysctl_key] = val
            except Exception:
                pass
    return {
        "os": system,
        "kernel_params": params,
        "smurf_broadcast_protected": (
            params.get("icmp_echo_ignore_broadcasts") == "1"
            or params.get("net.inet.icmp.bmcastecho") == "0"
        ),
        "mitigations": [
            "RFC 2644: запретить направленную широковещательную маршрутизацию (no ip directed-broadcast)",
            "Хосты: игнорировать широковещательные ICMP Echo (net.ipv4.icmp_echo_ignore_broadcasts=1 / bmcastecho=0)",
            "BCP 38 / uRPF: фильтрация входящих пакетов по обратному маршруту (rp_filter=1)",
            "Rate-limiting ICMP на пограничных маршрутизаторах и мониторинг аномалий в Wireshark/tshark",
        ],
    }


def analyze_pcap_with_tshark(pcap_path: str | Path) -> dict:
    """Разбирает захваченный .pcap через tshark: поля IPv4/ICMP и поиск broadcast-ICMP аномалий."""
    tshark = shutil.which("tshark")
    pcap = Path(pcap_path)
    if not tshark:
        return {"ok": False, "error": "tshark не найден в PATH"}
    if not pcap.exists():
        return {"ok": False, "error": f"Файл дампа не найден: {pcap}"}

    cmd = [
        tshark,
        "-r",
        str(pcap),
        "-Y",
        "icmp",
        "-T",
        "fields",
        "-e",
        "frame.number",
        "-e",
        "frame.time_relative",
        "-e",
        "ip.src",
        "-e",
        "ip.dst",
        "-e",
        "ip.ttl",
        "-e",
        "ip.len",
        "-e",
        "icmp.type",
        "-e",
        "icmp.code",
        "-e",
        "icmp.ident",
        "-e",
        "icmp.seq",
    ]
    out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
    packets: List[dict] = []
    type_counts: dict[str, int] = {}
    broadcast_echo_alerts = []

    for line in out.splitlines():
        cols = line.split("\t")
        if len(cols) < 10:
            continue
        rec = {
            "frame": int(cols[0]) if cols[0].isdigit() else cols[0],
            "time_rel_s": round(float(cols[1]), 6) if cols[1] else 0.0,
            "ip_src": cols[2],
            "ip_dst": cols[3],
            "ip_ttl": int(cols[4]) if cols[4].isdigit() else None,
            "ip_len": int(cols[5]) if cols[5].isdigit() else None,
            "icmp_type": cols[6],
            "icmp_code": cols[7],
            "icmp_ident": cols[8],
            "icmp_seq": cols[9],
        }
        packets.append(rec)
        tkey = rec["icmp_type"] or "unknown"
        type_counts[tkey] = type_counts.get(tkey, 0) + 1

        # Защитная проверка на признак Smurf-усиления: ICMP Echo Request на широковещательный адрес
        try:
            dst_addr = ipaddress.IPv4Address(rec["ip_dst"])
            if rec["icmp_type"] == "8" and (str(dst_addr).endswith(".255") or dst_addr == ipaddress.IPv4Address("255.255.255.255")):
                broadcast_echo_alerts.append(rec)
        except ValueError:
            pass

    return {
        "ok": True,
        "pcap_path": str(pcap),
        "icmp_packets_total": len(packets),
        "icmp_type_counts": type_counts,
        "broadcast_echo_alerts": len(broadcast_echo_alerts),
        "sample_packets": packets[:20],
    }
