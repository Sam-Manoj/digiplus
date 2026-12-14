import pandas as pd
from src.detection.incidents import detect_cell_incidents, merge_site_incidents


def test_r5_requires_three_consecutive_down_intervals():
    df = pd.DataFrame([
        # C1: 3 consecutive down intervals -> incident
        {"cell_id": "C1", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:00:00+00:00"), "avail_sec": 0},
        {"cell_id": "C1", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:05:00+00:00"), "avail_sec": 0},
        {"cell_id": "C1", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:10:00+00:00"), "avail_sec": 0},
        # 10:15 missing -> breaks streak; 10:20+10:25 is only 2 intervals -> NOT an incident
        {"cell_id": "C1", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:20:00+00:00"), "avail_sec": 0},
        {"cell_id": "C1", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:25:00+00:00"), "avail_sec": 0},
        # C2: 3 consecutive down overlapping C1 at same site S1
        {"cell_id": "C2", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:05:00+00:00"), "avail_sec": 0},
        {"cell_id": "C2", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:10:00+00:00"), "avail_sec": 0},
        {"cell_id": "C2", "site_id": "S1", "cluster": "CL1", "ts_utc": pd.Timestamp("2026-12-07 10:15:00+00:00"), "avail_sec": 0},
    ])
    cell_inc = detect_cell_incidents(df)
    assert len(cell_inc) == 2

    site_inc = merge_site_incidents(cell_inc)
    assert len(site_inc) == 1
    assert site_inc.iloc[0]["start_utc"] == pd.Timestamp("2026-12-07 10:00:00+00:00")
    assert site_inc.iloc[0]["end_utc"] == pd.Timestamp("2026-12-07 10:20:00+00:00")
    assert site_inc.iloc[0]["affected_cells"] == ["C1", "C2"]