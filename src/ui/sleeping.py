"""Sleeping Cells page: suspicious candidates with Day-1 and peer evidence."""

from datetime import timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.services.analysis import AnalysisBundle
from src.ui.theme import COLORS, style_plotly


def render_sleeping(bundle: AnalysisBundle) -> None:
    st.header("Sleeping-Cell Candidates (Suspicious)")
    st.caption("Heuristic candidates where avail_sec > 0 with sustained zero traffic during historically active hours. Treat as suspicious pending field verification.")

    cand = bundle.sleeping_candidates
    if cand.empty:
        st.info("No sleeping-cell candidates detected.")
        return

    disp = cand.copy()
    disp["day2_mb_5m"] = (disp["day2_mean_bytes"] / 1e6).round(3)
    disp["day1_mb_5m"] = (disp["day1_baseline_bytes"] / 1e6).round(2)
    disp["peer_mb_5m"] = (disp["peer_mean_bytes"] / 1e6).round(2)

    st.dataframe(
        disp[["cell_id", "site_id", "cluster", "start_utc", "end_utc", "duration_minutes", "day2_mb_5m", "day1_mb_5m", "peer_mb_5m", "drop_vs_day1_pct", "reason"]],
        use_container_width=True,
        hide_index=True,
    )

    selected_cell = st.selectbox("Inspect candidate time-series", cand["cell_id"].tolist())
    cand_row = cand.loc[cand["cell_id"] == selected_cell].iloc[0]

    df = bundle.df
    cell_df = df.loc[df["cell_id"] == selected_cell].sort_values("ts_utc")
    site_id = cell_df["site_id"].iloc[0]

    day2_start = pd.Timestamp("2026-12-08 00:00:00+00:00")
    day2 = cell_df.loc[cell_df["ts_utc"] >= day2_start].copy()
    day1 = cell_df.loc[cell_df["ts_utc"] < day2_start].copy()
    day1["ts_shifted"] = day1["ts_utc"] + timedelta(hours=24)

    peers = df.loc[(df["site_id"] == site_id) & (df["cell_id"] != selected_cell) & (df["ts_utc"] >= day2_start)]
    peer_agg = peers.groupby("ts_utc", as_index=False)["dl_bytes_volume"].mean()

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=day2["ts_utc"], y=day2["dl_bytes_volume"] / 1e6, name="Day 2 (Suspected)", line=dict(color=COLORS["suspicious"], width=2.5)))
    fig.add_trace(go.Scatter(x=day1["ts_shifted"], y=day1["dl_bytes_volume"] / 1e6, name="Day 1 Baseline (+24h)", line=dict(color=COLORS["accent"], dash="dot")))
    fig.add_trace(go.Scatter(x=peer_agg["ts_utc"], y=peer_agg["dl_bytes_volume"] / 1e6, name=f"Site {site_id} Peer Mean", line=dict(color=COLORS["healthy"], dash="dash")))

    fig.add_vrect(
        x0=cand_row["start_utc"],
        x1=cand_row["end_utc"],
        fillcolor="rgba(244, 184, 96, 0.14)",
        layer="below",
        line_width=0,
        annotation_text="Suspected Sleeping Window",
        annotation_position="top left",
        annotation_font_color=COLORS["suspicious"],
    )

    st.plotly_chart(style_plotly(fig, f"{selected_cell} — Day 2 vs. Day 1 Baseline & Site Peers", "Traffic (MB / 5 min)"), use_container_width=True)

def render(bundle: AnalysisBundle, palette: dict[str, str] | None = None) -> None:
    """Standard page entry point for optional Sleeping Cells page routing."""
    _ = palette
    render_sleeping(bundle)
