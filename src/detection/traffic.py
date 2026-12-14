"""R3: Downlink traffic volume calculation from per-cell running counters."""

import numpy as np
import pandas as pd

from src.config import DECIMAL_GB_DIVISOR


def compute_traffic(df: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """
    Calculate per-interval downlink traffic volume (bytes) per cell in event-time order.
    - First reading for a cell = 0
    - current >= previous -> current - previous
    - current < previous (counter restart) -> current
    Returns (df_with_dl_bytes_volume, total_traffic_gb).
    """
    if df.empty:
        out = df.copy()
        out["dl_bytes_volume"] = pd.Series(dtype="float64")
        return out, 0.0

    out = df.sort_values(["cell_id", "ts_utc"], kind="mergesort").reset_index(drop=True)

    prev_counter = out.groupby("cell_id", sort=False)["dl_bytes_total"].shift(1)
    curr_counter = out["dl_bytes_total"].astype("float64")

    is_first = prev_counter.isna()
    is_restart = (~is_first) & (curr_counter < prev_counter)

    volume = np.where(
        is_first,
        0.0,
        np.where(is_restart, curr_counter, curr_counter - prev_counter),
    )
    out["dl_bytes_volume"] = volume
    out["counter_restart"] = is_restart

    total_gb = float(out["dl_bytes_volume"].sum() / DECIMAL_GB_DIVISOR)
    return out, total_gb