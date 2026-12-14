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


def test_late_backfill_replaces_finalized_and_fills_gaps():
    dedup = WatermarkDeduplicator(lateness_hours=2)
    t_old = pd.Timestamp("2026-12-07 10:00:00+00:00")
    t_gap = pd.Timestamp("2026-12-07 10:05:00+00:00")
    t_new = pd.Timestamp("2026-12-07 15:00:00+00:00")

    dedup.add_row({"cell_id": "C1", "ts_utc": t_old, "ingest_seq": 10, "dl_bytes_total": 100})
    dedup.add_row({"cell_id": "C1", "ts_utc": t_new, "ingest_seq": 20, "dl_bytes_total": 500})
    dedup.advance_watermark()  # Finalizes t_old

    # Late rows (>2h past t_new): replace t_old with higher ingest_seq and fill t_gap
    dedup.add_row({"cell_id": "C1", "ts_utc": t_old, "ingest_seq": 99, "dl_bytes_total": 999})
    dedup.add_row({"cell_id": "C1", "ts_utc": t_gap, "ingest_seq": 100, "dl_bytes_total": 300})

    df = dedup.flush_all()
    assert len(df) == 3
    assert df.loc[df["ts_utc"] == t_old, "dl_bytes_total"].iloc[0] == 999
    assert dedup.late_beyond_watermark_rows == 2