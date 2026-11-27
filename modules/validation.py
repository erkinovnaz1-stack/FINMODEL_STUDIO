"""Input validation. Errors block model generation; warnings are shown but do not block."""
from __future__ import annotations

from dataclasses import dataclass, field

from modules.assumptions import Assumptions, CAPEX_CATEGORIES, OPEX_CATEGORIES


@dataclass
class ValidationResult:
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors


def validate_assumptions(a: Assumptions) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []

    if a.projection_years != 5:
        errors.append("This version projects exactly five years.")
    if a.revenue_y1 <= 0:
        errors.append("Annual revenue must be greater than zero. Enter your expected sales.")
    if not 0 <= a.cogs_pct < 1:
        errors.append("Cost of goods sold must be at least 0% and below 100% of revenue.")
    elif a.cogs_pct > 0.9:
        warnings.append("Cost of goods sold above 90% of revenue leaves a gross margin below 10%. Check this value.")
    if a.revenue_growth <= -1:
        errors.append("Revenue growth cannot be -100% or lower.")
    elif abs(a.revenue_growth) > 0.5:
        warnings.append("Revenue growth above 50% or below -50% a year is unusual. Check this assumption.")
    for cat in OPEX_CATEGORIES:
        if a.opex[cat] < 0:
            errors.append(f"{cat} cannot be negative.")
    if a.opex_inflation <= -1:
        errors.append("Cost inflation must be greater than -100%.")
    for cat in CAPEX_CATEGORIES:
        if a.capex[cat] < 0:
            errors.append(f"{cat} purchase cannot be negative.")
        if a.capex[cat] > 0 and a.useful_life[cat] < 1:
            errors.append(f"{cat} needs a useful life of at least 1 year.")
    if any(v < 0 for v in a.additional_capex):
        errors.append("Additional investment cannot be negative.")
    if any(v > 0 for v in a.additional_capex) and a.additional_capex_life < 1:
        errors.append("Additional investment needs a useful life of at least 1 year.")
    if a.equity < 0 or a.loan < 0:
        errors.append("Equity and loan amounts cannot be negative.")
    if a.loan > 0:
        if a.loan_term < 1:
            errors.append("A loan needs a term of at least 1 year.")
        if a.loan_rate < 0:
            errors.append("Loan interest rate cannot be negative.")
    if not 0 <= a.tax_rate < 1:
        errors.append("Tax rate must be between 0% and 100%.")
    if not 0 <= a.dividend_payout <= 1:
        errors.append("Dividend payout must be between 0% and 100%.")
    if a.discount_rate <= -1:
        errors.append("Discount rate must be greater than -100%.")
    for label, value in (("Inventory days", a.inventory_days), ("Receivable days", a.ar_days),
                         ("Payable days", a.ap_days)):
        if value < 0:
            errors.append(f"{label} cannot be negative.")

    # Funding check: does equity plus loan cover start-up investment and opening inventory?
    if not errors:
        capex_total = sum(a.capex.values())
        opening_inventory = a.revenue_y1 * a.cogs_pct * a.inventory_days / 365
        opening_cash = a.equity + a.loan - capex_total - opening_inventory
        if opening_cash < 0:
            warnings.append(
                f"Equity and loan do not cover start-up investment and opening inventory. "
                f"Opening cash would be {-opening_cash:,.0f} KZT short.")

    return ValidationResult(errors=errors, warnings=warnings)
