import pandas as pd
from src.pipeline.worker import WatermarkDeduplicator


def test_r1_deduplication_keeps_highest_ingest_seq():
    dedup = WatermarkDeduplicator(lateness_hours=2)
    ts = pd.Timestamp("2026-12-07 10:00:00+00:00")
    dedup.add_row({"cell_id": "C1", "ts_utc": ts, "ingest_seq": 10, "dl_bytes_total": 100})
    dedup.add_row({"cell_id": "C1", "ts_utc": ts, "ingest_seq": 25, "dl_bytes_total": 250})
    dedup.add_row({"cell_id": "C1", "ts_utc": ts, "ingest_seq": 15, "dl_bytes_total": 150})

    df = dedup.flush_all()
    assert len(df) == 1
    assert df.iloc[0]["ingest_seq"] == 25
    assert df.iloc[0]["dl_bytes_total"] == 250
    assert dedup.duplicate_rows == 2