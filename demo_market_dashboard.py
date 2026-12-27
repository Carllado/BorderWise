"""Local preview of the Market Intelligence dashboard."""

import streamlit as st

from ui.market_intelligence import render_market_intelligence

st.set_page_config(
    page_title="BorderWise | Market Intelligence",
    page_icon="📊",
    layout="wide",
)

render_market_intelligence()
