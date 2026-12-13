#!/usr/bin/env python3
"""Серия реальных MPI-замеров ЛР 8 (коллективные операции и группы) с сравнением с ЛР 7."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
ROOT = LAB_DIR.parent
RESULTS_DIR = LAB_DIR / "results"


def _mpi_env() -> dict[str, str]:
    env = os.environ.copy()
    env["VECLIB_MAXIMUM_THREADS"] = "1"
    env["OMP_NUM_THREADS"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    return env


def _python_bin() -> str:
    venv_py = ROOT / ".venv" / "bin" / "python"
    return str(venv_py) if venv_py.exists() else sys.executable


def run_case(n: int, procs: int, groups: int, seed: int) -> dict:
    tmp_json = RESULTS_DIR / f"_tmp_n{n}_p{procs}_g{groups}.json"
    cmd = [
        "mpiexec",
        "--oversubscribe",
        "-n",
        str(procs),
        _python_bin(),
        str(LAB_DIR / "main.py"),
        "--size",
        str(n),
        "--groups",
        str(groups),
        "--seed",
        str(seed),
        "--json",
        str(tmp_json),
    ]
    proc = subprocess.run(cmd, env=_mpi_env(), text=True, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(f"mpiexec failed (N={n}, P={procs}, G={groups}):\n{proc.stdout}\n{proc.stderr}")
    print(proc.stdout.strip())
    data = json.loads(tmp_json.read_text(encoding="utf-8"))
    tmp_json.unlink(missing_ok=True)
    return data


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    # 1 группа (все 4 процесса -> прямое сравнение с парными операциями ЛР 7)
    single_group_compare = [run_case(n, procs=4, groups=1, seed=42) for n in (1024, 1280, 1536)]
    # Произвольное число групп со случайным составом процессов (G=2 и G=3 на P=6)
    multi_group_runs = [
        run_case(1024, procs=6, groups=2, seed=101),
        run_case(1024, procs=6, groups=3, seed=202),
        run_case(1280, procs=6, groups=2, seed=303),
    ]

    # Подгружаем замеры ЛР 7, если уже собраны, для таблицы прямого сравнения
    lab7_path = ROOT / "lab7" / "results" / "metrics.json"
    lab7_ref = json.loads(lab7_path.read_text(encoding="utf-8")) if lab7_path.exists() else None

    comparison = []
    if lab7_ref:
        l7_by_n = {item["matrix_size"]: item for item in lab7_ref.get("size_sweep", [])}
        for col_item in single_group_compare:
            n = col_item["matrix_size"]
            col_t = col_item["groups"][0]["elapsed_s"]
            if n in l7_by_n:
                comparison.append(
                    {
                        "matrix_size": n,
                        "processes": 4,
                        "p2p_blocking_s": l7_by_n[n]["blocking_avg_s"],
                        "p2p_nonblocking_s": l7_by_n[n]["nonblocking_avg_s"],
                        "collective_s": col_t,
                    }
                )

    summary = {
        "lab": "lab8",
        "ok": all(r["ok"] for r in single_group_compare + multi_group_runs),
        "single_group_compare": single_group_compare,
        "multi_group_runs": multi_group_runs,
        "comparison_with_lab7": comparison,
    }
    out = RESULTS_DIR / "metrics.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[lab8] Saved {out} (ok={summary['ok']})")
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
