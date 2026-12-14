import pandas as pd
from src.detection.traffic import compute_traffic


def test_r3_traffic_first_reading_normal_and_restart():
    df = pd.DataFrame([
        # Out-of-order arrival: ts=10:10 arrives before 10:05
        {"cell_id": "C1", "ts_utc": pd.Timestamp("2026-12-07 10:10:00+00:00"), "dl_bytes_total": 300},
        {"cell_id": "C1", "ts_utc": pd.Timestamp("2026-12-07 10:00:00+00:00"), "dl_bytes_total": 1_000_000_000},
        {"cell_id": "C1", "ts_utc": pd.Timestamp("2026-12-07 10:05:00+00:00"), "dl_bytes_total": 1_500_000_000},
    ])
    out, total_gb = compute_traffic(df)
    # Chronological volumes: 0, 500_000_000, 300 (restart)
    assert list(out["dl_bytes_volume"]) == [0.0, 500_000_000.0, 300.0]
    assert abs(total_gb - 0.5000003) < 1e-9