import numpy as np
import pandas as pd
from src.detection.prb import normalize_prb


def test_r7_prb_vendor_normalization_and_nan_exclusion():
    df = pd.DataFrame([
        {"vendor": "ALPHA", "prb_util": 50.0},
        {"vendor": "BRAVO", "prb_util": 70.0},
        {"vendor": "CHARLIE", "prb_util": 0.60},
        {"vendor": "CHARLIE", "prb_util": np.nan},
    ])
    out, stats = normalize_prb(df)
    assert list(out["prb_norm_pct"].dropna()) == [50.0, 70.0, 60.0]
    assert abs(stats.mean_prb_pct - 60.0) < 1e-9
    assert stats.missing_count == 1