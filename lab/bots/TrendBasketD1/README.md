# TrendBasketD1 — D1 Donchian trend following across ten FX pairs

Status: **rejected** — the 2015–2024 basket failed on gross and net. 2025 was not run;
it stays held out and untouched. Frozen aggregate:
[`repro/2015-2024-basket/`](repro/2015-2024-basket/) (verified by
`tools/verify_basket.py`, exit 0).

## Hypothesis

Time-series momentum in FX is a structural effect: a pair that closes beyond its
prior N-day range tends to keep moving in that direction, and a D1 move is large
enough to pay a low-frequency cost structure. The six single-pair screens that
preceded it all tried to capture moves the same size as the round-trip cost on one
pair and one year. This experiment changes three things at once:

- **Breadth.** Ten pre-registered pairs, not one.
- **Time.** Ten years, not one.
- **Horizon.** D1 breakout with a trailing stop, so winners can run for weeks.

This is a portfolio experiment, not another single-indicator rule. The sample comes
from breadth and time, and the verdict is on the aggregate before any pair is
inspected.

## Universe (fixed before the run)

EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, EURGBP, EURJPY, GBPJPY.

No pair is added or removed after the first result. A pair that loses is still part
of the basket.

## Rules

- **Entry, at the D1 close:** buy when the close is above the highest high of the
  prior `EntryPeriod` (55) D1 bars; sell when it is below the lowest low of those
  bars. The signal bar is excluded from its own channel.
- **Initial stop:** `InitialStopAtr` (2.0) × ATR(`AtrPeriod` 20) from the fill,
  server-side.
- **Trailing stop:** at each D1 close, the stop is the highest high since entry
  (long) or lowest low since entry (short) minus/plus `TrailingStopAtr` (2.0) ×
  ATR(20). It only ratchets tighter.
- **Exit:** a close beyond the opposite `ExitPeriod` (20) channel (long: close below
  the prior 20-day low; short: close above the prior 20-day high), or the stop.
- One position per pair; no pyramiding; no re-entry on the bar a position exits.
- **Sizing:** fixed-fractional, `RiskPercent` (0.6%) of equity, sized from the
  initial ATR stop.
- **Spread cap:** skip a new entry when the spread is above 2.0 pips.
- No martingale, no grid, no averaging down, no recovery logic.
- Only closed bars are read (`OnBarClosed`), so nothing repaints.

## Parameters (fixed before the run)

| Parameter | Value |
|---|---:|
| EntryPeriod | 55 |
| ExitPeriod | 20 |
| AtrPeriod | 20 |
| InitialStopAtr | 2.0 |
| TrailingStopAtr | 2.0 |
| RiskPercent | 0.6 |
| MaxSpreadPips | 2.0 |

## Periods

| Stage | Period | Use |
|---|---|---|
| Basket verdict | 2015-01-01 → 2024-12-31 | The only period used to judge the hypothesis. |
| Forward check | 2025-01-01 → 2025-12-31 | Not run: conditional on a `candidate`, and the basket was rejected. The data stays untouched. |

The 2025 data is held out. It is not inspected during the basket run.

## Costs and account

| Item | Value |
|---|---|
| Starting capital | **€10,000 per pair** (ten independent silos) |
| Account | hedging, 1:100, EUR |
| Data | `m1BarsFromServer`, non-visual |
| Spread | fixed 0.3 pip |
| Commission | €30 per million USD volume |
| Swap | on |

## Portfolio method

Each pair is run as an independent €10,000 cTrader backtest at 0.6% risk. This is
deliberate: the lab's runner is single-symbol, and a ten-symbol margined simulation
would be a new, fragile engine. The basket report therefore states exactly what it
measures:

- **Aggregate trade metrics** (net, gross, profit factor, trade count, side split,
  yearly net, top-3 concentration) are computed from the **union of all trades**
  across the ten frozen runs.
- **Portfolio return and drawdown** use an equal-weight portfolio: each pair's P&L
  is expressed as a percentage of its €10,000 silo, and the portfolio return is the
  mean across the pairs at each trade-close mark. The portfolio starts at €10,000
  notional.
- **Drawdown** is measured on that realized close-to-close curve. The report also
  computes an intratrade worst-case bound (each pair's reported `minEquity` applied
  simultaneously) and prints it; the gate uses the realized curve, and a bound above
  15% is flagged for review rather than silently accepted.
- **Heat:** 0.6% × ten concurrent positions is 6% of a single €10,000 sleeve. Because
  the ten silos are separate, this is a breadth test, not a margin-usage simulation.
  The aggregate report does not claim a margined account would have been flat.

## Gates (pre-registered)

The basket is a `candidate` only if **all** of these hold:

| Gate | Threshold |
|---|---|
| Frozen runs | All ten pairs finished with `error=None`, reports exist, and every internal check passes. |
| Aggregate gross before costs | **> 0** |
| Aggregate net | **> 0** |
| Aggregate profit factor | **≥ 1.2** |
| Portfolio max drawdown (realized) | **≤ 15%** |
| Aggregate trades | **≥ 100** |
| Positive calendar years | **≥ 6 of 10** (2015–2024) |
| Single-pair dependence | No pair contributes **> 30%** of aggregate net profit. |
| Trade concentration | The three largest winning trades are **< 50%** of aggregate gross profit. |
| Breadth | At least **8 of 10** pairs have ≥ 1 trade. |

If every gate passes except the trade count or breadth, the tier is
`needs-more-data`, not `candidate`. If gross ≤ 0, net ≤ 0, PF < 1.2, drawdown > 15%,
or concentration fails, the tier is `rejected`. A run error or a failed frozen check
is `error`, and the basket is incomplete.

## Result — 2015-01-01 → 2024-12-31

Ten frozen runs, 689 trades, verified. **Tier: `rejected`.**

| Gate | Result | Pass |
|---|---|---|
| All ten runs frozen and checked | 10 / 10 | ✅ |
| Aggregate gross before costs | −€2,463.27 | ❌ |
| Aggregate net | −€5,836.21 | ❌ |
| Aggregate profit factor | 0.614 | ❌ |
| Portfolio max drawdown (realized) | −6.09% | ✅ |
| Aggregate trades | 689 | ✅ |
| Positive calendar years | 1 / 10 | ❌ |
| Single-pair share of net | undefined (net ≤ 0) | ❌ |
| Top-3 wins, share of gross profit | 7.9% | ✅ |
| Pairs with trades | 10 / 10 | ✅ |

### Aggregate

| Metric | 10 × €10,000 silos | Equal-weight €10,000 portfolio |
|---|---:|---:|
| Net | **−€5,836.21** | −€583.62 (−5.84%) |
| Gross before costs | −€2,463.27 | −€246.33 |
| Commission / swap | −€151.34 / −€3,221.60 | −€15.13 / −€322.16 |
| Trades | 689 (208 W / 481 L) | — |
| Win rate | 30.19% | — |
| Profit factor | 0.614 | — |
| Expectancy | −€8.47 per trade | — |
| Average win / loss | €44.58 / −€31.41 | — |
| Payoff ratio | 1.419 | — |
| Max drawdown (realized / intratrade bound) | — | −6.09% / −6.29% |
| Positive years / green months | 1 / 10, 28 / 119 | — |
| Top-3 wins, share of gross profit | 7.9% | — |

Per trade: gross −€3.57, commission −€0.22, swap −€4.68, net −€8.47. The break-even
win rate for a 1.419 payoff is 41.3%; the basket won 30.2%.

### Per pair

| Pair | Trades | Net | Gross | PF | Swap | Max DD | Positive years |
|---|---:|---:|---:|---:|---:|---:|---:|
| GBPJPY | 53 | **+€744.29** | **+€954.71** | 2.206 | −€198.66 | 1.09% | 6 |
| USDJPY | 69 | −€281.65 | −€5.57 | 0.827 | −€253.84 | 7.65% | 4 |
| USDCAD | 65 | −€285.32 | −€131.55 | 0.796 | −€135.05 | 6.52% | 5 |
| EURUSD | 67 | −€482.83 | −€116.21 | 0.673 | −€351.98 | 6.92% | 4 |
| USDCHF | 67 | −€574.59 | −€103.33 | 0.641 | −€456.26 | 6.67% | 2 |
| GBPUSD | 73 | −€587.85 | −€252.08 | 0.616 | −€322.51 | 5.97% | 4 |
| EURJPY | 65 | −€608.99 | −€326.87 | 0.506 | −€265.56 | 7.99% | 3 |
| EURGBP | 70 | −€1,031.86 | −€732.04 | 0.422 | −€282.60 | 11.15% | 2 |
| NZDUSD | 77 | −€1,262.74 | −€736.98 | 0.309 | −€515.68 | 13.35% | 2 |
| AUDUSD | 83 | −€1,464.67 | −€1,013.35 | 0.271 | −€439.46 | 14.65% | 1 |

### Yearly

| Year | Trades | Win rate | Net (10 silos) | Return on €10k equal weight |
|---|---:|---:|---:|---:|
| 2015 | 64 | 34.4% | −€303.87 | −0.30% |
| 2016 | 75 | 32.0% | −€187.24 | −0.19% |
| 2017 | 60 | 25.0% | −€863.59 | −0.86% |
| 2018 | 70 | 28.6% | −€940.77 | −0.94% |
| 2019 | 73 | 26.0% | −€1,136.16 | −1.14% |
| 2020 | 63 | 46.0% | **+€439.69** | +0.44% |
| 2021 | 74 | 23.0% | −€847.60 | −0.85% |
| 2022 | 66 | 37.9% | −€308.97 | −0.31% |
| 2023 | 69 | 23.2% | −€924.62 | −0.92% |
| 2024 | 75 | 28.0% | −€763.08 | −0.76% |

Side split: longs 341 trades, −€1,514.09, PF 0.78; shorts 348 trades, −€4,322.12,
PF 0.475. Both legs lose, so this is not a one-sided regime artefact like the 2025
screens.

### Run notes (provenance)

- All ten pair folders are frozen with `summary.json`, `trades.csv`, `report.html`,
  `RUN.md` and `SHA256SUMS`; the aggregate adds `basket.json`, `basket.md`, `pairs.csv`,
  `yearly.csv`, `portfolio_equity.csv`.
- USDJPY failed once with `error=Other` immediately after a plugin restart and succeeded
  on the runner's automatic retry. The frozen USDJPY report is from the successful run;
  no other pair was affected.
- The aggregate files were regenerated **from the same frozen pair folders** after a
  reporting fix (the per-pair "share of net" column is meaningless when aggregate net is
  negative and is now shown as `—`). No backtest was re-run and no pair folder changed;
  `tools/verify_basket.py` passes on the regenerated folder.
- An earlier attempt at this basket wedged the cTrader engine on GBPUSD (100% CPU, no
  log). cTrader was restarted and GBPUSD re-ran cleanly in 48s. That stall is a known
  platform pitfall, not a result.

## Verdict

**Rejected. The failure is in the rule, not in the costs.** Gross is −€3.57 per trade;
swap (−€4.68 per trade) more than doubles a loss that already exists before costs. No
spread, commission or swap assumption rescues this configuration, and no parameter
change is a legitimate fix after seeing the result.

Three things the numbers say:

1. **It is not an anecdote.** 689 trades across ten pairs and ten years is the
   best-powered test the lab has run, and it fails in eight of ten years. The six
   earlier screens were one pair × one year; this one is not.
2. **It is not concentration.** The top three wins are 7.9% of gross profit, and every
   pair traded. The loss is a slow, broad bleed — win rate 30.2% against a 41.3%
   break-even — which is what a trend rule with too many false breakouts looks like.
3. **One pair is positive and that changes nothing.** GBPJPY made +€744.29 (PF 2.21,
   +€954.71 gross). Selecting it after the fact is exactly the cherry-picking the
   pre-registration forbids; it is one of ten, with 53 trades. It is recorded as an
   observation about a high-volatility cross, not as a candidate.

What this closes: the 55/20 Donchian breakout with a 2×ATR trail on this ten-pair FX
universe over 2015–2024. It does **not** say trend following is dead, nor anything
about H4, intraday, carry, or cross-sectional momentum. Those remain untested families,
not refutations.

2025 is **not** run. The forward check is conditional on `candidate`, and there is no
candidate.

## 2025 forward-check rule (pre-registered)

If and only if the 2015–2024 basket is a `candidate`, run the same bot, universe, rules
and costs on 2025 **once**. The forward check passes if:

- aggregate gross before costs > 0,
- aggregate net > 0,
- aggregate PF ≥ 1.2,
- portfolio max drawdown (realized) ≤ 15%,
- no single pair contributes > 30% of net,
- the three largest wins are < 50% of gross profit.

The 100-trade and 6-positive-year gates belong to the ten-year verdict; for 2025 they are
reported but not applied, because one year cannot contain six positive years. A forward
check with fewer than 50 trades is labelled provisional. If it fails, the basket is
recorded as `rejected-forward` and is not promoted. The 2025 data is never used to
change the bot, the universe or the gates. `tools/basket.py --forward-check` writes the
tiers `forward-pass` or `forward-fail`; the non-applicable gates stay in the report as
informational rows.

## Falsification

- If the aggregate fails, **stop**. Do not drop the losing pairs, flip to long-only,
  add a filter, or tune on 2025.
- A basket that only works after removing the losers is not a basket.
- A positive year carried by one pair or three trades is not a distribution.

## Known limitations

- **Swap.** D1 trend following holds winners for weeks. Swap is reported per pair and
  in the aggregate; a gross edge that swap eats is not an edge.
- **M1 path.** Stops and trailing levels are bar-close decisions; the server-side stop
  fills on the M1 path. Tick data would differ.
- **Silo aggregation.** Ten independent €10,000 runs are not a margined portfolio.
  Correlated pairs can lose together; the realized drawdown is a lower bound and the
  intratrade bound is printed alongside.
- **Ten years is not forever.** 2015–2024 covers several regimes but not every one.
- **One timeframe, one rule family.** This says nothing about H4, intraday, mean
  reversion, or carry.
