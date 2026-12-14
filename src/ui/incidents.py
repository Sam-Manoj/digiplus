"""Incident Detection page: NOC view for site outages (R4–R6) and sleeping candidates."""

from datetime import timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.services.analysis import AnalysisBundle
from src.ui.theme import get_palette, render_kpi_card, style_plotly


def render_incidents(bundle: AnalysisBundle, df_view: pd.DataFrame, site_inc_view: pd.DataFrame) -> None:
    p = get_palette()
    site_inc = site_inc_view.copy()
    cell_inc = bundle.cell_incidents
    sleeping = bundle.sleeping_candidates

    total_site = len(site_inc)
    critical_cnt = int((site_inc["classification"] == "unplanned").sum()) if not site_inc.empty else 0
    planned_cnt = int((site_inc["classification"] == "planned").sum()) if not site_inc.empty else 0
    warning_cnt = len(sleeping)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Site Incidents", f"{total_site}", "Merged overlapping outages (R5)", "⚡", p["accent_primary"])
    with k2:
        render_kpi_card("Critical (Unplanned)", f"{critical_cnt}", "Outside maintenance windows (R6)", "▲", p["critical"])
    with k3:
        render_kpi_card("Warning (Sleeping)", f"{warning_cnt}", "Sustained zero-traffic candidates", "◐", p["warning"])
    with k4:
        render_kpi_card("Planned Maintenance", f"{planned_cnt}", "Fully inside approved IST windows", "✓", p["success"])

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["Outage Incidents (R4–R6)", "Sleeping-Cell Candidates"])

    with tab1:
        if site_inc.empty:
            st.info("No outage incidents in this time range.")
        else:
            f1, f2, f3 = st.columns(3)
            cls_sel = f1.multiselect("Severity / Classification", ["unplanned", "planned"], default=["unplanned", "planned"])
            clusters = sorted(site_inc["cluster"].dropna().unique().tolist())
            cl_sel = f2.multiselect("Cluster", clusters, default=clusters)
            site_q = f3.text_input("Search Site ID", "")

            filtered = site_inc.loc[site_inc["classification"].isin(cls_sel) & site_inc["cluster"].isin(cl_sel)].copy()
            if site_q.strip():
                filtered = filtered.loc[filtered["site_id"].str.contains(site_q.strip(), case=False, na=False)]

            if not filtered.empty:
                filtered["incident_id"] = [f"INC-{i+1:03d}" for i in range(len(filtered))]
                filtered["severity"] = filtered["classification"].map({"unplanned": "Critical", "planned": "Planned"})
                filtered["cells"] = filtered["affected_cells"].apply(lambda c: ", ".join(c))
                filtered["maintenance_ticket"] = filtered["maintenance_ticket"].fillna("—")

                tl = filtered.copy()
                tl["site_label"] = tl["incident_id"] + " · " + tl["site_id"]
                fig_tl = px.timeline(
                    tl, x_start="start_utc", x_end="end_utc", y="site_label", color="severity",
                    color_discrete_map={"Critical": p["critical"], "Planned": p["accent_primary"]},
                    hover_data=["duration_minutes", "cells", "maintenance_ticket"],
                )
                fig_tl.update_yaxes(autorange="reversed")
                st.plotly_chart(style_plotly(fig_tl, "Incident Timeline", "Incident", "Time (UTC)", hovermode="closest"), use_container_width=True)

                st.dataframe(
                    filtered[["incident_id", "severity", "site_id", "cluster", "cells", "start_utc", "end_utc", "duration_minutes", "maintenance_evidence"]],
                    use_container_width=True, hide_index=True,
                )

                st.subheader("Incident Root-Cause & Before/After Traffic")
                idx = st.selectbox("Select incident", range(len(filtered)), format_func=lambda i: f"{filtered.iloc[i]['incident_id']} — {filtered.iloc[i]['site_id']} ({filtered.iloc[i]['severity']})")
                sel = filtered.iloc[idx]
                st.write(f"**Maintenance Check:** {sel['maintenance_evidence']}")

                # Before vs After Site Traffic Chart (2h before -> 2h after)
                w_start = sel["start_utc"] - timedelta(hours=2)
                w_end = sel["end_utc"] + timedelta(hours=2)
                site_tr = (
                    bundle.df.loc[(bundle.df["site_id"] == sel["site_id"]) & (bundle.df["ts_utc"] >= w_start) & (bundle.df["ts_utc"] <= w_end)]
                    .groupby("ts_utc", as_index=False)["dl_bytes_volume"]
                    .sum()
                )
                if not site_tr.empty:
                    fig_ba = go.Figure()
                    fig_ba.add_trace(go.Scatter(x=site_tr["ts_utc"], y=site_tr["dl_bytes_volume"] / 1e6, name=f"Site {sel['site_id']} Traffic", line=dict(color=p["accent_secondary"], width=2.2)))
                    shade_color = "rgba(239, 68, 68, 0.16)" if sel["classification"] == "unplanned" else "rgba(139, 92, 246, 0.16)"
                    fig_ba.add_vrect(x0=sel["start_utc"], x1=sel["end_utc"], fillcolor=shade_color, layer="below", line_width=0, annotation_text="Incident Window", annotation_position="top left")
                    st.plotly_chart(style_plotly(fig_ba, f"{sel['incident_id']} ({sel['site_id']}) — Before vs. After Traffic", "Site Traffic (MB / 5m)"), use_container_width=True)

                contrib = cell_inc.loc[
                    (cell_inc["site_id"] == sel["site_id"])
                    & (cell_inc["start_utc"] < sel["end_utc"])
                    & (cell_inc["end_utc"] > sel["start_utc"])
                ]
                st.dataframe(contrib, use_container_width=True, hide_index=True)

    with tab2:
        if sleeping.empty:
            st.info("No sleeping-cell candidates detected.")
        else:
            disp = sleeping.copy()
            disp["day2_mb_5m"] = (disp["day2_mean_bytes"] / 1e6).round(3)
            disp["day1_mb_5m"] = (disp["day1_baseline_bytes"] / 1e6).round(2)
            disp["peer_mb_5m"] = (disp["peer_mean_bytes"] / 1e6).round(2)
            st.dataframe(
                disp[["cell_id", "site_id", "cluster", "start_utc", "end_utc", "duration_minutes", "day2_mb_5m", "day1_mb_5m", "peer_mb_5m", "drop_vs_day1_pct", "reason"]],
                use_container_width=True, hide_index=True,
            )

            sel_cell = st.selectbox("Inspect Before-vs-After & Peer Traffic", sleeping["cell_id"].tolist())
            cand_row = sleeping.loc[sleeping["cell_id"] == sel_cell].iloc[0]
            cell_df = bundle.df.loc[bundle.df["cell_id"] == sel_cell].sort_values("ts_utc")
            site_id = cell_df["site_id"].iloc[0]

            day2_start = pd.Timestamp("2026-12-08 00:00:00+00:00")
            day2 = cell_df.loc[cell_df["ts_utc"] >= day2_start]
            day1 = cell_df.loc[cell_df["ts_utc"] < day2_start].copy()
            day1["ts_shifted"] = day1["ts_utc"] + timedelta(hours=24)

            peers = bundle.df.loc[(bundle.df["site_id"] == site_id) & (bundle.df["cell_id"] != sel_cell) & (bundle.df["ts_utc"] >= day2_start)]
            peer_agg = peers.groupby("ts_utc", as_index=False)["dl_bytes_volume"].mean()

            fig = go.Figure()
            fig.add_trace(go.Scatter(x=day2["ts_utc"], y=day2["dl_bytes_volume"] / 1e6, name="Day 2 (Observed)", line=dict(color=p["warning"], width=2.4)))
            fig.add_trace(go.Scatter(x=day1["ts_shifted"], y=day1["dl_bytes_volume"] / 1e6, name="Day 1 Baseline (+24h)", line=dict(color=p["accent_secondary"], dash="dot")))
            fig.add_trace(go.Scatter(x=peer_agg["ts_utc"], y=peer_agg["dl_bytes_volume"] / 1e6, name=f"Site {site_id} Peer Mean", line=dict(color=p["success"], dash="dash")))
            fig.add_vrect(x0=cand_row["start_utc"], x1=cand_row["end_utc"], fillcolor="rgba(245, 158, 11, 0.14)", layer="below", line_width=0)
            st.plotly_chart(style_plotly(fig, f"{sel_cell} — Day 2 vs. Day 1 & Peer Baseline", "Traffic (MB / 5m)"), use_container_width=True)

def render(bundle: AnalysisBundle, palette: dict[str, str] | None = None) -> None:
    """Standard page entry point used by app.py."""
    _ = palette
    render_incidents(bundle, bundle.df, bundle.site_incidents)
