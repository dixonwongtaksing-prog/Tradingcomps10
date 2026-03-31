"""
Overview page: cross sector valuation summary (LTM metrics).
"""

import streamlit as st
import pandas as pd
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from components.sidebar import render_sidebar
from config.settings import DB_PATH, SECTOR_DISPLAY, SECTOR_ORDER
from config.color_palette import BADGE_STYLES
from fetcher.db_manager import DBManager

render_sidebar()

st.title("Services Comps Overview")

db = DBManager(DB_PATH)
data = db.get_all_latest_snapshots()

if not data:
    st.warning("Database is empty. Go to **Fetch Data** in the sidebar to pull data from Yahoo Finance.")
    st.stop()

df = pd.DataFrame(data)

if "fetch_timestamp" in df.columns:
    latest = df["fetch_timestamp"].dropna().max()
    if latest:
        st.markdown(
            f'<p style="color:#94A3B8;font-size:12px;margin:-8px 0 16px 0;">'
            f'Data as of {str(latest)[:10]} · {len(df)} companies across {df["sector"].nunique()} sectors · LTM metrics</p>',
            unsafe_allow_html=True,
        )

# Top metrics
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("Companies", len(df))
with c2:
    med = df["ltm_ev_ebitda"].dropna().median()
    st.metric("Median EV/EBITDA", f"{med:.1f}x" if med else "N/A")
with c3:
    med = df["ltm_ev_revenue"].dropna().median()
    st.metric("Median EV/Revenue", f"{med:.1f}x" if med else "N/A")
with c4:
    med = df["revenue_growth"].dropna().median()
    st.metric("Median Rev Growth", f"{med*100:.1f}%" if med else "N/A")

st.markdown("<div style='height:20px;'></div>", unsafe_allow_html=True)

st.markdown(
    '<h4 style="font-size:15px;font-weight:600;border-left:3px solid #3B82F6;'
    'padding-left:10px;color:#374151;margin:0 0 12px 0;">Sector Summary</h4>',
    unsafe_allow_html=True,
)

TH = (
    "padding:8px 10px;font-size:10px;font-weight:600;"
    "text-transform:uppercase;letter-spacing:0.03em;"
    "color:#64748B;background:#F9FAFB;"
    "border-bottom:2px solid #E5E7EB;white-space:nowrap;text-align:right;"
)
TD = "padding:7px 10px;border-bottom:1px solid #F3F4F6;white-space:nowrap;font-size:12px;text-align:right;"

header = '<tr>'
header += f'<th style="{TH}text-align:left;min-width:200px;">Sector</th>'
header += f'<th style="{TH}">#</th>'
header += f'<th style="{TH}">Med EV/EBITDA</th>'
header += f'<th style="{TH}">Med EV/Rev</th>'
header += f'<th style="{TH}">Med P/E</th>'
header += f'<th style="{TH}">Med Rev Gr</th>'
header += f'<th style="{TH}">Med EBITDA Mgn</th>'
header += f'<th style="{TH}">Med FCF Yield</th>'
header += f'<th style="{TH}">Med ND/EBITDA</th>'
header += '</tr>'

body = ""
for sector_key in SECTOR_ORDER:
    sdf = df[df["sector"] == sector_key]
    if len(sdf) == 0:
        continue

    display_name = SECTOR_DISPLAY.get(sector_key, sector_key)
    bg, color = BADGE_STYLES.get(sector_key, ("#F3F4F6", "#6B7280"))

    def _med(col):
        if col in sdf.columns:
            return sdf[col].dropna().median()
        return None

    ev_ebitda = _med("ltm_ev_ebitda")
    ev_rev = _med("ltm_ev_revenue")
    pe = _med("trailing_pe")
    growth = _med("revenue_growth")
    ebitda_m = _med("ebitda_margin")
    fcf_y = _med("fcf_yield")
    nd_eb = _med("net_debt_ebitda")

    def _f_mult(v):
        return f"{v:.1f}x" if v is not None and not np.isnan(v) else '<span style="color:#CBD5E1;">&mdash;</span>'

    def _f_pct(v):
        if v is None or np.isnan(v):
            return '<span style="color:#CBD5E1;">&mdash;</span>'
        return f"{v*100:.1f}%"

    body += '<tr>'
    body += (
        f'<td style="{TD}text-align:left;">'
        f'<span style="background:{bg};color:{color};padding:2px 8px;'
        f'border-radius:4px;font-size:11px;font-weight:500;">{display_name}</span></td>'
    )
    body += f'<td style="{TD}color:#6B7280;">{len(sdf)}</td>'
    body += f'<td style="{TD}font-weight:600;">{_f_mult(ev_ebitda)}</td>'
    body += f'<td style="{TD}">{_f_mult(ev_rev)}</td>'
    body += f'<td style="{TD}">{_f_mult(pe)}</td>'
    body += f'<td style="{TD}">{_f_pct(growth)}</td>'
    body += f'<td style="{TD}">{_f_pct(ebitda_m)}</td>'
    body += f'<td style="{TD}">{_f_pct(fcf_y)}</td>'
    body += f'<td style="{TD}">{_f_mult(nd_eb)}</td>'
    body += '</tr>'

html = f"""
<div style="overflow-x:auto;border:1px solid #E5E7EB;border-radius:8px;background:#FFFFFF;">
    <table style="width:100%;border-collapse:collapse;font-family:'DM Sans',sans-serif;">
        <thead>{header}</thead>
        <tbody>{body}</tbody>
    </table>
</div>
"""
st.markdown(html, unsafe_allow_html=True)
