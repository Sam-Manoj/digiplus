"""Dark glassmorphism design system, sanitized UI components, and Plotly helpers."""

import html
import plotly.graph_objects as go
import streamlit as st

PALETTE = {
    "bg_main": "#090D18",
    "bg_secondary": "#0F172A",
    "card_bg": "rgba(255, 255, 255, 0.045)",
    "card_border": "rgba(255, 255, 255, 0.10)",
    "accent_primary": "#8B5CF6",
    "accent_secondary": "#22D3EE",
    "text_primary": "#F1F5F9",
    "text_secondary": "#94A3B8",
    "success": "#10B981",
    "warning": "#F59E0B",
    "critical": "#EF4444",
    "neutral": "#64748B",
}


def apply_glass_theme() -> None:
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            font-variant-numeric: tabular-nums;
            color: {PALETTE['text_primary']};
        }}
        code, pre {{
            font-family: 'JetBrains Mono', monospace;
        }}
        .stApp {{
            background-color: {PALETTE['bg_main']};
            background-image:
                radial-gradient(circle at 12% 8%, rgba(139, 92, 246, 0.12), transparent 36%),
                radial-gradient(circle at 88% 12%, rgba(34, 211, 238, 0.09), transparent 34%);
        }}
        section[data-testid="stSidebar"] {{
            background-color: {PALETTE['bg_secondary']};
            border-right: 1px solid {PALETTE['card_border']};
        }}
        .niq-header {{
            background: {PALETTE['card_bg']};
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid {PALETTE['card_border']};
            border-radius: 16px;
            padding: 18px 22px;
            margin-bottom: 18px;
        }}
        .niq-header-title {{
            font-size: 28px;
            font-weight: 600;
            color: {PALETTE['text_primary']};
            margin: 0;
            line-height: 1.2;
        }}
        .niq-header-sub {{
            font-size: 13px;
            color: {PALETTE['text_secondary']};
            margin-top: 4px;
        }}
        .niq-card {{
            background: {PALETTE['card_bg']};
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid {PALETTE['card_border']};
            border-radius: 16px;
            padding: 18px 20px;
            min-height: 132px;
            transition: transform 0.18s ease, border-color 0.18s ease;
        }}
        .niq-card:hover {{
            transform: translateY(-2px);
            border-color: rgba(139, 92, 246, 0.45);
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
            color: {PALETTE['text_secondary']};
        }}
        .niq-card-icon {{
            font-size: 16px;
            padding: 4px 8px;
            border-radius: 8px;
            background: rgba(255, 255, 255, 0.05);
        }}
        .niq-card-value {{
            font-size: 30px;
            font-weight: 700;
            color: {PALETTE['text_primary']};
            line-height: 1.15;
            margin-bottom: 6px;
        }}
        .niq-card-sub {{
            font-size: 12px;
            color: {PALETTE['text_secondary']};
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
            border-bottom: 1px solid {PALETTE['card_border']};
            margin-bottom: 14px;
        }}
        .niq-brand-title {{
            font-size: 20px;
            font-weight: 700;
            color: {PALETTE['text_primary']};
            letter-spacing: -0.02em;
        }}
        .niq-brand-sub {{
            font-size: 10px;
            font-weight: 600;
            letter-spacing: 0.12em;
            color: {PALETTE['accent_secondary']};
            text-transform: uppercase;
            margin-top: 2px;
        }}
        .niq-nav-section {{
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.08em;
            color: {PALETTE['neutral']};
            margin: 14px 0 6px 4px;
            text-transform: uppercase;
        }}
        div.stButton > button {{
            border-radius: 10px;
            border: 1px solid {PALETTE['card_border']};
            background: {PALETTE['card_bg']};
            color: {PALETTE['text_primary']};
            transition: all 0.16s ease;
        }}
        div.stButton > button:hover {{
            border-color: {PALETTE['accent_primary']};
            background: rgba(139, 92, 246, 0.16);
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
    accent_color: str = PALETTE["accent_primary"],
) -> None:
    safe_label = html.escape(str(label))
    safe_value = html.escape(str(value))
    safe_sub = html.escape(str(subtitle))
    safe_icon = html.escape(str(icon))
    st.markdown(
        f"""
        <div class="niq-card" style="border-top: 2px solid {accent_color};">
            <div class="niq-card-top">
                <span class="niq-card-label">{safe_label}</span>
                <span class="niq-card-icon" style="color:{accent_color};">{safe_icon}</span>
            </div>
            <div class="niq-card-value">{safe_value}</div>
            <div class="niq-card-sub">{safe_sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, window_text: str, updated_at: str) -> None:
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
                <div style="text-align:right; font-size:12px; color:{PALETTE['text_secondary']};">
                    <div><strong style="color:{PALETTE['accent_secondary']};">Window:</strong> {safe_win}</div>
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
    fig.update_layout(
        title=dict(text=title, font=dict(size=17, color=PALETTE["text_primary"])),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.02)",
        font=dict(family="Inter, sans-serif", size=12, color=PALETTE["text_primary"]),
        hovermode=hovermode,
        xaxis=dict(title=x_title, gridcolor="rgba(255,255,255,0.07)", zeroline=False),
        yaxis=dict(title=y_title, gridcolor="rgba(255,255,255,0.07)", zeroline=False),
        margin=dict(l=44, r=18, t=54, b=40),
        legend=dict(bgcolor="rgba(0,0,0,0)", orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig