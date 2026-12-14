"""Streamlit entrypoint for Network IQ / Network Operations Monitor."""

from __future__ import annotations

import streamlit as st

from src.config import DEFAULT_CHUNK_SIZE, DEFAULT_WORKERS
from src.services.analysis import run_full_analysis
from src.ui import (
    cell_grid,
    data_quality,
    incidents,
    overview,
    reports,
    traffic_analytics,
)
from src.ui.theme import inject_theme_css, render_dot_loader

NAV_ITEMS: list[tuple[str, str]] = [
    ("overview", "Overview"),
    ("traffic", "Traffic Analytics"),
    ("cells", "Cell Activity Grid"),
    ("incidents", "Incidents & Sleeping"),
    ("quality", "Data Quality & Pipeline"),
    ("reports", "Reports & Exports"),
]


@st.cache_data(show_spinner=False)
def _cached_analysis(
    include_late: bool,
    min_incident_intervals: int,
    workers: int,
    chunk_size: int,
) -> dict:
    """Cache full pipeline results per configuration."""
    return run_full_analysis(
        include_late=include_late,
        min_incident_intervals=min_incident_intervals,
        workers=workers,
        chunk_size=chunk_size,
    )


def main() -> None:
    st.set_page_config(
        page_title="Network IQ · NOC Monitor",
        page_icon="📡",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Session state defaults
    if "theme_mode" not in st.session_state:
        st.session_state.theme_mode = "dark"
    if "active_page" not in st.session_state:
        st.session_state.active_page = "overview"

    # Sidebar controls
    with st.sidebar:
        st.markdown(
            """
            <div class="niq-sidebar-brand-wrap">
                <div class="niq-sidebar-brand">
                    <span class="niq-sidebar-dot"></span>
                    <span>Network IQ</span>
                </div>
                <div class="niq-sidebar-sub">NOC-5249 · 480 Cells · 48h Window</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="niq-nav-section-label">Workspace</div>', unsafe_allow_html=True)
        for key, label in NAV_ITEMS:
            is_active = st.session_state.active_page == key
            if st.button(
                label,
                key=f"nav_{key}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                st.session_state.active_page = key
                st.rerun()

        st.markdown('<div class="niq-nav-section-label">Pipeline & View</div>', unsafe_allow_html=True)

        apply_change_request = st.toggle(
            "Change Request (kpi_late + R5=3)",
            value=True,
            help="Include >2h late backfill (kpi_late.csv) and 3-interval R5 threshold.",
        )
        workers = st.radio(
            "Worker Processes",
            options=[1, 4],
            index=1 if DEFAULT_WORKERS == 4 else 0,
            horizontal=True,
        )
        light_mode = st.toggle(
            "Light Mode",
            value=(st.session_state.theme_mode == "light"),
        )
        st.session_state.theme_mode = "light" if light_mode else "dark"

    # Inject active theme CSS (fonts, sidebar pills, dot loader, fade-in)
    palette = inject_theme_css(st.session_state.theme_mode)

    min_intervals = 3 if apply_change_request else 2
    mode_label = (
        "Post-Change (kpi_late.csv · R5 >= 3)"
        if apply_change_request
        else "Baseline (kpi_5min.csv · R5 >= 2)"
    )

    # Show 4-dot preloader while pipeline runs or fetches cache
    loader_slot = st.empty()
    loader_slot.markdown(
        render_dot_loader(
            title="Running Network IQ Telemetry Pipeline...",
            subtitle=f"{mode_label} · {workers} worker(s) · chunk={DEFAULT_CHUNK_SIZE:,}",
        ),
        unsafe_allow_html=True,
    )

    try:
        analysis = _cached_analysis(
            include_late=apply_change_request,
            min_incident_intervals=min_intervals,
            workers=workers,
            chunk_size=DEFAULT_CHUNK_SIZE,
        )
    finally:
        # Clear loader so output fades in cleanly
        loader_slot.empty()

    # Route to selected page inside a fade-in container
    page = st.session_state.active_page
    with st.container():
        st.markdown('<div class="niq-fade-in">', unsafe_allow_html=True)
        if page == "overview":
            overview.render(analysis, palette)
        elif page == "traffic":
            traffic_analytics.render(analysis, palette)
        elif page == "cells":
            cell_grid.render(analysis, palette)
        elif page == "incidents":
            incidents.render(analysis, palette)
        elif page == "quality":
            data_quality.render(analysis, palette)
        elif page == "reports":
            reports.render(analysis, palette)
        st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()