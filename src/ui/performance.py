"""Pipeline Performance page: row diagnostics and 1-worker vs 4-worker benchmark."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.services.analysis import AnalysisBundle, run_worker_benchmark
from src.ui.theme import COLORS, style_plotly


def render_performance(bundle: AnalysisBundle) -> None:
    st.header("Pipeline Performance & Worker Benchmark")
    s = bundle.pipeline_stats

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Input Rows", f"{s.input_rows:,}")
    c2.metric("Duplicates Removed (R1)", f"{s.duplicate_rows:,}")
    c3.metric("Clean Finalized Rows", f"{s.finalized_rows:,}")
    c4.metric("Invalid / Unmatched", f"{s.invalid_rows} / {s.unmatched_cell_rows}")

    st.write(
        f"**Active Run Config:** `workers={s.num_workers}`, `chunk_size={s.chunk_size:,}`, "
        f"`elapsed={s.elapsed_seconds:.3f}s`, `throughput={s.rows_per_second:,.1f} rows/sec`"
    )

    st.subheader("1-Worker vs. 4-Worker Benchmark")
    st.caption("Runs the exact same dataset, chunk size, and machine for 1 worker and 4 workers and verifies identical outputs.")

    if st.button("Run Live 1 vs. 4 Worker Benchmark"):
        with st.spinner("Running 1-worker and 4-worker pipelines..."):
            bench = run_worker_benchmark(chunk_size=s.chunk_size)
        st.session_state["bench_result"] = bench

    bench = st.session_state.get("bench_result")
    if bench:
        w1 = bench["one_worker"]
        w4 = bench["four_workers"]
        bench_df = pd.DataFrame([
            {"Workers": 1, "Chunk Size": w1.chunk_size, "Elapsed (s)": w1.elapsed_seconds, "Rows / sec": w1.rows_per_second, "Finalized Rows": w1.finalized_rows},
            {"Workers": 4, "Chunk Size": w4.chunk_size, "Elapsed (s)": w4.elapsed_seconds, "Rows / sec": w4.rows_per_second, "Finalized Rows": w4.finalized_rows},
        ])
        st.dataframe(bench_df, use_container_width=True, hide_index=True)
        st.success(f"Output Agreement Check: {'PASSED (identical A1–A5)' if bench['answers_match'] else 'MISMATCH'}")

        fig_bench = px.bar(
            bench_df,
            x="Workers",
            y="Rows / sec",
            text="Elapsed (s)",
            color=bench_df["Workers"].astype(str),
            color_discrete_sequence=[COLORS["text_secondary"], COLORS["accent"]],
        )
        fig_bench.update_traces(texttemplate="%{text:.2f}s", textposition="outside")
        fig_bench.update_xaxes(type="category")
        st.plotly_chart(
            style_plotly(fig_bench, "1-Worker vs. 4-Worker Throughput", "Rows / second", "Worker Count", hovermode="closest"),
            use_container_width=True,
        )
        st.caption(f"Environment: {bench['environment']} | Run: {bench['run_timestamp_utc']}")

def render(bundle: AnalysisBundle, palette: dict[str, str] | None = None) -> None:
    """Standard page entry point for optional Performance page routing."""
    _ = palette
    render_performance(bundle)
