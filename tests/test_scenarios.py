import pytest

from modules.financial_model import build_model
from modules.scenario_analysis import (DEFAULT_SCENARIOS, ScenarioAdjustment, apply_adjustment,
                                       run_scenarios, scenario_comparison)


def test_three_default_scenarios_run(sample_assumptions):
    results = run_scenarios(sample_assumptions)
    assert list(results) == ["Optimistic", "Base", "Pessimistic"]


def test_base_scenario_matches_unadjusted_model(sample_assumptions):
    base = run_scenarios(sample_assumptions)["Base"]
    direct = build_model(sample_assumptions)
    assert base.kpis["total_revenue"] == pytest.approx(direct.kpis["total_revenue"])
    assert base.kpis["npv"] == pytest.approx(direct.kpis["npv"])


def test_revenue_ordering_optimistic_base_pessimistic(sample_assumptions):
    r = run_scenarios(sample_assumptions)
    assert r["Optimistic"].kpis["total_revenue"] > r["Base"].kpis["total_revenue"] > r["Pessimistic"].kpis["total_revenue"]


def test_adjustments_are_applied_explicitly(sample_assumptions):
    adj = ScenarioAdjustment("Custom", growth_delta=0.02, cogs_delta=0.01, opex_multiplier=1.1, capex_multiplier=2.0)
    b = apply_adjustment(sample_assumptions, adj)
    assert b.revenue_growth == pytest.approx(sample_assumptions.revenue_growth + 0.02)
    assert b.cogs_pct == pytest.approx(sample_assumptions.cogs_pct + 0.01)
    assert b.opex["Rent"] == pytest.approx(sample_assumptions.opex["Rent"] * 1.1)
    assert b.capex["Equipment"] == pytest.approx(sample_assumptions.capex["Equipment"] * 2.0)


def test_original_assumptions_not_mutated(sample_assumptions):
    before = sample_assumptions.revenue_growth
    apply_adjustment(sample_assumptions, DEFAULT_SCENARIOS[0])
    assert sample_assumptions.revenue_growth == before


def test_comparison_table_has_one_row_per_scenario(sample_assumptions):
    table = scenario_comparison(run_scenarios(sample_assumptions))
    assert list(table.index) == ["Optimistic", "Base", "Pessimistic"]
    assert "NPV" in table.columns and "IRR" in table.columns
