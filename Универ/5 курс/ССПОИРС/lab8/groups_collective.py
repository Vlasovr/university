"""Коллективные операции и динамические группы MPI для умножения матриц (ЛР 8)."""

from __future__ import annotations

import random
import numpy as np
from mpi4py import MPI


def build_random_groups(world_size: int, num_groups: int, seed: int = 42) -> list[list[int]]:
    """Случайным образом распределяет ранги 0..world_size-1 по num_groups непустым группам."""
    if num_groups < 1 or num_groups > world_size:
        raise ValueError(f"Число групп ({num_groups}) должно быть в диапазоне 1..{world_size}")

    rng = random.Random(seed)
    ranks = list(range(world_size))
    rng.shuffle(ranks)

    # Гарантируем минимум 1 процесс в каждой группе, остальные распределяем случайно
    groups: list[list[int]] = [[ranks[i]] for i in range(num_groups)]
    for r in ranks[num_groups:]:
        groups[rng.randrange(num_groups)].append(r)

    for grp in groups:
        grp.sort()
    return groups


def row_distribution(n: int, group_size: int) -> tuple[list[int], list[int]]:
    base, rem = divmod(n, group_size)
    counts = [(base + (1 if r < rem else 0)) * n for r in range(group_size)]
    displs = []
    offset = 0
    for c in counts:
        displs.append(offset)
        offset += c
    return counts, displs


def create_group_communicator(world: MPI.Comm, groups: list[list[int]]) -> tuple[int, list[int], MPI.Comm]:
    """Создаёт коммуникатор группы через MPI.Group.Incl + Comm.Create_group."""
    my_rank = world.Get_rank()
    world_group = world.Get_group()
    my_gid = -1
    my_members: list[int] = []
    for gid, members in enumerate(groups):
        if my_rank in members:
            my_gid = gid
            my_members = members
            break
    sub_group = world_group.Incl(my_members)
    group_comm = world.Create_group(sub_group, tag=100 + my_gid)
    sub_group.Free()
    world_group.Free()
    return my_gid, my_members, group_comm


def collective_matmul(group_comm: MPI.Comm, n: int, seed: int = 42) -> tuple[np.ndarray | None, float, float]:
    """Умножение матриц N×N внутри группы коллективными операциями Bcast, Scatterv, Gatherv."""
    g_rank = group_comm.Get_rank()
    g_size = group_comm.Get_size()
    counts, displs = row_distribution(n, g_size)
    local_rows = counts[g_rank] // n

    a_full = None
    b_buf = np.empty((n, n), dtype=np.float64)
    c_full = None

    if g_rank == 0:
        rng = np.random.default_rng(seed)
        a_full = np.ascontiguousarray(rng.standard_normal((n, n), dtype=np.float64))
        b_buf[:] = rng.standard_normal((n, n), dtype=np.float64)
        c_full = np.empty((n, n), dtype=np.float64)

    a_local = np.empty((local_rows, n), dtype=np.float64)

    group_comm.Barrier()
    t0 = MPI.Wtime()

    group_comm.Bcast([b_buf, MPI.DOUBLE], root=0)
    group_comm.Scatterv(
        [a_full, counts, displs, MPI.DOUBLE] if g_rank == 0 else None,
        [a_local, MPI.DOUBLE],
        root=0,
    )
    c_local = np.ascontiguousarray(a_local @ b_buf)
    group_comm.Gatherv(
        [c_local, MPI.DOUBLE],
        [c_full, counts, displs, MPI.DOUBLE] if g_rank == 0 else None,
        root=0,
    )

    group_comm.Barrier()
    elapsed = MPI.Wtime() - t0

    max_err = 0.0
    if g_rank == 0:
        assert a_full is not None and c_full is not None
        max_err = float(np.max(np.abs(c_full - (a_full @ b_buf))))
    return c_full, elapsed, max_err
