"""Overview page: 4-column glass KPIs, traffic deviations, health donut, and incident timeline."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.services.analysis import AnalysisBundle
from src.ui.theme import PALETTE, render_kpi_card, style_plotly


def render_overview(bundle: AnalysisBundle, df_view: pd.DataFrame, site_inc_view: pd.DataFrame) -> None:
    if df_view.empty:
        st.info("No KPI data matches the selected time range.")
        return

    total_gb = float(df_view["dl_bytes_volume"].sum() / 1e9)
    healthy_pct = float((df_view["avail_state"] == "healthy").mean() * 100.0)
    unplanned = int((site_inc_view["classification"] == "unplanned").sum()) if not site_inc_view.empty else 0
    planned = int((site_inc_view["classification"] == "planned").sum()) if not site_inc_view.empty else 0
    sleeping_cnt = len(bundle.sleeping_candidates)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Downlink Traffic", f"{total_gb:,.2f} GB", f"{len(df_view):,} clean intervals (R3)", "⇅", PALETTE["accent_secondary"])
    with k2:
        render_kpi_card("Network Availability", f"{healthy_pct:.2f}%", "Intervals with avail_sec > 0 (R4)", "●", PALETTE["success"])
    with k3:
        render_kpi_card("Unplanned Incidents", f"{unplanned}", f"{planned} planned maintenance excluded (R5–R6)", "▲", PALETTE["critical"])
    with k4:
        render_kpi_card("Sleeping Candidates", f"{sleeping_cnt}", "Available cells with zero Day-2 load", "◐", PALETTE["warning"])

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    # Row 1: Traffic Overview + Network Health Donut
    ts_agg = (
        df_view.groupby("ts_utc", as_index=False)
        .agg(traffic_gb=("dl_bytes_volume", lambda s: s.sum() / 1e9), mean_prb=("prb_norm_pct", "mean"))
    )
    mean_tr = ts_agg["traffic_gb"].mean()
    std_tr = ts_agg["traffic_gb"].std() or 1.0
    anomalies = ts_agg.loc[(ts_agg["traffic_gb"] - mean_tr).abs() > 2.0 * std_tr]

    c_left, c_right = st.columns([2, 1])
    with c_left:
        fig_tr = go.Figure()
        fig_tr.add_trace(
            go.Scatter(
                x=ts_agg["ts_utc"],
                y=ts_agg["traffic_gb"],
                mode="lines",
                name="Traffic (GB)",
                line=dict(color=PALETTE["accent_secondary"], width=2.2),
                fill="tozeroy",
                fillcolor="rgba(139, 92, 246, 0.18)",
            )
        )
        if not anomalies.empty:
            fig_tr.add_trace(
                go.Scatter(
                    x=anomalies["ts_utc"],
                    y=anomalies["traffic_gb"],
                    mode="markers",
                    name="Deviation (>2σ)",
                    marker=dict(color=PALETTE["warning"], size=7, line=dict(color=PALETTE["bg_main"], width=1)),
                )
            )
        st.plotly_chart(style_plotly(fig_tr, "Traffic Overview (5-Minute Intervals)", "Traffic (GB)"), use_container_width=True)

    with c_right:
        healthy_n = int((df_view["avail_state"] == "healthy").sum())
        down_n = int((df_view["avail_state"] == "down").sum())
        susp_n = int(bundle.sleeping_candidates["interval_count"].sum()) if not bundle.sleeping_candidates.empty else 0
        healthy_adj = max(healthy_n - susp_n, 0)

        fig_donut = go.Figure(
            data=[
                go.Pie(
                    labels=["Healthy", "Suspicious (Sleeping)", "Critical (Down)"],
                    values=[healthy_adj, susp_n, down_n],
                    hole=0.66,
                    marker=dict(colors=[PALETTE["success"], PALETTE["warning"], PALETTE["critical"]]),
                    textinfo="percent",
                    textposition="inside",
                    hoverinfo="label+value+percent",
                    sort=False,
                )
            ]
        )
        fig_donut.add_annotation(
            text=f"<b>{healthy_pct:.1f}%</b><br><span style='font-size:11px;color:#94A3B8'>Healthy</span>",
            x=0.5, y=0.5, showarrow=False, font=dict(size=18, color=PALETTE["text_primary"]),
        )
        fig_donut = style_plotly(fig_donut, "Network Health Distribution", "", "", hovermode="closest")
        fig_donut.update_layout(
            margin=dict(l=16, r=16, t=56, b=64),
            legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="center", x=0.5),
            uniformtext=dict(minsize=11, mode="hide"),
        )
        st.plotly_chart(fig_donut, use_container_width=True)

    # Row 2: Incident Timeline + Computed Answers
    if not site_inc_view.empty:
        tl = site_inc_view.copy()
        tl["site_label"] = tl["site_id"] + " (" + tl["cluster"].fillna("-") + ")"
        fig_tl = px.timeline(
            tl,
            x_start="start_utc",
            x_end="end_utc",
            y="site_label",
            color="classification",
            color_discrete_map={"unplanned": PALETTE["critical"], "planned": PALETTE["accent_primary"]},
            hover_data=["duration_minutes", "cell_count", "maintenance_ticket"],
        )
        fig_tl.update_yaxes(autorange="reversed")
        st.plotly_chart(style_plotly(fig_tl, "Site Incident Timeline (UTC)", "Site", "Time (UTC)", hovermode="closest"), use_container_width=True)

    with st.expander("Challenge Answers (Computed Live from Pipeline)", expanded=False):
        st.json(bundle.answers)

def render(bundle: AnalysisBundle, palette: dict[str, str] | None = None) -> None:
    """Standard page entry point used by app.py."""
    _ = palette
    render_overview(bundle, bundle.df, bundle.site_incidents)
