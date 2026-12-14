
"""Analysis service combining pipeline ingestion, detection rules, and benchmarking."""

from dataclasses import dataclass
from datetime import datetime, timezone
import platform

import pandas as pd

from src.config import (
    CELLS_CSV_PATH,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_WORKERS,
    KPI_CSV_PATH,
    KPI_LATE_CSV_PATH,
    MAINTENANCE_CSV_PATH,
    MIN_INCIDENT_INTERVALS,
)
from src.detection.incidents import (
    classify_availability,
    detect_cell_incidents,
    merge_site_incidents,
)
from src.detection.maintenance import classify_incidents_against_maintenance
from src.detection.prb import PrbStats, normalize_prb
from src.detection.sleeping import detect_sleeping_cells
from src.detection.traffic import compute_traffic
from src.pipeline.orchestrator import PipelineStats, run_ingestion_pipeline
from src.pipeline.reader import load_cells, load_maintenance


@dataclass
class AnalysisBundle:
    df: pd.DataFrame
    cells_df: pd.DataFrame
    maintenance_df: pd.DataFrame
    cell_incidents: pd.DataFrame
    site_incidents: pd.DataFrame
    sleeping_candidates: pd.DataFrame
    pipeline_stats: PipelineStats
    prb_stats: PrbStats
    total_traffic_gb: float
    answers: dict[str, str]
    generated_at_utc: str


def run_full_analysis(
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    num_workers: int | None = None,
    *,
    include_late: bool = True,
    min_incident_intervals: int = MIN_INCIDENT_INTERVALS,
    workers: int | None = None,
) -> AnalysisBundle:
    """
    Execute the complete Network IQ analysis pipeline.

    Supports:
    - Optional late KPI backfill.
    - Configurable incident interval threshold.
    - Configurable worker count.
    - Backward compatibility with num_workers.
    """

    # Resolve worker count while maintaining backward compatibility.
    selected_workers = (
        workers
        if workers is not None
        else num_workers
        if num_workers is not None
        else DEFAULT_WORKERS
    )

    if selected_workers < 1:
        raise ValueError("Worker count must be at least 1.")

    if chunk_size < 1:
        raise ValueError("Chunk size must be at least 1.")

    if min_incident_intervals < 1:
        raise ValueError("Minimum incident intervals must be at least 1.")

    # Include late backfill only when requested.
    late_path = KPI_LATE_CSV_PATH if include_late else None

    # 1. KPI ingestion and parallel processing.
    df, p_stats = run_ingestion_pipeline(
        kpi_path=KPI_CSV_PATH,
        cells_path=CELLS_CSV_PATH,
        kpi_late_path=late_path,
        chunk_size=chunk_size,
        num_workers=selected_workers,
    )

    # 2. Load supporting datasets.
    cells_df = load_cells(CELLS_CSV_PATH)
    maintenance_df = load_maintenance(MAINTENANCE_CSV_PATH)

    # 3. Traffic calculations.
    df, total_gb = compute_traffic(df)

    # 4. Availability classification.
    df = classify_availability(df)

    # 5. Cell-level incident detection.
    cell_inc = detect_cell_incidents(
        df,
        min_consecutive_intervals=min_incident_intervals,
    )

    # 6. Site-level incident merging.
    site_inc = merge_site_incidents(cell_inc)

    # 7. Maintenance classification.
    site_inc = classify_incidents_against_maintenance(
        site_inc,
        maintenance_df,
    )

    # 8. PRB normalization.
    df, prb_stats = normalize_prb(df)

    # 9. Sleeping-cell detection.
    sleeping = detect_sleeping_cells(df)

    # 10. Generate analysis answers.
    unplanned_count = (
        int((site_inc["classification"] == "unplanned").sum())
        if not site_inc.empty
        else 0
    )

    candidate_ids = (
        ",".join(sleeping["cell_id"].tolist())
        if not sleeping.empty
        else ""
    )

    answers = {
        "handover_ref": "NOC-5249",
        "A1": str(p_stats.finalized_rows),
        "A2": f"{total_gb:.3f}",
        "A3": str(unplanned_count),
        "A4": f"{prb_stats.mean_prb_pct:.2f}",
        "A5": candidate_ids,
    }

    # 11. Return complete analysis bundle.
    return AnalysisBundle(
        df=df,
        cells_df=cells_df,
        maintenance_df=maintenance_df,
        cell_incidents=cell_inc,
        site_incidents=site_inc,
        sleeping_candidates=sleeping,
        pipeline_stats=p_stats,
        prb_stats=prb_stats,
        total_traffic_gb=total_gb,
        answers=answers,
        generated_at_utc=datetime.now(timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S UTC"
        ),
    )


def run_worker_benchmark(
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> dict:
    """Benchmark 1 worker vs 4 workers on the same dataset and chunk size."""

    # Legacy num_workers calls remain supported.
    b1 = run_full_analysis(
        chunk_size=chunk_size,
        num_workers=1,
    )

    b4 = run_full_analysis(
        chunk_size=chunk_size,
        num_workers=4,
    )

    answers_match = b1.answers == b4.answers

    return {
        "one_worker": b1.pipeline_stats,
        "four_workers": b4.pipeline_stats,
        "answers_match": answers_match,
        "environment": (
            f"Python {platform.python_version()} | "
            f"{platform.system()} {platform.machine()}"
        ),
        "run_timestamp_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S UTC"
        ),
    }
