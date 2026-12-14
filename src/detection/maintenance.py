"""R6: Maintenance window classification (planned vs. unplanned)."""

import pandas as pd


def classify_incidents_against_maintenance(
    site_incidents: pd.DataFrame,
    maintenance_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    R6: An incident is 'planned' ONLY if its entire [start_utc, end_utc) interval
    falls inside an approved maintenance window [start_utc, end_utc] for the same site_id.
    Partial overlap or no matching window is 'unplanned'.
    """
    out = site_incidents.copy()
    if out.empty:
        out["classification"] = pd.Series(dtype="object")
        out["maintenance_ticket"] = pd.Series(dtype="object")
        out["maintenance_evidence"] = pd.Series(dtype="object")
        return out

    maint_by_site: dict[str, list[dict]] = {}
    if not maintenance_df.empty:
        for site_id, grp in maintenance_df.groupby("site_id", sort=False):
            maint_by_site[str(site_id)] = grp.to_dict(orient="records")

    classifications: list[str] = []
    tickets: list[str | None] = []
    evidences: list[str] = []

    for row in out.to_dict(orient="records"):
        site_id = str(row["site_id"])
        inc_start = row["start_utc"]
        inc_end = row["end_utc"]

        windows = maint_by_site.get(site_id, [])
        matched_full = None
        partial_matches: list[str] = []

        for w in windows:
            w_start = w["start_utc"]
            w_end = w["end_utc"]
            if pd.isna(w_start) or pd.isna(w_end):
                continue

            if inc_start >= w_start and inc_end <= w_end:
                matched_full = w
                break
            elif inc_start < w_end and inc_end > w_start:
                partial_matches.append(str(w.get("ticket", "unknown")))

        if matched_full is not None:
            classifications.append("planned")
            tickets.append(str(matched_full.get("ticket")))
            evidences.append(
                f"Fully contained in {matched_full.get('ticket')} ({matched_full.get('activity', '')})"
            )
        elif partial_matches:
            classifications.append("unplanned")
            tickets.append(", ".join(partial_matches))
            evidences.append(f"Partial overlap only with ticket(s): {', '.join(partial_matches)}")
        else:
            classifications.append("unplanned")
            tickets.append(None)
            evidences.append("No matching site maintenance window")

    out["classification"] = classifications
    out["maintenance_ticket"] = tickets
    out["maintenance_evidence"] = evidences
    return out