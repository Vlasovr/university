#!/usr/bin/env python3
"""Точка входа ЛР 7: сравнение блокирующих и неблокирующих парных операций MPI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from mpi4py import MPI

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from matmul_p2p import generate_matrices, matmul_blocking_p2p, matmul_nonblocking_p2p


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ЛР 7: MPI парные коммуникации (умножение матриц)")
    parser.add_argument("--size", type=int, default=1024, help="Размер квадратной матрицы N (>= 1000)")
    parser.add_argument("--tiles", type=int, default=4, help="Число тайлов на один рабочий процесс")
    parser.add_argument("--repeats", type=int, default=3, help="Число повторений для усреднения")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--json", dest="json_out", default=None)
    return parser.parse_args()


def main() -> int:
    comm = MPI.COMM_WORLD
    rank = comm.Get_rank()
    size = comm.Get_size()
    args = parse_args()

    if size < 2:
        if rank == 0:
            print("[ERROR] Для парных операций MPI требуется минимум 2 процесса (mpiexec -n 4 ...).", file=sys.stderr)
        return 2

    a = b = None
    if rank == 0:
        a, b = generate_matrices(args.size, seed=args.seed)

    # Прогрев BLAS и MPI-буферов перед серией замеров
    matmul_nonblocking_p2p(comm, a, b, args.size, tiles_per_rank=args.tiles)

    blocking_times = []
    nonblocking_times = []
    c_block = c_nonblock = None

    for _ in range(args.repeats):
        c_block, tb = matmul_blocking_p2p(comm, a, b, args.size, tiles_per_rank=args.tiles)
        c_nonblock, tnb = matmul_nonblocking_p2p(comm, a, b, args.size, tiles_per_rank=args.tiles)
        if rank == 0:
            blocking_times.append(tb)
            nonblocking_times.append(tnb)

    if rank == 0:
        assert a is not None and b is not None and c_block is not None and c_nonblock is not None
        ref = a @ b
        err_block = float(np.max(np.abs(c_block - ref)))
        err_nonblock = float(np.max(np.abs(c_nonblock - ref)))
        avg_block = float(np.mean(blocking_times))
        avg_nonblock = float(np.mean(nonblocking_times))
        speedup = avg_block / max(avg_nonblock, 1e-9)

        summary = {
            "lab": "lab7",
            "matrix_size": args.size,
            "processes": size,
            "tiles_per_rank": args.tiles,
            "repeats": args.repeats,
            "blocking_times_s": [round(x, 4) for x in blocking_times],
            "nonblocking_times_s": [round(x, 4) for x in nonblocking_times],
            "blocking_avg_s": round(avg_block, 4),
            "nonblocking_avg_s": round(avg_nonblock, 4),
            "speedup_nonblocking_vs_blocking": round(speedup, 3),
            "nonblocking_is_faster": avg_nonblock < avg_block,
            "max_abs_err_blocking": err_block,
            "max_abs_err_nonblocking": err_nonblock,
            "ok": err_block < 1e-8 and err_nonblock < 1e-8 and avg_nonblock < avg_block,
        }
        print(
            f"[ЛР 7] N={args.size}, P={size} | Blocking={summary['blocking_avg_s']} с | "
            f"Non-blocking={summary['nonblocking_avg_s']} с | "
            f"Ускорение={summary['speedup_nonblocking_vs_blocking']}x | "
            f"err={max(err_block, err_nonblock):.2e}"
        )
        if args.json_out:
            out_path = Path(args.json_out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        return 0 if summary["ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
