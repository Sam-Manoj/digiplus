"""Explainable sleeping-cell candidate detection."""

from datetime import timedelta

import pandas as pd

from src.config import INTERVAL_MINUTES


def detect_sleeping_cells(
    df: pd.DataFrame,
    min_intervals: int = 12,
    near_zero_bytes: float = 1_000.0,
    min_baseline_bytes: float = 10_000_000.0,
) -> pd.DataFrame:
    """
    Identify sleeping-cell candidates using availability, sustained zero/near-zero
    traffic, same-cell Day-1 time-of-day baseline (>= 10 MB/5m), and peer activity.
    """
    columns = [
        "cell_id",
        "site_id",
        "cluster",
        "vendor",
        "start_utc",
        "end_utc",
        "interval_count",
        "duration_minutes",
        "day2_mean_bytes",
        "day1_baseline_bytes",
        "peer_mean_bytes",
        "drop_vs_day1_pct",
        "reason",
    ]
    if df.empty:
        return pd.DataFrame(columns=columns)

    work = df.sort_values(["cell_id", "ts_utc"], kind="mergesort").copy()

    # Exclude decommissioned cells
    if "status" in work.columns:
        work = work.loc[work["status"].astype(str).str.lower() != "decommissioned"].copy()

    if work.empty:
        return pd.DataFrame(columns=columns)

    # Exclude each cell's first reading (R3 defines first reading volume = 0)
    work["row_idx_in_cell"] = work.groupby("cell_id", sort=False).cumcount()
    work = work.loc[work["row_idx_in_cell"] > 0].copy()

    cell_ts_traffic = work.set_index(["cell_id", "ts_utc"])["dl_bytes_volume"]

    active_peers = work.loc[(work["avail_sec"] > 0) & (work["dl_bytes_volume"] > near_zero_bytes)]
    site_ts_mean = active_peers.groupby(["site_id", "ts_utc"])["dl_bytes_volume"].mean()
    cluster_ts_mean = active_peers.groupby(["cluster", "ts_utc"])["dl_bytes_volume"].mean()

    expected_step = timedelta(minutes=INTERVAL_MINUTES)
    suspected_mask = (work["avail_sec"] > 0) & (work["dl_bytes_volume"] <= near_zero_bytes)
    suspected_df = work.loc[suspected_mask]

    raw_streaks: list[dict] = []

    for cell_id, group in suspected_df.groupby("cell_id", sort=False):
        rows = group.to_dict(orient="records")
        streaks: list[list[dict]] = []
        current_streak = [rows[0]]

        for row in rows[1:]:
            if row["ts_utc"] - current_streak[-1]["ts_utc"] == expected_step:
                current_streak.append(row)
            else:
                if len(current_streak) >= min_intervals:
                    streaks.append(current_streak)
                current_streak = [row]

        if len(current_streak) >= min_intervals:
            streaks.append(current_streak)

        for streak in streaks:
            site_id = streak[0].get("site_id")
            cluster = streak[0].get("cluster")
            vendor = streak[0].get("vendor")
            day2_mean = sum(r["dl_bytes_volume"] for r in streak) / len(streak)

            day1_vals = [
                float(val)
                for r in streak
                if (val := cell_ts_traffic.get((cell_id, r["ts_utc"] - timedelta(hours=24)))) is not None
            ]
            if not day1_vals:
                continue
            day1_mean = sum(day1_vals) / len(day1_vals)

            peer_vals = []
            for r in streak:
                ts = r["ts_utc"]
                val = site_ts_mean.get((site_id, ts))
                if val is None:
                    val = cluster_ts_mean.get((cluster, ts))
                if val is not None:
                    peer_vals.append(float(val))
            peer_mean = sum(peer_vals) / len(peer_vals) if peer_vals else 0.0

            if day1_mean < min_baseline_bytes or peer_mean < min_baseline_bytes:
                continue

            raw_streaks.append({
                "cell_id": cell_id,
                "site_id": site_id,
                "cluster": cluster,
                "vendor": vendor,
                "start_utc": streak[0]["ts_utc"],
                "end_utc": streak[-1]["ts_utc"] + expected_step,
                "interval_count": len(streak),
                "day2_sum": sum(r["dl_bytes_volume"] for r in streak),
                "day1_sum": day1_mean * len(streak),
                "peer_sum": peer_mean * len(streak),
            })

    if not raw_streaks:
        return pd.DataFrame(columns=columns)

    # Aggregate multiple qualifying streaks per cell into one candidate record
    candidates: list[dict] = []
    for cell_id, grp in pd.DataFrame(raw_streaks).groupby("cell_id", sort=True):
        total_intervals = int(grp["interval_count"].sum())
        duration_min = total_intervals * INTERVAL_MINUTES
        day2_mean = float(grp["day2_sum"].sum() / total_intervals)
        day1_mean = float(grp["day1_sum"].sum() / total_intervals)
        peer_mean = float(grp["peer_sum"].sum() / total_intervals)
        drop_pct = ((day1_mean - day2_mean) / day1_mean) * 100.0 if day1_mean > 0 else 0.0

        first = grp.iloc[0]
        reason = (
            f"Available (avail_sec > 0) with near-zero traffic ({day2_mean:,.0f} B/5m) "
            f"for {duration_min} min; Day-1 baseline was {day1_mean/1e6:,.1f} MB/5m "
            f"({drop_pct:.1f}% drop) while peers averaged {peer_mean/1e6:,.1f} MB/5m."
        )
        candidates.append({
            "cell_id": cell_id,
            "site_id": first["site_id"],
            "cluster": first["cluster"],
            "vendor": first["vendor"],
            "start_utc": grp["start_utc"].min(),
            "end_utc": grp["end_utc"].max(),
            "interval_count": total_intervals,
            "duration_minutes": duration_min,
            "day2_mean_bytes": round(day2_mean, 1),
            "day1_baseline_bytes": round(day1_mean, 1),
            "peer_mean_bytes": round(peer_mean, 1),
            "drop_vs_day1_pct": round(drop_pct, 2),
            "reason": reason,
        })

    return pd.DataFrame(candidates).sort_values("cell_id").reset_index(drop=True)