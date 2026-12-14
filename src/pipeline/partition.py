"""Deterministic cell-to-worker partitioning."""

import zlib


def get_partition_id(cell_id: str, num_workers: int) -> int:
    """Map a cell_id deterministically to a worker partition [0, num_workers)."""
    if num_workers < 1:
        raise ValueError("num_workers must be >= 1")
    digest = zlib.crc32(str(cell_id).encode("utf-8"))
    return digest % num_workers