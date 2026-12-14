import pandas as pd
from src.detection.incidents import detect_cell_incidents, merge_site_incidents


def test_r5_consecutive_down_and_missing_gap():
    df = pd.DataFrame([
        {"cell_id": "C1", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:00:00+00:00"), "avail_sec": 0},
        {"cell_id": "C1", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:05:00+00:00"), "avail_sec": 0},
        # 10:10 missing -> breaks streak; 10:15 is single down interval -> NOT an incident
        {"cell_id": "C1", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:15:00+00:00"), "avail_sec": 0},
        # Overlapping down on C2 at same site S1
        {"cell_id": "C2", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:05:00+00:00"), "avail_sec": 0},
        {"cell_id": "C2", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:10:00+00:00"), "avail_sec": 0},
    ])
    cell_inc = detect_cell_incidents(df)
    assert len(cell_inc) == 2

    site_inc = merge_site_incidents(cell_inc)
    assert len(site_inc) == 1
    assert site_inc.iloc[0]["start_utc"] == pd.Timestamp("2026-12-07 10:00:00+00:00")
    assert site_inc.iloc[0]["end_utc"] == pd.Timestamp("2026-12-07 10:15:00+00:00")
    assert site_inc.iloc[0]["affected_cells"] == ["C1", "C2"]