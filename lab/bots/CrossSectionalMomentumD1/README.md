# CrossSectionalMomentumD1

Status: blocked before implementation. Batch: `SWEEP-2026-12-08-01`, order 2 of 2,
non-optional. This pre-registration is fixed before the first batch result; it does not
make the missing engine available.

## Hypothesis

Across the fixed ten-pair FX universe, pairs with stronger trailing returns outperform
weaker pairs over the next week. Ranking and holding both sides may capture a relative
momentum effect while reducing broad USD-direction exposure. The test is a single
pre-registered configuration; no alternate lookback or portfolio size is allowed.

## Locked rules and parameters

- Universe, in tie-break order: EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD,
  EURGBP, EURJPY, GBPJPY.
- Timeframe and verdict period: synchronized D1 observations, 2015-01-01 through
  2024-12-31. Held-out period: 2025-01-01 through 2025-12-31, only after a candidate.
- Rebalance every five synchronized completed D1 sessions. At each rebalance, rank every
  pair by `close[t] / close[t-63] - 1`, using 63 completed daily returns. Higher return
  ranks first; exact ties use the universe order above.
- Close the prior book at each rebalance. Open long positions in the top two pairs and
  short positions in the bottom two. Do not substitute another pair for a leg that
  fails the spread guard.
- Each of the four legs risks 0.15% of current EUR equity at a 2.0 × ATR(20) simple
  moving-average stop, for 0.6% total initial stop risk when all legs are open. No
  target or trailing stop. Close all open positions at the next scheduled rebalance;
  a stopped leg stays flat until that rebalance.
- Maximum spread: 2.0 pips per leg. Use server M1 bars, fixed 0.3-pip spread, €30
  commission per million USD volume, swap on, EUR account, 1:100 leverage.

## Account, aggregation, and gates

This is one synchronized €10,000 portfolio with four equal-risk legs, not ten independent
silos. Aggregate all closed legs by rebalance date and report net/gross/fees/PF,
year-clustered gross confidence interval, equal-account drawdown and intratrade bound,
positive years, pair contribution, and top-three trade concentration.

A candidate requires complete run checks, positive gross and net, PF ≥ 1.2, drawdown
≤ 15%, at least 500 closed legs, at least 6 of 10 years positive, and trades in at least
8 of 10 pairs. No pair may contribute more than 30% of net; the top three winning legs
must contribute less than 50% of gross profit. Gross per leg must exceed realized cost,
and the lower 95% confidence bound clustered by weekly rebalance year must be above zero.
Any missed hard gate is `rejected`; a positive result below the sample/breadth floor is
`needs-more-data`. A candidate stops the batch and receives no held-out run in this
session.

## Blocker and falsification

The lab currently runs one symbol at a time. `basket.py` cannot synchronize ten symbols,
rank them, rebalance one shared account, or calculate portfolio margin and drawdown. Do
not approximate this with ten independent pair runs. The row stays `blocked` until a
multi-symbol portfolio engine exists and an independent review confirms its alignment,
execution, cost, and risk accounting. If later run, this strategy gets its own cBot and
`repro/2015-2024-cross-section/` folder.

No alternate lookback, long-only variant, pair removal, or tuning on 2025 is allowed.

## Verdict

Not run. The engine blocker remains open.
