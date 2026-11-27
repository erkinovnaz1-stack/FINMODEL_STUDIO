"""Deterministic financial formulas. Pure functions only: no I/O, no AI."""
from __future__ import annotations

from typing import Optional, Sequence

import numpy as np


def safe_div(numerator: float, denominator: float, default: Optional[float] = 0.0):
    """Divide, returning `default` instead of raising on a zero denominator."""
    if denominator == 0:
        return default
    return numerator / denominator


def growth_path(base: float, rate: float, periods: int) -> np.ndarray:
    """Base value in period 1 compounded at `rate` for each later period."""
    return np.array([base * (1 + rate) ** i for i in range(periods)], dtype=float)


def npv(rate: float, cashflows: Sequence[float]) -> float:
    """Net present value. cashflows[0] occurs at t = 0 and is not discounted."""
    if rate <= -1:
        raise ValueError("Discount rate must be greater than -100%.")
    return float(sum(cf / (1 + rate) ** t for t, cf in enumerate(cashflows)))


def irr(cashflows: Sequence[float], lower: float = -0.99, upper: float = 10.0,
        tol: float = 1e-8, max_iter: int = 500) -> Optional[float]:
    """Internal rate of return by bisection. Returns None when no root is bracketed,
    which happens when the cash flows never change sign."""
    cfs = [float(c) for c in cashflows]
    if not (any(c > 0 for c in cfs) and any(c < 0 for c in cfs)):
        return None
    lo, hi = lower, upper
    f_lo, f_hi = npv(lo, cfs), npv(hi, cfs)
    if f_lo * f_hi > 0:
        return None
    mid = (lo + hi) / 2
    for _ in range(max_iter):
        mid = (lo + hi) / 2
        f_mid = npv(mid, cfs)
        if abs(f_mid) < tol or (hi - lo) / 2 < tol:
            return mid
        if f_lo * f_mid < 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return mid


def payback_period(cashflows: Sequence[float]) -> Optional[float]:
    """Years until cumulative cash flow turns non-negative, interpolated within the year.
    Returns None if the investment is never recovered within the horizon."""
    cfs = [float(c) for c in cashflows]
    if cfs[0] >= 0:
        return 0.0
    cumulative = cfs[0]
    for t in range(1, len(cfs)):
        previous = cumulative
        cumulative += cfs[t]
        if previous < 0 <= cumulative and cfs[t] > 0:
            return (t - 1) + (-previous) / cfs[t]
    return None


def discounted_payback_period(cashflows: Sequence[float], rate: float) -> Optional[float]:
    """Payback period computed on present values."""
    return payback_period([cf / (1 + rate) ** t for t, cf in enumerate(cashflows)])


def profitability_index(rate: float, cashflows: Sequence[float]) -> Optional[float]:
    """Present value of future inflows divided by the initial investment."""
    if cashflows[0] >= 0:
        return None
    pv_inflows = sum(cf / (1 + rate) ** t for t, cf in enumerate(cashflows) if t > 0)
    return float(pv_inflows / -cashflows[0])
