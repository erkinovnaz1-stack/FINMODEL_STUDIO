"""Optimistic, base and pessimistic scenarios. Every adjustment is explicit and visible."""
from __future__ import annotations

import copy
from dataclasses import dataclass

import pandas as pd

from modules.assumptions import Assumptions, CAPEX_CATEGORIES, OPEX_CATEGORIES
from modules.financial_model import ModelResult, build_model


@dataclass(frozen=True)
class ScenarioAdjustment:
    name: str
    growth_delta: float = 0.0       # added to revenue growth (percentage points)
    cogs_delta: float = 0.0         # added to COGS % of revenue
    opex_multiplier: float = 1.0    # multiplies all operating expenses
    capex_multiplier: float = 1.0   # multiplies all investment amounts


DEFAULT_SCENARIOS = (
    ScenarioAdjustment("Optimistic", growth_delta=0.03, cogs_delta=-0.02, opex_multiplier=1.00, capex_multiplier=1.00),
    ScenarioAdjustment("Base", growth_delta=0.0, cogs_delta=0.0, opex_multiplier=1.00, capex_multiplier=1.00),
    ScenarioAdjustment("Pessimistic", growth_delta=-0.05, cogs_delta=0.02, opex_multiplier=1.05, capex_multiplier=1.10),
)


def apply_adjustment(a: Assumptions, adj: ScenarioAdjustment) -> Assumptions:
    b = copy.deepcopy(a)
    b.revenue_growth = a.revenue_growth + adj.growth_delta
    b.cogs_pct = a.cogs_pct + adj.cogs_delta
    b.opex = {c: a.opex[c] * adj.opex_multiplier for c in OPEX_CATEGORIES}
    b.capex = {c: a.capex[c] * adj.capex_multiplier for c in CAPEX_CATEGORIES}
    b.additional_capex = [v * adj.capex_multiplier for v in a.additional_capex]
    return b


def run_scenarios(a: Assumptions, adjustments=DEFAULT_SCENARIOS) -> dict[str, ModelResult]:
    return {adj.name: build_model(apply_adjustment(a, adj)) for adj in adjustments}


def scenario_comparison(results: dict[str, ModelResult]) -> pd.DataFrame:
    rows = {}
    for name, m in results.items():
        is_ = m.income_statement
        rows[name] = {
            "Revenue (5-year total)": is_.loc["Revenue"].sum(),
            "EBITDA (5-year total)": is_.loc["EBITDA"].sum(),
            "Net income (5-year total)": is_.loc["Net income"].sum(),
            "Free cash flow (5-year total)": sum(m.investment["free_cash_flows"]),
            "NPV": m.investment["npv"],
            "IRR": m.investment["irr"],
        }
    return pd.DataFrame.from_dict(rows, orient="index")
