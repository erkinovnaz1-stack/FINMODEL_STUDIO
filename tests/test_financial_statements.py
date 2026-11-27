import numpy as np
import pytest

from modules.assumptions import build_assumptions_from_answers
from modules.financial_model import ModelBuildError, build_model


@pytest.fixture
def model(sample_assumptions):
    return build_model(sample_assumptions)


def test_balance_sheet_balances_every_year(model):
    bs = model.balance_sheet
    diff = bs.loc["Total assets"].values - bs.loc["Total liabilities and equity"].values
    assert np.all(np.abs(diff) < 0.5)


def test_ending_cash_reconciles_to_balance_sheet(model):
    assert np.allclose(model.cash_flow.loc["Ending cash"].values,
                       model.balance_sheet.loc["Cash"].values[1:])


def test_net_change_is_sum_of_sections(model):
    cf = model.cash_flow
    total = cf.loc["Cash flow from operating activities"] + cf.loc["Cash flow from investing activities"] \
        + cf.loc["Cash flow from financing activities"]
    assert np.allclose(total.values, cf.loc["Net change in cash"].values)


def test_revenue_growth_compounds(model):
    rev = model.income_statement.loc["Revenue"].values
    assert np.allclose(rev[1:] / rev[:-1], 1.08)


def test_cogs_and_gross_profit_consistent(model):
    is_ = model.income_statement
    assert np.allclose(is_.loc["Gross profit"].values,
                       is_.loc["Revenue"].values + is_.loc["Cost of goods sold"].values)


def test_depreciation_straight_line_from_year_one(model):
    # Equipment 15m over 5 years = 3m; renovation 8m over 5 years = 1.6m; both start in year 1.
    dep = model.income_statement.loc["Depreciation and amortisation"].values
    assert np.allclose(dep, -(3_000_000 + 1_600_000))


def test_loan_fully_repaid_over_term(model):
    debt = model.debt_schedule
    assert np.allclose(debt.loc["Closing balance"].values, [8e6, 6e6, 4e6, 2e6, 0])
    assert model.kpis["total_debt_end"] == pytest.approx(0)


def test_retained_earnings_equal_net_income_when_no_dividends(model):
    re = model.balance_sheet.loc["Retained earnings"].values[-1]
    assert re == pytest.approx(model.income_statement.loc["Net income"].sum())


def test_tax_zero_on_losses_and_not_negative(sample_assumptions):
    sample_assumptions.revenue_y1 = 3_000_000   # forces a loss
    m = build_model(sample_assumptions)
    tax = m.income_statement.loc["Income tax"].values
    ebt = m.income_statement.loc["Profit before tax (EBT)"].values
    assert np.all(tax <= 1e-9)
    assert np.all(ebt < 0)
    assert np.allclose(m.income_statement.loc["Net income"].values, ebt)


def test_tax_applied_on_positive_profit(model):
    ebt = model.income_statement.loc["Profit before tax (EBT)"].values
    tax = -model.income_statement.loc["Income tax"].values
    assert np.allclose(tax, np.maximum(ebt, 0) * 0.20)


def test_additional_investment_flows_into_cash_and_depreciation(sample_assumptions):
    sample_assumptions.additional_capex[1] = 1_000_000   # bought in forecast year 2
    m = build_model(sample_assumptions)
    capex = m.cash_flow.loc["Capital expenditure"].values
    assert capex[1] == pytest.approx(-1_000_000)
    base = build_model(build_assumptions_from_answers(_answers_without_addition()))
    extra_dep = (m.income_statement.loc["Depreciation and amortisation"].values
                 - base.income_statement.loc["Depreciation and amortisation"].values)
    # Depreciation starts the year after purchase (year 3) and runs 5 years.
    assert np.allclose(extra_dep, [0, 0, -200_000, -200_000, -200_000])


def test_depreciation_never_exceeds_cost(model):
    from modules.depreciation import DepreciableAsset, check_no_over_depreciation
    assets = [DepreciableAsset("eq", 0, 15e6, 5), DepreciableAsset("ren", 0, 8e6, 5)]
    assert check_no_over_depreciation(assets, 5)


def test_all_integrity_checks_pass(model):
    assert model.integrity_passed
    assert set(model.checks["Status"]) <= {"PASS", "WARNING"}


def test_invalid_assumptions_raise_clear_error(sample_assumptions):
    sample_assumptions.revenue_y1 = 0
    with pytest.raises(ModelBuildError) as exc:
        build_model(sample_assumptions)
    assert any("revenue" in m.lower() for m in exc.value.messages)


def test_engine_is_deterministic(sample_assumptions):
    a1 = build_model(sample_assumptions).income_statement.values
    a2 = build_model(sample_assumptions).income_statement.values
    assert np.array_equal(a1, a2)


def _answers_without_addition():
    from conftest import profitable_answers
    return profitable_answers()
