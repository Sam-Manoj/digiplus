"""R7: Vendor-aware PRB utilization normalization and mean calculation."""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class PrbStats:
    mean_prb_pct: float
    valid_count: int
    missing_count: int
    unexpected_count: int
    unknown_vendor_count: int


def normalize_prb(df: pd.DataFrame) -> tuple[pd.DataFrame, PrbStats]:
    """
    R7: Normalize PRB to percentage points [0, 100].
    Observed data (contradicting swapped dictionary):
      - ALPHA: percentage points (0..100)
      - BRAVO: percentage points (0..100)
      - CHARLIE: ratio (0..1) -> multiply by 100
    Excludes missing/NaN values from the mean and reports out-of-range values.
    """
    out = df.copy()
    if out.empty:
        out["prb_norm_pct"] = pd.Series(dtype="float64")
        return out, PrbStats(0.0, 0, 0, 0, 0)

    vendor = out["vendor"].astype(str).str.strip().str.upper()
    raw_prb = pd.to_numeric(out["prb_util"], errors="coerce")

    known_vendors = {"ALPHA", "BRAVO", "CHARLIE"}
    unknown_vendor_mask = ~vendor.isin(known_vendors) & raw_prb.notna()

    norm = np.where(
        vendor == "CHARLIE",
        raw_prb * 100.0,
        np.where(vendor.isin(["ALPHA", "BRAVO"]), raw_prb, np.nan),
    )
    norm_series = pd.Series(norm, index=out.index, dtype="float64")
    out["prb_norm_pct"] = norm_series

    missing_count = int(raw_prb.isna().sum())
    unexpected_mask = norm_series.notna() & ((norm_series < 0.0) | (norm_series > 100.0))
    unexpected_count = int(unexpected_mask.sum())

    valid_series = norm_series.dropna()
    mean_val = float(valid_series.mean()) if not valid_series.empty else 0.0

    stats = PrbStats(
        mean_prb_pct=mean_val,
        valid_count=int(valid_series.shape[0]),
        missing_count=missing_count,
        unexpected_count=unexpected_count,
        unknown_vendor_count=int(unknown_vendor_mask.sum()),
    )
    return out, stats