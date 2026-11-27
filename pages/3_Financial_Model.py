"""Page 3: generate the model and explore statements, appraisal, scenarios and the Excel download."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import math

import plotly.graph_objects as go
import streamlit as st

from excel.workbook_generator import build_workbook
from modules.assumptions import OPEX_CATEGORIES
from modules.financial_model import ModelBuildError, build_model
from modules.scenario_analysis import ScenarioAdjustment, run_scenarios, scenario_comparison
from modules.session import PAGE_REVIEW, apply_theme, init_state, show_validation
from modules.validation import validate_assumptions

st.set_page_config(page_title="Financial model · FinModel Studio", layout="wide")
init_state()
apply_theme()

PURPLE, LAVENDER, GREY = "#5B2C8F", "#B9A6E0", "#8E8AA0"

st.title("Financial model")
a = st.session_state["assumptions"]
if a is None:
    st.info("No assumptions yet. Start with business information.")
    st.stop()

result = validate_assumptions(a)
if not result.is_valid:
    show_validation(result)
    if st.button("Back to assumptions review"):
        st.switch_page(PAGE_REVIEW)
    st.stop()


def kzt(x) -> str:
    return "n/a" if x is None else f"{x:,.0f} KZT"


def pct(x) -> str:
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.1%}"


if st.button("Generate financial model", type="primary"):
    try:
        st.session_state["model"] = build_model(a)
        st.session_state["scenarios"] = run_scenarios(a, st.session_state["scenario_adjustments"])
    except ModelBuildError as exc:
        for message in exc.messages:
            st.error(message)

model = st.session_state["model"]
if model is None:
    st.info("Click **Generate financial model** to build the three statements, investment appraisal and scenarios.")
    st.stop()

scenarios = st.session_state["scenarios"]
for w in model.warnings:
    st.warning(w)

tabs = st.tabs(["Dashboard", "Income statement", "Balance sheet", "Cash flow", "Investment",
                "Scenarios", "Validation checks", "Download"])

# ---- Dashboard
with tabs[0]:
    chosen = st.selectbox("Scenario shown", list(scenarios.keys()), index=1)
    m = scenarios[chosen]
    k = m.kpis
    st.caption(f"{m.assumptions.company_name} · {m.years[0]}–{m.years[-1]} · KZT")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total revenue (5 years)", kzt(k["total_revenue"]))
    c2.metric("Revenue growth (CAGR)", pct(k["revenue_cagr"]))
    c3.metric("EBITDA (5 years)", kzt(k["ebitda_total"]))
    c4.metric("Net income (5 years)", kzt(k["net_income_total"]))
    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Ending cash", kzt(k["ending_cash"]))
    c6.metric("Total assets, final year", kzt(k["total_assets_end"]))
    c7.metric("Debt, final year", kzt(k["total_debt_end"]))
    c8.metric("NPV", kzt(k["npv"]))
    c9, c10 = st.columns(2)
    c9.metric("IRR", pct(k["irr"]) if k["irr"] is not None else "n/a")
    c10.metric("Payback period", "n/a" if k["payback_years"] is None else f"{k['payback_years']:.1f} years")

    rev = m.income_statement.loc["Revenue"].values
    fig = go.Figure(go.Bar(x=m.years, y=rev, marker_color=PURPLE, name="Revenue"))
    fig.update_layout(title="Revenue by year (KZT)", height=340, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig)

    is_ = m.income_statement
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=m.years, y=is_.loc["EBITDA"].values, name="EBITDA", line=dict(color=PURPLE)))
    fig2.add_trace(go.Scatter(x=m.years, y=is_.loc["Net income"].values, name="Net income", line=dict(color=LAVENDER)))
    fig2.update_layout(title="EBITDA and net income (KZT)", height=340, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig2)

    cf = m.cash_flow
    fig3 = go.Figure()
    for label, color in [("Cash flow from operating activities", PURPLE),
                         ("Cash flow from investing activities", LAVENDER),
                         ("Cash flow from financing activities", GREY)]:
        fig3.add_trace(go.Bar(x=m.years, y=cf.loc[label].values, name=label.replace("Cash flow from ", "").capitalize(),
                              marker_color=color))
    fig3.add_trace(go.Scatter(x=m.years, y=cf.loc["Ending cash"].values, name="Ending cash",
                              line=dict(color="#222", dash="dot")))
    fig3.update_layout(barmode="group", title="Cash flows and ending cash (KZT)", height=360,
                       margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig3)

    st.caption("Not available in this version: sensitivity heatmaps and historical data upload.")


def _statement_table(df, pct_rows=()):
    display = df.copy().astype(object)
    for row in display.index:
        for col in display.columns:
            v = display.loc[row, col]
            if row in pct_rows:
                display.loc[row, col] = "n/a" if v != v else f"{v:.1%}"
            else:
                display.loc[row, col] = f"{v:,.0f}"
    return display


with tabs[1]:
    st.dataframe(_statement_table(m.income_statement))
    st.markdown("**Key ratios**")
    st.dataframe(_statement_table(m.ratios, pct_rows=("Revenue growth", "Gross margin", "EBITDA margin",
                                                      "Net profit margin")))

with tabs[2]:
    st.dataframe(_statement_table(m.balance_sheet))
    diff = m.balance_sheet.loc["Total assets"] - m.balance_sheet.loc["Total liabilities and equity"]
    st.caption(f"Assets minus liabilities and equity: {', '.join(f'{v:,.2f}' for v in diff.values)} KZT")

with tabs[3]:
    st.dataframe(_statement_table(m.cash_flow))
    st.markdown("**Debt schedule**")
    st.dataframe(_statement_table(m.debt_schedule))

with tabs[4]:
    inv = m.investment
    i1, i2, i3, i4 = st.columns(4)
    i1.metric("NPV", kzt(inv["npv"]))
    i2.metric("IRR", pct(inv["irr"]) if inv["irr"] is not None else "n/a")
    i3.metric("Payback", "n/a" if inv["payback_years"] is None else f"{inv['payback_years']:.2f} years")
    i4.metric("Discounted payback", "n/a" if inv["discounted_payback_years"] is None
              else f"{inv['discounted_payback_years']:.2f} years")
    i5, i6 = st.columns(2)
    i5.metric("Profitability index", "n/a" if inv["profitability_index"] is None
              else f"{inv['profitability_index']:.2f}")
    i6.metric("ROI (5-year net income ÷ investment)", pct(inv["roi"]))
    st.write(f"Discount rate used: {inv['discount_rate']:.1%}. Initial investment includes equipment, renovation, "
             f"vehicles and opening inventory: {kzt(inv['initial_investment'])}.")
    for note in inv["notes"]:
        st.info(note)
    st.markdown("**Project cash flows (unlevered, KZT)**")
    cash_df = {"Year": ["Year 0 (investment)"] + [str(y) for y in m.years],
               "Cash flow (KZT)": [f"{v:,.0f}" for v in inv["cash_flows"]]}
    st.table(cash_df)
    st.caption("No terminal value is included. Results reflect five years of cash flows only.")

with tabs[5]:
    st.markdown("Scenario adjustments are explicit. Change them and apply to recalculate all three scenarios.")
    with st.form("scenario_form"):
        edited = []
        for adj in st.session_state["scenario_adjustments"]:
            st.markdown(f"**{adj.name}**")
            c1, c2, c3, c4 = st.columns(4)
            g = c1.number_input("Revenue growth change (pp)", value=adj.growth_delta * 100, step=0.5,
                                format="%.2f", key=f"g_{adj.name}")
            cg = c2.number_input("COGS change (pp of revenue)", value=adj.cogs_delta * 100, step=0.5,
                                 format="%.2f", key=f"c_{adj.name}")
            ox = c3.number_input("Operating expense multiplier", value=adj.opex_multiplier, step=0.01,
                                 format="%.2f", min_value=0.0, key=f"o_{adj.name}")
            cx = c4.number_input("Investment multiplier", value=adj.capex_multiplier, step=0.01,
                                 format="%.2f", min_value=0.0, key=f"x_{adj.name}")
            edited.append(ScenarioAdjustment(adj.name, g / 100, cg / 100, ox, cx))
        applied = st.form_submit_button("Apply scenario adjustments", type="primary")
    if applied:
        try:
            st.session_state["scenario_adjustments"] = edited
            st.session_state["scenarios"] = run_scenarios(a, edited)
            scenarios = st.session_state["scenarios"]
            st.success("Scenarios recalculated.")
        except ModelBuildError as exc:
            for message in exc.messages:
                st.error(message)
    comparison = scenario_comparison(scenarios)
    shown = comparison.copy().astype(object)
    for col in shown.columns:
        for row in shown.index:
            v = shown.loc[row, col]
            if col == "IRR":
                shown.loc[row, col] = "n/a" if v is None or v != v else f"{v:.1%}"
            else:
                shown.loc[row, col] = f"{v:,.0f}" if v is not None and v == v else "n/a"
    st.dataframe(shown)
    fig4 = go.Figure()
    for col, color in [("EBITDA (5-year total)", PURPLE), ("Net income (5-year total)", LAVENDER),
                       ("Free cash flow (5-year total)", GREY)]:
        fig4.add_trace(go.Bar(x=list(comparison.index), y=comparison[col].values, name=col, marker_color=color))
    fig4.update_layout(barmode="group", height=340, title="Scenario comparison (5-year totals, KZT)",
                       margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig4)

with tabs[6]:
    st.dataframe(model.checks, hide_index=True)
    if model.integrity_passed:
        st.success("All integrity checks passed.")
    else:
        st.error("One or more integrity checks failed. Do not use this model until resolved.")

with tabs[7]:
    st.write("Download an Excel workbook with the assumptions, statements, investment appraisal, scenarios and "
             "validation checks. Subtotals, the balance check, NPV and IRR are live formulas.")
    workbook_bytes = build_workbook(model, scenarios)
    file_name = f"FinModel_{a.company_name.replace(' ', '_')}_{a.first_forecast_year}.xlsx"
    st.download_button("Download Excel workbook (.xlsx)", data=workbook_bytes, file_name=file_name,
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
    st.caption("Not included in this version: a Revenue and COGS sheet, a sensitivity sheet and Excel charts.")
