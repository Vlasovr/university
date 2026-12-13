#!/usr/bin/env python3
"""Точка входа ЛР 8: MPI коллективные операции и произвольное число случайных групп."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from mpi4py import MPI

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from groups_collective import build_random_groups, collective_matmul, create_group_communicator


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ЛР 8: MPI коллективные операции и группы")
    parser.add_argument("--size", type=int, default=1024, help="Размер квадратной матрицы N (>= 1000)")
    parser.add_argument("--groups", type=int, default=2, help="Количество MPI-групп")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--json", dest="json_out", default=None)
    return parser.parse_args()


def main() -> int:
    world = MPI.COMM_WORLD
    rank = world.Get_rank()
    size = world.Get_size()
    args = parse_args()

    if args.groups < 1 or args.groups > size:
        if rank == 0:
            print(f"[ERROR] Некорректное число групп {args.groups} для {size} процессов.", file=sys.stderr)
        return 2

    groups = build_random_groups(size, args.groups, seed=args.seed) if rank == 0 else None
    groups = world.bcast(groups, root=0)

    gid, members, group_comm = create_group_communicator(world, groups)
    try:
        # Прогрев
        collective_matmul(group_comm, args.size, seed=args.seed)
        # Контрольный замер
        _, elapsed, max_err = collective_matmul(group_comm, args.size, seed=args.seed)
        g_rank = group_comm.Get_rank()
        g_size = group_comm.Get_size()
    finally:
        group_comm.Free()

    report_item = None
    if g_rank == 0:
        report_item = {
            "group_id": gid,
            "members_world_ranks": members,
            "group_size": g_size,
            "elapsed_s": round(elapsed, 4),
            "max_abs_err": max_err,
            "ok": max_err < 1e-8,
        }

    gathered = world.gather(report_item, root=0)
    if rank == 0:
        group_results = sorted([x for x in gathered if x is not None], key=lambda item: item["group_id"])
        summary = {
            "lab": "lab8",
            "matrix_size": args.size,
            "world_processes": size,
            "groups_count": args.groups,
            "seed": args.seed,
            "groups": group_results,
            "ok": all(g["ok"] for g in group_results),
        }
        print(f"[ЛР 8] N={args.size}, P={size}, групп={args.groups}:")
        for g in group_results:
            print(
                f"  Группа {g['group_id']} (ранги {g['members_world_ranks']}, size={g['group_size']}): "
                f"время={g['elapsed_s']} с | err={g['max_abs_err']:.2e}"
            )
        if args.json_out:
            out_path = Path(args.json_out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        return 0 if summary["ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
