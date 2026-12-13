#!/usr/bin/env python3
"""Серия реальных MPI-замеров ЛР 7 (blocking vs non-blocking) и сохранение в results/metrics.json."""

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
    # Фиксируем 1 BLAS-поток на процесс MPI, чтобы процессы не конкурировали за одни и те же ядра
    env["VECLIB_MAXIMUM_THREADS"] = "1"
    env["OMP_NUM_THREADS"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    return env


def _python_bin() -> str:
    venv_py = ROOT / ".venv" / "bin" / "python"
    return str(venv_py) if venv_py.exists() else sys.executable


def run_case(n: int, procs: int, tiles: int = 4, repeats: int = 3) -> dict:
    tmp_json = RESULTS_DIR / f"_tmp_n{n}_p{procs}.json"
    cmd = [
        "mpiexec",
        "--oversubscribe",
        "-n",
        str(procs),
        _python_bin(),
        str(LAB_DIR / "main.py"),
        "--size",
        str(n),
        "--tiles",
        str(tiles),
        "--repeats",
        str(repeats),
        "--json",
        str(tmp_json),
    ]
    proc = subprocess.run(cmd, env=_mpi_env(), text=True, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(f"mpiexec failed (N={n}, P={procs}):\n{proc.stdout}\n{proc.stderr}")
    print(proc.stdout.strip())
    data = json.loads(tmp_json.read_text(encoding="utf-8"))
    tmp_json.unlink(missing_ok=True)
    return data


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    # Матрицы >= 1000x1000 и варьирование числа процессов (3, 4, 6)
    size_sweep = [run_case(n, procs=4, tiles=4, repeats=3) for n in (1024, 1280, 1536)]
    proc_sweep = [run_case(1280, procs=p, tiles=4, repeats=3) for p in (3, 4, 6)]

    summary = {
        "lab": "lab7",
        "ok": all(r["ok"] for r in size_sweep + proc_sweep),
        "size_sweep": size_sweep,
        "proc_sweep": proc_sweep,
    }
    out = RESULTS_DIR / "metrics.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[lab7] Saved {out} (ok={summary['ok']})")
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
