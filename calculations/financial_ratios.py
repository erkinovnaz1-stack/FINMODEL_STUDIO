"""Financial ratios for the forecast years."""
from __future__ import annotations

from typing import Sequence

import numpy as np
import pandas as pd

from calculations.formulas import safe_div


def compute_ratios(labels: Sequence[str], revenue, gross_profit, ebitda, net_income,
                   total_debt, total_equity) -> pd.DataFrame:
    """Margins, growth and leverage. Undefined ratios are NaN rather than invented values."""
    nan = np.nan
    growth = [nan] + [safe_div(revenue[i] - revenue[i - 1], revenue[i - 1], nan)
                      for i in range(1, len(revenue))]
    rows = {
        "Revenue growth": growth,
        "Gross margin": [safe_div(g, r, nan) for g, r in zip(gross_profit, revenue)],
        "EBITDA margin": [safe_div(e, r, nan) for e, r in zip(ebitda, revenue)],
        "Net profit margin": [safe_div(n, r, nan) for n, r in zip(net_income, revenue)],
        "Debt-to-equity": [safe_div(d, e, nan) for d, e in zip(total_debt, total_equity)],
    }
    return pd.DataFrame.from_dict(rows, orient="index", columns=list(labels))
