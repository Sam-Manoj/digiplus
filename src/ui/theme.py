"""Dark & Light glassmorphism design system, sanitized components, and Plotly helpers."""

import html
import plotly.graph_objects as go
import streamlit as st

DARK_PALETTE = {
    "bg_main": "#090D18",
    "bg_secondary": "#0F172A",
    "card_bg": "rgba(255, 255, 255, 0.045)",
    "card_border": "rgba(255, 255, 255, 0.10)",
    "plot_bg": "rgba(255, 255, 255, 0.02)",
    "grid": "rgba(255, 255, 255, 0.07)",
    "accent_primary": "#8B5CF6",
    "accent_secondary": "#22D3EE",
    "text_primary": "#F1F5F9",
    "text_secondary": "#94A3B8",
    "success": "#10B981",
    "warning": "#F59E0B",
    "critical": "#EF4444",
    "neutral": "#64748B",
}

LIGHT_PALETTE = {
    "bg_main": "#F1F5F9",
    "bg_secondary": "#FFFFFF",
    "card_bg": "rgba(255, 255, 255, 0.90)",
    "card_border": "rgba(15, 23, 42, 0.14)",
    "plot_bg": "rgba(255, 255, 255, 0.78)",
    "grid": "rgba(15, 23, 42, 0.09)",
    "accent_primary": "#7C3AED",
    "accent_secondary": "#0891B2",
    "text_primary": "#0F172A",
    "text_secondary": "#334155",
    "success": "#059669",
    "warning": "#D97706",
    "critical": "#DC2626",
    "neutral": "#475569",
}

PALETTE = DARK_PALETTE


def get_palette() -> dict[str, str]:
    mode = st.session_state.get("theme_mode", "Dark")
    return LIGHT_PALETTE if mode == "Light" else DARK_PALETTE


def apply_glass_theme() -> None:
    p = get_palette()
    is_light = st.session_state.get("theme_mode", "Dark") == "Light"
    glow_1 = "rgba(124, 58, 237, 0.06)" if is_light else "rgba(139, 92, 246, 0.12)"
    glow_2 = "rgba(8, 145, 178, 0.05)" if is_light else "rgba(34, 211, 238, 0.09)"
    active_bg = "rgba(124, 58, 237, 0.15)" if is_light else "rgba(139, 92, 246, 0.24)"

    light_overrides = ""
    if is_light:
        light_overrides = f"""
        .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
        [data-testid="stWidgetLabel"] p,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stExpander"] summary p,
        .stTabs [data-baseweb="tab"] {{
            color: {p['text_primary']} !important;
        }}
        [data-testid="stCaptionContainer"],
        [data-testid="stCaptionContainer"] p {{
            color: {p['text_secondary']} !important;
        }}
        """

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            font-variant-numeric: tabular-nums;
            color: {p['text_primary']};
        }}
        code, pre {{
            font-family: 'JetBrains Mono', monospace;
        }}
        .stApp {{
            background-color: {p['bg_main']};
            background-image:
                radial-gradient(circle at 12% 8%, {glow_1}, transparent 36%),
                radial-gradient(circle at 88% 12%, {glow_2}, transparent 34%);
        }}
        section[data-testid="stSidebar"] {{
            background-color: {p['bg_secondary']};
            border-right: 1px solid {p['card_border']};
        }}
        {light_overrides}
        .niq-header {{
            background: {p['card_bg']};
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid {p['card_border']};
            border-radius: 16px;
            padding: 18px 22px;
            margin-bottom: 18px;
        }}
        .niq-header-title {{
            font-size: 28px;
            font-weight: 600;
            color: {p['text_primary']};
            margin: 0;
            line-height: 1.2;
        }}
        .niq-header-sub {{
            font-size: 13px;
            color: {p['text_secondary']};
            margin-top: 4px;
        }}
        .niq-card {{
            background: {p['card_bg']};
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid {p['card_border']};
            border-radius: 16px;
            padding: 18px 20px;
            min-height: 132px;
            transition: transform 0.18s ease, border-color 0.18s ease;
        }}
        .niq-card:hover {{
            transform: translateY(-2px);
            border-color: {p['accent_primary']};
        }}
        .niq-card-top {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }}
        .niq-card-label {{
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: {p['text_secondary']};
        }}
        .niq-card-icon {{
            font-size: 16px;
            padding: 4px 8px;
            border-radius: 8px;
            background: rgba(127, 127, 127, 0.10);
        }}
        .niq-card-value {{
            font-size: 30px;
            font-weight: 700;
            color: {p['text_primary']};
            line-height: 1.15;
            margin-bottom: 6px;
        }}
        .niq-card-sub {{
            font-size: 12px;
            color: {p['text_secondary']};
        }}
        .niq-badge {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            margin-right: 6px;
            margin-bottom: 6px;
        }}
        .niq-brand {{
            padding: 6px 4px 12px 4px;
            border-bottom: 1px solid {p['card_border']};
            margin-bottom: 14px;
        }}
        .niq-brand-title {{
            font-size: 20px;
            font-weight: 700;
            color: {p['text_primary']};
            letter-spacing: -0.02em;
        }}
        .niq-brand-sub {{
            font-size: 10px;
            font-weight: 600;
            letter-spacing: 0.12em;
            color: {p['accent_secondary']};
            text-transform: uppercase;
            margin-top: 2px;
        }}
        .niq-nav-section {{
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.08em;
            color: {p['neutral']};
            margin: 14px 0 6px 4px;
            text-transform: uppercase;
        }}
        div.stButton > button,
        div.stDownloadButton > button {{
            border-radius: 10px !important;
            border: 1px solid {p['card_border']} !important;
            background: {p['card_bg']} !important;
            color: {p['text_primary']} !important;
            transition: all 0.16s ease !important;
        }}
        div.stButton > button p,
        div.stDownloadButton > button p {{
            color: {p['text_primary']} !important;
        }}
        div.stButton > button:hover,
        div.stDownloadButton > button:hover {{
            border-color: {p['accent_primary']} !important;
            background: rgba(139, 92, 246, 0.14) !important;
        }}
        div.stButton > button[kind="primary"] {{
            background: {active_bg} !important;
            border: 1px solid {p['accent_primary']} !important;
            font-weight: 600 !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtitle: str,
    icon: str = "◈",
    accent_color: str | None = None,
) -> None:
    p = get_palette()
    color = accent_color or p["accent_primary"]
    safe_label = html.escape(str(label))
    safe_value = html.escape(str(value))
    safe_sub = html.escape(str(subtitle))
    safe_icon = html.escape(str(icon))
    st.markdown(
        f"""
        <div class="niq-card" style="border-top: 2px solid {color};">
            <div class="niq-card-top">
                <span class="niq-card-label">{safe_label}</span>
                <span class="niq-card-icon" style="color:{color};">{safe_icon}</span>
            </div>
            <div class="niq-card-value">{safe_value}</div>
            <div class="niq-card-sub">{safe_sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, window_text: str, updated_at: str) -> None:
    p = get_palette()
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)
    safe_win = html.escape(window_text)
    safe_upd = html.escape(updated_at)
    st.markdown(
        f"""
        <div class="niq-header">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:12px;">
                <div>
                    <h1 class="niq-header-title">{safe_title}</h1>
                    <div class="niq-header-sub">{safe_sub}</div>
                </div>
                <div style="text-align:right; font-size:12px; color:{p['text_secondary']};">
                    <div><strong style="color:{p['accent_secondary']};">Window:</strong> {safe_win}</div>
                    <div style="margin-top:3px;">Last updated: {safe_upd}</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_badge(text: str, color: str) -> str:
    safe_text = html.escape(str(text))
    return (
        f'<span class="niq-badge" style="background:{color}20; color:{color}; '
        f'border:1px solid {color}55;">{safe_text}</span>'
    )


def style_plotly(
    fig: go.Figure,
    title: str,
    y_title: str,
    x_title: str = "Time (UTC)",
    hovermode: str = "x unified",
) -> go.Figure:
    p = get_palette()
    is_light = st.session_state.get("theme_mode", "Dark") == "Light"
    fig.update_layout(
        template="plotly_white" if is_light else "plotly_dark",
        title=dict(text=title, font=dict(size=17, color=p["text_primary"])),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=p["plot_bg"],
        font=dict(family="Inter, sans-serif", size=12, color=p["text_primary"]),
        hovermode=hovermode,
        xaxis=dict(
            title=dict(text=x_title, font=dict(color=p["text_secondary"])),
            tickfont=dict(color=p["text_secondary"]),
            gridcolor=p["grid"],
            zeroline=False,
        ),
        yaxis=dict(
            title=dict(text=y_title, font=dict(color=p["text_secondary"])),
            tickfont=dict(color=p["text_secondary"]),
            gridcolor=p["grid"],
            zeroline=False,
        ),
        margin=dict(l=44, r=18, t=54, b=40),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=p["text_primary"]),
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
    )
    return fig