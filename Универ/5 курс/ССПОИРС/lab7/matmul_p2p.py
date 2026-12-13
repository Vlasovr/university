"""Умножение матриц в MPI с использованием парных коммуникаций (ЛР 7).

Реализованы два режима на базе парных операций (Send/Recv и Isend/Irecv):
1. Блокирующий (blocking): синхронная поочерёдная рассылка/приём полос без перекрытия
   коммуникаций и вычислений.
2. Неблокирующий (nonblocking): конвейерная двойная буферизация на Isend/Irecv/Waitall
   (аналог CUDA Streams cudaMemcpyAsync) с перекрытием пересылки следующего тайла и
   вычисления текущего произведения матриц.
"""

from __future__ import annotations

import numpy as np
from mpi4py import MPI

TAG_B = 10
TAG_TILE_BASE = 100
TAG_RES_BASE = 2000


def split_ranges(total: int, parts: int) -> list[tuple[int, int]]:
    base, rem = divmod(total, parts)
    ranges = []
    start = 0
    for idx in range(parts):
        length = base + (1 if idx < rem else 0)
        ranges.append((start, start + length))
        start += length
    return ranges


def generate_matrices(n: int, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    a = rng.standard_normal((n, n), dtype=np.float64)
    b = rng.standard_normal((n, n), dtype=np.float64)
    return np.ascontiguousarray(a), np.ascontiguousarray(b)


def matmul_blocking_p2p(
    comm: MPI.Comm,
    a: np.ndarray | None,
    b: np.ndarray | None,
    n: int,
    tiles_per_rank: int = 4,
) -> tuple[np.ndarray | None, float]:
    """Блокирующее парное умножение (Send/Recv): обмен и счёт выполняются строго последовательно."""
    rank = comm.Get_rank()
    size = comm.Get_size()
    rank_ranges = split_ranges(n, size)
    my_start, my_end = rank_ranges[rank]

    comm.Barrier()
    t0 = MPI.Wtime()

    if rank == 0:
        assert a is not None and b is not None
        c = np.empty((n, n), dtype=np.float64)

        # Последовательная блокирующая рассылка B и всех тайлов A каждому рабочему процессу
        for dst in range(1, size):
            comm.Send([b, MPI.DOUBLE], dest=dst, tag=TAG_B)
            r0, r1 = rank_ranges[dst]
            sub_ranges = split_ranges(r1 - r0, tiles_per_rank)
            for t_idx, (s0, s1) in enumerate(sub_ranges):
                tile = np.ascontiguousarray(a[r0 + s0 : r0 + s1])
                comm.Send([tile, MPI.DOUBLE], dest=dst, tag=TAG_TILE_BASE + t_idx)
                res_buf = np.empty((s1 - s0, n), dtype=np.float64)
                comm.Recv([res_buf, MPI.DOUBLE], source=dst, tag=TAG_RES_BASE + t_idx)
                c[r0 + s0 : r0 + s1] = res_buf

        # Ранг 0 вычисляет свою полосу после блокирующего обслуживания рабочих процессов
        c[my_start:my_end] = a[my_start:my_end] @ b
        comm.Barrier()
        return c, MPI.Wtime() - t0

    b_buf = np.empty((n, n), dtype=np.float64)
    comm.Recv([b_buf, MPI.DOUBLE], source=0, tag=TAG_B)
    sub_ranges = split_ranges(my_end - my_start, tiles_per_rank)
    for t_idx, (s0, s1) in enumerate(sub_ranges):
        tile = np.empty((s1 - s0, n), dtype=np.float64)
        comm.Recv([tile, MPI.DOUBLE], source=0, tag=TAG_TILE_BASE + t_idx)
        res = np.ascontiguousarray(tile @ b_buf)
        comm.Send([res, MPI.DOUBLE], dest=0, tag=TAG_RES_BASE + t_idx)

    comm.Barrier()
    return None, MPI.Wtime() - t0


def _master_nonblocking(
    comm: MPI.Comm,
    a: np.ndarray,
    b: np.ndarray,
    n: int,
    tiles_per_rank: int,
) -> np.ndarray:
    size = comm.Get_size()
    rank_ranges = split_ranges(n, size)
    c = np.empty((n, n), dtype=np.float64)
    send_reqs: list[MPI.Request] = []
    recv_reqs: list[MPI.Request] = []
    keepalive: list[np.ndarray] = []

    # 1. Асинхронная рассылка B всем рабочим процессам одновременно
    for dst in range(1, size):
        send_reqs.append(comm.Isend([b, MPI.DOUBLE], dest=dst, tag=TAG_B))

    # 2. Конвейерная постановка Isend для тайлов A и Irecv для полос C всех рабочих рангов
    for dst in range(1, size):
        r0, r1 = rank_ranges[dst]
        sub_ranges = split_ranges(r1 - r0, tiles_per_rank)
        for t_idx, (s0, s1) in enumerate(sub_ranges):
            tile = np.ascontiguousarray(a[r0 + s0 : r0 + s1])
            keepalive.append(tile)
            send_reqs.append(comm.Isend([tile, MPI.DOUBLE], dest=dst, tag=TAG_TILE_BASE + t_idx))
            c_view = c[r0 + s0 : r0 + s1]
            recv_reqs.append(comm.Irecv([c_view, MPI.DOUBLE], source=dst, tag=TAG_RES_BASE + t_idx))

    # 3. Перекрытие коммуникаций и вычислений: ранг 0 считает свою полосу, пока идут обмены
    my_start, my_end = rank_ranges[0]
    c[my_start:my_end] = a[my_start:my_end] @ b

    MPI.Request.Waitall(send_reqs)
    MPI.Request.Waitall(recv_reqs)
    return c


def _worker_nonblocking(comm: MPI.Comm, n: int, my_rows: int, tiles_per_rank: int) -> None:
    b_buf = np.empty((n, n), dtype=np.float64)
    req_b = comm.Irecv([b_buf, MPI.DOUBLE], source=0, tag=TAG_B)

    sub_ranges = split_ranges(my_rows, tiles_per_rank)
    tile_bufs = [np.empty((s1 - s0, n), dtype=np.float64) for s0, s1 in sub_ranges]
    recv_reqs = [
        comm.Irecv([tile_bufs[idx], MPI.DOUBLE], source=0, tag=TAG_TILE_BASE + idx)
        for idx in range(len(sub_ranges))
    ]

    req_b.Wait()
    send_reqs: list[MPI.Request] = []
    out_bufs: list[np.ndarray] = []

    # Двойная буферизация: пока отправляется результат тайла t-1 (Isend), вычисляется тайл t
    for idx in range(len(sub_ranges)):
        recv_reqs[idx].Wait()
        res = np.ascontiguousarray(tile_bufs[idx] @ b_buf)
        out_bufs.append(res)
        send_reqs.append(comm.Isend([res, MPI.DOUBLE], dest=0, tag=TAG_RES_BASE + idx))

    MPI.Request.Waitall(send_reqs)


def matmul_nonblocking_p2p(
    comm: MPI.Comm,
    a: np.ndarray | None,
    b: np.ndarray | None,
    n: int,
    tiles_per_rank: int = 4,
) -> tuple[np.ndarray | None, float]:
    """Неблокирующее парное умножение (Isend/Irecv/Waitall) с перекрытием обмена и счёта."""
    rank = comm.Get_rank()
    size = comm.Get_size()
    rank_ranges = split_ranges(n, size)
    my_start, my_end = rank_ranges[rank]

    comm.Barrier()
    t0 = MPI.Wtime()

    if rank == 0:
        assert a is not None and b is not None
        c = _master_nonblocking(comm, a, b, n, tiles_per_rank)
        comm.Barrier()
        return c, MPI.Wtime() - t0

    _worker_nonblocking(comm, n, my_end - my_start, tiles_per_rank)
    comm.Barrier()
    return None, MPI.Wtime() - t0
