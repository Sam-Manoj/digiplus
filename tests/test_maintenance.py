import pandas as pd
from src.detection.maintenance import classify_incidents_against_maintenance


def test_r6_full_containment_vs_partial_overlap():
    site_inc = pd.DataFrame([
        {
            "site_id": "S1",
            "start_utc": pd.Timestamp("2026-12-07 05:00:00+00:00"),
            "end_utc": pd.Timestamp("2026-12-07 05:30:00+00:00"),
        },
        {
            "site_id": "S1",
            "start_utc": pd.Timestamp("2026-12-07 05:45:00+00:00"),
            "end_utc": pd.Timestamp("2026-12-07 06:15:00+00:00"),
        },
    ])
    maint = pd.DataFrame([
        {
            "ticket": "CHG-1",
            "site_id": "S1",
            "activity": "Upgrade",
            "start_utc": pd.Timestamp("2026-12-07 04:30:00+00:00"),
            "end_utc": pd.Timestamp("2026-12-07 06:00:00+00:00"),
        }
    ])
    out = classify_incidents_against_maintenance(site_inc, maint)
    assert list(out["classification"]) == ["planned", "unplanned"]