"""Worker-level R1 deduplication and R2 two-hour watermark processing."""

from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import LATE_ARRIVAL_HOURS


@dataclass
class PartitionResult:
    partition_id: int
    df: pd.DataFrame
    input_rows: int
    duplicate_rows: int
    finalized_rows: int
    late_beyond_watermark_rows: int


class WatermarkDeduplicator:
    """
    Applies R1 (keep greatest ingest_seq per (cell_id, ts_utc)) and R2
    (hold intervals >= max_event_time - 2h until watermark advances or EOF).
    Also reconciles >2h late backfill rows (e.g. kpi_late.csv) against
    already-finalized keys via R1 so gaps are filled and readings updated.
    """

    def __init__(self, lateness_hours: int = LATE_ARRIVAL_HOURS) -> None:
        self.lateness_delta = timedelta(hours=lateness_hours)
        self.max_event_time: pd.Timestamp | None = None
        self.buffer: dict[tuple[str, pd.Timestamp], dict[str, Any]] = {}
        self.finalized: list[dict[str, Any]] = []
        self.finalized_index: dict[tuple[str, pd.Timestamp], int] = {}
        self.input_rows = 0
        self.duplicate_rows = 0
        self.late_beyond_watermark_rows = 0

    @property
    def watermark(self) -> pd.Timestamp | None:
        if self.max_event_time is None:
            return None
        return self.max_event_time - self.lateness_delta

    def add_row(self, row: dict[str, Any]) -> None:
        self.input_rows += 1
        ts_utc: pd.Timestamp = row["ts_utc"]
        key = (str(row["cell_id"]), ts_utc)

        if self.max_event_time is None or ts_utc > self.max_event_time:
            self.max_event_time = ts_utc

        wm = self.watermark
        if wm is not None and ts_utc < wm:
            self.late_beyond_watermark_rows += 1

        # 1. Reconcile against already-finalized keys (late backfill > 2h)
        fin_idx = self.finalized_index.get(key)
        if fin_idx is not None:
            self.duplicate_rows += 1
            if int(row["ingest_seq"]) > int(self.finalized[fin_idx]["ingest_seq"]):
                self.finalized[fin_idx] = row
            return

        # 2. Deduplicate inside the active watermark buffer
        existing = self.buffer.get(key)
        if existing is None:
            self.buffer[key] = row
        else:
            self.duplicate_rows += 1
            if int(row["ingest_seq"]) > int(existing["ingest_seq"]):
                self.buffer[key] = row

    def advance_watermark(self) -> None:
        """Finalize intervals strictly older than (max_event_time - 2h)."""
        wm = self.watermark
        if wm is None:
            return
        ready_keys = [k for k in self.buffer if k[1] < wm]
        for k in ready_keys:
            idx = len(self.finalized)
            self.finalized.append(self.buffer.pop(k))
            self.finalized_index[k] = idx

    def flush_all(self) -> pd.DataFrame:
        """Flush remaining buffered intervals at end-of-file."""
        if self.buffer:
            for k, row in self.buffer.items():
                idx = len(self.finalized)
                self.finalized.append(row)
                self.finalized_index[k] = idx
            self.buffer.clear()

        if not self.finalized:
            return pd.DataFrame()

        df = pd.DataFrame(self.finalized)
        df = df.sort_values(["cell_id", "ts_utc"], kind="mergesort").reset_index(drop=True)
        return df


def process_partition_file(args: tuple[int, str, int]) -> PartitionResult:
    """
    Worker entrypoint executed in ProcessPoolExecutor.
    Reads a single cell-partitioned CSV in bounded chunks and runs R1 + R2.
    """
    partition_id, partition_path_str, chunk_size = args
    partition_path = Path(partition_path_str)

    if not partition_path.exists():
        return PartitionResult(
            partition_id=partition_id,
            df=pd.DataFrame(),
            input_rows=0,
            duplicate_rows=0,
            finalized_rows=0,
            late_beyond_watermark_rows=0,
        )

    dedup = WatermarkDeduplicator(lateness_hours=LATE_ARRIVAL_HOURS)

    for chunk in pd.read_csv(partition_path, chunksize=chunk_size):
        chunk["ts_utc"] = pd.to_datetime(chunk["ts_utc"], utc=True)
        for row in chunk.to_dict(orient="records"):
            dedup.add_row(row)
        dedup.advance_watermark()

    df = dedup.flush_all()
    return PartitionResult(
        partition_id=partition_id,
        df=df,
        input_rows=dedup.input_rows,
        duplicate_rows=dedup.duplicate_rows,
        finalized_rows=len(df),
        late_beyond_watermark_rows=dedup.late_beyond_watermark_rows,
    )