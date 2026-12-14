"""Reports page: executive summaries and JSON/CSV/Excel exports from processed data."""

import io
import json
import pandas as pd
import streamlit as st

from src.services.analysis import AnalysisBundle
from src.ui.theme import PALETTE, render_kpi_card


def render_reports(bundle: AnalysisBundle) -> None:
    s = bundle.pipeline_stats
    unplanned = int((bundle.site_incidents["classification"] == "unplanned").sum()) if not bundle.site_incidents.empty else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("A1 · Clean Rows", bundle.answers["A1"], f"From {s.input_rows:,} raw rows", "▤", PALETTE["accent_secondary"])
    with c2:
        render_kpi_card("A2 · Traffic (GB)", bundle.answers["A2"], "48h decimal GB (R3)", "⇅", PALETTE["accent_primary"])
    with c3:
        render_kpi_card("A3 · Unplanned", str(unplanned), "Merged site incidents (R4–R6)", "▲", PALETTE["critical"])
    with c4:
        render_kpi_card("A4 · Mean PRB", f"{bundle.answers['A4']}%", "Normalized across vendors", "◔", PALETTE["success"])

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    st.subheader("Downloadable Operational Reports")
    d1, d2, d3, d4 = st.columns(4)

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
    with d4:
        try:
            buf = io.BytesIO()
            with pd.ExcelWriter(buf, engine="openpyxl") as writer:
                pd.DataFrame([bundle.answers]).to_excel(writer, sheet_name="Answers", index=False)
                inc_export.to_excel(writer, sheet_name="Site_Incidents", index=False)
                sleep_export.to_excel(writer, sheet_name="Sleeping_Cells", index=False)
            st.download_button(
                "Download Full Workbook (Excel)",
                data=buf.getvalue(),
                file_name="network_iq_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        except ImportError:
            st.caption("Install `openpyxl` to enable multi-sheet Excel export.")