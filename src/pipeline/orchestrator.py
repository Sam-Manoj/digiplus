"""Orchestrates bounded-chunk KPI ingestion (including late backfill), partitioning, and metadata join."""

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
import tempfile
import time

import pandas as pd

from src.config import (
    CELLS_CSV_PATH,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_WORKERS,
    KPI_CSV_PATH,
    KPI_LATE_CSV_PATH,
)
from src.pipeline.partition import get_partition_id
from src.pipeline.reader import iter_kpi_chunks, load_cells
from src.pipeline.worker import PartitionResult, process_partition_file


@dataclass
class PipelineStats:
    input_rows: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    finalized_rows: int
    unmatched_cell_rows: int
    late_beyond_watermark_rows: int
    chunk_size: int
    num_workers: int
    elapsed_seconds: float
    rows_per_second: float


def run_ingestion_pipeline(
    kpi_path: Path = KPI_CSV_PATH,
    cells_path: Path = CELLS_CSV_PATH,
    kpi_late_path: Path | None = KPI_LATE_CSV_PATH,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    num_workers: int = DEFAULT_WORKERS,
) -> tuple[pd.DataFrame, PipelineStats]:
    """
    1. Stream kpi_5min.csv (and kpi_late.csv if present) in bounded chunks.
    2. Partition valid rows deterministically by cell_id into temporary partition CSVs.
    3. Process partitions in parallel via ProcessPoolExecutor (R1 dedup + R2 watermark).
    4. Join cells.csv metadata and return clean DataFrame + diagnostics.
    """
    start_time = time.perf_counter()
    cells_df = load_cells(cells_path)

    total_input = 0
    total_valid = 0
    total_invalid = 0

    kpi_sources = [kpi_path]
    if kpi_late_path is not None and kpi_late_path.exists():
        kpi_sources.append(kpi_late_path)

    with tempfile.TemporaryDirectory(prefix="nom_partitions_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        partition_paths = {p: tmp_path / f"part_{p}.csv" for p in range(num_workers)}
        header_written = {p: False for p in range(num_workers)}

        for source_path in kpi_sources:
            for valid_chunk, chunk_stats in iter_kpi_chunks(source_path, chunk_size=chunk_size):
                total_input += chunk_stats.input_rows
                total_valid += chunk_stats.valid_rows
                total_invalid += chunk_stats.invalid_rows

                if valid_chunk.empty:
                    continue

                valid_chunk["partition_id"] = valid_chunk["cell_id"].map(
                    lambda cid: get_partition_id(cid, num_workers)
                )

                for p_id, part_df in valid_chunk.groupby("partition_id", sort=False):
                    out_df = part_df.drop(columns=["partition_id"])
                    out_df.to_csv(
                        partition_paths[int(p_id)],
                        mode="a",
                        header=not header_written[int(p_id)],
                        index=False,
                    )
                    header_written[int(p_id)] = True

        tasks = [
            (p_id, str(partition_paths[p_id]), chunk_size)
            for p_id in range(num_workers)
            if header_written[p_id]
        ]

        results: list[PartitionResult] = []
        if num_workers == 1:
            for t in tasks:
                results.append(process_partition_file(t))
        else:
            with ProcessPoolExecutor(max_workers=num_workers) as executor:
                results = list(executor.map(process_partition_file, tasks))

    non_empty_dfs = [r.df for r in results if not r.df.empty]
    if non_empty_dfs:
        clean_df = pd.concat(non_empty_dfs, ignore_index=True)
        clean_df = clean_df.sort_values(["cell_id", "ts_utc"], kind="mergesort").reset_index(drop=True)
    else:
        clean_df = pd.DataFrame()

    total_duplicates = sum(r.duplicate_rows for r in results)
    total_finalized = len(clean_df)
    total_late_beyond = sum(r.late_beyond_watermark_rows for r in results)

    unmatched_cells = 0
    if not clean_df.empty:
        clean_df = clean_df.merge(
            cells_df[["cell_id", "site_id", "cluster", "vendor", "band_mhz", "status", "decommissioned_at"]],
            on="cell_id",
            how="left",
        )
        unmatched_cells = int(clean_df["site_id"].isna().sum())

    elapsed = time.perf_counter() - start_time
    rps = total_input / elapsed if elapsed > 0 else 0.0

    stats = PipelineStats(
        input_rows=total_input,
        valid_rows=total_valid,
        invalid_rows=total_invalid,
        duplicate_rows=total_duplicates,
        finalized_rows=total_finalized,
        unmatched_cell_rows=unmatched_cells,
        late_beyond_watermark_rows=total_late_beyond,
        chunk_size=chunk_size,
        num_workers=num_workers,
        elapsed_seconds=round(elapsed, 3),
        rows_per_second=round(rps, 1),
    )
    return clean_df, stats