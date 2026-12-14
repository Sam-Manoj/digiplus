"""Data Quality & Pipeline Performance page: R1–R2 audit, completeness, and 1-vs-4 benchmark."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.services.analysis import AnalysisBundle, run_worker_benchmark
from src.ui.theme import PALETTE, render_kpi_card, style_plotly


def render_data_quality(bundle: AnalysisBundle) -> None:
    s = bundle.pipeline_stats
    p = bundle.prb_stats

    expected_total = 480 * 576
    missing_intervals = max(expected_total - s.finalized_rows, 0)
    completeness_pct = (s.finalized_rows / expected_total) * 100.0 if expected_total else 0.0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Incoming Records", f"{s.input_rows:,}", f"{s.invalid_rows} invalid / {s.unmatched_cell_rows} unmatched", "⬇", PALETTE["accent_secondary"])
    with k2:
        render_kpi_card("Duplicates Removed", f"{s.duplicate_rows:,}", "R1 kept max(ingest_seq) per key", "❐", PALETTE["accent_primary"])
    with k3:
        render_kpi_card("Data Completeness", f"{completeness_pct:.2f}%", f"{missing_intervals:,} missing intervals vs 480×576", "✓", PALETTE["success"])
    with k4:
        render_kpi_card("Late Beyond 2h", f"{s.late_beyond_watermark_rows:,}", "R2 2-hour watermark respected", "⏱", PALETTE["warning"])

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    # Completeness trend over event time
    ts_counts = bundle.df.groupby("ts_utc", as_index=False)["cell_id"].nunique()
    ts_counts["completeness_pct"] = (ts_counts["cell_id"] / 480.0) * 100.0
    fig_comp = px.line(ts_counts, x="ts_utc", y="completeness_pct", color_discrete_sequence=[PALETTE["success"]])
    st.plotly_chart(style_plotly(fig_comp, "Interval Completeness Over Event Time (% of 480 Cells)", "Completeness (%)"), use_container_width=True)

    # R7 PRB Dictionary Audit
    st.subheader("R7 PRB Vendor Normalization Audit")
    st.info(
        f"Data inspection confirmed BRAVO & CHARLIE dictionary descriptions were swapped. "
        f"ALPHA & BRAVO are normalized as % (0–100); CHARLIE is scaled ×100. "
        f"Missing PRB values excluded from mean: **{p.missing_count:,}** | Unexpected out-of-range: **{p.unexpected_count}**."
    )

    # Live 1-vs-4 Worker Benchmark
    st.subheader("Pipeline Benchmark (1 Worker vs. 4 Workers)")
    st.write(
        f"**Active Run:** `workers={s.num_workers}`, `chunk_size={s.chunk_size:,}`, "
        f"`elapsed={s.elapsed_seconds:.3f}s`, `throughput={s.rows_per_second:,.1f} rows/sec`"
    )

    if st.button("Run Live 1 vs. 4 Worker Benchmark"):
        with st.spinner("Benchmarking 1-worker and 4-worker pipelines..."):
            bench = run_worker_benchmark(chunk_size=s.chunk_size)
        st.session_state["bench_result"] = bench
        st.toast("Benchmark completed!", icon="✅")

    bench = st.session_state.get("bench_result")
    if bench:
        w1, w4 = bench["one_worker"], bench["four_workers"]
        bench_df = pd.DataFrame([
            {"Workers": "1 Worker", "Chunk Size": w1.chunk_size, "Elapsed (s)": w1.elapsed_seconds, "Rows / sec": w1.rows_per_second, "Finalized Rows": w1.finalized_rows},
            {"Workers": "4 Workers", "Chunk Size": w4.chunk_size, "Elapsed (s)": w4.elapsed_seconds, "Rows / sec": w4.rows_per_second, "Finalized Rows": w4.finalized_rows},
        ])
        st.dataframe(bench_df, use_container_width=True, hide_index=True)
        st.success(f"Output Agreement Check: {'PASSED (identical A1–A5)' if bench['answers_match'] else 'MISMATCH'}")

        fig_b = px.bar(bench_df, x="Workers", y="Rows / sec", text="Elapsed (s)", color="Workers", color_discrete_sequence=[PALETTE["neutral"], PALETTE["accent_primary"]])
        fig_b.update_traces(texttemplate="%{text:.2f}s", textposition="outside")
        st.plotly_chart(style_plotly(fig_b, "1-Worker vs. 4-Worker Throughput", "Rows / second", "Configuration", hovermode="closest"), use_container_width=True)
        st.caption(f"Environment: {bench['environment']} | Run: {bench['run_timestamp_utc']}")