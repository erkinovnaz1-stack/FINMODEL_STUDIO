import pytest

from calculations.formulas import (discounted_payback_period, irr, npv, payback_period,
                                   profitability_index)
from modules.investment_appraisal import appraise_project


def test_npv_known_value():
    # -100 today, 110 in one year at 10%: NPV is exactly zero.
    assert npv(0.10, [-100, 110]) == pytest.approx(0.0)


def test_npv_first_flow_not_discounted():
    assert npv(0.5, [-100]) == pytest.approx(-100)


def test_irr_known_value():
    assert irr([-100, 110]) == pytest.approx(0.10, abs=1e-6)


def test_irr_multi_year():
    flows = [-1000, 300, 400, 500]
    rate = irr(flows)
    assert npv(rate, flows) == pytest.approx(0.0, abs=1e-4)


def test_irr_none_when_no_sign_change():
    assert irr([100, 50, 20]) is None
    assert irr([-100, -50, -20]) is None


def test_payback_interpolated():
    assert payback_period([-100, 50, 50, 50]) == pytest.approx(2.0)
    assert payback_period([-100, 40, 40, 40]) == pytest.approx(2.5)


def test_payback_none_when_not_recovered():
    assert payback_period([-100, 10, 10]) is None


def test_discounted_payback_longer_than_simple():
    cfs = [-100, 60, 60, 60]
    assert discounted_payback_period(cfs, 0.10) > payback_period(cfs)


def test_profitability_index():
    assert profitability_index(0.10, [-100, 110]) == pytest.approx(1.0)


def test_appraisal_reports_npv_irr_and_payback():
    r = appraise_project(100, [40, 40, 40, 40], 0.10, [10, 10, 10, 10])
    assert r["npv"] == pytest.approx(npv(0.10, [-100, 40, 40, 40, 40]))
    assert r["irr"] is not None
    assert r["payback_years"] == pytest.approx(2.5)
    assert r["roi"] == pytest.approx(40 / 100)


def test_appraisal_without_investment_is_not_meaningful():
    r = appraise_project(0, [10, 10], 0.10, [5, 5])
    assert r["npv"] is None and r["irr"] is None and r["payback_years"] is None
    assert r["notes"]


def test_irr_unavailable_note_when_flows_never_turn_positive():
    r = appraise_project(100, [-10, -10, -10, -10], 0.10, [-5, -5, -5, -5])
    assert r["irr"] is None
    assert any("IRR cannot be calculated" in n for n in r["notes"])
