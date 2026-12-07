# MeanRevBasketD1 — Bollinger mean reversion across ten FX pairs

Status: **pre-registered, not yet run.** This file was written and committed before the
first backtest. Nothing below was chosen after seeing a result on the verdict period.

## Why this experiment

Two facts from the lab decide the design:

1. **No entry tested so far has a gross edge.** The D1 breakout was −€3.58 per trade and
   its random-entry control was −€1.46, statistically the same (`review.md` §9). The
   failure is the rule, not the cost.
2. **Cost is time × position size.** Swap is 96% of the bill at ~9-day holds and is
   linear in days (`carry.md`). Commission is €0.21/trade — rounding error.

So the cheapest surviving hypothesis is a *short* hold on a *wide* stop. Both matter:
swap per trade ≈ `risk × 5.2%/yr × days / stop%`, so halving the hold halves the bill,
but halving the stop **doubles** it, because the position doubles.

That correction matters, and it is why this bot is D1 and not H4. A 1.5 × ATR(14) stop on
H4 is roughly a fifth to a quarter of a 2 × ATR(20) D1 stop; the H4 mean-reversion
screen therefore traded four to five times the notional and paid ~€4.45/day in swap at 1% risk. Its cost per trade
(€6.56) was *higher* than the D1 trend basket's (€5.03), not lower. Shortening the hold
alone does not lower the bar — shortening the hold **at the same stop distance** does.

## Hypothesis

A close outside a Bollinger band is a short-term extreme. When ADX says the market is
not trending, the close reverts to the middle band. A 3-day cap exits the trades where
the reversion does not happen, and it is the shortest cap that still leaves a 2σ band
touch (~2 daily ranges) time to revert.

The rule is carried over unchanged from the rejected EURGBP H4 screen; the timeframe,
the stop multiple and the time stop are set by the cost model above, not by a result.

## Rules

- **Regime filter:** `ADX(14) < 25`. No trade when the market is trending.
- **Entry, at the close of a completed bar:** buy when the close is below the lower
  Bollinger(20, 2.0) band; sell when it is above the upper band.
- **Exit:** close at the middle band (SMA 20), at the server-side
  `2.0 × ATR(20)` stop, or after 3 bars (3 days).
- One position per pair at a time; no entry on the bar it exits; spread cap 2.0 pips.
- **Sizing:** fixed-fractional, 0.6% of the €10,000 silo, sized from the ATR stop.
- No martingale, no grid, no averaging down, no recovery logic.
- Only closed bars are read (`OnBarClosed`), so nothing repaints.

## Pre-registration

| Field | Value |
|---|---|
| Universe | EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, EURGBP, EURJPY, GBPJPY |
| Timeframe | D1 |
| Verdict period | 2015-01-01 → 2024-12-31 |
| Held-out period | 2025-01-01 → 2025-12-31 — **not run** unless the verdict is `candidate` |
| Capital | €10,000 per pair silo (€100,000 across ten), hedging, 1:100, EUR |
| Data | `m1BarsFromServer`, non-visual |
| Spread | fixed 0.3 pip |
| Commission | €30 per million USD volume |
| Swap | on |
| Parameters | Bollinger 20 / 2.0, ADX 14 < 25, ATR 14, stop 2.0×, max 3 bars, risk 0.6%, max spread 2.0 |
| Source | `src/MeanRevBasketD1.cs` (mirror of the cTrader file) |

### Expected cost, stated before the run

0.6% of €10,000 is €60 of risk; a 2 × ATR(20) D1 stop is ~130–160 pips, so ~4,000 units
per trade. At the measured 5.2%/yr swap rate that is **€0.55–0.60 per day**, and a 3-day
cap is **€1.7–1.8 of swap plus €0.22 of commission ≈ €1.9–2.0 per trade**.

For comparison, the same silo paid €5.03/trade in the 8.7-day trend basket. If the
realised cost per trade is not materially below €3, the design assumption is wrong and
that is itself the finding.

### Aggregation

Each pair is an independent €10,000 cTrader run. The aggregate is the union of trades;
the portfolio is the equal-weight €10,000 curve (mean of the ten silo balances). This is
breadth, not a margined multi-symbol account.

### Gates (all must pass for `candidate`)

| Gate | Threshold |
|---|---|
| Runs complete | 10/10, every per-run check passes |
| Gross | > 0 |
| Gross per trade | ≥ €1.50 **and** ≥ realised cost per trade |
| Gross per trade, 95% CI | lower bound > 0 |
| Net | > 0 |
| Profit factor | ≥ 1.2 |
| Max drawdown (realized) | ≤ 15% |
| Trades | ≥ 500 |
| Positive years | ≥ 6 / 10 |
| Single pair share of net | ≤ 30% |
| Top-3 wins, share of gross profit | < 50% |
| Pairs with trades | ≥ 8 / 10 |

The CI is trade-level and is therefore optimistic — ten pairs trade the same days. The
yearly gate (6/10) is the real breadth test; a year-clustered CI is reported next to the
trade-level one and is not gated.

## Falsification

- **Gross ≤ 0** → mean reversion at this frequency has no edge on these pairs. Costs did
  not cause it, and the family is closed for this account at D1/H4. No retune of the
  bands, the ADX filter or the time stop.
- **Gross > 0 but below the cost per trade** → the edge is real but unpayable here. That
  is a cost-model result, not a strategy result, and it is not a candidate.
- **Gross > 0, net > 0, but concentrated in one pair or one year** → rejected on the
  concentration gates. No dropping the losing pairs.

What this session will not do: add or remove a pair, flip to long-only, widen or narrow
the bands after seeing the aggregate, or touch 2025.

## Prior, stated honestly

The one existing run of this rule (EURGBP H4, 2025, 44 trades) was −€3.5 per trade gross.
The pre-registered expectation is gross-flat to negative. The experiment's value is not
the point estimate — it is a ~700-trade sample with a confidence interval narrow enough
to tell a €2/trade edge from zero, at a cost bar one third of the last basket's.
