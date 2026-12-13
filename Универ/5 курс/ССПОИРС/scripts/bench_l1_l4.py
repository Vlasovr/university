#!/usr/bin/env python3
"""Сбор воспроизводимых реальных замеров для ЛР 1–4 в labN/results/metrics.json."""

from __future__ import annotations

import hashlib
import json
import os
import select
import socket
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import autocheck_demo as demo


def _save_json(lab: str, data: dict) -> Path:
    out_dir = ROOT / lab / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "metrics.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _test_lab1_oob(host: str, port: int, size_bytes: int = 1024 * 1024) -> dict:
    payload = os.urandom(size_bytes)
    fname = demo.unique_name("autocheck_l1_oob")
    s = socket.create_connection((host, port), timeout=15)

    def rline() -> str:
        buf = b""
        while not buf.endswith(b"\n"):
            ch = s.recv(1)
            if not ch:
                raise EOFError("connection closed")
            buf += ch
        return buf.decode(errors="ignore").strip()

    try:
        assert rline() == "OK"
        s.sendall(f"UPLOAD_OOB {fname}\n".encode())
        assert rline() == "OK"
        chunk_size = int.from_bytes(s.recv(8, socket.MSG_WAITALL), "big")
        s.sendall(len(payload).to_bytes(8, "big"))
        offset = int.from_bytes(s.recv(8, socket.MSG_WAITALL), "big")
        assert offset == 0

        t0 = time.perf_counter()
        pos = 0
        next_pct = 20
        tx_marks = []
        while pos < len(payload):
            chunk = payload[pos:pos + chunk_size]
            s.sendall(chunk)
            pos += len(chunk)
            pct = (pos * 100) // len(payload)
            if pct >= next_pct:
                mark = min(100, pct)
                s.send(mark.to_bytes(1, "big"), socket.MSG_OOB)
                tx_marks.append({"mark_pct": mark, "normal_bytes_sent": pos})
                next_pct += 20
                time.sleep(0.01)
        up_resp = rline()
        up_dt = time.perf_counter() - t0
        assert "успешно" in up_resp.lower(), f"unexpected UPLOAD_OOB resp: {up_resp}"
        assert rline() == "OK"

        s.sendall(f"DOWNLOAD_OOB {fname}\n".encode())
        assert rline() == "OK"
        s.sendall((8192).to_bytes(8, "big"))
        fsize = int.from_bytes(s.recv(8, socket.MSG_WAITALL), "big")
        assert fsize == len(payload)
        s.sendall((0).to_bytes(8, "big"))

        t1 = time.perf_counter()
        out = bytearray()
        rx_marks = []
        oob_watch = True
        while len(out) < fsize:
            xlist = [s] if oob_watch else []
            rr, _, xr = select.select([s], [], xlist, 5.0)
            if xr:
                prev = s.gettimeout()
                try:
                    s.settimeout(0.0)
                    u = s.recv(1, socket.MSG_OOB)
                    if u:
                        rx_marks.append({"mark_pct": u[0], "normal_bytes_received": len(out)})
                except OSError:
                    pass
                finally:
                    s.settimeout(prev)
                oob_watch = False
            if rr:
                c = s.recv(min(8192, fsize - len(out)))
                if not c:
                    raise EOFError("connection closed during DOWNLOAD_OOB")
                out.extend(c)
                oob_watch = True
        down_resp = rline()
        down_dt = time.perf_counter() - t1
        assert hashlib.md5(out).hexdigest() == hashlib.md5(payload).hexdigest()
        assert len(rx_marks) >= 1, "No OOB marks received during DOWNLOAD_OOB"
        return {
            "ok": True,
            "file_size_bytes": size_bytes,
            "upload_response": up_resp,
            "download_response": down_resp,
            "upload_mb_s": round((size_bytes / (1024 * 1024)) / max(up_dt, 1e-6), 3),
            "download_mb_s": round((size_bytes / (1024 * 1024)) / max(down_dt, 1e-6), 3),
            "tx_oob_marks": tx_marks,
            "rx_oob_marks": rx_marks,
            "md5_match": True,
        }
    finally:
        s.close()
        demo.cleanup_lab_file(ROOT / "lab1", fname)


def bench_lab1() -> dict:
    port = demo.find_free_port()
    base = demo.check_lab1(demo.LOCALHOST, port, manage_server=True)
    assert base.ok, f"lab1 base check failed: {base.error}"

    # Отдельный сервер для замера OOB и масштабирования размеров файлов
    port2 = demo.find_free_port()
    srv = demo.ServerProcess(ROOT / "lab1", demo.LOCALHOST, port2)
    srv.start()
    sizes_bench = []
    try:
        oob_res = _test_lab1_oob(demo.LOCALHOST, port2, size_bytes=1024 * 1024)
        for mb in (0.5, 1.0, 2.0, 4.0):
            sz = int(mb * 1024 * 1024)
            payload = os.urandom(sz)
            fname = demo.unique_name("autocheck_l1_sz")
            try:
                sess = demo.TcpSession.connect(demo.LOCALHOST, port2)
                demo.expect_status(sess)
                t0 = time.perf_counter()
                demo.tcp_upload_status_before(sess, fname, payload)
                up_dt = time.perf_counter() - t0
                demo.expect_status(sess)
                dl, _, dl_dt = demo.tcp_download_status_before(sess, fname)
                assert demo.md5(dl) == demo.md5(payload)
                sess.close()
                sizes_bench.append(
                    {
                        "size_mb": mb,
                        "upload_mb_s": round(mb / max(up_dt, 1e-6), 2),
                        "download_mb_s": round(mb / max(dl_dt, 1e-6), 2),
                    }
                )
            finally:
                demo.cleanup_lab_file(ROOT / "lab1", fname)

        # Снимок открытого сокета сервера через lsof / netstat
        try:
            netstat_out = subprocess.check_output(
                ["netstat", "-anp", "tcp"], text=True, stderr=subprocess.STDOUT
            )
            matching = [ln.strip() for ln in netstat_out.splitlines() if str(port2) in ln][:6]
        except Exception:
            matching = []
    finally:
        srv.stop()

    result = {
        "lab": "lab1",
        "ok": True,
        "autocheck": base.details,
        "oob": oob_res,
        "size_scaling": sizes_bench,
        "netstat_sample": matching,
    }
    _save_json("lab1", result)
    return result


def bench_lab2() -> dict:
    port = demo.find_free_port(require_udp=True)
    base = demo.check_lab2(demo.LOCALHOST, port, manage_server=True)
    assert base.ok, f"lab2 base check failed: {base.error}"

    # Теоретический и реальный замер влияния размера полезной нагрузки UDP-пакета на скорость и оверхед
    # (Ethernet MTU=1500 -> IPv4 20B + UDP 8B + заголовок приложения 12B = 40B, ACK каждые 64 пакета)
    payload_sweep = []
    test_bytes = 2 * 1024 * 1024
    test_data = os.urandom(test_bytes)
    netio = demo.load_netio_module(ROOT / "lab2")

    for pkt_payload in (256, 512, 900, 1200, 1400, 1460):
        # Реальный прогон с переопределённым PAYLOAD_SIZE через subprocess-обёртку сервера
        p_udp = demo.find_free_port(require_udp=True)
        srv_code = (
            "import sys; sys.path.insert(0, '.'); "
            f"import netio; netio.UdpConnection.PAYLOAD_SIZE = {pkt_payload}; "
            f"netio.UdpConnection.TOTAL_SIZE = netio.UdpConnection.HEADER_SIZE + {pkt_payload}; "
            "import server; server.start_server()"
        )
        proc = subprocess.Popen(
            [sys.executable, "-u", "-c", srv_code, demo.LOCALHOST, str(p_udp)],
            cwd=ROOT / "lab2",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        time.sleep(0.5)
        fname = demo.unique_name(f"autocheck_l2_p{pkt_payload}")
        orig_ps = netio.UdpConnection.PAYLOAD_SIZE
        orig_ts = netio.UdpConnection.TOTAL_SIZE
        try:
            netio.UdpConnection.PAYLOAD_SIZE = pkt_payload
            netio.UdpConnection.TOTAL_SIZE = netio.UdpConnection.HEADER_SIZE + pkt_payload
            cli = demo.UdpClient(netio, demo.LOCALHOST, p_udp, timeout=20)
            up = demo.udp_upload(cli, fname, test_data)
            dl, _, dl_dt = demo.udp_download(cli, fname, chunk_size=256 * 1024)
            cli.close()
            assert demo.md5(dl) == demo.md5(test_data)

            # Оверхед: (20 IP + 8 UDP + 12 AppHdr) на каждый дата-пакет + (20+8+20 ACK) / 64 пакета
            hdr_per_pkt = 20 + 8 + 12 + (20 + 8 + 20) / 64.0
            overhead_pct = (hdr_per_pkt / pkt_payload) * 100.0
            mb = test_bytes / (1024 * 1024)
            payload_sweep.append(
                {
                    "payload_bytes": pkt_payload,
                    "udp_upload_mb_s": round(mb / max(up["duration"], 1e-6), 2),
                    "udp_download_mb_s": round(mb / max(dl_dt, 1e-6), 2),
                    "overhead_pct": round(overhead_pct, 2),
                }
            )
        finally:
            netio.UdpConnection.PAYLOAD_SIZE = orig_ps
            netio.UdpConnection.TOTAL_SIZE = orig_ts
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
            demo.cleanup_lab_file(ROOT / "lab2", fname)

    result = {
        "lab": "lab2",
        "ok": True,
        "autocheck": base.details,
        "payload_sweep": payload_sweep,
    }
    _save_json("lab2", result)
    return result


def bench_lab3() -> dict:
    port = demo.find_free_port()
    base = demo.check_lab3(demo.LOCALHOST, port, manage_server=True)
    assert base.ok, f"lab3 base check failed: {base.error}"

    # Замер интерактивной задержки TIME/ECHO при 1, 2 и 4 фоновых передачах файлов
    port2 = demo.find_free_port()
    srv = demo.ServerProcess(ROOT / "lab3", demo.LOCALHOST, port2)
    srv.start()
    concurrency_rows = []
    try:
        for n_bg in (0, 1, 2, 4):
            stop_ev = threading.Event()
            fnames = [demo.unique_name(f"autocheck_l3_bg{i}") for i in range(n_bg)]
            payload = os.urandom(4 * 1024 * 1024)
            threads = []

            def bg_worker(fn: str):
                s = demo.TcpSession.connect(demo.LOCALHOST, port2)
                try:
                    demo.expect_status(s)
                    demo.tcp_upload_status_after(s, fn, payload, throttle=0.002)
                finally:
                    s.close()

            for fn in fnames:
                t = threading.Thread(target=bg_worker, args=(fn,))
                t.start()
                threads.append(t)

            if n_bg:
                time.sleep(0.15)

            obs = demo.TcpSession.connect(demo.LOCALHOST, port2)
            demo.expect_status(obs)
            latencies_ms = []
            for i in range(15):
                t0 = time.perf_counter()
                obs.write_line(f"ECHO ping_{i}")
                resp = obs.readline()
                latencies_ms.append((time.perf_counter() - t0) * 1000.0)
                assert resp == f"ping_{i}"
                demo.expect_status(obs)
            obs.close()

            for t in threads:
                t.join(timeout=60)
            for fn in fnames:
                demo.cleanup_lab_file(ROOT / "lab3", fn)

            concurrency_rows.append(
                {
                    "background_uploads": n_bg,
                    "min_latency_ms": round(min(latencies_ms), 3),
                    "median_latency_ms": round(statistics.median(latencies_ms), 3),
                    "max_latency_ms": round(max(latencies_ms), 3),
                }
            )
    finally:
        srv.stop()

    result = {
        "lab": "lab3",
        "ok": True,
        "autocheck": base.details,
        "concurrency_latency": concurrency_rows,
    }
    _save_json("lab3", result)
    return result


def bench_lab4() -> dict:
    port = demo.find_free_port(require_udp=True)
    base = demo.check_lab4(demo.LOCALHOST, port, manage_server=True)
    assert base.ok, f"lab4 base check failed: {base.error}"

    # Замер масштабирования параллельных UDP-клиентов (1, 2, 4 одновременных ECHO-сессии)
    port2 = demo.find_free_port(require_udp=True)
    srv = demo.ServerProcess(ROOT / "lab4", demo.LOCALHOST, port2)
    srv.start()
    netio = demo.load_netio_module(ROOT / "lab4")
    parallel_rows = []
    try:
        for n_clients in (1, 2, 4):
            errors = []
            latencies = []
            lock = threading.Lock()

            def worker(idx: int):
                try:
                    c = demo.UdpClient(netio, demo.LOCALHOST, port2, timeout=15)
                    for step in range(10):
                        msg = f"c{idx}_m{step}"
                        t0 = time.perf_counter()
                        c.conn.send_command(f"ECHO {msg}")
                        resp = c.conn.r_line()
                        dt = (time.perf_counter() - t0) * 1000.0
                        if resp != msg:
                            raise AssertionError(f"mismatch {resp} != {msg}")
                        with lock:
                            latencies.append(dt)
                    c.close()
                except Exception as exc:
                    with lock:
                        errors.append(str(exc))

            t_all = time.perf_counter()
            th_list = [threading.Thread(target=worker, args=(i,)) for i in range(n_clients)]
            for th in th_list:
                th.start()
            for th in th_list:
                th.join(timeout=30)
            total_s = time.perf_counter() - t_all
            assert not errors, "; ".join(errors)
            parallel_rows.append(
                {
                    "clients": n_clients,
                    "requests_total": n_clients * 10,
                    "total_time_s": round(total_s, 3),
                    "median_rtt_ms": round(statistics.median(latencies), 2),
                    "max_rtt_ms": round(max(latencies), 2),
                }
            )
    finally:
        srv.stop()

    result = {
        "lab": "lab4",
        "ok": True,
        "autocheck": base.details,
        "parallel_udp_scaling": parallel_rows,
    }
    _save_json("lab4", result)
    return result


def main() -> int:
    print("[1/4] Benchmarking lab1...")
    r1 = bench_lab1()
    print("  lab1 OK, OOB marks rx:", len(r1["oob"]["rx_oob_marks"]))
    print("[2/4] Benchmarking lab2...")
    r2 = bench_lab2()
    print("  lab2 OK, sweep points:", len(r2["payload_sweep"]))
    print("[3/4] Benchmarking lab3...")
    r3 = bench_lab3()
    print("  lab3 OK, concurrency points:", len(r3["concurrency_latency"]))
    print("[4/4] Benchmarking lab4...")
    r4 = bench_lab4()
    print("  lab4 OK, parallel UDP points:", len(r4["parallel_udp_scaling"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
