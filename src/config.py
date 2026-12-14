"""Central configuration and schema constants for Network Operations Monitor."""

from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

KPI_CSV_PATH = DATA_DIR / "kpi_5min.csv"
KPI_LATE_CSV_PATH = DATA_DIR / "kpi_late.csv"
CELLS_CSV_PATH = DATA_DIR / "cells.csv"
MAINTENANCE_CSV_PATH = DATA_DIR / "maintenance.csv"

# Pipeline & detection defaults
DEFAULT_CHUNK_SIZE = 25_000
DEFAULT_WORKERS = 4
LATE_ARRIVAL_HOURS = 2
INTERVAL_MINUTES = 5
MIN_INCIDENT_INTERVALS = 3
DECIMAL_GB_DIVISOR = 1_000_000_000

# Timezones
UTC_TZ = ZoneInfo("UTC")
IST_TZ = ZoneInfo("Asia/Kolkata")

# Required columns
KPI_REQUIRED_COLUMNS = (
    "ingest_seq",
    "ts",
    "cell_id",
    "dl_bytes_total",
    "prb_util",
    "rrc_conn",
    "drop_calls",
    "call_attempts",
    "avail_sec",
)

CELLS_REQUIRED_COLUMNS = (
    "cell_id",
    "site_id",
    "cluster",
    "vendor",
    "band_mhz",
    "status",
    "decommissioned_at",
)

MAINTENANCE_REQUIRED_COLUMNS = (
    "ticket",
    "site_id",
    "activity",
    "start_ist",
    "end_ist",
)