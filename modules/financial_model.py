"""Integrated three-statement engine. Deterministic: same inputs always give the same outputs."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from calculations.financial_ratios import compute_ratios
from calculations.formulas import growth_path
from modules.assumptions import Assumptions, CAPEX_CATEGORIES, OPEX_CATEGORIES
from modules.depreciation import DepreciableAsset, check_no_over_depreciation, depreciation_schedule
from modules.investment_appraisal import appraise_project
from modules.validation import validate_assumptions

BALANCE_TOLERANCE = 0.5  # KZT


class ModelBuildError(Exception):
    def __init__(self, messages):
        self.messages = list(messages)
        super().__init__("; ".join(self.messages))


def _prev(arr: np.ndarray, first: float) -> np.ndarray:
    return np.concatenate([[first], arr[:-1]])


def _with_opening(opening: float, arr: np.ndarray) -> np.ndarray:
    return np.concatenate([[opening], arr])


@dataclass
class ModelResult:
    assumptions: Assumptions
    years: list
    income_statement: pd.DataFrame
    balance_sheet: pd.DataFrame
    cash_flow: pd.DataFrame
    debt_schedule: pd.DataFrame
    working_capital: pd.DataFrame
    investment: dict
    ratios: pd.DataFrame
    kpis: dict
    checks: pd.DataFrame
    warnings: list = field(default_factory=list)

    @property
    def integrity_passed(self) -> bool:
        return not (self.checks["Status"] == "FAIL").any()


def build_model(a: Assumptions) -> ModelResult:
    validation = validate_assumptions(a)
    if not validation.is_valid:
        raise ModelBuildError(validation.errors)

    n = a.projection_years
    years = [a.first_forecast_year + i for i in range(n)]
    labels = [str(y) for y in years]
    open_labels = ["Opening"] + labels
    idx = np.arange(n)

    # ---- Revenue, COGS, operating expenses
    revenue = growth_path(a.revenue_y1, a.revenue_growth, n)
    cogs = revenue * a.cogs_pct
    gross_profit = revenue - cogs
    inflation = (1 + a.opex_inflation) ** idx
    opex = {cat: a.opex[cat] * inflation for cat in OPEX_CATEGORIES}
    total_opex = np.sum([opex[c] for c in OPEX_CATEGORIES], axis=0)
    ebitda = gross_profit - total_opex

    # ---- Fixed assets and depreciation
    opening_capex = float(sum(a.capex[c] for c in CAPEX_CATEGORIES))
    additional = np.array(a.additional_capex, dtype=float)
    assets = [DepreciableAsset(c, 0, a.capex[c], a.useful_life[c])
              for c in CAPEX_CATEGORIES if a.capex[c] > 0]
    assets += [DepreciableAsset(f"Additional investment, year {i + 1}", i + 1, float(v), a.additional_capex_life)
               for i, v in enumerate(a.additional_capex) if v > 0]
    depreciation = depreciation_schedule(assets, n)
    dep_ok = check_no_over_depreciation(assets, n)
    ppe = opening_capex + np.cumsum(additional - depreciation)

    # ---- Debt: equal annual principal instalments on the opening loan
    principal_per_year = a.loan / a.loan_term if a.loan > 0 else 0.0
    debt_open = np.zeros(n)
    interest = np.zeros(n)
    repayment = np.zeros(n)
    debt_close = np.zeros(n)
    balance = a.loan
    for i in range(n):
        debt_open[i] = balance
        interest[i] = balance * a.loan_rate
        repay = min(balance, principal_per_year)
        repayment[i] = repay
        balance -= repay
        debt_close[i] = balance
    st_debt = np.minimum(debt_close, principal_per_year)
    lt_debt = debt_close - st_debt
    opening_st = min(a.loan, principal_per_year)
    opening_lt = a.loan - opening_st

    # ---- Income statement
    ebit = ebitda - depreciation
    ebt = ebit - interest
    tax = np.maximum(ebt, 0) * a.tax_rate          # no tax credit on losses in this version
    net_income = ebt - tax
    dividends = np.maximum(net_income, 0) * a.dividend_payout

    # ---- Working capital
    inventory_open = cogs[0] * a.inventory_days / 365
    receivables = revenue * a.ar_days / 365
    inventory = cogs * a.inventory_days / 365
    payables = cogs * a.ap_days / 365
    d_receivables = receivables - _prev(receivables, 0.0)
    d_inventory = inventory - _prev(inventory, inventory_open)
    d_payables = payables - _prev(payables, 0.0)

    # ---- Cash flow statement
    cfo = net_income + depreciation - d_receivables - d_inventory + d_payables
    cfi = -additional
    cff_repay = -repayment
    cff_div = -dividends
    cff = cff_repay + cff_div
    net_change = cfo + cfi + cff
    opening_cash = a.equity + a.loan - opening_capex - inventory_open
    ending_cash = opening_cash + np.cumsum(net_change)
    beginning_cash = _prev(ending_cash, opening_cash)
    zeros = np.zeros(n)

    # ---- Balance sheet (cash comes from the cash flow statement)
    retained = np.cumsum(net_income - dividends)
    total_assets = ending_cash + receivables + inventory + ppe
    total_liabilities = payables + st_debt + lt_debt
    total_equity = a.equity + retained
    total_le = total_liabilities + total_equity
    bs_rows = {
        "Cash": _with_opening(opening_cash, ending_cash),
        "Accounts receivable": _with_opening(0.0, receivables),
        "Inventory": _with_opening(inventory_open, inventory),
        "Property, plant and equipment (net)": _with_opening(opening_capex, ppe),
        "Total assets": _with_opening(opening_cash + inventory_open + opening_capex, total_assets),
        "Accounts payable": _with_opening(0.0, payables),
        "Short-term debt": _with_opening(opening_st, st_debt),
        "Long-term debt": _with_opening(opening_lt, lt_debt),
        "Total liabilities": _with_opening(opening_st + opening_lt, total_liabilities),
        "Share capital": np.full(n + 1, a.equity),
        "Retained earnings": _with_opening(0.0, retained),
        "Total equity": _with_opening(a.equity, total_equity),
        "Total liabilities and equity": _with_opening(a.equity + a.loan, total_le),
    }
    balance_sheet = pd.DataFrame.from_dict(bs_rows, orient="index", columns=open_labels)
    bs_diff = balance_sheet.loc["Total assets"].values - balance_sheet.loc["Total liabilities and equity"].values

    # ---- Statement tables (costs shown as negatives)
    is_rows = {
        "Revenue": revenue,
        "Cost of goods sold": -cogs,
        "Gross profit": gross_profit,
        **{c: -opex[c] for c in OPEX_CATEGORIES},
        "Total operating expenses": -total_opex,
        "EBITDA": ebitda,
        "Depreciation and amortisation": -depreciation,
        "EBIT": ebit,
        "Interest expense": -interest,
        "Profit before tax (EBT)": ebt,
        "Income tax": -tax,
        "Net income": net_income,
    }
    income_statement = pd.DataFrame.from_dict(is_rows, orient="index", columns=labels)

    cf_rows = {
        "Net income": net_income,
        "Depreciation": depreciation,
        "(Increase) / decrease in receivables": -d_receivables,
        "(Increase) / decrease in inventory": -d_inventory,
        "Increase / (decrease) in payables": d_payables,
        "Cash flow from operating activities": cfo,
        "Capital expenditure": cfi,
        "Asset disposals": zeros,
        "Cash flow from investing activities": cfi,
        "Loan proceeds": zeros,
        "Loan repayments": cff_repay,
        "Equity contributions": zeros,
        "Dividends paid": cff_div,
        "Cash flow from financing activities": cff,
        "Net change in cash": net_change,
        "Beginning cash": beginning_cash,
        "Ending cash": ending_cash,
    }
    cash_flow = pd.DataFrame.from_dict(cf_rows, orient="index", columns=labels)

    debt_schedule = pd.DataFrame.from_dict({
        "Opening balance": debt_open,
        "New borrowing": zeros,
        "Principal repayment": -repayment,
        "Closing balance": debt_close,
        "Interest expense": interest,
    }, orient="index", columns=labels)

    working_capital = pd.DataFrame.from_dict({
        "Accounts receivable": _with_opening(0.0, receivables),
        "Inventory": _with_opening(inventory_open, inventory),
        "Accounts payable": _with_opening(0.0, payables),
        "Net working capital": _with_opening(inventory_open, receivables + inventory - payables),
    }, orient="index", columns=open_labels)

    # ---- Investment appraisal (unlevered)
    nopat = ebit - np.maximum(ebit, 0) * a.tax_rate
    fcf = nopat + depreciation - additional - (d_receivables + d_inventory - d_payables)
    initial_investment = opening_capex + inventory_open
    investment = appraise_project(initial_investment, fcf, a.discount_rate, net_income)

    ratios = compute_ratios(labels, revenue, gross_profit, ebitda, net_income, debt_close, total_equity)

    cagr = ((revenue[-1] / revenue[0]) ** (1 / (n - 1)) - 1) if (revenue[0] > 0 and n > 1) else None
    kpis = {
        "total_revenue": float(revenue.sum()),
        "revenue_cagr": cagr,
        "gross_profit_year1": float(gross_profit[0]),
        "ebitda_margin_year1": float(ebitda[0] / revenue[0]) if revenue[0] else None,
        "ebitda_total": float(ebitda.sum()),
        "net_income_total": float(net_income.sum()),
        "ending_cash": float(ending_cash[-1]),
        "total_assets_end": float(total_assets[-1]),
        "total_debt_end": float(debt_close[-1]),
        "npv": investment["npv"],
        "irr": investment["irr"],
        "payback_years": investment["payback_years"],
    }

    # ---- Integrity checks
    checks: list[tuple[str, str, str]] = []
    warnings: list[str] = []

    def add(name: str, ok: bool, detail: str, warn_only: bool = False):
        status = "PASS" if ok else ("WARNING" if warn_only else "FAIL")
        checks.append((name, status, detail))
        if status == "WARNING":
            warnings.append(f"{name}: {detail}")

    add("Opening balance sheet balances", abs(bs_diff[0]) <= BALANCE_TOLERANCE,
        f"Difference {bs_diff[0]:,.2f} KZT")
    add("Balance sheet balances in every forecast year",
        bool(np.all(np.abs(bs_diff[1:]) <= BALANCE_TOLERANCE)),
        f"Largest difference {np.max(np.abs(bs_diff)):,.2f} KZT")
    add("Ending cash equals balance sheet cash",
        bool(np.allclose(ending_cash, balance_sheet.loc["Cash"].values[1:])),
        "Balance sheet cash is linked to the cash flow statement")
    add("Retained earnings reconcile to net income less dividends",
        bool(np.isclose(retained[-1], np.sum(net_income - dividends))),
        "Sum of net income less dividends over the horizon")
    rollforward = np.allclose(debt_open - repayment, debt_close) and bool(np.all(debt_close >= -BALANCE_TOLERANCE))
    add("Debt roll-forward reconciles", rollforward,
        "Opening balance less repayments equals closing balance; no negative balances")
    add("Depreciation does not exceed depreciable cost", dep_ok,
        "Accumulated depreciation per asset is within its cost")
    add("Revenue and COGS are non-negative", bool(np.all(revenue >= 0) and np.all(cogs >= 0)),
        "No negative revenue or cost of goods sold")
    add("Cash never negative", bool(np.all(ending_cash >= 0) and opening_cash >= 0),
        f"Lowest cash balance {min(opening_cash, ending_cash.min()):,.0f} KZT",
        warn_only=True)

    return ModelResult(
        assumptions=a,
        years=years,
        income_statement=income_statement,
        balance_sheet=balance_sheet,
        cash_flow=cash_flow,
        debt_schedule=debt_schedule,
        working_capital=working_capital,
        investment=investment,
        ratios=ratios,
        kpis=kpis,
        checks=pd.DataFrame(checks, columns=["Check", "Status", "Detail"]),
        warnings=warnings + validation.warnings,
    )