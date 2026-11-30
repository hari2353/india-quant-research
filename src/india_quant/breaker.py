"""Breaker: sealed holdout plus a doubled-cost, worst-market check.

An idea is tested on a sealed tail of history and judged on the worst market
days, not on its average performance. The purpose is to kill fragile strategies
before paper trading; nothing here promotes an idea or places an order.
"""

from __future__ import annotations

import math

import pandas as pd

from .models import PortfolioConfig


def seal_holdout(prices: pd.DataFrame, *, holdout_fraction: float = 0.25) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split chronologically so the tail can never leak into research."""
    if not 0 < holdout_fraction < 1:
        raise ValueError("holdout_fraction must be in (0, 1)")
    if prices.empty or "date" not in prices.columns:
        raise ValueError("prices must be non-empty and have a date column")
    ordered = prices.sort_values("date").reset_index(drop=True)
    cut = math.floor(len(ordered) * (1 - holdout_fraction))
    cut = min(max(cut, 1), len(ordered) - 1)
    return ordered.iloc[:cut].copy(), ordered.iloc[cut:].copy()


def breaker_verdict(
    equity: pd.Series,
    *,
    sealed_trade_count: int,
    holdout_fraction: float = 0.25,
    cost_multiplier: float = 2.0,
    worst_fraction: float = 0.2,
    cost_allowance: float = 0.05,
    drawdown_limit: float = 0.15,
) -> dict:
    """Return a pass/fail verdict over the sealed tail and worst market days."""
    if len(equity) < 20:
        raise ValueError("at least 20 equity observations are required")
    if sealed_trade_count < 0:
        raise ValueError("sealed_trade_count cannot be negative")
    if not 0 < holdout_fraction < 1 or not 0 < worst_fraction < 1:
        raise ValueError("fractions must be in (0, 1)")
    sealed_n = max(1, math.ceil(len(equity) * holdout_fraction))
    sealed = equity.iloc[-sealed_n:]
    returns = equity.pct_change().dropna()
    if returns.empty:
        raise ValueError("equity must vary to compute returns")
    worst_n = max(1, math.ceil(len(returns) * worst_fraction))
    worst = returns.nsmallest(worst_n)
    worst_return = float(worst.sum())
    running_peak = sealed.cummax()
    sealed_drawdown = float(((running_peak - sealed) / running_peak).max())
    cost_drag = sealed_trade_count * max(0.0, cost_multiplier - 1) * PortfolioConfig().cost_rate
    passed = worst_return >= 0 and sealed_drawdown <= drawdown_limit and cost_drag <= cost_allowance
    return {
        "passed": bool(passed),
        "sealed_days": len(sealed),
        "worst_window_return": round(worst_return, 6),
        "sealed_max_drawdown": round(sealed_drawdown, 6),
        "cost_drag": round(cost_drag, 6),
        "cost_allowance": cost_allowance,
        "drawdown_limit": drawdown_limit,
    }
