#!/usr/bin/env python3
"""Точка входа ЛР 9: MPI файловые операции (MPI-IO чтение 2 матриц и запись по группам)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from mpi4py import MPI

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from matrix_io import build_random_groups, mpi_io_group_matmul, prepare_input_files, verify_output_file


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ЛР 9: MPI-IO (чтение из 2 файлов и запись в файлы групп)")
    parser.add_argument("--size", type=int, default=1024, help="Размер квадратных матриц N (>= 1000)")
    parser.add_argument("--groups", type=int, default=2, help="Количество MPI-групп")
    parser.add_argument("--data-dir", default=str(LAB_DIR / "data"), help="Каталог входных и выходных файлов")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--keep-files", action="store_true", help="Не удалять бинарные матрицы после проверки")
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

    data_dir = Path(args.data_dir)
    if rank == 0:
        path_a, path_b = prepare_input_files(data_dir, args.size, seed=args.seed)
        groups = build_random_groups(size, args.groups, seed=args.seed)
    else:
        path_a = path_b = groups = None

    path_a, path_b, groups = world.bcast((path_a, path_b, groups), root=0)

    world_group = world.Get_group()
    my_gid = -1
    my_members: list[int] = []
    for gid, members in enumerate(groups):
        if rank in members:
            my_gid = gid
            my_members = members
            break

    sub_group = world_group.Incl(my_members)
    group_comm = world.Create_group(sub_group, tag=200 + my_gid)
    sub_group.Free()
    world_group.Free()

    out_path = data_dir / f"result_group_{my_gid}_{args.size}.bin"
    try:
        g_rank = group_comm.Get_rank()
        g_size = group_comm.Get_size()
        timing = mpi_io_group_matmul(group_comm, path_a, path_b, out_path, args.size)
    finally:
        group_comm.Free()

    report_item = None
    if g_rank == 0:
        err = verify_output_file(path_a, path_b, out_path, args.size)
        report_item = {
            "group_id": my_gid,
            "members_world_ranks": my_members,
            "group_size": g_size,
            "output_file": out_path.name,
            "output_bytes": out_path.stat().st_size,
            "read_s": timing["read_s"],
            "compute_s": timing["compute_s"],
            "write_s": timing["write_s"],
            "total_s": timing["total_s"],
            "max_abs_err": err,
            "ok": err < 1e-8 and out_path.stat().st_size == args.size * args.size * 8,
        }

    gathered = world.gather(report_item, root=0)
    world.Barrier()

    if rank == 0:
        group_results = sorted([x for x in gathered if x is not None], key=lambda item: item["group_id"])
        summary = {
            "lab": "lab9",
            "matrix_size": args.size,
            "world_processes": size,
            "groups_count": args.groups,
            "seed": args.seed,
            "input_file_a": path_a.name,
            "input_file_b": path_b.name,
            "input_file_bytes": path_a.stat().st_size,
            "groups": group_results,
            "ok": all(g["ok"] for g in group_results),
        }
        print(f"[ЛР 9] MPI-IO N={args.size}, P={size}, групп={args.groups}:")
        for g in group_results:
            print(
                f"  Группа {g['group_id']} (ранги {g['members_world_ranks']}): "
                f"read={g['read_s']}с, calc={g['compute_s']}с, write={g['write_s']}с, "
                f"total={g['total_s']}с | файл={g['output_file']} ({g['output_bytes']} Б) | err={g['max_abs_err']:.2e}"
            )
        if args.json_out:
            out_json = Path(args.json_out)
            out_json.parent.mkdir(parents=True, exist_ok=True)
            out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

        if not args.keep_files:
            for f in [path_a, path_b] + [data_dir / g["output_file"] for g in group_results]:
                if f.exists():
                    f.unlink()
        return 0 if summary["ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
