# Self-improving research loop — mapping the IG carousel

Source: Instagram post `DgWKEQDFWIw` by @raycfu, "How to Build an AI Trading Bot
That Fixes Itself" (carousel, accessed 2026-11-30). The slides describe six
steps. This repo adopts the *structure*, not autonomous trading: live execution
stays behind the plan-review-approval gate (`LIVE-TRADING.md`) and every result
is paper-first. This is not financial advice.

| Slide | Idea | Repo status |
|---|---|---|
| Context | research → code → test → trade → review loop | `backtest.py` + `paper.py` + `report.py` already implement the research and review halves |
| Step 1 | research agents: price, fundamentals, macro, Skeptic | **partial** — deterministic strategies and walk-forward selection stand in for agents; no LLM calls, no fundamentals/macro data adapter |
| Step 2 | describe idea in plain English → entry/exit/size/risk rules | **partial** — rules live in `strategies.py` as typed Python, not generated from prose; codegen deferred by repo policy |
| Step 3 | seal off last 20–30% of data; breaker at 2x costs in worst markets | **done this round** — `breaker.seal_holdout` and `breaker.breaker_verdict` (sealed tail, worst-market returns, doubled costs) |
| Step 4 | critic finds losing trades and rewrites only that rule; max 3–5 rewrites | **done this round** — `critic.autopsy` + `critic.bounded_rewrite`, deterministic, no auto-promotion |
| Step 5 | kill switch in code: daily loss, drawdown, position size | **done before** — `paper.PaperRiskConfig` and `broker.py` kill switch; prompts cannot override code |
| Step 6 | hypothesis ledger so the bot never retests a failed idea | **done this round** — `hypothesis_ledger.HypothesisLedger`, append-only JSONL keyed by idea hash |

## What the new modules do

- `breaker.seal_holdout(prices, holdout_fraction=0.25)` splits chronologically.
  `breaker_verdict(equity, sealed_trade_count=...)` returns a pass/fail dict
  with worst-window return, sealed drawdown and doubled-cost drag.
- `critic.autopsy(trades, rules)` pairs buys and sells per symbol, counts losing
  round trips and names the implicated sizing/stop rule.
  `critic.bounded_rewrite(..., attempt=1, max_rewrites=3)` halves that rule or
  declares the idea dead at the rewrite limit. The caller decides whether to adopt.
- `HypothesisLedger.record(idea, verdict=..., reason=...)` is idempotent by idea
  hash; `can_test(idea)` returns False once an idea has any recorded verdict.

## Boundaries

Nothing here places an order, promotes a strategy, or calls a language model.
The rewrite is a *proposal*; a human still reviews it before any strategy file
changes. The breaker is a research gate on paper results, not a live risk control.
The existing broker kill switch and paper risk config remain the code-level
controls. Paper trade for weeks before any live discussion, as the slide says.

## Tests

`tests/test_breaker.py`, `tests/test_critic.py`, `tests/test_hypothesis_ledger.py`
cover the new behaviour. Full suite: 83 passed.
