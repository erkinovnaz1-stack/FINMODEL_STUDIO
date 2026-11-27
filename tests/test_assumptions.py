from modules.assumptions import (KIND_CALCULATED, KIND_DEFAULT, KIND_NOT_SET, OPEX_CATEGORIES,
                                 STANDARD_CIT_RATE, build_assumptions_from_answers, default_assumptions,
                                 get_value, set_value, source_of)
from modules.validation import validate_assumptions


def test_monthly_sales_are_annualised_per_store(sample_answers):
    sample_answers["stores"] = 2
    a = build_assumptions_from_answers(sample_answers)
    assert a.revenue_y1 == 6_000_000 * 12 * 2
    assert source_of(a, "revenue_y1")["kind"] == KIND_CALCULATED


def test_product_level_inputs_used_when_monthly_sales_blank(sample_answers):
    sample_answers["monthly_sales_per_store"] = 0
    sample_answers.update({"n_products": 50, "avg_price": 2_000, "units_per_month": 100})
    a = build_assumptions_from_answers(sample_answers)
    assert a.revenue_y1 == 50 * 2_000 * 100 * 12


def test_logistics_not_double_counted_when_included_in_purchases(sample_answers):
    sample_answers.update({"purchases_annual": 40_000_000, "logistics_annual": 5_000_000,
                           "logistics_in_purchases": True})
    a = build_assumptions_from_answers(sample_answers)
    assert abs(a.cogs_pct - 40_000_000 / a.revenue_y1) < 1e-12


def test_logistics_added_once_when_separate(sample_answers):
    sample_answers.update({"purchases_annual": 40_000_000, "logistics_annual": 5_000_000,
                           "logistics_in_purchases": False})
    a = build_assumptions_from_answers(sample_answers)
    assert abs(a.cogs_pct - 45_000_000 / a.revenue_y1) < 1e-12


def test_monthly_opex_converted_to_annual(sample_answers):
    a = build_assumptions_from_answers(sample_answers)
    assert a.opex["Employee salaries"] == 900_000 * 12
    assert a.opex["Rent"] == 300_000 * 12
    assert set(a.opex) == set(OPEX_CATEGORIES)


def test_tax_defaults_to_standard_rate_with_source(sample_answers):
    a = build_assumptions_from_answers(sample_answers)
    assert a.tax_rate == STANDARD_CIT_RATE
    assert source_of(a, "tax_rate")["kind"] == KIND_DEFAULT


def test_unsure_tax_choice_is_flagged_for_confirmation(sample_answers):
    sample_answers["tax_choice"] = "Not sure"
    a = build_assumptions_from_answers(sample_answers)
    assert "confirm" in source_of(a, "tax_rate")["explanation"].lower()


def test_every_field_has_a_source(sample_assumptions):
    from modules.assumptions import FIELD_SPECS
    for spec in FIELD_SPECS:
        assert spec.path in sample_assumptions.sources


def test_zero_revenue_blocks_generation():
    a = default_assumptions("Shop", "Clothing", 2027)
    result = validate_assumptions(a)
    assert not result.is_valid
    assert any("revenue" in e.lower() for e in result.errors)
    assert source_of(a, "revenue_y1")["kind"] == KIND_NOT_SET


def test_valid_sample_has_no_errors(sample_assumptions):
    assert validate_assumptions(sample_assumptions).is_valid


def test_negative_opex_is_rejected(sample_assumptions):
    set_value(sample_assumptions, "opex.Rent", -1)
    assert not validate_assumptions(sample_assumptions).is_valid


def test_loan_without_term_is_rejected(sample_assumptions):
    sample_assumptions.loan = 1_000_000
    sample_assumptions.loan_term = 0
    assert not validate_assumptions(sample_assumptions).is_valid


def test_field_path_get_and_set(sample_assumptions):
    set_value(sample_assumptions, "additional_capex.2", 123.0)
    assert get_value(sample_assumptions, "additional_capex.2") == 123.0
    assert get_value(sample_assumptions, "opex.Rent") == 300_000 * 12
