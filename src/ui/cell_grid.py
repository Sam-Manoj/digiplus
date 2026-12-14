"""Cell Monitoring page: 480-cell interactive grid, quick jumps, filters, and cell detail."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.services.analysis import AnalysisBundle
from src.ui.theme import get_palette, render_kpi_card, status_badge, style_plotly


def render_cell_grid(bundle: AnalysisBundle, df_view: pd.DataFrame) -> None:
    p = get_palette()
    cells_df = bundle.cells_df.sort_values(["cluster", "site_id", "cell_id"]).reset_index(drop=True)
    if df_view.empty or cells_df.empty:
        st.warning("No cell or KPI data available for this window.")
        return

    timestamps = sorted(df_view["ts_utc"].unique())
    if "grid_ts" not in st.session_state or st.session_state["grid_ts"] not in timestamps:
        st.session_state["grid_ts"] = timestamps[-1]

    # Quick-jump buttons
    q1, q2, q3 = st.columns(3)
    if q1.button("Jump to Peak Outage", use_container_width=True):
        down_counts = df_view.loc[df_view["avail_state"] == "down"].groupby("ts_utc").size()
        if not down_counts.empty:
            st.session_state["grid_ts"] = down_counts.idxmax()
    if q2.button("Jump to Day-2 Sleeping Window", use_container_width=True):
        if not bundle.sleeping_candidates.empty:
            mid = bundle.sleeping_candidates["start_utc"].max()
            closest = min(timestamps, key=lambda t: abs((t - mid).total_seconds()))
            st.session_state["grid_ts"] = closest
    if q3.button("Jump to Latest Interval", use_container_width=True):
        st.session_state["grid_ts"] = timestamps[-1]

    selected_ts = st.select_slider(
        "Inspect 5-Minute Interval (UTC)",
        options=timestamps,
        key="grid_ts",
        format_func=lambda t: t.strftime("%Y-%m-%d %H:%M UTC"),
    )

    f1, f2, f3, f4 = st.columns([2, 2, 2, 1])
    search_q = f1.text_input("Search Cell ID", key="cell_search")
    clusters = sorted(cells_df["cluster"].dropna().unique().tolist())
    sel_clusters = f2.multiselect("Cluster / Region", clusters, default=clusters, key="cell_clusters")
    sel_statuses = f3.multiselect("Status", ["healthy", "warning", "critical", "missing"], default=["healthy", "warning", "critical", "missing"], key="cell_statuses")
    if f4.button("Clear", use_container_width=True):
        st.session_state["cell_search"] = ""
        st.session_state["cell_clusters"] = clusters
        st.session_state["cell_statuses"] = ["healthy", "warning", "critical", "missing"]
        st.rerun()

    snap = df_view.loc[df_view["ts_utc"] == selected_ts, ["cell_id", "avail_state", "dl_bytes_volume", "prb_norm_pct"]]
    merged = cells_df.merge(snap, on="cell_id", how="left")
    merged["status"] = merged["avail_state"].map({"healthy": "healthy", "down": "critical"}).fillna("missing")

    suspicious_cells = set(
        bundle.sleeping_candidates.loc[
            (bundle.sleeping_candidates["start_utc"] <= selected_ts)
            & (bundle.sleeping_candidates["end_utc"] > selected_ts),
            "cell_id",
        ]
    )
    merged.loc[(merged["status"] == "healthy") & (merged["cell_id"].isin(suspicious_cells)), "status"] = "warning"

    cnt = merged["status"].value_counts().to_dict()
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Monitored Cells", f"{len(merged)}", "Total inventory", "▦", p["accent_secondary"])
    with k2:
        render_kpi_card("Healthy Cells", f"{cnt.get('healthy', 0)}", "Available & active", "●", p["success"])
    with k3:
        render_kpi_card("Degraded / Sleeping", f"{cnt.get('warning', 0)}", "Suspicious zero traffic", "◐", p["warning"])
    with k4:
        render_kpi_card("Critical / Missing", f"{cnt.get('critical', 0)} / {cnt.get('missing', 0)}", "Down / Missing interval", "▲", p["critical"])

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

    filtered = merged.loc[merged["cluster"].isin(sel_clusters) & merged["status"].isin(sel_statuses)].copy()
    if search_q.strip():
        filtered = filtered.loc[filtered["cell_id"].str.contains(search_q.strip(), case=False, na=False)]

    badges = (
        status_badge(f"Healthy: {cnt.get('healthy', 0)}", p["success"])
        + status_badge(f"Warning: {cnt.get('warning', 0)}", p["warning"])
        + status_badge(f"Critical: {cnt.get('critical', 0)}", p["critical"])
        + status_badge(f"Missing: {cnt.get('missing', 0)}", p["neutral"])
    )
    st.markdown(badges + f" <span style='font-size:12px;color:{p['text_secondary']};'>Schematic grid (cells.csv has no lat/lon coordinates)</span>", unsafe_allow_html=True)

    grid_df = filtered.reset_index(drop=True)
    if not grid_df.empty:
        cols_per_row = 24
        grid_df["gx"] = grid_df.index % cols_per_row
        grid_df["gy"] = -(grid_df.index // cols_per_row)
        code_map = {"healthy": 0, "warning": 1, "critical": 2, "missing": 3}
        grid_df["code"] = grid_df["status"].map(code_map)

        colorscale = [
            [0.00, p["success"]], [0.25, p["success"]],
            [0.25, p["warning"]], [0.50, p["warning"]],
            [0.50, p["critical"]], [0.75, p["critical"]],
            [0.75, p["neutral"]], [1.00, p["neutral"]],
        ]
        hover = [
            f"Cell: {r['cell_id']}<br>Site: {r['site_id']} ({r['cluster']})<br>Status: {r['status']}<br>"
            f"Traffic: {r['dl_bytes_volume']/1e6:.2f} MB | PRB: {r['prb_norm_pct']:.1f}%"
            if pd.notna(r["dl_bytes_volume"])
            else f"Cell: {r['cell_id']}<br>Site: {r['site_id']} ({r['cluster']})<br>Status: missing"
            for _, r in grid_df.iterrows()
        ]
        fig = go.Figure(
            go.Heatmap(
                x=grid_df["gx"], y=grid_df["gy"], z=grid_df["code"],
                text=hover, hoverinfo="text", colorscale=colorscale,
                zmin=0, zmax=3, showscale=False, xgap=2, ygap=2,
            )
        )
        fig.update_layout(
            title=dict(text=f"Cell Grid Snapshot — {selected_ts.strftime('%Y-%m-%d %H:%M UTC')}", font=dict(color=p["text_primary"])),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor=p["plot_bg"],
            font=dict(color=p["text_primary"]),
            xaxis=dict(showticklabels=False, showgrid=False, zeroline=False),
            yaxis=dict(showticklabels=False, showgrid=False, zeroline=False),
            height=460,
            margin=dict(l=16, r=16, t=46, b=16),
        )
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Cell Performance Table & Detail View")
    disp = filtered[["cell_id", "site_id", "cluster", "vendor", "status", "dl_bytes_volume", "prb_norm_pct"]].copy()
    disp["traffic_mb"] = (disp["dl_bytes_volume"] / 1e6).round(2)
    disp["prb_pct"] = disp["prb_norm_pct"].round(1)
    st.dataframe(disp[["cell_id", "site_id", "cluster", "vendor", "status", "traffic_mb", "prb_pct"]], use_container_width=True, hide_index=True)

    if not filtered.empty:
        sel_cell = st.selectbox("Inspect Individual Cell History", filtered["cell_id"].tolist())
        hist = df_view.loc[df_view["cell_id"] == sel_cell].sort_values("ts_utc")
        fig_cell = go.Figure()
        fig_cell.add_trace(go.Scatter(x=hist["ts_utc"], y=hist["dl_bytes_volume"] / 1e6, name="Traffic (MB)", line=dict(color=p["accent_secondary"], width=2)))
        fig_cell.add_trace(go.Scatter(x=hist["ts_utc"], y=hist["prb_norm_pct"], name="PRB (%)", yaxis="y2", line=dict(color=p["accent_primary"], dash="dot")))
        fig_cell.update_layout(yaxis2=dict(title="PRB (%)", overlaying="y", side="right", showgrid=False))
        st.plotly_chart(style_plotly(fig_cell, f"{sel_cell} — Traffic & PRB History", "Traffic (MB / 5m)"), use_container_width=True)

def render(bundle: AnalysisBundle, palette: dict[str, str] | None = None) -> None:
    """Standard page entry point used by app.py."""
    _ = palette
    render_cell_grid(bundle, bundle.df)
