"""Straight-line depreciation for fixed assets."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np


@dataclass(frozen=True)
class DepreciableAsset:
    name: str
    purchase_year: int   # 0 = already owned at the start; 1..N = bought during forecast year N
    cost: float
    useful_life: int


def straight_line_charge(asset: DepreciableAsset, year: int) -> float:
    """Charge for forecast year `year` (1-based). Depreciation starts the year after purchase."""
    if asset.useful_life <= 0:
        raise ValueError(f"Useful life of '{asset.name}' must be at least 1 year.")
    if asset.purchase_year + 1 <= year <= asset.purchase_year + asset.useful_life:
        return asset.cost / asset.useful_life
    return 0.0


def depreciation_schedule(assets: Sequence[DepreciableAsset], periods: int) -> np.ndarray:
    """Total depreciation charge per forecast year."""
    charge = np.zeros(periods, dtype=float)
    for asset in assets:
        if asset.cost < 0:
            raise ValueError(f"Cost of '{asset.name}' cannot be negative.")
        for year in range(1, periods + 1):
            charge[year - 1] += straight_line_charge(asset, year)
    return charge


def check_no_over_depreciation(assets: Sequence[DepreciableAsset], periods: int,
                               tolerance: float = 1e-6) -> bool:
    """True when no asset's accumulated depreciation exceeds its cost."""
    for asset in assets:
        accumulated = sum(straight_line_charge(asset, y) for y in range(1, periods + 1))
        if accumulated > asset.cost + tolerance:
            return False
    return True
