"""Project-level investment appraisal on unlevered free cash flow."""
from __future__ import annotations

from typing import Sequence

from calculations.formulas import (discounted_payback_period, irr, npv, payback_period,
                                   profitability_index, safe_div)


def appraise_project(initial_investment: float, free_cash_flows: Sequence[float],
                     discount_rate: float, net_income: Sequence[float]) -> dict:
    """Appraise a project. Cash flows are unlevered: the financing structure is excluded.
    No terminal value is included, so results reflect the five-year horizon only."""
    cfs = [-float(initial_investment)] + [float(x) for x in free_cash_flows]
    notes: list[str] = []
    if initial_investment <= 0:
        notes.append("No initial investment entered, so NPV, IRR, payback and profitability index "
                     "are not meaningful.")
        return {
            "npv": None, "irr": None, "payback_years": None, "discounted_payback_years": None,
            "profitability_index": None, "roi": None, "initial_investment": 0.0,
            "free_cash_flows": [float(x) for x in free_cash_flows], "cash_flows": cfs,
            "discount_rate": discount_rate, "notes": notes,
        }

    npv_value = npv(discount_rate, cfs)
    irr_value = irr(cfs)
    if irr_value is None:
        notes.append("IRR cannot be calculated because the project cash flows do not change sign.")
    payback = payback_period(cfs)
    if payback is None:
        notes.append("The investment is not recovered within the five-year horizon.")
    return {
        "npv": npv_value,
        "irr": irr_value,
        "payback_years": payback,
        "discounted_payback_years": discounted_payback_period(cfs, discount_rate),
        "profitability_index": profitability_index(discount_rate, cfs),
        # ROI: cumulative net income over the horizon divided by the initial investment.
        "roi": safe_div(sum(net_income), initial_investment, None),
        "initial_investment": float(initial_investment),
        "free_cash_flows": [float(x) for x in free_cash_flows],
        "cash_flows": cfs,
        "discount_rate": discount_rate,
        "notes": notes,
    }
