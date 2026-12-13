"""Параллельный ICMP ping нескольких хостов с использованием MSG_PEEK (ЛР 5)."""

from __future__ import annotations

import socket
import statistics
import threading
import time
from typing import Dict, List

from packets import ICMP_ECHO_REPLY, build_echo_request
from raw_socket import RawIcmpSocket


def _thread_icmp_id(index: int) -> int:
    tid = threading.get_ident()
    return ((tid ^ (index * 2654435761)) & 0x7FFF) | 0x1000


def _ping_single_host(
    raw_sock: RawIcmpSocket,
    host: str,
    index: int,
    count: int,
    timeout: float,
    interval: float,
    out_results: Dict[str, dict],
    lock: threading.Lock,
) -> None:
    try:
        target_ip = socket.gethostbyname(host)
    except socket.gaierror as exc:
        with lock:
            out_results[host] = {"host": host, "ok": False, "error": f"Ошибка DNS: {exc}"}
        return

    icmp_id = _thread_icmp_id(index)
    samples = []
    rtts_ms = []
    one_way_ms = []
    peeks_total = 0

    for seq in range(1, count + 1):
        t_send = time.time()
        pkt = build_echo_request(identifier=icmp_id, sequence=seq, send_ts=t_send)
        raw_sock.send_icmp(target_ip, pkt)

        res = raw_sock.recv_for_owner(
            expected_id=icmp_id,
            expected_seq=seq,
            timeout=timeout,
            allowed_types=(ICMP_ECHO_REPLY,),
            expected_src_ip=target_ip,
        )
        if res is None:
            samples.append({"seq": seq, "ok": False, "timeout": True})
        else:
            ip_hdr, icmp_msg, t_recv, peeks = res
            peeks_total += peeks
            origin_ts = icmp_msg.origin_timestamp if icmp_msg.origin_timestamp is not None else t_send
            rtt_ms = max(0.0, (t_recv - origin_ts) * 1000.0)
            delay_ms = rtt_ms / 2.0
            rtts_ms.append(rtt_ms)
            one_way_ms.append(delay_ms)
            samples.append(
                {
                    "seq": seq,
                    "ok": True,
                    "src_ip": ip_hdr.src_ip,
                    "ttl": ip_hdr.ttl,
                    "rtt_ms": round(rtt_ms, 3),
                    "one_way_delay_ms": round(delay_ms, 3),
                    "msg_peek_calls": peeks,
                }
            )
        if seq < count:
            time.sleep(interval)

    received = len(rtts_ms)
    loss_pct = round(((count - received) / max(count, 1)) * 100.0, 1)
    summary = {
        "host": host,
        "ip": target_ip,
        "thread_name": threading.current_thread().name,
        "icmp_id": icmp_id,
        "transmitted": count,
        "received": received,
        "loss_pct": loss_pct,
        "rtt_min_ms": round(min(rtts_ms), 3) if rtts_ms else None,
        "rtt_avg_ms": round(statistics.mean(rtts_ms), 3) if rtts_ms else None,
        "rtt_max_ms": round(max(rtts_ms), 3) if rtts_ms else None,
        "one_way_avg_ms": round(statistics.mean(one_way_ms), 3) if one_way_ms else None,
        "total_msg_peek_calls": peeks_total,
        "samples": samples,
        "ok": received > 0,
    }
    with lock:
        out_results[host] = summary


def run_parallel_ping(
    hosts: List[str],
    count: int = 4,
    timeout: float = 1.5,
    interval: float = 0.15,
) -> dict:
    """Запускает параллельный ICMP ping по одному потоку на каждый хост."""
    t0 = time.perf_counter()
    results: Dict[str, dict] = {}
    lock = threading.Lock()
    threads: List[threading.Thread] = []

    with RawIcmpSocket() as raw_sock:
        for idx, host in enumerate(hosts, start=1):
            th = threading.Thread(
                target=_ping_single_host,
                name=f"ping-{idx}-{host}",
                args=(raw_sock, host, idx, count, timeout, interval, results, lock),
            )
            th.start()
            threads.append(th)
        for th in threads:
            th.join()

    ordered = [results[h] for h in hosts]
    return {
        "mode": "parallel_ping",
        "hosts_count": len(hosts),
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "hosts": ordered,
        "ok": all(item.get("ok", False) for item in ordered),
    }
