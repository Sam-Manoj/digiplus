"""Traffic Analytics page: cluster/vendor breakdown, PRB normalization, and top cells."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.services.analysis import AnalysisBundle
from src.ui.theme import PALETTE, render_kpi_card, style_plotly


def render_traffic_analytics(bundle: AnalysisBundle, df_view: pd.DataFrame) -> None:
    if df_view.empty:
        st.info("No traffic data matches the selected time range.")
        return

    total_gb = float(df_view["dl_bytes_volume"].sum() / 1e9)
    peak_5m_gb = float(df_view.groupby("ts_utc")["dl_bytes_volume"].sum().max() / 1e9)
    mean_prb = float(df_view["prb_norm_pct"].dropna().mean())
    restarts = int(df_view["counter_restart"].sum()) if "counter_restart" in df_view.columns else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Window Traffic", f"{total_gb:,.2f} GB", "Downlink volume (R3)", "⇅", PALETTE["accent_secondary"])
    with c2:
        render_kpi_card("Peak 5-Min Load", f"{peak_5m_gb:,.2f} GB", "Max network interval", "▲", PALETTE["accent_primary"])
    with c3:
        render_kpi_card("Mean PRB (R7)", f"{mean_prb:.2f}%", "Vendor-normalized utilization", "◔", PALETTE["success"])
    with c4:
        render_kpi_card("Counter Restarts", f"{restarts:,}", "Handled via R3 reset rule", "↻", PALETTE["warning"])

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    with col_a:
        cluster_df = (
            df_view.groupby("cluster", as_index=False)["dl_bytes_volume"]
            .sum()
            .assign(traffic_gb=lambda d: d["dl_bytes_volume"] / 1e9)
            .sort_values("traffic_gb", ascending=False)
        )
        fig_cl = px.bar(cluster_df, x="cluster", y="traffic_gb", color_discrete_sequence=[PALETTE["accent_primary"]])
        st.plotly_chart(style_plotly(fig_cl, "Traffic by Cluster", "Traffic (GB)", "Cluster", hovermode="closest"), use_container_width=True)

    with col_b:
        vendor_prb = (
            df_view.groupby("vendor", as_index=False)["prb_norm_pct"]
            .mean()
            .sort_values("prb_norm_pct", ascending=False)
        )
        fig_v = px.bar(vendor_prb, x="vendor", y="prb_norm_pct", color_discrete_sequence=[PALETTE["accent_secondary"]])
        st.plotly_chart(style_plotly(fig_v, "Mean Normalized PRB by Vendor (R7)", "PRB (%)", "Vendor", hovermode="closest"), use_container_width=True)

    st.subheader("Top Cells by Traffic Volume")
    cell_agg = (
        df_view.groupby(["cell_id", "site_id", "cluster", "vendor"], as_index=False)
        .agg(
            traffic_gb=("dl_bytes_volume", lambda s: round(s.sum() / 1e9, 3)),
            mean_prb_pct=("prb_norm_pct", lambda s: round(s.mean(), 2)),
            down_intervals=("is_down", "sum"),
            intervals=("ts_utc", "count"),
        )
        .sort_values("traffic_gb", ascending=False)
    )
    st.dataframe(cell_agg, use_container_width=True, hide_index=True)

def render(bundle: AnalysisBundle, palette: dict[str, str] | None = None) -> None:
    """Standard page entry point used by app.py."""
    _ = palette
    render_traffic_analytics(bundle, bundle.df)
