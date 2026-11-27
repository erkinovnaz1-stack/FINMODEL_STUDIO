"""Shared fixtures. Puts the project root on sys.path so tests import the modules directly."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest

from modules.assumptions import build_assumptions_from_answers


def profitable_answers() -> dict:
    """A plausible grocery store with positive margins, used as the reference case in tests."""
    return {
        "company_name": "Test Grocery",
        "business_type": "Grocery",
        "first_forecast_year": 2027,
        "monthly_sales_per_store": 6_000_000,
        "stores": 1,
        "growth_choice": "Moderate growth",
        "purchases_annual": 42_000_000,          # COGS = 42m / 72m = 58.3%
        "logistics_in_purchases": True,
        "opex_monthly": {"Employee salaries": 900_000, "Rent": 300_000, "Utilities": 100_000,
                         "Marketing": 50_000, "Transportation": 50_000, "Administrative": 40_000,
                         "Other operating": 30_000},
        "capex": {"Equipment": 15_000_000, "Renovation": 8_000_000, "Vehicles": 0},
        "equity": 20_000_000,
        "loan": 10_000_000,
        "loan_rate_pct": 16,
        "loan_term": 5,
        "tax_choice": "Standard corporate income tax",
    }


@pytest.fixture
def sample_answers() -> dict:
    return profitable_answers()


@pytest.fixture
def sample_assumptions():
    return build_assumptions_from_answers(profitable_answers())
