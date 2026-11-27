"""Page 1: business information. Basic mode asks guided questions; Advanced mode sets the basics."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from modules.assumptions import (BUSINESS_TYPES, CAPEX_CATEGORIES, GROWTH_OPTIONS, OPEX_CATEGORIES,
                                 build_assumptions_from_answers, default_assumptions)
from modules.session import PAGE_REVIEW, apply_theme, init_state, reset_review_widgets

st.set_page_config(page_title="Business information · FinModel Studio", layout="wide")
init_state()
apply_theme()

st.title("Business information")


def _store(assumptions) -> None:
    st.session_state["assumptions"] = assumptions
    st.session_state["model"] = None
    st.session_state["scenarios"] = None
    reset_review_widgets()


if st.session_state["mode"] == "Advanced":
    st.caption("Advanced mode: enter the basics here. Every model parameter is editable on the next page.")
    with st.form("advanced_basics"):
        name = st.text_input("Company name")
        btype = st.selectbox("Business type", BUSINESS_TYPES)
        st.text_input("Country", value="Kazakhstan", disabled=True)
        st.text_input("Reporting currency", value="KZT", disabled=True)
        year = st.number_input("First forecast year", min_value=2026, max_value=2040, value=2027, step=1)
        submitted = st.form_submit_button("Continue to assumptions review", type="primary")
    if submitted:
        _store(default_assumptions(name, btype, int(year)))
        st.switch_page(PAGE_REVIEW)
    st.stop()

# ---------------- Basic mode: guided questions ----------------
st.caption("Answer what you know. Each answer is shown with its source on the next page, and you can change any value there. "
           "Leave a field at 0 if it does not apply.")

with st.form("basic_questions"):
    st.subheader("1. Your business")
    c1, c2 = st.columns(2)
    company_name = c1.text_input("Company name")
    business_type = c2.selectbox("Business type", BUSINESS_TYPES)
    c3, c4 = st.columns(2)
    c3.text_input("Country", value="Kazakhstan", disabled=True,
                  help="Only Kazakhstan is supported in this version.")
    c4.text_input("Reporting currency", value="KZT", disabled=True)
    first_year = st.number_input("First forecast year", min_value=2026, max_value=2040, value=2027, step=1,
                                 help="The model covers this year and the following four years.")

    st.subheader("2. Sales")
    st.caption("Enter your average monthly sales. If you do not know it, enter products, prices and units instead.")
    s1, s2 = st.columns(2)
    monthly_sales = s1.number_input("Average monthly sales per store (KZT)", min_value=0.0, step=100000.0,
                                    format="%.0f")
    stores = s2.number_input("Number of stores", min_value=1, max_value=100, value=1, step=1,
                             help="Enter the number of stores that have the monthly sales above.")
    p1, p2, p3 = st.columns(3)
    n_products = p1.number_input("Number of products sold", min_value=0, step=1)
    avg_price = p2.number_input("Average selling price (KZT)", min_value=0.0, step=100.0, format="%.0f")
    units = p3.number_input("Units sold per product per month", min_value=0.0, step=1.0, format="%.0f")
    growth_choice = st.selectbox(
        "How do you expect sales to change?", list(GROWTH_OPTIONS.keys()), index=1,
        help="Translated into an illustrative annual growth rate. You can edit the rate on the next page.")
    seasonality = st.checkbox("My sales are seasonal", help="Recorded for review. Seasonality is not modelled yet.")

    st.subheader("3. Cost of products")
    st.caption("Enter the annual amount you pay suppliers. If you do not know it, enter a percentage of sales instead.")
    k1, k2, k3 = st.columns(3)
    purchases = k1.number_input("Annual purchases from suppliers (KZT)", min_value=0.0, step=100000.0, format="%.0f")
    logistics = k2.number_input("Annual delivery and logistics costs (KZT)", min_value=0.0, step=100000.0, format="%.0f")
    logistics_included = k3.checkbox("Delivery costs are already included in purchase prices",
                                     help="Prevents counting delivery costs twice.")
    cogs_pct = st.number_input("Or: purchase cost as % of sales (used only if purchases are 0)",
                               min_value=0.0, max_value=99.0, value=0.0, step=1.0, format="%.1f")

    st.subheader("4. Monthly operating costs (KZT)")
    opex_monthly = {}
    cols = st.columns(4)
    for i, cat in enumerate(OPEX_CATEGORIES):
        opex_monthly[cat] = cols[i % 4].number_input(f"{cat} (per month)", min_value=0.0, step=10000.0, format="%.0f")

    st.subheader("5. Investment and financing")
    st.caption("Amounts spent before the first forecast year, and how the business is funded.")
    i1, i2, i3 = st.columns(3)
    capex = {
        "Equipment": i1.number_input("Equipment (KZT)", min_value=0.0, step=100000.0, format="%.0f"),
        "Renovation": i2.number_input("Premises renovation (KZT)", min_value=0.0, step=100000.0, format="%.0f"),
        "Vehicles": i3.number_input("Vehicles (KZT)", min_value=0.0, step=100000.0, format="%.0f"),
    }
    f1, f2, f3, f4 = st.columns(4)
    equity = f1.number_input("Your own money invested (KZT)", min_value=0.0, step=100000.0, format="%.0f")
    loan = f2.number_input("Bank loan (KZT)", min_value=0.0, step=100000.0, format="%.0f")
    loan_rate = f3.number_input("Loan interest rate (% a year)", min_value=0.0, max_value=100.0, value=16.0,
                                step=0.5, format="%.1f")
    loan_term = f4.number_input("Loan term (years)", min_value=1, max_value=10, value=5, step=1)

    st.subheader("6. Tax")
    tax_choice = st.radio(
        "Tax treatment", ["Standard corporate income tax", "Custom rate", "Not sure"], horizontal=True,
        help="Standard is 20%. Special and simplified regimes are not modelled. Confirm with an accountant.")
    tax_custom = st.number_input("Custom tax rate (%)", min_value=0.0, max_value=99.0, value=20.0, step=0.5,
                                 format="%.1f")

    submitted = st.form_submit_button("Build my assumptions", type="primary")

if submitted:
    answers = {
        "company_name": company_name, "business_type": business_type, "first_forecast_year": int(first_year),
        "monthly_sales_per_store": monthly_sales, "stores": int(stores), "n_products": n_products,
        "avg_price": avg_price, "units_per_month": units, "growth_choice": growth_choice,
        "has_seasonality": seasonality, "purchases_annual": purchases, "logistics_annual": logistics,
        "logistics_in_purchases": logistics_included, "cogs_pct_input": cogs_pct,
        "opex_monthly": opex_monthly, "capex": capex, "equity": equity, "loan": loan,
        "loan_rate_pct": loan_rate, "loan_term": int(loan_term), "tax_choice": tax_choice,
        "tax_custom_pct": tax_custom,
    }
    st.session_state["answers"] = answers
    _store(build_assumptions_from_answers(answers))
    st.switch_page(PAGE_REVIEW)
