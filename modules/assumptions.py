"""Assumption model, field registry, and translation of Basic-mode answers into assumptions.

Every value carries a source record (kind, source, explanation) so the review page and the
Excel workbook can show where it came from."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

PROJECTION_YEARS = 5
OPEX_CATEGORIES = ["Employee salaries", "Rent", "Utilities", "Marketing",
                   "Transportation", "Administrative", "Other operating"]
CAPEX_CATEGORIES = ["Equipment", "Renovation", "Vehicles"]
BUSINESS_TYPES = ["Grocery", "Clothing", "Electronics", "General merchandise"]
GROWTH_OPTIONS = {
    "Declining sales": -0.05,
    "Stable sales": 0.0,
    "Moderate growth": 0.08,
    "Significant growth": 0.20,
    "Not sure (base case)": 0.04,
}
# Standard corporate income tax rate in Kazakhstan. Confirm with an accountant.
# Special and simplified tax regimes are NOT modelled in this version.
STANDARD_CIT_RATE = 0.20
DEFAULT_INFLATION = 0.07        # illustrative
DEFAULT_LOAN_RATE = 0.16        # illustrative
DEFAULT_DISCOUNT_RATE = 0.15    # illustrative

KIND_ENTERED = "Entered manually"
KIND_CALCULATED = "Calculated from your answers"
KIND_SCENARIO = "Illustrative scenario"
KIND_DEFAULT = "System default, please confirm"
KIND_NOT_SET = "Not set, please enter"

CATEGORY_ORDER = ["Revenue", "Cost of goods sold", "Operating expenses", "Working capital",
                  "Investment", "Investment appraisal", "Financing", "Tax"]


@dataclass
class Assumptions:
    company_name: str = "My Company"
    business_type: str = "Grocery"
    country: str = "Kazakhstan"
    currency: str = "KZT"
    first_forecast_year: int = 2027
    projection_years: int = PROJECTION_YEARS
    mode: str = "Basic"
    # Revenue and COGS
    revenue_y1: float = 0.0
    revenue_growth: float = 0.0
    cogs_pct: float = 0.0
    # Operating expenses: annual amounts in the first forecast year
    opex: dict = field(default_factory=lambda: {c: 0.0 for c in OPEX_CATEGORIES})
    opex_inflation: float = DEFAULT_INFLATION
    # Working capital
    inventory_days: float = 45.0
    ar_days: float = 5.0
    ap_days: float = 30.0
    # Investment
    capex: dict = field(default_factory=lambda: {c: 0.0 for c in CAPEX_CATEGORIES})
    useful_life: dict = field(default_factory=lambda: {c: 5 for c in CAPEX_CATEGORIES})
    additional_capex: list = field(default_factory=lambda: [0.0] * PROJECTION_YEARS)
    additional_capex_life: int = 5
    discount_rate: float = DEFAULT_DISCOUNT_RATE
    # Financing
    equity: float = 0.0
    loan: float = 0.0
    loan_rate: float = DEFAULT_LOAN_RATE
    loan_term: int = 5
    dividend_payout: float = 0.0
    # Tax
    tax_rate: float = STANDARD_CIT_RATE
    # Source records keyed by field path
    sources: dict = field(default_factory=dict)


@dataclass(frozen=True)
class FieldSpec:
    path: str
    label: str
    category: str
    unit: str        # "kzt" | "pct" | "days" | "years"
    advanced: bool   # advanced fields are collapsed in Basic mode
    help: str


OPEX_HELP = {
    "Employee salaries": "Total gross salaries and payroll for all staff in the first forecast year.",
    "Rent": "Annual rent for the premises, including service charges you pay.",
    "Utilities": "Electricity, water, heating and internet for the year.",
    "Marketing": "Advertising, promotions, signage and social media spend.",
    "Transportation": "Delivery and vehicle running costs (fuel, repairs) excluding depreciation.",
    "Administrative": "Accounting, licences, bank fees, office supplies and similar costs.",
    "Other operating": "Any other recurring operating cost not listed above.",
}

FIELD_SPECS: list[FieldSpec] = [
    FieldSpec("revenue_y1", "Annual revenue, first forecast year", "Revenue", "kzt", False,
              "Total sales expected in the first forecast year, in KZT."),
    FieldSpec("revenue_growth", "Annual revenue growth (from year 2)", "Revenue", "pct", False,
              "Applied each year after the first forecast year. Negative values mean declining sales."),
    FieldSpec("cogs_pct", "Cost of goods sold, % of revenue", "Cost of goods sold", "pct", False,
              "Purchase cost of products sold, including delivery costs not already in purchase prices."),
    *[FieldSpec(f"opex.{c}", f"{c} (annual, first year)", "Operating expenses", "kzt", False, OPEX_HELP[c])
      for c in OPEX_CATEGORIES],
    FieldSpec("opex_inflation", "Annual cost inflation (from year 2)", "Operating expenses", "pct", True,
              "Operating costs rise by this rate each year after the first. Illustrative; check current inflation forecasts."),
    FieldSpec("inventory_days", "Inventory days (on COGS)", "Working capital", "days", False,
              "Average days of stock held. Determines cash tied up in inventory."),
    FieldSpec("ar_days", "Receivable days (on revenue)", "Working capital", "days", True,
              "Average days customers take to pay. Retail is usually close to zero because most sales are paid immediately."),
    FieldSpec("ap_days", "Payable days (on COGS)", "Working capital", "days", True,
              "Average days you take to pay suppliers."),
    FieldSpec("capex.Equipment", "Equipment purchases (KZT, at start)", "Investment", "kzt", False,
              "Cost of equipment bought before the first forecast year."),
    FieldSpec("capex.Renovation", "Premises renovation (KZT, at start)", "Investment", "kzt", False,
              "Cost of fit-out and renovation bought before the first forecast year."),
    FieldSpec("capex.Vehicles", "Vehicles (KZT, at start)", "Investment", "kzt", False,
              "Cost of vehicles bought before the first forecast year."),
    FieldSpec("useful_life.Equipment", "Useful life: equipment (years)", "Investment", "years", True,
              "Years over which equipment cost is depreciated, straight line."),
    FieldSpec("useful_life.Renovation", "Useful life: renovation (years)", "Investment", "years", True,
              "Years over which renovation cost is depreciated, straight line."),
    FieldSpec("useful_life.Vehicles", "Useful life: vehicles (years)", "Investment", "years", True,
              "Years over which vehicle cost is depreciated, straight line."),
    *[FieldSpec(f"additional_capex.{i}", f"Additional investment in year {i + 1} (KZT)", "Investment", "kzt", True,
                "Fixed assets bought during the forecast. Depreciation starts the following year.")
      for i in range(PROJECTION_YEARS)],
    FieldSpec("additional_capex_life", "Useful life of additional investment (years)", "Investment", "years", True,
              "Straight-line life applied to additional investments."),
    FieldSpec("discount_rate", "Discount rate for NPV", "Investment appraisal", "pct", False,
              "Required annual return used to discount project cash flows. Illustrative; set to your cost of capital."),
    FieldSpec("equity", "Owner's equity invested (KZT)", "Financing", "kzt", False,
              "Cash you put into the business at the start. Enter 0 if none."),
    FieldSpec("loan", "Bank loan received at start (KZT)", "Financing", "kzt", False,
              "Borrowing received at the start. Enter 0 if none."),
    FieldSpec("loan_rate", "Loan interest rate (annual)", "Financing", "pct", False,
              "Interest on the opening loan balance each year. Illustrative; confirm with your bank."),
    FieldSpec("loan_term", "Loan term (years)", "Financing", "years", False,
              "Loan repaid in equal annual principal instalments over this term."),
    FieldSpec("dividend_payout", "Dividend payout ratio", "Financing", "pct", True,
              "Share of positive net income paid out as dividends each year."),
    FieldSpec("tax_rate", "Corporate income tax rate", "Tax", "pct", False,
              "Standard Kazakhstan corporate income tax rate (20%). Confirm with an accountant. Special or simplified regimes are not modelled."),
]


def get_value(a: Assumptions, path: str) -> Any:
    head, _, key = path.partition(".")
    container = getattr(a, head)
    if not key:
        return container
    if isinstance(container, list):
        return container[int(key)]
    return container[key]


def set_value(a: Assumptions, path: str, value: Any) -> None:
    head, _, key = path.partition(".")
    if not key:
        setattr(a, head, value)
        return
    container = getattr(a, head)
    if isinstance(container, list):
        container[int(key)] = value
    else:
        container[key] = value


def set_source(a: Assumptions, path: str, kind: str, source: str, explanation: str = "") -> None:
    a.sources[path] = {"kind": kind, "source": source, "explanation": explanation}


def source_of(a: Assumptions, path: str) -> dict:
    return a.sources.get(path, {"kind": KIND_DEFAULT, "source": "System default", "explanation": ""})


def ensure_sources(a: Assumptions) -> None:
    """Attach a source record to every field that does not have one yet."""
    for spec in FIELD_SPECS:
        if spec.path in a.sources:
            continue
        value = get_value(a, spec.path)
        if spec.unit == "kzt" and not value:
            set_source(a, spec.path, KIND_NOT_SET, "No value yet", spec.help)
        else:
            set_source(a, spec.path, KIND_DEFAULT, "System default", spec.help)


def _num(ans: dict, key: str, default: float = 0.0) -> float:
    value = ans.get(key)
    if value is None or value == "":
        return default
    return float(value)


def build_assumptions_from_answers(ans: dict[str, Any]) -> Assumptions:
    """Translate Basic-mode questionnaire answers into a complete Assumptions object."""
    a = Assumptions(
        company_name=(ans.get("company_name") or "").strip() or "My Company",
        business_type=ans.get("business_type", BUSINESS_TYPES[0]),
        first_forecast_year=int(ans.get("first_forecast_year", 2027)),
        mode="Basic",
    )

    # Revenue: monthly sales per store take precedence; otherwise product-level inputs.
    stores = max(1, int(ans.get("stores") or 1))
    monthly_per_store = _num(ans, "monthly_sales_per_store")
    if monthly_per_store > 0:
        monthly = monthly_per_store
        rev_source = "Your average monthly sales"
    else:
        monthly = _num(ans, "n_products") * _num(ans, "avg_price") * _num(ans, "units_per_month")
        rev_source = "Products × average price × units sold per month"
    a.revenue_y1 = monthly * 12 * stores
    seasonality_note = (" Seasonal patterns are not modelled in this version; annual totals are used."
                        if ans.get("has_seasonality") else "")
    set_source(a, "revenue_y1", KIND_CALCULATED, rev_source,
               f"Monthly amount × 12 × {stores} store(s).{seasonality_note}")

    a.revenue_growth = GROWTH_OPTIONS[ans.get("growth_choice", "Stable sales")]
    set_source(a, "revenue_growth", KIND_SCENARIO, f"Scenario selected: {ans.get('growth_choice')}",
               "Illustrative growth rate from your choice. It is not a statistically validated market forecast.")

    # COGS: purchase amount preferred. Logistics are added only if not already in purchase prices.
    purchases = _num(ans, "purchases_annual")
    logistics = _num(ans, "logistics_annual")
    if purchases > 0:
        total_cogs = purchases if ans.get("logistics_in_purchases") else purchases + logistics
        a.cogs_pct = total_cogs / a.revenue_y1 if a.revenue_y1 > 0 else 0.0
        note = ("Logistics already included in purchase prices, so not added again."
                if ans.get("logistics_in_purchases") else "Separate logistics costs added once.")
        set_source(a, "cogs_pct", KIND_CALCULATED, "Annual purchase cost ÷ annual revenue", note)
    else:
        a.cogs_pct = _num(ans, "cogs_pct_input") / 100
        set_source(a, "cogs_pct", KIND_ENTERED, "You entered COGS as % of sales",
                   "Your percentage is treated as including any delivery costs.")

    # Operating expenses: monthly amounts × 12.
    monthly_opex = ans.get("opex_monthly", {})
    for cat in OPEX_CATEGORIES:
        a.opex[cat] = _num(monthly_opex, cat) * 12
        set_source(a, f"opex.{cat}", KIND_CALCULATED, "Monthly amount × 12", OPEX_HELP[cat])

    # Investment at start
    capex_answers = ans.get("capex", {})
    for cat in CAPEX_CATEGORIES:
        a.capex[cat] = _num(capex_answers, cat)
        set_source(a, f"capex.{cat}", KIND_ENTERED, "You entered this amount", "")

    # Financing
    a.equity = _num(ans, "equity")
    a.loan = _num(ans, "loan")
    a.loan_rate = _num(ans, "loan_rate_pct", DEFAULT_LOAN_RATE * 100) / 100
    a.loan_term = int(_num(ans, "loan_term", 5))
    set_source(a, "equity", KIND_ENTERED, "You entered this amount", "")
    set_source(a, "loan", KIND_ENTERED, "You entered this amount", "")
    set_source(a, "loan_rate", KIND_ENTERED if a.loan > 0 else KIND_DEFAULT,
               "You entered this rate" if a.loan > 0 else "System default (no loan entered)",
               "Interest on the opening loan balance. Confirm with your bank.")
    set_source(a, "loan_term", KIND_ENTERED, "You entered this term", "")

    # Tax
    choice = ans.get("tax_choice", "Standard corporate income tax")
    if choice == "Custom rate":
        a.tax_rate = _num(ans, "tax_custom_pct", STANDARD_CIT_RATE * 100) / 100
        set_source(a, "tax_rate", KIND_ENTERED, "You entered a custom rate",
                   "Confirm the rate and calculation method with an accountant.")
    elif choice == "Not sure":
        a.tax_rate = STANDARD_CIT_RATE
        set_source(a, "tax_rate", KIND_DEFAULT, "Placeholder: standard corporate income tax rate (20%)",
                   "You were unsure of your tax regime. Confirm with an accountant before relying on this result.")
    else:
        a.tax_rate = STANDARD_CIT_RATE
        set_source(a, "tax_rate", KIND_DEFAULT, "Standard corporate income tax rate (20%)",
                   "Confirm with an accountant. Special or simplified regimes are not modelled.")

    a.opex_inflation = DEFAULT_INFLATION
    a.discount_rate = DEFAULT_DISCOUNT_RATE
    ensure_sources(a)
    return a


def default_assumptions(company_name: str, business_type: str, first_forecast_year: int) -> Assumptions:
    """Advanced-mode starting point: basics filled, every parameter ready for direct entry."""
    a = Assumptions(
        company_name=(company_name or "").strip() or "My Company",
        business_type=business_type,
        first_forecast_year=int(first_forecast_year),
        mode="Advanced",
    )
    ensure_sources(a)
    for path in ("revenue_y1", "cogs_pct", "revenue_growth"):
        spec = next(s for s in FIELD_SPECS if s.path == path)
        set_source(a, path, KIND_NOT_SET, "Enter a value", spec.help)
    return a
