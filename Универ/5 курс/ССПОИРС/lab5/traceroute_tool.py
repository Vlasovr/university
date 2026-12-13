"""Определение маршрута traceroute с модификацией TTL IP-заголовка (ЛР 5)."""

from __future__ import annotations

import socket
import threading
import time
from typing import Dict, List

from packets import (
    DEST_UNREACH_CODES,
    ICMP_DEST_UNREACH,
    ICMP_ECHO_REPLY,
    ICMP_TIME_EXCEEDED,
    TIME_EXCEEDED_CODES,
    ICMPMessage,
    IPv4Header,
    build_echo_request,
)
from raw_socket import RawIcmpSocket


def _handle_echo_reply(ip_hdr: IPv4Header, icmp_msg: ICMPMessage, rtt_ms: float) -> dict:
    return {
        "status": "echo_reply",
        "responder_ip": ip_hdr.src_ip,
        "icmp_type": icmp_msg.icmp_type,
        "icmp_code": icmp_msg.icmp_code,
        "rtt_ms": round(rtt_ms, 3),
        "one_way_delay_ms": round(rtt_ms / 2.0, 3),
        "detail": "Достигнут целевой узел (Echo Reply)",
        "terminal": True,
    }


def _handle_time_exceeded(ip_hdr: IPv4Header, icmp_msg: ICMPMessage, rtt_ms: float) -> dict:
    desc = TIME_EXCEEDED_CODES.get(icmp_msg.icmp_code, f"код {icmp_msg.icmp_code}")
    return {
        "status": "time_exceeded",
        "responder_ip": ip_hdr.src_ip,
        "icmp_type": icmp_msg.icmp_type,
        "icmp_code": icmp_msg.icmp_code,
        "rtt_ms": round(rtt_ms, 3),
        "one_way_delay_ms": round(rtt_ms / 2.0, 3),
        "detail": desc,
        "terminal": False,
    }


def _handle_dest_unreachable(ip_hdr: IPv4Header, icmp_msg: ICMPMessage, rtt_ms: float) -> dict:
    desc = DEST_UNREACH_CODES.get(icmp_msg.icmp_code, f"код {icmp_msg.icmp_code}")
    return {
        "status": "host_unreachable",
        "responder_ip": ip_hdr.src_ip,
        "icmp_type": icmp_msg.icmp_type,
        "icmp_code": icmp_msg.icmp_code,
        "rtt_ms": round(rtt_ms, 3),
        "one_way_delay_ms": round(rtt_ms / 2.0, 3),
        "detail": desc,
        "terminal": True,
    }


HANDLERS = {
    ICMP_ECHO_REPLY: _handle_echo_reply,
    ICMP_TIME_EXCEEDED: _handle_time_exceeded,
    ICMP_DEST_UNREACH: _handle_dest_unreachable,
}


def _trace_single_host(
    raw_sock: RawIcmpSocket,
    host: str,
    index: int,
    max_hops: int,
    probes_per_hop: int,
    timeout: float,
    out_results: Dict[str, dict],
    lock: threading.Lock,
) -> None:
    try:
        target_ip = socket.gethostbyname(host)
    except socket.gaierror as exc:
        with lock:
            out_results[host] = {"host": host, "ok": False, "error": f"Ошибка DNS: {exc}"}
        return

    icmp_id = ((threading.get_ident() ^ (index * 1140071481)) & 0x7FFF) | 0x2000
    hops = []
    reached = False
    unreachable = False
    seq = 0

    for ttl in range(1, max_hops + 1):
        hop_probes = []
        hop_terminal = False
        hop_status = "timeout"
        hop_ip = None

        for _ in range(probes_per_hop):
            seq += 1
            t_send = time.time()
            pkt = build_echo_request(identifier=icmp_id, sequence=seq, send_ts=t_send)
            raw_sock.send_icmp(target_ip, pkt, ttl=ttl)

            res = raw_sock.recv_for_owner(
                expected_id=icmp_id,
                expected_seq=seq,
                timeout=timeout,
                allowed_types=(ICMP_ECHO_REPLY, ICMP_TIME_EXCEEDED, ICMP_DEST_UNREACH),
            )
            if res is None:
                hop_probes.append({"seq": seq, "status": "timeout", "rtt_ms": None})
                continue

            ip_hdr, icmp_msg, t_recv, peeks = res
            origin_ts = icmp_msg.origin_timestamp if icmp_msg.origin_timestamp is not None else t_send
            rtt_ms = max(0.0, (t_recv - origin_ts) * 1000.0)
            handler = HANDLERS[icmp_msg.icmp_type]
            event = handler(ip_hdr, icmp_msg, rtt_ms)
            event["seq"] = seq
            event["msg_peek_calls"] = peeks
            hop_probes.append(event)

            hop_ip = event["responder_ip"]
            hop_status = event["status"]
            if event["terminal"]:
                hop_terminal = True
                if event["status"] == "echo_reply":
                    reached = True
                elif event["status"] == "host_unreachable":
                    unreachable = True

        hops.append(
            {
                "ttl": ttl,
                "responder_ip": hop_ip,
                "status": hop_status,
                "probes": hop_probes,
            }
        )
        if hop_terminal:
            break

    with lock:
        out_results[host] = {
            "host": host,
            "target_ip": target_ip,
            "icmp_id": icmp_id,
            "reached": reached,
            "unreachable": unreachable,
            "hops_count": len(hops),
            "hops": hops,
            "ok": reached or unreachable,
        }


def run_parallel_traceroute(
    hosts: List[str],
    max_hops: int = 12,
    probes_per_hop: int = 2,
    timeout: float = 1.2,
) -> dict:
    """Параллельно определяет маршруты до нескольких узлов через модификацию TTL."""
    t0 = time.perf_counter()
    results: Dict[str, dict] = {}
    lock = threading.Lock()
    threads: List[threading.Thread] = []

    with RawIcmpSocket() as raw_sock:
        for idx, host in enumerate(hosts, start=1):
            th = threading.Thread(
                target=_trace_single_host,
                name=f"trace-{idx}-{host}",
                args=(raw_sock, host, idx, max_hops, probes_per_hop, timeout, results, lock),
            )
            th.start()
            threads.append(th)
        for th in threads:
            th.join()

    ordered = [results[h] for h in hosts]
    return {
        "mode": "traceroute",
        "hosts_count": len(hosts),
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "routes": ordered,
        "ok": all(item.get("ok", False) for item in ordered),
    }
