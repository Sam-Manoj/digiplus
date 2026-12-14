"""Theme tokens, global CSS, sidebar navigation styling, dot preloader, and UI helpers."""

from __future__ import annotations

import html
import streamlit as st

DARK_PALETTE: dict[str, str] = {
    "mode": "dark",
    "bg": "#0B1118",
    "surface": "#121B26",
    "surface_elevated": "#182433",
    "surface_glass": "rgba(18, 27, 38, 0.78)",
    "sidebar_bg": "#0F1722",
    "sidebar_pill": "#1B2938",
    "border": "#243447",
    "text_primary": "#EDF3F8",
    "text_secondary": "#9FB1C3",
    "text_muted": "#728599",
    "accent": "#35C6E8",
    "accent_soft": "rgba(53, 198, 232, 0.14)",
    "green": "#35C98A",
    "red": "#F06B70",
    "amber": "#F4B860",
    "blue": "#6CA9F5",
    "grey": "#778493",
    "plotly_template": "plotly_dark",
    "grid_color": "rgba(159, 177, 195, 0.12)",
}

LIGHT_PALETTE: dict[str, str] = {
    "mode": "light",
    "bg": "#F4F7FB",
    "surface": "#FFFFFF",
    "surface_elevated": "#EDF2F8",
    "surface_glass": "rgba(255, 255, 255, 0.88)",
    "sidebar_bg": "#FFFFFF",
    "sidebar_pill": "#E8F1FC",
    "border": "#D7E1EC",
    "text_primary": "#0F172A",
    "text_secondary": "#1E293B",
    "text_muted": "#334155",
    "accent": "#0284C7",
    "accent_soft": "rgba(2, 132, 199, 0.12)",
    "green": "#159A63",
    "red": "#DC3545",
    "amber": "#D97706",
    "blue": "#2563EB",
    "grey": "#475569",
    "plotly_template": "plotly_white",
    "grid_color": "rgba(15, 23, 42, 0.08)",
}

# Backward-compatible semantic aliases used by the page modules.
def _with_page_aliases(palette: dict[str, str]) -> dict[str, str]:
    result = dict(palette)
    result.update({
        "accent_primary": palette["accent"],
        "accent_secondary": palette["blue"],
        "success": palette["green"],
        "critical": palette["red"],
        "warning": palette["amber"],
        "neutral": palette["grey"],
        "bg_main": palette["bg"],
        "plot_bg": palette["surface"],
        "healthy": palette["green"],
        "suspicious": palette["amber"],
    })
    return result


# Backward-compatible default palette export
PALETTE: dict[str, str] = _with_page_aliases(DARK_PALETTE)
COLORS: dict[str, str] = {
    "accent": PALETTE["accent_primary"],
    "text_secondary": PALETTE["text_secondary"],
    "healthy": PALETTE["success"],
    "suspicious": PALETTE["warning"],
    "critical": PALETTE["critical"],
}

_TONE_MAP: dict[str, str] = {
    "green": "green",
    "healthy": "green",
    "ok": "green",
    "active": "green",
    "up": "green",
    "red": "red",
    "down": "red",
    "critical": "red",
    "unplanned": "red",
    "error": "red",
    "amber": "amber",
    "warning": "amber",
    "suspicious": "amber",
    "candidate": "amber",
    "blue": "blue",
    "planned": "blue",
    "maintenance": "blue",
    "info": "blue",
    "accent": "accent",
    "cyan": "accent",
    "grey": "grey",
    "gray": "grey",
    "missing": "grey",
    "neutral": "grey",
    "decommissioned": "grey",
}


def get_palette(theme_mode: str | None = None) -> dict[str, str]:
    """Return the active color palette dictionary."""
    mode = theme_mode or st.session_state.get("theme_mode", "dark")
    return _with_page_aliases(LIGHT_PALETTE if str(mode).lower() == "light" else DARK_PALETTE)


def inject_theme_css(theme_mode: str = "dark") -> dict[str, str]:
    """Inject Google Fonts, dark/light glassmorphism CSS, sidebar nav styling,
    4-dot preloader keyframes, and output fade-in animations."""
    p = get_palette(theme_mode)
    is_light = p["mode"] == "light"

    css = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    :root {{
        --niq-bg: {p["bg"]};
        --niq-surface: {p["surface"]};
        --niq-surface-elevated: {p["surface_elevated"]};
        --niq-glass: {p["surface_glass"]};
        --niq-sidebar-bg: {p["sidebar_bg"]};
        --niq-sidebar-pill: {p["sidebar_pill"]};
        --niq-border: {p["border"]};
        --niq-text: {p["text_primary"]};
        --niq-text-sec: {p["text_secondary"]};
        --niq-text-muted: {p["text_muted"]};
        --niq-accent: {p["accent"]};
        --niq-accent-soft: {p["accent_soft"]};
        --niq-green: {p["green"]};
        --niq-red: {p["red"]};
        --niq-amber: {p["amber"]};
        --niq-blue: {p["blue"]};
        --niq-grey: {p["grey"]};
        --niq-font-sans: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        --niq-font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;

        /* Playful 4-Dot Preloader Variables */
        --hue: 223;
        --primary: hsl(var(--hue), 90%, 50%);
        --dot-a: hsl(223, 90%, 50%);
        --dot-b: hsl(3, 90%, 50%);
        --dot-c: hsl(33, 90%, 50%);
        --dot-d: hsl(273, 90%, 50%);
        --trans-dur: 0.3s;
    }}

    /* Global App Background & Typography (exclude Material Symbols icon spans!) */
    .stApp {{
        background-color: var(--niq-bg);
        color: var(--niq-text);
        font-family: var(--niq-font-sans);
    }}

    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {{
        background-color: var(--niq-bg);
        color: var(--niq-text);
    }}

    h1, h2, h3, h4, h5, h6,
    .stMarkdown p, .stMarkdown li,
    [data-testid="stWidgetLabel"] p,
    [data-testid="stMain"] label p,
    [data-testid="stCaptionContainer"] {{
        font-family: var(--niq-font-sans);
        color: var(--niq-text);
    }}

    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p {{
        color: var(--niq-text-sec) !important;
    }}

    {'.stPlotlyChart svg .gtitle { fill: #0F172A !important; }' if is_light else ''}

    code, pre, .niq-mono {{
        font-family: var(--niq-font-mono) !important;
        font-variant-numeric: tabular-nums;
    }}

    /* Preserve Streamlit's Material Symbols icon font */
    span[data-testid="stIconMaterial"],
    .material-symbols-rounded,
    .material-icons {{
        font-family: 'Material Symbols Rounded' !important;
    }}

    /* Output Generation Fade-In Transitions */
    @keyframes niqFadeIn {{
        0% {{
            opacity: 0;
            transform: translateY(10px);
        }}
        100% {{
            opacity: 1;
            transform: translateY(0);
        }}
    }}

    [data-testid="stMainBlockContainer"] .element-container,
    .niq-fade-in,
    .niq-kpi-card,
    .stPlotlyChart,
    [data-testid="stDataFrame"] {{
        animation: niqFadeIn 0.42s cubic-bezier(0.22, 1, 0.36, 1) both;
    }}

    /* Modern SaaS Sidebar */
    section[data-testid="stSidebar"] {{
        background-color: var(--niq-sidebar-bg) !important;
        border-right: 1px solid var(--niq-border);
    }}

    /* Scope sidebar font-family strictly to text labels so collapse icon stays intact */
    section[data-testid="stSidebar"] button p,
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
    section[data-testid="stSidebar"] label p,
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] .niq-sidebar-brand,
    section[data-testid="stSidebar"] .niq-sidebar-sub {{
        font-family: var(--niq-font-sans) !important;
        color: var(--niq-text) !important;
    }}

    .niq-sidebar-brand-wrap {{
        padding: 0.35rem 0.25rem 0.95rem 0.25rem;
        margin-bottom: 0.65rem;
        border-bottom: 1px solid var(--niq-border);
    }}

    .niq-sidebar-brand {{
        font-size: 1.08rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: var(--niq-text);
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }}

    .niq-sidebar-dot {{
        width: 10px;
        height: 10px;
        border-radius: 999px;
        background: var(--niq-accent);
        box-shadow: 0 0 10px var(--niq-accent);
        display: inline-block;
    }}

    .niq-sidebar-sub {{
        font-size: 0.74rem;
        font-weight: 500;
        color: var(--niq-text-muted);
        margin-top: 0.2rem;
    }}

    .niq-nav-section-label {{
        font-family: var(--niq-font-sans);
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: var(--niq-text-muted);
        margin: 0.75rem 0 0.35rem 0.25rem;
    }}

    /* Sidebar Navigation Buttons (Modern Pill Style) */
    section[data-testid="stSidebar"] div.stButton > button {{
        width: 100%;
        justify-content: flex-start !important;
        text-align: left !important;
        border-radius: 14px !important;
        padding: 0.58rem 0.9rem !important;
        margin-bottom: 0.22rem !important;
        border: 1px solid transparent !important;
        background: transparent !important;
        color: var(--niq-text-sec) !important;
        font-weight: 600 !important;
        transition: all 0.2s ease !important;
    }}

    section[data-testid="stSidebar"] div.stButton > button p {{
        color: var(--niq-text-sec) !important;
    }}

    section[data-testid="stSidebar"] div.stButton > button:hover {{
        background: var(--niq-surface-elevated) !important;
        color: var(--niq-text) !important;
        transform: translateX(3px);
    }}

    section[data-testid="stSidebar"] div.stButton > button:hover p {{
        color: var(--niq-text) !important;
    }}

    section[data-testid="stSidebar"] div.stButton > button[kind="primary"] {{
        background: var(--niq-sidebar-pill) !important;
        color: var(--niq-accent) !important;
        border: 1px solid var(--niq-accent-soft) !important;
        box-shadow: {"0 4px 14px rgba(2, 132, 199, 0.12)" if is_light else "0 4px 16px rgba(53, 198, 232, 0.14)"} !important;
    }}

    section[data-testid="stSidebar"] div.stButton > button[kind="primary"] p {{
        color: var(--niq-accent) !important;
        font-weight: 700 !important;
    }}

    /* Download & Action Buttons (Light + Dark readable text) */
    div.stDownloadButton > button,
    [data-testid="stMain"] div.stButton > button {{
        background-color: var(--niq-surface) !important;
        color: var(--niq-text) !important;
        border: 1px solid var(--niq-border) !important;
        border-radius: 10px !important;
        font-family: var(--niq-font-sans) !important;
        font-weight: 600 !important;
        transition: all 0.18s ease !important;
    }}

    div.stDownloadButton > button p,
    [data-testid="stMain"] div.stButton > button p {{
        color: var(--niq-text) !important;
    }}

    div.stDownloadButton > button:hover,
    [data-testid="stMain"] div.stButton > button:hover {{
        border-color: var(--niq-accent) !important;
        background-color: var(--niq-surface-elevated) !important;
    }}

    /* Glass KPI Cards */
    .niq-kpi-card {{
        background: var(--niq-glass);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid var(--niq-border);
        border-radius: 16px;
        padding: 1rem 1.15rem;
        margin-bottom: 0.75rem;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }}

    .niq-kpi-card:hover {{
        transform: translateY(-2px);
        border-color: var(--niq-accent);
    }}

    .niq-kpi-label {{
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: var(--niq-text-sec);
        margin-bottom: 0.35rem;
    }}

    .niq-kpi-value {{
        font-family: var(--niq-font-mono);
        font-variant-numeric: tabular-nums;
        font-size: 1.65rem;
        font-weight: 700;
        color: var(--niq-text);
        line-height: 1.2;
    }}

    .niq-kpi-sub {{
        font-size: 0.78rem;
        color: var(--niq-text-muted);
        margin-top: 0.35rem;
    }}

    /* Section Header */
    .niq-section-header {{
        margin: 0.35rem 0 0.85rem 0;
        padding-bottom: 0.55rem;
        border-bottom: 1px solid var(--niq-border);
    }}

    .niq-section-title {{
        font-size: 1.15rem;
        font-weight: 700;
        color: var(--niq-text);
        letter-spacing: -0.01em;
    }}

    .niq-section-desc {{
        font-size: 0.84rem;
        color: var(--niq-text-sec);
        margin-top: 0.15rem;
    }}

    /* Status Badge */
    .niq-badge {{
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        padding: 0.2rem 0.62rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 700;
        font-family: var(--niq-font-sans);
        letter-spacing: 0.02em;
    }}

    /* ============================================================
       Playful 4-Dot Preloader (Compiled Pure CSS)
       ============================================================ */
    .niq-loader-card {{
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 2.2rem 1.5rem;
        margin: 1rem auto;
        max-width: 420px;
        background: var(--niq-glass);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid var(--niq-border);
        border-radius: 20px;
        animation: niqFadeIn 0.28s ease-out both;
    }}

    .niq-loader-stage {{
        font-size: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-bottom: 0.9rem;
    }}

    .pl {{
        margin: auto;
        position: relative;
        width: 14em;
        height: 14em;
    }}

    .pl__dot {{
        position: absolute;
        top: calc(50% - 4em);
        left: calc(50% - 4em);
        width: 8em;
        height: 8em;
        animation-duration: 1.333s;
        animation-timing-function: cubic-bezier(0.65, 0, 0.35, 1);
        animation-iteration-count: infinite;
    }}

    .pl__dot:before {{
        background-color: var(--primary);
        border-radius: 50%;
        content: "";
        display: block;
        width: 100%;
        height: 100%;
        transition: background-color var(--trans-dur);
        animation-duration: 1.333s;
        animation-timing-function: cubic-bezier(0.65, 0, 0.35, 1);
        animation-iteration-count: infinite;
    }}

    .pl__dot--a {{
        animation-name: dot-a-x;
    }}
    .pl__dot--a:before {{
        animation-name: dot-a-y;
    }}

    .pl__dot--b {{
        animation-name: dot-b-x;
    }}
    .pl__dot--b:before {{
        animation-name: dot-b-y;
    }}

    .pl__dot--c {{
        animation-name: dot-c-x;
    }}
    .pl__dot--c:before {{
        animation-name: dot-c-y;
    }}

    .pl__dot--d {{
        animation-name: dot-d-x;
    }}
    .pl__dot--d:before {{
        animation-name: dot-d-y, dot-d-color;
    }}

    .niq-loader-title {{
        font-family: var(--niq-font-sans);
        font-size: 0.95rem;
        font-weight: 700;
        color: var(--niq-text);
        text-align: center;
    }}

    .niq-loader-sub {{
        font-family: var(--niq-font-mono);
        font-size: 0.76rem;
        color: var(--niq-text-sec);
        text-align: center;
        margin-top: 0.25rem;
    }}

    @keyframes dot-a-x {{
        from {{
            animation-timing-function: cubic-bezier(0.32, 0, 0.67, 0);
            transform: rotate(0) translateX(-75%);
        }}
        36% {{
            animation-timing-function: cubic-bezier(0.33, 1, 0.68, 1);
            transform: rotate(45deg) translateX(-75%);
        }}
        71%, to {{
            transform: rotate(180deg) translateX(-75%);
        }}
    }}

    @keyframes dot-a-y {{
        from, to {{
            animation-timing-function: cubic-bezier(0.32, 0, 0.67, 0);
            transform: scale(0.25);
        }}
        27%, 52% {{
            animation-timing-function: cubic-bezier(0.33, 1, 0.68, 1);
            transform: scale(0.5);
        }}
    }}

    @keyframes dot-b-x {{
        from {{
            animation-timing-function: cubic-bezier(0.32, 0, 0.67, 0);
            transform: rotate(0) translateX(-25%);
        }}
        36% {{
            animation-timing-function: cubic-bezier(0.33, 1, 0.68, 1);
            transform: rotate(-45deg) translateX(-25%);
        }}
        to {{
            transform: rotate(180deg) translateX(-25%);
        }}
    }}

    @keyframes dot-b-y {{
        from {{
            animation-timing-function: cubic-bezier(0.32, 0, 0.67, 0);
            background-color: var(--primary);
            transform: translateX(0) scale(0.25);
        }}
        42%, 52% {{
            animation-timing-function: cubic-bezier(0.33, 1, 0.68, 1);
            background-color: var(--dot-b);
            transform: translateX(-25%) scale(1);
        }}
        to {{
            background-color: var(--primary);
            transform: translateX(0) scale(0.25);
        }}
    }}

    @keyframes dot-c-x {{
        from {{
            animation-timing-function: cubic-bezier(0.32, 0, 0.67, 0);
            transform: rotate(0) translateX(25%);
        }}
        39% {{
            animation-timing-function: cubic-bezier(0.33, 1, 0.68, 1);
            transform: rotate(-45deg) translateX(25%);
        }}
        to {{
            transform: rotate(180deg) translateX(25%);
        }}
    }}

    @keyframes dot-c-y {{
        from {{
            animation-timing-function: cubic-bezier(0.32, 0, 0.67, 0);
            background-color: var(--primary);
            transform: translateX(0) scale(0.25);
        }}
        39%, 64% {{
            animation-timing-function: cubic-bezier(0.33, 1, 0.68, 1);
            background-color: var(--dot-c);
            transform: translateX(25%) scale(0.5);
        }}
        to {{
            background-color: var(--primary);
            transform: translateX(0) scale(0.25);
        }}
    }}

    @keyframes dot-d-x {{
        from {{
            transform: rotate(0) translateX(75%);
        }}
        82% {{
            transform: rotate(204deg) translateX(75%);
        }}
        to {{
            transform: rotate(180deg) translateX(75%);
        }}
    }}

    @keyframes dot-d-y {{
        from {{
            animation-timing-function: cubic-bezier(0.32, 0, 0.67, 0);
            transform: scale(0.25);
        }}
        66%, 82% {{
            animation-timing-function: cubic-bezier(0.65, 0, 0.35, 1);
            transform: scale(0.6);
        }}
        to {{
            transform: scale(0.25);
        }}
    }}

    @keyframes dot-d-color {{
        from {{
            animation-timing-function: cubic-bezier(0.32, 0, 0.67, 0);
            background-color: var(--primary);
        }}
        36%, 82% {{
            animation-timing-function: cubic-bezier(0.65, 0, 0.35, 1);
            background-color: var(--dot-d);
        }}
        to {{
            background-color: var(--primary);
        }}
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
    return p


def render_dot_loader(
    title: str = "Processing 48h KPI Telemetry...",
    subtitle: str = "Bounded-chunk multi-worker pipeline",
) -> str:
    """Return HTML for the 4-dot preloader card."""
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)
    return f"""
    <div class="niq-loader-card">
        <div class="niq-loader-stage">
            <div class="pl" role="status" aria-label="{safe_title}">
                <div class="pl__dot pl__dot--a"></div>
                <div class="pl__dot pl__dot--b"></div>
                <div class="pl__dot pl__dot--c"></div>
                <div class="pl__dot pl__dot--d"></div>
            </div>
        </div>
        <div class="niq-loader-title">{safe_title}</div>
        <div class="niq-loader-sub">{safe_sub}</div>
    </div>
    """


def render_kpi_card(
    label: str,
    value: str,
    subtext: str = "",
    icon: str = "",
    accent: str | None = None,
    delta: str = "",
    color: str | None = None,
    palette: dict[str, str] | None = None,
) -> None:
    """Render a glassmorphic KPI card; supports the page modules' icon/accent API."""
    _ = palette
    resolved_accent = accent or color
    resolved_sub = subtext or delta
    border_style = f"border-left: 3px solid {resolved_accent};" if resolved_accent else ""
    icon_html = (
        f'<span style="float:right;font-size:1.15rem;color:{resolved_accent or "var(--niq-text-sec)"};'
        f'line-height:1.2;">{html.escape(str(icon))}</span>'
        if icon else ""
    )
    st.markdown(
        f"""
        <div class="niq-kpi-card" style="{border_style}">
            <div class="niq-kpi-label">{html.escape(str(label))}{icon_html}</div>
            <div class="niq-kpi-value">{html.escape(str(value))}</div>
            {f'<div class="niq-kpi-sub">{html.escape(str(resolved_sub))}</div>' if resolved_sub else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str, description: str = "") -> None:
    """Render a consistent section header."""
    st.markdown(
        f"""
        <div class="niq-section-header niq-fade-in">
            <div class="niq-section-title">{html.escape(title)}</div>
            {f'<div class="niq-section-desc">{html.escape(description)}</div>' if description else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_badge(
    text: str,
    tone: str = "neutral",
    palette: dict[str, str] | None = None,
) -> str:
    """Return an inline HTML status pill supporting either named tones or hex colors."""
    p = palette or get_palette()
    raw = str(tone).strip()
    if raw.startswith("#") or raw.startswith("rgb"):
        color = raw
    else:
        key = _TONE_MAP.get(raw.lower(), "grey")
        color = p.get(key, p["grey"])
    return (
        f'<span class="niq-badge" style="background:{color}22; color:{color}; '
        f'border:1px solid {color}55;">{html.escape(str(text))}</span>'
    )


def render_status_badge(text: str, color: str) -> str:
    """Backward-compatible alias for status_badge."""
    return status_badge(text=text, tone=color)


def style_plotly(
    fig,
    *args,
    palette: dict[str, str] | None = None,
    height: int = 360,
    title: str | None = None,
    hovermode: str | None = None,
):
    """Style a Plotly figure; supports both legacy page calls and keyword calls.

    Legacy page form:
        style_plotly(fig, title, y_axis_title, x_axis_title, hovermode="closest")
    Current form:
        style_plotly(fig, palette=palette, height=360, title=title)
    """
    positional = list(args)

    # A dict as the first positional argument is the palette.
    if positional and isinstance(positional[0], dict):
        palette = positional.pop(0)

    # Otherwise accept the older title / y-axis / x-axis positional contract.
    if positional:
        if title is None:
            title = positional.pop(0)
        else:
            positional.pop(0)

    yaxis_title = positional.pop(0) if positional else None
    xaxis_title = positional.pop(0) if positional else None

    # If a page passes the module-level PALETTE constant, still honor active Light/Dark theme.
    p = get_palette() if (palette is None or palette is PALETTE) else palette
    title_dict: dict = dict(
        font=dict(
            family="Plus Jakarta Sans, sans-serif",
            color=p["text_primary"],
            size=15,
        )
    )
    if title is not None:
        title_dict["text"] = title

    layout_kwargs: dict = dict(
        template=p["plotly_template"],
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Plus Jakarta Sans, sans-serif",
            color=p["text_primary"],
            size=12,
        ),
        title=title_dict,
        legend=dict(
            font=dict(color=p["text_primary"], size=11),
            bgcolor="rgba(0,0,0,0)",
        ),
        hoverlabel=dict(
            bgcolor=p["surface"],
            bordercolor=p["border"],
            font=dict(
                family="Plus Jakarta Sans, sans-serif",
                color=p["text_primary"],
                size=12,
            ),
        ),
        coloraxis=dict(
            colorbar=dict(
                tickfont=dict(color=p["text_primary"]),
                title=dict(font=dict(color=p["text_primary"])),
            )
        ),
        xaxis=dict(
            gridcolor=p["grid_color"],
            tickfont=dict(color=p["text_secondary"]),
            title_font=dict(color=p["text_primary"]),
        ),
        yaxis=dict(
            gridcolor=p["grid_color"],
            tickfont=dict(color=p["text_secondary"]),
            title_font=dict(color=p["text_primary"]),
        ),
        margin=dict(l=16, r=16, t=44, b=16),
    )
    if yaxis_title:
        layout_kwargs["yaxis"]["title"] = yaxis_title
    if xaxis_title:
        layout_kwargs["xaxis"]["title"] = xaxis_title
    if hovermode is not None:
        layout_kwargs["hovermode"] = hovermode

    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(
        gridcolor=p["grid_color"],
        tickfont=dict(color=p["text_secondary"]),
        title_font=dict(color=p["text_primary"]),
    )
    fig.update_yaxes(
        gridcolor=p["grid_color"],
        tickfont=dict(color=p["text_secondary"]),
        title_font=dict(color=p["text_primary"]),
    )
    fig.update_annotations(font=dict(color=p["text_primary"]))
    return fig


def apply_plotly_theme(fig, palette: dict[str, str], height: int = 360):
    """Backward-compatible alias for style_plotly."""
    return style_plotly(fig=fig, palette=palette, height=height)