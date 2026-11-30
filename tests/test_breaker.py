import pandas as pd
import pytest

from india_quant.breaker import breaker_verdict, seal_holdout


def _equity(values):
    idx = pd.date_range("2024-01-01", periods=len(values), freq="D")
    return pd.Series(values, index=idx, name="equity")


def test_seal_holdout_keeps_chronological_boundary():
    idx = pd.date_range("2024-01-01", periods=100, freq="D")
    prices = pd.DataFrame({"date": idx, "symbol": "NIFTYBEES.NS", "open": range(100)})
    train, sealed = seal_holdout(prices, holdout_fraction=0.25)
    assert len(sealed) == 25
    assert train["date"].max() < sealed["date"].min()
    assert set(train["date"]).isdisjoint(set(sealed["date"]))


def test_breaker_passes_steady_equity():
    equity = _equity([100 + i for i in range(40)])
    verdict = breaker_verdict(equity, sealed_trade_count=2)
    assert verdict["passed"] is True
    assert verdict["sealed_days"] == 10


def test_breaker_fails_worst_market_losses():
    values = [100 + i for i in range(30)] + [130 - 4 * i for i in range(10)]
    verdict = breaker_verdict(_equity(values), sealed_trade_count=8, cost_multiplier=2.0)
    assert verdict["passed"] is False
    assert verdict["worst_window_return"] < 0
    assert verdict["sealed_max_drawdown"] > 0


def test_breaker_fails_when_sealed_trade_costs_exceed_allowance():
    equity = _equity([100 + i for i in range(40)])
    tight = breaker_verdict(equity, sealed_trade_count=10, cost_multiplier=2.0, cost_allowance=0.01)
    assert tight["cost_drag"] > tight["cost_allowance"]
    assert tight["passed"] is False


def test_breaker_refuses_tiny_history():
    with pytest.raises(ValueError):
        breaker_verdict(_equity([100, 101, 102]), sealed_trade_count=0)
