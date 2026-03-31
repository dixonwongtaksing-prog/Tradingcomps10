"""
Comp table renderer: LTM metrics, JS sortable columns, Mean/Median pinned at top.
"""

import html as _html
import math
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as _st_comps

from config.color_palette import BADGE_STYLES
from components.formatters import (
    fmt_dollar_m, fmt_price, fmt_multiple, fmt_pct,
    fmt_growth, fmt_margin, fmt_leverage, fmt_change,
    fmt_fcf_yield, fmt_div_yield, DASH,
)

# Column definitions: (label, df_key, width_px, format_func, text_align)
COLUMNS = [
    ("TEV ($mm)",       "enterprise_value",    90,  fmt_dollar_m,  "right"),
    ("Mkt Cap ($mm)",   "market_cap",          90,  fmt_dollar_m,  "right"),
    ("Price",           "current_price",       70,  fmt_price,     "right"),
    ("% 52wk Hi",       "pct_52wk_high",       76,  fmt_pct,       "right"),
    ("Rev Growth",      "revenue_growth",      80,  fmt_growth,    "right"),
    ("EPS Growth",      "earnings_growth",     80,  fmt_growth,    "right"),
    ("Gross Mgn",       "gross_margin",        76,  fmt_margin,    "right"),
    ("EBITDA Mgn",      "ebitda_margin",       80,  fmt_margin,    "right"),
    ("EBIT Mgn",        "ebit_margin",         76,  fmt_margin,    "right"),
    ("EV/Rev",          "ltm_ev_revenue",      70,  fmt_multiple,  "right"),
    ("EV/EBITDA",       "ltm_ev_ebitda",       80,  fmt_multiple,  "right"),
    ("P/E",             "trailing_pe",         70,  fmt_multiple,  "right"),
    ("FCF Yield",       "fcf_yield",           76,  fmt_fcf_yield, "right"),
    ("Div Yield",       "dividend_yield",      76,  fmt_div_yield, "right"),
    ("ND/EBITDA",       "net_debt_ebitda",     80,  fmt_leverage,  "right"),
    ("2W Chg",          "price_change_2w",     60,  fmt_change,    "right"),
    ("2M Chg",          "price_change_2m",     60,  fmt_change,    "right"),
]


def _safe_median(series):
    clean = series.dropna()
    return clean.median() if len(clean) > 0 else None


def _safe_mean(series):
    clean = series.dropna()
    return clean.mean() if len(clean) > 0 else None


def _sub_sector_badge(sub_sector: str, sector: str) -> str:
    if not sub_sector:
        return ""
    bg, color = BADGE_STYLES.get(sector, ("#F3F4F6", "#6B7280"))
    label = sub_sector.replace("_", " ").title()
    if len(label) > 35:
        label = label[:32] + "..."
    return (
        f'<span style="background:{bg};color:{color};padding:1px 6px;'
        f'border-radius:3px;font-size:9px;font-weight:500;'
        f'white-space:nowrap;">{_html.escape(label)}</span>'
    )


def _render_html_table(df: pd.DataFrame, show_sub_sectors: bool = True) -> str:
    """Build the full HTML table with sortable columns and pinned summary rows."""

    TH = (
        "padding:7px 10px;font-size:10px;font-weight:600;"
        "text-transform:uppercase;letter-spacing:0.03em;"
        "color:#64748B;background:#F9FAFB;"
        "border-bottom:2px solid #E5E7EB;white-space:nowrap;"
        "position:sticky;top:0;z-index:2;cursor:pointer;user-select:none;"
    )
    TD = "padding:6px 10px;border-bottom:1px solid #F3F4F6;white-space:nowrap;font-size:12px;"
    STICKY_TH = TH + "position:sticky;z-index:4;background:#F9FAFB;"
    STICKY_TD = TD + "position:sticky;z-index:3;background:inherit;"

    # Compute summaries
    summary = {}
    for _, key, _, _, _ in COLUMNS:
        if key in df.columns:
            summary[key] = {
                "median": _safe_median(df[key]),
                "mean": _safe_mean(df[key]),
            }

    # Header
    col_idx = 0
    header = '<tr>'
    header += f'<th style="{STICKY_TH}left:0;min-width:160px;text-align:left;" data-col="{col_idx}" data-type="text">Company &#x25B5;</th>'
    col_idx += 1
    header += f'<th style="{STICKY_TH}left:160px;min-width:70px;text-align:left;" data-col="{col_idx}" data-type="text">Ticker &#x25B5;</th>'
    col_idx += 1
    if show_sub_sectors:
        header += f'<th style="{TH}min-width:140px;text-align:left;" data-col="{col_idx}" data-type="text">Sub Sector &#x25B5;</th>'
        col_idx += 1
    for label, _, width, _, align in COLUMNS:
        header += f'<th style="{TH}min-width:{width}px;text-align:{align};" data-col="{col_idx}" data-type="num">{label} &#x25B5;</th>'
        col_idx += 1
    header += '</tr>'

    # Summary rows (pinned, class="summary-row" so JS skips them)
    summary_html = ""
    for lbl, func_key in [("Median", "median"), ("Mean", "mean")]:
        summary_html += '<tr class="summary-row" style="background:#F0F4FF;">'
        summary_html += (
            f'<td style="{STICKY_TD}left:0;font-weight:600;color:#1D4ED8;font-size:11px;">{lbl}</td>'
        )
        summary_html += f'<td style="{STICKY_TD}left:160px;"></td>'
        if show_sub_sectors:
            summary_html += f'<td style="{TD}"></td>'
        for _, key, _, fmt_fn, align in COLUMNS:
            val = summary.get(key, {}).get(func_key)
            cell = fmt_fn(val) if val is not None else DASH
            summary_html += f'<td style="{TD}text-align:{align};font-weight:600;font-size:11px;">{cell}</td>'
        summary_html += '</tr>'

    # Data rows
    body_html = ""
    for _, row in df.iterrows():
        name = _html.escape(str(row.get("name", "")))
        ticker = _html.escape(str(row.get("ticker", "")))
        sector = row.get("sector", "")
        sub = row.get("sub_sector", "")

        body_html += '<tr class="data-row">'
        body_html += (
            f'<td style="{STICKY_TD}left:0;background:#FFFFFF;" data-val="{name.lower()}">'
            f'<span style="font-size:12px;color:#111827;">{name}</span></td>'
        )
        body_html += (
            f'<td style="{STICKY_TD}left:160px;background:#FFFFFF;" data-val="{ticker.lower()}">'
            f'<span style="font-size:11px;font-weight:600;color:#1D4ED8;">{ticker}</span></td>'
        )
        if show_sub_sectors:
            badge = _sub_sector_badge(sub, sector)
            body_html += f'<td style="{TD}" data-val="{_html.escape(str(sub))}">{badge}</td>'

        for _, key, _, fmt_fn, align in COLUMNS:
            val = row.get(key)
            raw_val = ""
            try:
                if val is not None and not math.isnan(val) and not math.isinf(val):
                    raw_val = f"{val:.6f}"
            except (TypeError, ValueError):
                pass
            cell = fmt_fn(val)
            body_html += f'<td style="{TD}text-align:{align};" data-val="{raw_val}">{cell}</td>'
        body_html += '</tr>'

    total_width = 160 + 70 + (140 if show_sub_sectors else 0) + sum(w for _, _, w, _, _ in COLUMNS) + 100

    # JS for column sorting: sorts data-row elements only, keeps summary-row pinned at top
    sort_js = """
<script>
(function() {
  var table = document.getElementById('comp-table');
  if (!table) return;
  var ths = table.querySelectorAll('thead th[data-col]');
  var sortState = {};

  ths.forEach(function(th) {
    th.addEventListener('click', function() {
      var col = parseInt(th.getAttribute('data-col'));
      var type = th.getAttribute('data-type');
      var dir = (sortState.col === col && sortState.dir === 'asc') ? 'desc' : 'asc';
      sortState = {col: col, dir: dir};

      var tbody = table.querySelector('tbody');
      var summaryRows = Array.from(tbody.querySelectorAll('.summary-row'));
      var dataRows = Array.from(tbody.querySelectorAll('.data-row'));

      dataRows.sort(function(a, b) {
        var aVal = a.cells[col].getAttribute('data-val') || '';
        var bVal = b.cells[col].getAttribute('data-val') || '';

        if (type === 'num') {
          var aNum = aVal === '' ? -Infinity : parseFloat(aVal);
          var bNum = bVal === '' ? -Infinity : parseFloat(bVal);
          return dir === 'asc' ? aNum - bNum : bNum - aNum;
        } else {
          if (dir === 'asc') return aVal.localeCompare(bVal);
          return bVal.localeCompare(aVal);
        }
      });

      // Rebuild: summary rows first, then sorted data rows
      while (tbody.firstChild) tbody.removeChild(tbody.firstChild);
      summaryRows.forEach(function(r) { tbody.appendChild(r); });
      dataRows.forEach(function(r) { tbody.appendChild(r); });

      // Update arrow indicators
      ths.forEach(function(h) {
        var txt = h.innerHTML.replace(/ \\u25B5| \\u25B4| \\u25BE/g, '').replace(/ ▵| ▴| ▾/g, '');
        h.innerHTML = txt + ' \\u25B5';
      });
      var arrow = dir === 'asc' ? ' \\u25B4' : ' \\u25BE';
      var txt = th.innerHTML.replace(/ \\u25B5| \\u25B4| \\u25BE/g, '').replace(/ ▵| ▴| ▾/g, '');
      th.innerHTML = txt + arrow;
    });
  });
})();
</script>
"""

    return f"""
    <div style="overflow-x:auto;border:1px solid #E5E7EB;border-radius:8px;background:#FFFFFF;">
        <table id="comp-table" style="width:{total_width}px;border-collapse:collapse;font-family:'DM Sans',sans-serif;">
            <thead>{header}</thead>
            <tbody>{summary_html}{body_html}</tbody>
        </table>
    </div>
    {sort_js}
    """


def render_comp_table(data: list[dict], title: str, show_sub_sectors: bool = True):
    """
    Main entry point: renders a full comp table from snapshot data.
    """
    if not data:
        st.warning("No data available. Go to **Fetch Data** in the sidebar to pull data from Yahoo Finance.")
        return

    df = pd.DataFrame(data)

    # Data freshness
    if "fetch_timestamp" in df.columns:
        latest = df["fetch_timestamp"].dropna().max()
        if latest:
            st.markdown(
                f'<p style="color:#94A3B8;font-size:12px;margin:-8px 0 12px 0;">'
                f'Data as of {str(latest)[:10]} · {len(df)} companies · LTM metrics</p>',
                unsafe_allow_html=True,
            )

    # Numeric conversion
    for _, key, _, _, _ in COLUMNS:
        if key in df.columns:
            df[key] = pd.to_numeric(df[key], errors="coerce")

    # Sort by name
    df = df.sort_values("name", key=lambda s: s.str.lower(), na_position="last")

    # Render
    html = _render_html_table(df, show_sub_sectors)
    _st_comps.html(html, height=max(400, 44 * (len(df) + 3)), scrolling=True)
