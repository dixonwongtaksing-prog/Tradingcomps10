"""
Regression chart builder for sector comp pages.
Two charts:
  1. Revenue Growth vs. LTM EV/EBITDA
  2. EPS Growth vs. LTM P/E
Uses Plotly with OLS trendline.
"""

import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from config.color_palette import SECTOR_COLORS, PLOTLY_BG, PLOTLY_GRID, PLOTLY_TEXT


def _ols(x, y):
    """Simple OLS regression. Returns slope, intercept, r_squared."""
    mask = np.isfinite(x) & np.isfinite(y)
    x, y = x[mask], y[mask]
    if len(x) < 3:
        return None, None, None, 0
    x_mean = np.mean(x)
    y_mean = np.mean(y)
    ss_xy = np.sum((x - x_mean) * (y - y_mean))
    ss_xx = np.sum((x - x_mean) ** 2)
    if ss_xx == 0:
        return None, None, None, 0
    slope = ss_xy / ss_xx
    intercept = y_mean - slope * x_mean
    y_pred = slope * x + intercept
    ss_res = np.sum((y - y_pred) ** 2)
    ss_tot = np.sum((y - y_mean) ** 2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
    return slope, intercept, len(x), r2


def _make_scatter(df, x_col, y_col, x_label, y_label, title, sector_key):
    """Build a Plotly scatter with OLS trendline."""
    plot_df = df.dropna(subset=[x_col, y_col]).copy()

    # Filter outliers (clip to reasonable ranges)
    if x_col == "revenue_growth":
        plot_df = plot_df[(plot_df[x_col] > -0.5) & (plot_df[x_col] < 1.0)]
    if x_col == "earnings_growth":
        plot_df = plot_df[(plot_df[x_col] > -1.0) & (plot_df[x_col] < 3.0)]
    if y_col == "ltm_ev_ebitda":
        plot_df = plot_df[(plot_df[y_col] > 0) & (plot_df[y_col] < 60)]
    if y_col == "trailing_pe":
        plot_df = plot_df[(plot_df[y_col] > 0) & (plot_df[y_col] < 80)]

    if len(plot_df) < 3:
        return None

    x_vals = plot_df[x_col].values
    y_vals = plot_df[y_col].values
    color = SECTOR_COLORS.get(sector_key, "#3B82F6")

    slope, intercept, n, r2 = _ols(x_vals, y_vals)

    fig = go.Figure()

    # Scatter points
    fig.add_trace(go.Scatter(
        x=x_vals * 100 if "growth" in x_col else x_vals,
        y=y_vals,
        mode="markers+text",
        marker=dict(color=color, size=8, opacity=0.7, line=dict(width=0.5, color="#FFFFFF")),
        text=plot_df["ticker"].values,
        textposition="top center",
        textfont=dict(size=9, color="#6B7280"),
        hovertemplate=(
            "<b>%{text}</b><br>"
            f"{x_label}: %{{x:.1f}}{'%' if 'growth' in x_col else ''}<br>"
            f"{y_label}: %{{y:.1f}}x<br>"
            "<extra></extra>"
        ),
    ))

    # Trendline
    if slope is not None:
        x_line = np.linspace(x_vals.min(), x_vals.max(), 50)
        y_line = slope * x_line + intercept
        fig.add_trace(go.Scatter(
            x=x_line * 100 if "growth" in x_col else x_line,
            y=y_line,
            mode="lines",
            line=dict(color=color, width=2, dash="dot"),
            showlegend=False,
            hoverinfo="skip",
        ))

    # R² annotation
    if r2 is not None:
        fig.add_annotation(
            x=0.02, y=0.98, xref="paper", yref="paper",
            text=f"R² = {r2:.2f}  ·  n = {n}",
            showarrow=False, font=dict(size=11, color="#6B7280"),
            bgcolor="rgba(255,255,255,0.8)", borderpad=4,
            xanchor="left", yanchor="top",
        )

    fig.update_layout(
        title=dict(text=title, font=dict(size=14, color="#374151"), x=0, xanchor="left"),
        xaxis=dict(
            title=x_label,
            gridcolor=PLOTLY_GRID, showgrid=True,
            tickfont=dict(size=10, color=PLOTLY_TEXT),
            titlefont=dict(size=11, color="#374151"),
            ticksuffix="%" if "growth" in x_col else "",
            zeroline=True, zerolinecolor="#E5E7EB", zerolinewidth=1,
        ),
        yaxis=dict(
            title=y_label,
            gridcolor=PLOTLY_GRID, showgrid=True,
            tickfont=dict(size=10, color=PLOTLY_TEXT),
            titlefont=dict(size=11, color="#374151"),
            ticksuffix="x",
        ),
        plot_bgcolor=PLOTLY_BG,
        paper_bgcolor=PLOTLY_BG,
        margin=dict(l=50, r=20, t=50, b=50),
        height=420,
        showlegend=False,
    )

    return fig


def render_regression_charts(data: list[dict], sector_key: str):
    """
    Render two regression scatter charts below a sector comp table.
    1. Revenue Growth vs. LTM EV/EBITDA
    2. EPS Growth vs. LTM P/E
    """
    if not data or len(data) < 3:
        return

    df = pd.DataFrame(data)
    num_cols = ["revenue_growth", "earnings_growth", "ltm_ev_ebitda", "trailing_pe"]
    for c in num_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    st.markdown(
        '<h4 style="font-size:15px;font-weight:600;border-left:3px solid #3B82F6;'
        'padding-left:10px;color:#374151;margin:28px 0 12px 0;">Regression Analysis</h4>',
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        fig1 = _make_scatter(
            df, "revenue_growth", "ltm_ev_ebitda",
            "Revenue Growth (%)", "EV / EBITDA (LTM)",
            "Revenue Growth vs. EV/EBITDA", sector_key,
        )
        if fig1:
            st.plotly_chart(fig1, use_container_width=True)
        else:
            st.caption("Not enough data for Revenue Growth vs. EV/EBITDA regression.")

    with col2:
        fig2 = _make_scatter(
            df, "earnings_growth", "trailing_pe",
            "EPS Growth (%)", "P/E (LTM)",
            "EPS Growth vs. P/E", sector_key,
        )
        if fig2:
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.caption("Not enough data for EPS Growth vs. P/E regression.")
