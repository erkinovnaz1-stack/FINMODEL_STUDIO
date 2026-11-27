"""FinModel Studio: welcome page and mode selection."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from modules.session import PAGE_BUSINESS, apply_theme, init_state

st.set_page_config(page_title="FinModel Studio", layout="wide")
init_state()
apply_theme()

st.title("FinModel Studio")
st.write("Generate a five-year integrated financial model for a retail business in Kazakhstan, "
         "in KZT, from your business answers. Financial calculations use deterministic Python "
         "formulas. No AI is used to calculate results.")

st.subheader("Choose how you want to work")
choice = st.radio(
    "Input mode",
    ["Basic: guided business questions (recommended)", "Advanced: direct control of every parameter"],
    key="mode_choice",
    label_visibility="collapsed",
)
st.caption("Both modes use the same calculation engine. Basic mode explains each assumption and "
           "translates your answers into one; Advanced mode lets you edit every parameter directly.")

if st.button("Start", type="primary"):
    st.session_state["mode"] = "Basic" if choice.startswith("Basic") else "Advanced"
    st.switch_page(PAGE_BUSINESS)

st.subheader("Workflow")
st.markdown(
    "1. **Business information**: answer simple questions, or set basics in Advanced mode.\n"
    "2. **Assumptions review**: see every calculated value, its source, and edit or accept it.\n"
    "3. **Financial model**: statements, investment appraisal, scenarios, checks, and Excel download."
)

st.subheader("Availability in this version")
st.table({
    "Feature": [
        "Basic and Advanced modes", "Assumptions review with sources and validation",
        "Integrated income statement, balance sheet and cash flow", "NPV, IRR, payback, profitability index",
        "Optimistic, base and pessimistic scenarios", "Editable Excel workbook export",
        "Historical data upload", "Seasonality modelling", "Sensitivity analysis",
        "Multi-store and special tax regimes",
    ],
    "Status": [
        "Available", "Available", "Available", "Available", "Available", "Available",
        "Not available yet (planned)", "Not available yet (planned)", "Not available yet (planned)",
        "Not available yet (planned)",
    ],
})
st.caption("Tax: the standard 20% corporate income tax rate is used as a default. Confirm the rate and "
           "method with an accountant. This tool does not provide tax or legal advice.")
