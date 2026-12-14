"""Bounded-memory CSV readers and input schema validation."""

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import pandas as pd

from src.config import (
    CELLS_REQUIRED_COLUMNS,
    KPI_REQUIRED_COLUMNS,
    MAINTENANCE_REQUIRED_COLUMNS,
    UTC_TZ,
)


@dataclass
class ChunkValidationStats:
    input_rows: int = 0
    valid_rows: int = 0
    invalid_rows: int = 0


def validate_columns(columns: list[str] | pd.Index, required: tuple[str, ...], source_name: str) -> None:
    """Raise ValueError if any required column is missing."""
    missing = [col for col in required if col not in columns]
    if missing:
        raise ValueError(f"{source_name} is missing required columns: {missing}")


def load_cells(path: Path) -> pd.DataFrame:
    """Load and validate cell inventory reference data."""
    if not path.exists():
        raise FileNotFoundError(f"Cells file not found: {path}")
    df = pd.read_csv(path)
    validate_columns(df.columns, CELLS_REQUIRED_COLUMNS, str(path))
    df["cell_id"] = df["cell_id"].astype(str).str.strip()
    df["site_id"] = df["site_id"].astype(str).str.strip()
    df["cluster"] = df["cluster"].astype(str).str.strip()
    df["vendor"] = df["vendor"].astype(str).str.strip().str.upper()
    df["status"] = df["status"].astype(str).str.strip().str.lower()
    return df


def load_maintenance(path: Path) -> pd.DataFrame:
    """Load and validate maintenance windows, converting IST to UTC."""
    if not path.exists():
        raise FileNotFoundError(f"Maintenance file not found: {path}")
    df = pd.read_csv(path)
    validate_columns(df.columns, MAINTENANCE_REQUIRED_COLUMNS, str(path))
    df["site_id"] = df["site_id"].astype(str).str.strip()

    # Parse IST timestamps and convert to UTC
    start_ist = pd.to_datetime(df["start_ist"], errors="coerce")
    end_ist = pd.to_datetime(df["end_ist"], errors="coerce")

    if start_ist.dt.tz is None:
        start_ist = start_ist.dt.tz_localize("Asia/Kolkata")
    else:
        start_ist = start_ist.dt.tz_convert("Asia/Kolkata")

    if end_ist.dt.tz is None:
        end_ist = end_ist.dt.tz_localize("Asia/Kolkata")
    else:
        end_ist = end_ist.dt.tz_convert("Asia/Kolkata")

    df["start_utc"] = start_ist.dt.tz_convert(UTC_TZ)
    df["end_utc"] = end_ist.dt.tz_convert(UTC_TZ)
    return df


def iter_kpi_chunks(
    path: Path,
    chunk_size: int,
) -> Iterator[tuple[pd.DataFrame, ChunkValidationStats]]:
    """
    Stream kpi_5min.csv in bounded chunks, validating required columns,
    UTC timestamps, and numeric fields without loading the whole file.
    """
    if not path.exists():
        raise FileNotFoundError(f"KPI file not found: {path}")
    if chunk_size < 1:
        raise ValueError("chunk_size must be >= 1")

    reader = pd.read_csv(path, chunksize=chunk_size)
    columns_checked = False

    for raw_chunk in reader:
        if not columns_checked:
            validate_columns(raw_chunk.columns, KPI_REQUIRED_COLUMNS, str(path))
            columns_checked = True

        stats = ChunkValidationStats(input_rows=len(raw_chunk))
        chunk = raw_chunk.copy()

        # Parse required identifiers and UTC timestamp
        chunk["cell_id"] = chunk["cell_id"].astype("string").str.strip()
        chunk["ingest_seq"] = pd.to_numeric(chunk["ingest_seq"], errors="coerce")
        chunk["ts_utc"] = pd.to_datetime(chunk["ts"], utc=True, errors="coerce")

        # Numeric KPI fields (prb_util may legitimately be empty/NaN)
        for col in ("dl_bytes_total", "rrc_conn", "drop_calls", "call_attempts", "avail_sec"):
            chunk[col] = pd.to_numeric(chunk[col], errors="coerce")
        chunk["prb_util"] = pd.to_numeric(chunk["prb_util"], errors="coerce")

        # A row is invalid if core keys or mandatory counters are missing/malformed
        valid_mask = (
            chunk["cell_id"].notna()
            & (chunk["cell_id"] != "")
            & chunk["ingest_seq"].notna()
            & chunk["ts_utc"].notna()
            & chunk["dl_bytes_total"].notna()
            & chunk["avail_sec"].notna()
        )

        valid_df = chunk.loc[valid_mask].copy()
        valid_df["ingest_seq"] = valid_df["ingest_seq"].astype("int64")

        stats.valid_rows = len(valid_df)
        stats.invalid_rows = stats.input_rows - stats.valid_rows

        yield valid_df, stats