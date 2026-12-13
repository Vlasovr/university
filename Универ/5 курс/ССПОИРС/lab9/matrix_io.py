"""Файловые операции MPI-IO для умножения матриц по группам (ЛР 9)."""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
from mpi4py import MPI


def build_random_groups(world_size: int, num_groups: int, seed: int = 42) -> list[list[int]]:
    if num_groups < 1 or num_groups > world_size:
        raise ValueError(f"Число групп ({num_groups}) должно быть в диапазоне 1..{world_size}")
    rng = random.Random(seed)
    ranks = list(range(world_size))
    rng.shuffle(ranks)
    groups: list[list[int]] = [[ranks[i]] for i in range(num_groups)]
    for r in ranks[num_groups:]:
        groups[rng.randrange(num_groups)].append(r)
    for grp in groups:
        grp.sort()
    return groups


def row_slice_for_rank(n: int, group_size: int, group_rank: int) -> tuple[int, int]:
    base, rem = divmod(n, group_size)
    row_start = group_rank * base + min(group_rank, rem)
    row_count = base + (1 if group_rank < rem else 0)
    return row_start, row_count


def prepare_input_files(data_dir: Path, n: int, seed: int = 42) -> tuple[Path, Path]:
    """Создаёт два бинарных файла матриц A и B (float64 row-major)."""
    data_dir.mkdir(parents=True, exist_ok=True)
    path_a = data_dir / f"matrix_A_{n}.bin"
    path_b = data_dir / f"matrix_B_{n}.bin"
    rng = np.random.default_rng(seed)
    a = np.ascontiguousarray(rng.standard_normal((n, n), dtype=np.float64))
    b = np.ascontiguousarray(rng.standard_normal((n, n), dtype=np.float64))
    a.tofile(path_a)
    b.tofile(path_b)
    return path_a, path_b


def mpi_io_group_matmul(
    group_comm: MPI.Comm,
    path_a: Path,
    path_b: Path,
    out_path: Path,
    n: int,
) -> dict:
    """Параллельное чтение A и B через MPI.File, умножение и параллельная запись в файл группы."""
    g_rank = group_comm.Get_rank()
    g_size = group_comm.Get_size()
    row_start, row_count = row_slice_for_rank(n, g_size, g_rank)
    byte_offset = row_start * n * np.dtype(np.float64).itemsize

    a_local = np.empty((row_count, n), dtype=np.float64)
    b_full = np.empty((n, n), dtype=np.float64)

    group_comm.Barrier()
    t_total = MPI.Wtime()

    # 1. Коллективное параллельное чтение своей полосы строк матрицы A и матрицы B
    t_read = MPI.Wtime()
    fh_a = MPI.File.Open(group_comm, str(path_a), MPI.MODE_RDONLY)
    try:
        fh_a.Read_at_all(byte_offset, [a_local, MPI.DOUBLE])
    finally:
        fh_a.Close()

    fh_b = MPI.File.Open(group_comm, str(path_b), MPI.MODE_RDONLY)
    try:
        fh_b.Read_at_all(0, [b_full, MPI.DOUBLE])
    finally:
        fh_b.Close()
    read_s = MPI.Wtime() - t_read

    # 2. Вычисление локальной полосы произведения C_local = A_local @ B
    t_comp = MPI.Wtime()
    c_local = np.ascontiguousarray(a_local @ b_full)
    comp_s = MPI.Wtime() - t_comp

    # 3. Коллективная параллельная запись результата каждым процессом в файл своей группы
    t_write = MPI.Wtime()
    fh_c = MPI.File.Open(group_comm, str(out_path), MPI.MODE_WRONLY | MPI.MODE_CREATE)
    try:
        fh_c.Set_size(n * n * np.dtype(np.float64).itemsize)
        fh_c.Write_at_all(byte_offset, [c_local, MPI.DOUBLE])
        fh_c.Sync()
    finally:
        fh_c.Close()
    write_s = MPI.Wtime() - t_write

    group_comm.Barrier()
    total_s = MPI.Wtime() - t_total

    return {
        "read_s": round(read_s, 4),
        "compute_s": round(comp_s, 4),
        "write_s": round(write_s, 4),
        "total_s": round(total_s, 4),
        "rows_written": row_count,
    }


def verify_output_file(path_a: Path, path_b: Path, path_c: Path, n: int) -> float:
    a = np.fromfile(path_a, dtype=np.float64).reshape((n, n))
    b = np.fromfile(path_b, dtype=np.float64).reshape((n, n))
    c = np.fromfile(path_c, dtype=np.float64).reshape((n, n))
    return float(np.max(np.abs(c - (a @ b))))
