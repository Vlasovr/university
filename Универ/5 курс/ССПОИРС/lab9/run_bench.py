#!/usr/bin/env python3
"""Серия реальных MPI-IO замеров ЛР 9 и сохранение в results/metrics.json."""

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
    tmp_json = RESULTS_DIR / f"_tmp_io_n{n}_p{procs}_g{groups}.json"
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
    runs = [
        run_case(1024, procs=4, groups=1, seed=42),
        run_case(1024, procs=6, groups=2, seed=101),
        run_case(1024, procs=6, groups=3, seed=202),
        run_case(1280, procs=6, groups=2, seed=303),
    ]
    summary = {
        "lab": "lab9",
        "ok": all(r["ok"] for r in runs),
        "runs": runs,
    }
    out = RESULTS_DIR / "metrics.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[lab9] Saved {out} (ok={summary['ok']})")
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
