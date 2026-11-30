import pandas as pd
import pytest

from india_quant.critic import autopsy, bounded_rewrite


def _trades(rows):
    return pd.DataFrame(rows, columns=["date", "symbol", "shares", "price", "notional", "fee"])


def test_autopsy_finds_losing_trades_and_worst_rule():
    trades = _trades([
        ("2024-01-01", "A", 1, 100, 100, 1),
        ("2024-01-02", "A", -1, 90, -90, 1),
        ("2024-01-03", "B", 1, 50, 50, 1),
    ])
    result = autopsy(trades, {"position_size": 0.5, "stop_loss": 0.1})
    assert result["losing_trade_count"] == 1
    assert result["worst_symbol"] == "A"
    assert result["worst_rule"] == "position_size"


def test_bounded_rewrite_changes_only_worst_rule():
    rules = {"position_size": 0.5, "stop_loss": 0.1, "max_assets": 2}
    result = bounded_rewrite(rules, {"worst_rule": "position_size"}, attempt=1, max_rewrites=3)
    assert result["status"] == "rewritten"
    assert result["rules"]["position_size"] < 0.5
    assert result["rules"]["stop_loss"] == 0.1
    assert result["rules"]["max_assets"] == 2
    assert result["rewritten_rule"] == "position_size"


def test_bounded_rewrite_kills_idea_at_limit():
    rules = {"position_size": 0.5}
    result = bounded_rewrite(rules, {"worst_rule": "position_size"}, attempt=3, max_rewrites=3)
    assert result["status"] == "dead"
    assert result["rules"] == rules


def test_critic_refuses_unknown_rule():
    with pytest.raises(ValueError):
        bounded_rewrite({"position_size": 0.5}, {"worst_rule": "missing"}, attempt=1)
