"""Deterministic critic autopsies.

A critic reads backtest trades, names the trades that lost money, and proposes
one bounded rule change. There is no language model and no auto-promotion: the
caller decides whether to adopt the rewrite. After a small number of rewrites
the idea is declared dead so a bad thesis cannot be polished forever.
"""

from __future__ import annotations

import pandas as pd


def _implicated_rule(rules: dict[str, float]) -> str | None:
    """Choose the sizing/stop rule that explains losing trades."""
    for key in rules:
        if "size" in key.lower():
            return key
    for key in rules:
        if "stop" in key.lower() or "loss" in key.lower():
            return key
    return next(iter(rules), None)


def autopsy(trades: pd.DataFrame, rules: dict[str, float]) -> dict:
    """Pair buys and sells per symbol; report losing round trips."""
    required = {"symbol", "shares", "price"}
    if not required.issubset(trades.columns):
        raise ValueError(f"trades must have columns {sorted(required)}")
    losses: dict[str, float] = {}
    open_buys: dict[str, list[tuple[float, float]]] = {}
    count = 0
    for row in trades.itertuples(index=False):
        symbol = str(row.symbol)
        shares = float(row.shares)
        price = float(row.price)
        if shares > 0:
            open_buys.setdefault(symbol, []).append((shares, price))
        elif shares < 0:
            remaining = -shares
            while remaining > 0 and open_buys.get(symbol):
                bought_shares, buy_price = open_buys[symbol][0]
                matched = min(remaining, bought_shares)
                loss = (buy_price - price) * matched
                if loss > 0:
                    losses[symbol] = losses.get(symbol, 0.0) + loss
                    count += 1
                remaining -= matched
                open_buys[symbol][0] = (bought_shares - matched, buy_price)
                if open_buys[symbol][0][0] <= 1e-12:
                    open_buys[symbol].pop(0)
    worst_symbol = max(losses, key=losses.get) if losses else None
    return {
        "losing_trade_count": count,
        "loss_by_symbol": losses,
        "worst_symbol": worst_symbol,
        "worst_rule": _implicated_rule(rules),
    }


def bounded_rewrite(
    rules: dict[str, float], findings: dict, *, attempt: int, max_rewrites: int = 3
) -> dict:
    """Halve the implicated rule, or kill the idea once the budget is spent."""
    if not rules:
        raise ValueError("rules must be non-empty")
    if attempt < 1 or max_rewrites < 1:
        raise ValueError("attempt and max_rewrites must be positive")
    rule = findings.get("worst_rule")
    if rule not in rules:
        raise ValueError("worst_rule is not present in rules")
    clean = dict(rules)
    if attempt >= max_rewrites:
        return {"status": "dead", "rules": clean, "attempt": attempt, "rewritten_rule": None}
    clean[rule] = clean[rule] * 0.5
    return {
        "status": "rewritten",
        "rules": clean,
        "attempt": attempt,
        "rewritten_rule": rule,
    }
