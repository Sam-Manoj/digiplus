"""Reports page: executive summaries, handover_ref JSON preview, and exports."""

import json
import streamlit as st

from src.services.analysis import AnalysisBundle
from src.ui.theme import get_palette, render_kpi_card, status_badge


def render_reports(bundle: AnalysisBundle) -> None:
    p = get_palette()
    s = bundle.pipeline_stats
    unplanned = int((bundle.site_incidents["classification"] == "unplanned").sum()) if not bundle.site_incidents.empty else 0

    st.markdown(status_badge("handover_ref: NOC-5249", p["accent_primary"]), unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Clean Rows (Post-Change)", bundle.answers["A1"], f"From {s.input_rows:,} raw rows", "▤", p["accent_secondary"])
    with c2:
        render_kpi_card("A6 · Traffic (GB)", bundle.answers["A2"], "48h decimal GB (R3 + late)", "⇅", p["accent_primary"])
    with c3:
        render_kpi_card("A7 · Unplanned", str(unplanned), "3-interval rule (R4–R6)", "▲", p["critical"])
    with c4:
        render_kpi_card("Mean PRB (R7)", f"{bundle.answers['A4']}%", "Normalized across vendors", "◔", p["success"])

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    inc_export = bundle.site_incidents.copy()
    if not inc_export.empty:
        inc_export["affected_cells"] = inc_export["affected_cells"].apply(lambda c: ", ".join(c))
        for col in ("start_utc", "end_utc"):
            inc_export[col] = inc_export[col].astype(str)

    sleep_export = bundle.sleeping_candidates.copy()
    if not sleep_export.empty:
        for col in ("start_utc", "end_utc"):
            sleep_export[col] = sleep_export[col].astype(str)

    json_payload = {
        "handover_ref": "NOC-5249",
        "answers": bundle.answers,
        "pipeline_stats": {
            "input_rows": s.input_rows,
            "duplicate_rows": s.duplicate_rows,
            "finalized_rows": s.finalized_rows,
            "late_beyond_watermark_rows": s.late_beyond_watermark_rows,
            "workers": s.num_workers,
            "elapsed_seconds": s.elapsed_seconds,
            "rows_per_second": s.rows_per_second,
        },
        "site_incidents": inc_export.to_dict(orient="records"),
        "sleeping_candidates": sleep_export.to_dict(orient="records"),
    }

    with st.expander("JSON Output Contract Preview (handover_ref: NOC-5249)", expanded=True):
        st.json({"handover_ref": "NOC-5249", "answers": bundle.answers, "pipeline_stats": json_payload["pipeline_stats"]})

    st.subheader("Downloadable Operational Reports")
    d1, d2, d3 = st.columns(3)

    with d1:
        st.download_button(
            "Download JSON Summary",
            data=json.dumps(json_payload, indent=2).encode("utf-8"),
            file_name="network_iq_summary.json",
            mime="application/json",
            use_container_width=True,
        )
    with d2:
        st.download_button(
            "Download Site Incidents (CSV)",
            data=inc_export.to_csv(index=False).encode("utf-8"),
            file_name="site_incidents.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with d3:
        st.download_button(
            "Download Sleeping Candidates (CSV)",
            data=sleep_export.to_csv(index=False).encode("utf-8"),
            file_name="sleeping_candidates.csv",
            mime="text/csv",
            use_container_width=True,
        )

def render(bundle: AnalysisBundle, palette: dict[str, str] | None = None) -> None:
    """Standard page entry point used by app.py."""
    _ = palette
    render_reports(bundle)
