"""R4 & R5: Availability classification, cell-level incidents, and site-level merging."""

from datetime import timedelta

import pandas as pd

from src.config import INTERVAL_MINUTES, MIN_INCIDENT_INTERVALS


def classify_availability(df: pd.DataFrame) -> pd.DataFrame:
    """
    R4: Only avail_sec == 0 is down. avail_sec > 0 is available.
    Missing avail_sec is unknown (not down).
    """
    out = df.copy()
    out["is_down"] = out["avail_sec"] == 0
    out["avail_state"] = "unknown"
    out.loc[out["avail_sec"] > 0, "avail_state"] = "healthy"
    out.loc[out["avail_sec"] == 0, "avail_state"] = "down"
    return out


def detect_cell_incidents(
    df: pd.DataFrame,
    min_consecutive_intervals: int = MIN_INCIDENT_INTERVALS,
) -> pd.DataFrame:
    """
    R5 (cell level): At least min_consecutive_intervals (default 3) consecutive
    5-minute observed down intervals for the same cell form an incident.
    A missing interval breaks the streak.
    Interval convention: [start_utc, end_utc) where end_utc = last_ts + 5 min.
    """
    columns = [
        "cell_id",
        "site_id",
        "cluster",
        "start_utc",
        "end_utc",
        "interval_count",
        "duration_minutes",
    ]
    if df.empty:
        return pd.DataFrame(columns=columns)

    down_df = df.loc[df["avail_sec"] == 0].sort_values(["cell_id", "ts_utc"], kind="mergesort")
    if down_df.empty:
        return pd.DataFrame(columns=columns)

    expected_step = timedelta(minutes=INTERVAL_MINUTES)
    incidents: list[dict] = []

    for cell_id, group in down_df.groupby("cell_id", sort=False):
        rows = group.to_dict(orient="records")
        streak = [rows[0]]

        for row in rows[1:]:
            if row["ts_utc"] - streak[-1]["ts_utc"] == expected_step:
                streak.append(row)
            else:
                if len(streak) >= min_consecutive_intervals:
                    incidents.append(_build_cell_incident(cell_id, streak, expected_step))
                streak = [row]

        if len(streak) >= min_consecutive_intervals:
            incidents.append(_build_cell_incident(cell_id, streak, expected_step))

    if not incidents:
        return pd.DataFrame(columns=columns)

    return pd.DataFrame(incidents).sort_values(["start_utc", "site_id", "cell_id"]).reset_index(drop=True)


def _build_cell_incident(cell_id: str, streak: list[dict], step: timedelta) -> dict:
    start_utc = streak[0]["ts_utc"]
    end_utc = streak[-1]["ts_utc"] + step
    return {
        "cell_id": cell_id,
        "site_id": streak[0].get("site_id"),
        "cluster": streak[0].get("cluster"),
        "start_utc": start_utc,
        "end_utc": end_utc,
        "interval_count": len(streak),
        "duration_minutes": len(streak) * INTERVAL_MINUTES,
    }


def merge_site_incidents(cell_incidents: pd.DataFrame) -> pd.DataFrame:
    """
    R5 (site level): Merge overlapping cell incidents at the same site_id
    into one site-level incident while preserving contributing cell evidence.
    Half-open intervals [start_utc, end_utc) overlap when next_start < current_end.
    """
    columns = [
        "site_id",
        "cluster",
        "start_utc",
        "end_utc",
        "duration_minutes",
        "affected_cells",
        "cell_count",
        "cell_incident_count",
    ]
    if cell_incidents.empty:
        return pd.DataFrame(columns=columns)

    sorted_inc = cell_incidents.sort_values(["site_id", "start_utc", "end_utc"], kind="mergesort")
    merged: list[dict] = []

    for site_id, group in sorted_inc.groupby("site_id", sort=False):
        rows = group.to_dict(orient="records")
        cur_start = rows[0]["start_utc"]
        cur_end = rows[0]["end_utc"]
        cur_cluster = rows[0].get("cluster")
        cur_cells = {rows[0]["cell_id"]}
        cur_inc_count = 1

        for row in rows[1:]:
            if row["start_utc"] < cur_end:
                if row["end_utc"] > cur_end:
                    cur_end = row["end_utc"]
                cur_cells.add(row["cell_id"])
                cur_inc_count += 1
            else:
                merged.append(_build_site_incident(site_id, cur_cluster, cur_start, cur_end, cur_cells, cur_inc_count))
                cur_start = row["start_utc"]
                cur_end = row["end_utc"]
                cur_cluster = row.get("cluster")
                cur_cells = {row["cell_id"]}
                cur_inc_count = 1

        merged.append(_build_site_incident(site_id, cur_cluster, cur_start, cur_end, cur_cells, cur_inc_count))

    return pd.DataFrame(merged).sort_values(["start_utc", "site_id"]).reset_index(drop=True)


def _build_site_incident(
    site_id: str,
    cluster: str | None,
    start_utc: pd.Timestamp,
    end_utc: pd.Timestamp,
    cells: set[str],
    inc_count: int,
) -> dict:
    duration_min = int((end_utc - start_utc).total_seconds() // 60)
    return {
        "site_id": site_id,
        "cluster": cluster,
        "start_utc": start_utc,
        "end_utc": end_utc,
        "duration_minutes": duration_min,
        "affected_cells": sorted(cells),
        "cell_count": len(cells),
        "cell_incident_count": inc_count,
    }