"""Streamlit entrypoint for Network IQ — Network Intelligence Platform."""

import pandas as pd
import streamlit as st

from src.config import DEFAULT_CHUNK_SIZE, DEFAULT_WORKERS
from src.services.analysis import run_full_analysis
from src.ui.cell_grid import render_cell_grid
from src.ui.data_quality import render_data_quality
from src.ui.incidents import render_incidents
from src.ui.overview import render_overview
from src.ui.reports import render_reports
from src.ui.theme import apply_glass_theme, render_page_header
from src.ui.traffic_analytics import render_traffic_analytics


@st.cache_data(show_spinner="Running bounded-chunk multi-worker pipeline...")
def get_analysis_bundle(chunk_size: int, num_workers: int):
    return run_full_analysis(chunk_size=chunk_size, num_workers=num_workers)


def _filter_by_window(bundle, window_choice: str):
    df = bundle.df
    inc = bundle.site_incidents
    if window_choice == "Day 1 (2026-12-07 UTC)":
        cutoff = pd.Timestamp("2026-12-08 00:00:00+00:00")
        df_v = df.loc[df["ts_utc"] < cutoff]
        inc_v = inc.loc[inc["start_utc"] < cutoff] if not inc.empty else inc
    elif window_choice == "Day 2 (2026-12-08 UTC)":
        cutoff = pd.Timestamp("2026-12-08 00:00:00+00:00")
        df_v = df.loc[df["ts_utc"] >= cutoff]
        inc_v = inc.loc[inc["end_utc"] > cutoff] if not inc.empty else inc
    else:
        df_v, inc_v = df, inc
    return df_v, inc_v


def main() -> None:
    st.set_page_config(
        page_title="Network IQ — Network Intelligence Platform",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    if "nav_page" not in st.session_state:
        st.session_state["nav_page"] = "Overview"
    if "theme_mode" not in st.session_state:
        st.session_state["theme_mode"] = "Dark"

    with st.sidebar:
        st.markdown(
            """
            <div class="niq-brand">
                <div class="niq-brand-title">◈ Network IQ</div>
                <div class="niq-brand-sub">Network Intelligence Platform</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.session_state["theme_mode"] = st.radio(
            "Appearance",
            ["Dark", "Light"],
            index=0 if st.session_state["theme_mode"] == "Dark" else 1,
            horizontal=True,
        )

        st.markdown('<div class="niq-nav-section">Monitoring</div>', unsafe_allow_html=True)
        for label, key in [("⊞  Overview", "Overview"), ("⇅  Traffic Analytics", "Traffic Analytics"), ("▦  Cell Monitoring", "Cell Monitoring")]:
            if st.button(label, key=f"nav_{key}", use_container_width=True, type="primary" if st.session_state["nav_page"] == key else "secondary"):
                st.session_state["nav_page"] = key
                st.rerun()

        st.markdown('<div class="niq-nav-section">Analysis</div>', unsafe_allow_html=True)
        for label, key in [("⚡  Incident Detection", "Incident Detection"), ("✓  Data Quality", "Data Quality")]:
            if st.button(label, key=f"nav_{key}", use_container_width=True, type="primary" if st.session_state["nav_page"] == key else "secondary"):
                st.session_state["nav_page"] = key
                st.rerun()

        st.markdown('<div class="niq-nav-section">Management</div>', unsafe_allow_html=True)
        if st.button("▤  Reports", key="nav_Reports", use_container_width=True, type="primary" if st.session_state["nav_page"] == "Reports" else "secondary"):
            st.session_state["nav_page"] = "Reports"
            st.rerun()

    apply_glass_theme()

    try:
        bundle = get_analysis_bundle(DEFAULT_CHUNK_SIZE, DEFAULT_WORKERS)
    except FileNotFoundError as exc:
        st.error(f"Missing required input file: {exc}")
        st.stop()
    except Exception as exc:
        st.error(f"Pipeline error: {exc}")
        st.stop()

    with st.sidebar:
        st.divider()
        window_choice = st.selectbox(
            "Time Window",
            ["48 Hours (All)", "Day 1 (2026-12-07 UTC)", "Day 2 (2026-12-08 UTC)"],
            key="global_window",
        )
        if st.button("↻ Refresh Pipeline", use_container_width=True):
            st.cache_data.clear()
            st.toast("Cache cleared. Recomputing...", icon="🔄")
            st.rerun()
        st.caption(f"Status: **Active** · 480 Cells · {bundle.pipeline_stats.num_workers} Workers")

    df_view, inc_view = _filter_by_window(bundle, window_choice)
    t_min = df_view["ts_utc"].min().strftime("%Y-%m-%d %H:%M UTC") if not df_view.empty else "N/A"
    t_max = df_view["ts_utc"].max().strftime("%Y-%m-%d %H:%M UTC") if not df_view.empty else "N/A"

    page = st.session_state["nav_page"]
    subtitles = {
        "Overview": "Real-time network health, traffic volume, and site incident summary",
        "Traffic Analytics": "Downlink throughput, cluster load, and vendor-normalized PRB utilization",
        "Cell Monitoring": "Interactive 480-cell schematic grid and per-cell performance diagnostics",
        "Incident Detection": "Site outage detection (R4–R6) and sleeping-cell candidate evidence",
        "Data Quality": "Bounded-chunk ingestion audit, R1–R2 watermark metrics, and worker benchmarks",
        "Reports": "Operational summaries and downloadable JSON/CSV/Excel deliverables",
    }
    render_page_header(page, subtitles[page], f"{t_min} → {t_max}", bundle.generated_at_utc)

    if page == "Overview":
        render_overview(bundle, df_view, inc_view)
    elif page == "Traffic Analytics":
        render_traffic_analytics(bundle, df_view)
    elif page == "Cell Monitoring":
        render_cell_grid(bundle, df_view)
    elif page == "Incident Detection":
        render_incidents(bundle, df_view, inc_view)
    elif page == "Data Quality":
        render_data_quality(bundle)
    elif page == "Reports":
        render_reports(bundle)


if __name__ == "__main__":
    main()