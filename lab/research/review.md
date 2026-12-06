# Lab review — six screens, one pattern

Date: 2026-12-06
Scope: the six frozen screens in `research/index.md`. This is a review, not a new result.

## 1. The results, per trade

| Strategy | Pair / TF | Year | Trades | Net | Gross | Gross/trade | Commission/trade | Swap/trade | PF |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| TrendRider | EURUSD H1 | 2024 | 114 | −€240.38 | −€161.15 | −€1.41 | −€0.31 | −€0.38 | 0.68 |
| ChannelBreakD1 | EURUSD D1 | 2025 | 9 | −€413.82 | −€234.45 | −€26.05 | −€0.39 | −€19.54 | 0.28 |
| TrendPullbackH4 | EURUSD H4 | 2025 | 75 | −€393.11 | **+€405.50** | **+€5.41** | −€1.23 | **−€9.41** | 0.85 |
| SessionRangeBreakH1 | EURUSD H1 | 2025 | 235 | −€2,050.42 | −€1,178.66 | −€5.02 | −€3.71 | €0.00 | 0.86 |
| SessionRangeBreakH1 | GBPUSD H1 | 2025 | 246 | −€3,678.05 | −€2,889.43 | −€11.75 | −€3.21 | €0.00 | 0.74 |
| MeanRevEURGBP | EURGBP H4 | 2025 | 44 | −€443.50 | −€154.69 | −€3.52 | −€2.11 | −€4.45 | 0.77 |

## 2. What the numbers say

1. **Only one screen had a positive gross edge**, TrendPullbackH4 at +€5.41 per trade.
   Its swap cost was −€9.41 per trade, so the edge was smaller than the cost of holding
   the position. The other five had negative gross per trade; costs cannot explain them.
2. **The short side is the common failure in 2025.**

   | Strategy | Long net | Short net |
   |---|---:|---:|
   | TrendRider (2024) | −€296.02 | +€55.64 |
   | ChannelBreakD1 | −€109.04 | −€304.78 |
   | TrendPullbackH4 | +€265.37 | −€658.48 |
   | SessionRangeBreakH1 EURUSD | +€523.64 | −€2,574.06 |
   | SessionRangeBreakH1 GBPUSD | −€525.34 | −€3,152.71 |
   | MeanRevEURGBP | −€271.41 | −€172.09 |

   Most of these are symmetric rules. A symmetric rule that loses only on one side is
   telling you about the year, not about the rule. 2025 was a poor year for short EUR
   and GBP exposure; a long-only version would have looked better for the wrong reason.
3. **The sample sizes are too small or too concentrated to carry a claim.** 9 and 44
   trades are anecdotes. TrendPullbackH4's top three wins were 70.1% of gross profit;
   ChannelBreakD1's were 100%. A result carried by three trades is not a distribution.
4. **Intraday and overnight strategies fail for opposite cost reasons.** The H1 session
   breakout paid €3.21–3.71 commission per trade against a negative gross edge. The H4
   and D1 swing strategies paid €4.45–19.54 swap per trade. Neither frequency has an
   edge large enough to clear its own cost structure.

## 3. Diagnosis

The lab has been testing **symmetric, regime-blind, single-indicator rules on one pair
and one year**. That design has three structural problems:

- **Edge size.** The average move captured is the same order of magnitude as the
  round-trip cost. A viable system needs the expected move to be several times the cost,
  not comparable to it.
- **Regime.** One pair × one year is a bet on that year's regime. The 2025 dollar trend
  systematically punished shorts; a 2024 range would have produced a different table.
- **Selection.** Six screens, each chosen after the previous one failed, is already a
  multiple-testing problem. Adding a seventh one-off rule makes it worse, even if one
  eventually shows a positive year by chance.

## 4. What a viable next hypothesis needs

1. **A structural reason to exist**, not just another indicator. The hypothesis should
   predict *why* the edge is larger than the cost.
2. **Moves large relative to cost.** Higher timeframe, wider targets, or a trailing stop
   that lets a winner run. A 5-pip average move cannot pay a 1.3-pip round trip.
3. **A sample across pairs and years.** A basket of 8–12 pairs over 10 years gives
   hundreds of trades and several regimes; one pair over one year does not.
4. **Positive skew without concentration.** Trend-following is allowed to win less than
   half the time, but the result must not depend on three trades.
5. **A pre-registered aggregate.** The basket is the experiment. Running ten pairs and
   reporting the winners is not.

## 5. Proposed next experiment — `TrendBasketD1` (run; rejected, see §8)

**Hypothesis.** Time-series momentum in FX is a documented structural effect: a pair
that has trended over the past N days tends to continue, and the average D1 move is
large enough to pay a low-frequency cost structure. The lab has not tested this
properly, because every D1 screen so far used one pair and a handful of trades.

**Design.**

- **Universe (pre-registered, 10 pairs):** EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD,
  AUDUSD, NZDUSD, EURGBP, EURJPY, GBPJPY.
- **Rules:** D1 Donchian breakout (entry N-day high/low), ATR trailing stop, exit on
  the opposite shorter channel or the trail. One position per pair. Risk 0.6% per pair,
  so ten independent positions stay near a 6% aggregate heat budget; the basket report
  checks the combined exposure and drawdown.
- **Period:** 2015–2024 for the verdict; 2025 held out as a forward check. Do not use
  2025 to select anything.
- **Costs:** the lab standard — 0.3-pip spread, €30/M commission, swap on, €10,000.
- **Implementation:** the bot stays single-symbol. A new `tools/basket.py` runs the same
  canonical bot on each pair, freezes each report, and writes one aggregate portfolio
  report. This avoids a fragile multi-symbol backtest engine and keeps one frozen report
  per pair.
- **Gates:** aggregate gross > 0, net > 0, PF ≥ 1.2, max DD ≤ 15%, ≥ 100 trades,
  ≥ 6 of 10 years positive, no single pair > 30% of net, top-3 wins < 50% of gross
  profit, at least 8 of the 10 pairs traded.
- **Falsification:** if the aggregate fails, stop. Do not flip to long-only, drop the
  losing pairs, or tune on 2025. A basket that only works after removing the losers is
  not a basket.

**Why this is different.** It is a portfolio experiment, not another indicator. The
sample comes from breadth and time, the cost ratio comes from D1 moves, and the result
is judged on the aggregate before any pair is inspected.

## 6. What not to do

- Do not promote the 2025 long side of the failed rules. It is a regime observation.
- Do not add filters to a negative-gross base. That is tuning a missing edge.
- Do not run a basket and report only the pairs that worked.
- Do not treat a 9-trade or 44-trade year as evidence, even if it is positive.

## 7. Decision

Approve `TrendBasketD1`, or choose a different structural hypothesis (carry, a
cost-aware mean-reversion basket, or a higher-timeframe single-pair test with a much
longer sample). The lab should not add another one-off indicator rule.

*Decision: `TrendBasketD1` was approved and run. Outcome in §8.*

## 8. The basket result — the failure is the rule, not the cost

`TrendBasketD1` ran on all ten pre-registered pairs, 2015–2024, 689 trades. Tier:
**`rejected`** on the aggregate. Frozen in `TrendBasketD1/repro/2015-2024-basket/`,
independently recomputed by `tools/verify_basket.py`.

| | Value | Per trade |
|---|---:|---:|
| Gross before costs | −€2,463.27 | −€3.57 |
| Commission | −€151.34 | −€0.22 |
| Swap | −€3,221.60 | −€4.68 |
| Net | −€5,836.21 | −€8.47 |
| Win rate / payoff | 30.19% / 1.419 | break-even 41.3% |
| Profit factor | 0.614 | — |
| Positive years | 1 of 10 (2020) | — |
| Pairs positive | 1 of 10 (GBPJPY) | — |

This is the result that answers the question §3 raised. The lab's problem was
**not** only sample size. With 689 trades, ten pairs and ten years — the most-powered
test here — the rule still loses **before** costs, and swap alone is larger than the
whole gross deficit. So the earlier pattern repeats at the aggregate: the entry rule
does not capture a move that exists, and the cost structure then makes a bad result
worse. A trend rule winning 30% of the time needs a 41% break-even at this payoff; the
breakouts were mostly false.

Four things this rules out, and two it does not:

**Ruled out.**

1. **"The screens failed because the samples were too small."** A ten-year, ten-pair
   basket with 689 trades failed the same way. Scale does not create an edge.
2. **"Costs killed a real edge."** Gross is negative at −€3.57 per trade. Swap
   (−€4.68) is an aggravating factor, not the cause.
3. **"The short leg / a bad regime is the problem."** Longs lost €1,514 (PF 0.78),
   shorts lost €4,322 (PF 0.475); eight of ten years were negative.
4. **"Try another Donchian/lookback setting."** This configuration is not a near miss:
   it loses in eight of ten years and in nine of ten pairs. Tuning seven parameters
   against this record is fitting the loss, not fixing it.

**Not ruled out — still untested families.**

1. **A cost-aware mean-reversion basket.** The opposite hypothesis on the same breadth
   harness; the failure mode is different (crashes, not false breakouts) and it has not
   been tested at all.
2. **Carry / cross-sectional momentum.** Both need either a multi-symbol engine or a
   basket of the same shape, and both have a structural reason for the edge. They are
   in the menu, not refuted.

**One observation, not a candidate.** GBPJPY was the only positive pair: +€744.29 net,
+€954.71 gross, PF 2.21, 6 of 10 positive years, 53 trades. A high-volatility JPY cross
gives a D1 breakout more room relative to cost. Picking it after the aggregate is
cherry-picking and the pre-registration forbids it. If volatility-scaled breadth is
worth testing, it must be a **new pre-registered basket** (e.g. position size scaled by
ATR relative to spread, universe chosen in advance), not a rescue of this one.

**Where this leaves the lab.** Seven frozen results, zero candidates. The evidence now
points at the entry logic, not the cost model: at D1 the lab's breakouts do not produce
a positive gross per trade on the pairs it trades. The next experiment should either
change the *source* of return (carry, mean reversion, cross-section) or make the
cost-to-move ratio explicit **before** the run, and it must keep the same frozen-aggregate
discipline. 2025 remains unused.
