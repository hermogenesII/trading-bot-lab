# Lab review — what the frozen runs show

Date: 2026-12-06; last updated 2026-12-10
Scope: every frozen run in `research/index.md`, plus the control. §1–§7 were written after
the first six screens; §8–§11 were appended as the first basket, its control, the cost
study and the mean-reversion basket landed; §12 closed volatility contraction; §13 closed
the benchmark-fix family; §14 records the minimum-volume gate that the six-symbol survey
established. This is a review, not a new result.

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

*§9 tests that "entry logic" reading directly.*

## 9. The calibration — what no edge looks like

`RandomEntryD1` ran the **same ten pairs, ten years, costs, stop, trail, exit and
sizing**, with the entry replaced by a seeded coin flip. 898 trades, frozen, verified.
Tier `control`. It is not a strategy and cannot be promoted.

| | Treatment (Donchian) | Control (random) |
|---|---:|---:|
| Trades | 689 | 898 |
| Gross per trade | −€3.58 | −€1.46 |
| 95% CI of gross/trade | [−€7.01, −€0.14] | [−€4.48, +€1.57] |
| Cost per trade | −€4.90 | −€5.03 |
| Win rate / payoff | 30.19% / 1.419 | 31.85% / 1.422 |
| Average hold | 11.4 d | 11.9 d |
| Net per trade | −€8.47 | −€6.49 |

Difference in gross per trade: −€2.12, Welch t = −0.91. Not distinguishable.

**What this settles.**

1. **Random entry is gross-flat.** The management machinery neither creates nor destroys
   a detectable gross edge; the control loses because of costs, not because of the rule.
2. **The breakout has no measurable edge over a coin flip.** The treatment's gross is
   negative on its own only barely (upper bound −€0.14), and its gap to the control is
   inside noise. The honest claim is "no measurable entry edge", not "the breakout is
   anti-edge".
3. **The trade distribution is set by management, not signal.** Win rate and payoff are
   almost identical across the two runs. A rule that leaves the distribution unchanged is
   not selecting anything.
4. **Pair-level gross is noise.** Random entry produced +€493 gross on GBPUSD and +€380
   on USDCHF. Any future claim resting on one pair making a few hundred euros over ten
   years is inside null variation — which is exactly why the GBPJPY result in §8 is
   recorded as an observation and not a candidate.

**The number the next experiment has to beat.** €4.90–5.03 per trade (treatment and
control), of which **96% is swap**, ≈13 pips at the average 3,840-unit position,
8.2–8.4% of the €60 risk unit. The lab
can resolve a gross effect of roughly ±€1.5–1.8 per trade at this sample size, so the
cost bill is about **three times** the largest edge the current design could detect.

That changes the shape of the next hypothesis. The lever is not another entry rule at
the same holding period; it is the **cost-to-move ratio**:

- **Shorter holds.** Swap scales with time; an 11-day hold costs ~€4.7 in swap alone.
  A 1–3 day mean-reversion hold cuts that by roughly 3–4×, which lowers the bar to
  something the sample could actually resolve.
- **Carry-positive sides.** If the position is paid to be held, the sign of the largest
  cost flips; that is a different hypothesis with its own failure mode (crashes).
- **Fewer, larger moves.** A higher timeframe with the same hold time does not help —
  swap is per day, so a W1 rule with 60-day holds is *worse* on this cost model. Larger
  moves per trade must come with equal or shorter time in the market.

**A pre-registration gap, recorded.** §8's control table said "control gross ≈ 0" would
mean the treatment is "actively losing", without defining a noise band. The control did
land at ≈ 0 (CI includes zero) but the difference is not significant, so the lab adopts
the weaker claim. Future pre-registrations must state the comparison test and the band
before the run.

## 10. The cost bill, priced directly

§8 and §9 left one number unexplained: €4.68 of swap per trade, 96% of the cost bill.
`carry.md` measures it from the swap actually booked on all 1,587 closed trades in the
two D1 runs, and the answer closes the carry family:

| | Value |
|---|---:|
| Pair-sides that are ever paid | 3 of 20 |
| Best carry available | +0.87%/yr (NZDUSD long) |
| Broker markup on the two sides together | 4.80%/yr |
| Cheapest short (the hedge leg) | −0.35%/yr |
| Paid side's carry as a share of its own volatility | 6% |

Three findings matter for what the lab does next:

- **Swap is linear in time.** Median swap per day is flat from 0–2 days to 40+ days, so
  hold time cannot be gamed. Every day in the market costs the same, which is why §7's
  higher-timeframe route is only a saving if the hold shortens with it — a W1 rule with
  60-day holds pays more, not less.
- **The payment is real but cannot be collected.** The three paid sides are correctly
  signed (long NZD, AUD, USD-vs-CHF) and recur every year from 2016, so this is a
  structural differential rather than noise. It is worth 0.4–0.9%/yr, against 12–14%
  annualised volatility — and the only hedge, the short side of the same pair, costs
  16.29%/yr. A hedged position loses 15.42%/yr before the price moves.
- **The schedule barely follows rates.** Across ten years in which policy differentials
  moved by whole percentage points, no pair's long−short spread changed sign except
  GBPUSD, where both sides sit within a fraction of a percent of zero. There is no year
  in which the expensive side becomes the paid one, so carry cannot be timed either.

Family 7 is therefore closed, and closed for a reason the lab can state with numbers
rather than opinion. The consequence for the remaining candidates is narrower than it
looks: cost reduction cannot rescue a zero edge (§8, §9), and the one cost that responds
to anything is time in the market. Any future hypothesis has to earn its gross edge in
**days, not months** — and then still beat a control, because the control already showed
that the management alone produces the same shape.

### 10a. Where the lab has already been on that axis

"Holding shorter" is the obvious response to §10, so it is worth recording that the lab
has already run it. `hold-map.md` (from `lab/tools/carry.py --hold-map`) places every
frozen run on the holding-time axis:

| Regime | Runs | Median hold | Swap share of cost | Outcome |
|---|---|---:|---:|---|
| Intraday | SessionRangeBreakH1 ×2 | 3.5–3.9 h | **0%** | gross −€2,889 and −€1,179 before any cost |
| Hours | TrendRiderBot | 6.1 h | 55% | gross −€161 |
| One day | TrendPullbackH4 | 20.0 h | 88% | **gross +€406**, swap −€706, net −€393 |
| One day | MeanRevEURGBP | 1.0 d | 68% | gross −€155 |
| Three days | MeanRevBasketD1 | 4.05 d | 88% | **cost €1.90/trade**, gross −€0.41/trade |
| Multi-day | TrendBasketD1, RandomEntryD1, ChannelBreakD1 | 6–22 d | 95–98% | gross ≈ 0, bill decides |

Both ends of the axis are tested and both lose, for different reasons: the intraday runs
have no gross edge at all before a cost is charged, and the multi-day runs have no gross
edge but pay a bill that scales with time. Cutting holding time therefore cannot be
presented as an untested fix.

The one row that leaves something open is `TrendPullbackH4`: the only positive gross in
the lab (+€406 at 20-hour holds), undone by a swap bill of €706. It is one pair, one
year and 75 trades — an anecdote by this lab's own rule — so it is a lead, not a result.
Any test of it has to be pre-registered as a *cost* hypothesis (same signal, shorter
hold, stated gate), run on a held-out period, and reported even if the gate fails.


## 11. The cost bar can be moved — the edge still does not appear

§10a left one response untested: shorten the hold **without** tightening the stop. It
matters because swap per trade is approximately

```
swap/trade  ≈  risk × 5.2%/yr × days-in-market / stop-distance%
```

so cutting days and cutting the stop distance move the bill in opposite directions. The
H4 mean-reversion screen did both at once (1.5×ATR H4 is a fifth to a quarter of a
2×ATR(20) D1 stop), which multiplied the position and paid **€6.56/trade** — more than the
trend basket, not less. `MeanRevBasketD1` changed only the days: D1 entries, the same
2×ATR(20) stop, a 3-bar cap.

**The prediction, made before the run:** €1.7–1.8 of swap + €0.22 commission = €1.9–2.0
per trade. **Realised: €1.90.** The cost lever is real, it is repeatable, and it is now
measured at three points on the same account: €6.56 (1-day H4), €4.90 (8.6-day D1),
€1.90 (3-day D1).

| | `TrendBasketD1` | `MeanRevBasketD1` |
|---|---:|---:|
| Trades | 689 | 1,044 |
| Hold (median) | 8.64 d | 4.05 d |
| Gross/trade | −€3.58 | **−€0.41** [−2.28, +1.46] |
| Cost/trade | €4.90 | **€1.90** |
| Net | −€5,836 | −€2,413 |
| PF | 0.614 | 0.825 |
| Positive years | 1/10 | 2/10 |

The bill fell by 61% and the gross edge did not move: still negative, still indistinguishable
from zero, still 2/10 positive years. The payoff explains it. The rule won 46% with a 0.96
payoff — a coin flip — because the 3-day cap exits exactly the trades that need longer to
revert. A mean-reversion rule whose winners are cut at three days is not the rule that was
supposed to have an edge.

Three conclusions the lab can now state without hedging:

- **The cost model is solved.** At a fixed stop distance the bill is linear in days and
  the arithmetic predicts it to the euro. Cost is no longer the open question.
- **No entry has shown a gross edge.** Seven rules plus a control, across H1, H4 and D1,
  on 2015–2024 and one 2025 screen: gross per trade is zero or negative every time, and
  the two confidence intervals that exist both span zero.
- **The remaining lever is the payoff, not the parameters.** A system that wins 46% with a
  0.96 payoff needs a 52%+ hit rate to break even; no band width or ADX threshold changes
  that. A retest needs a rule whose *shape* is different — a payoff above ~1.3 with the
  same cost bar — not a retune.

Mean reversion is closed at both frequencies. No strategy was queued when this section
was written; current queue status is in `strategies.md`.

## 12. Volatility contraction — the breadth test also failed gross

The declared `SWEEP-2026-12-08-01` tested one strict NR7(7) close-breakout configuration
on the fixed ten-pair universe over 2015–2024. All ten pair folders were frozen before
aggregation; `verify_basket.py` independently recomputed the aggregate and verified all
hashes (exit 0). The row failed its pre-registered gates:

| Metric | Result |
|---|---:|
| Trades | 1,945 |
| Gross per trade | −€0.40 [−€1.98, €1.17] trade-level; [−€3.58, €2.77] year-clustered 95% CI |
| Net / gross | −€5,743.05 / −€783.36 |
| Commission / swap | −€415.68 / −€4,544.01 |
| Cost per trade | €2.55 |
| Profit factor | 0.813 |
| Realized equal-weight drawdown | −6.34% (intratrade bound −6.45%) |
| Positive years | 3 / 10 |

Six pairs had positive gross, but the full pre-registered aggregate gross was negative;
four pairs had negative gross, and aggregate net was negative. That split does not justify
dropping pairs or selecting a side after the result. The strategy also failed the gross
confidence-bound and cost-coverage gates. Per the pre-registration, volatility
contraction is closed after this one variant. The 2025 holdout was not run.

The two-row sweep then reached `CrossSectionalMomentumD1`, which remains blocked because
the lab has no synchronized multi-symbol ranking and portfolio engine. The batch stopped
there without a build or run for row #11. Current status and future queue are in
`strategies.md`.

## 13. The benchmark-fix family — costs were never the suspect

`SWEEP-2026-12-09-01` ran two pre-registered rows on the €10,000 reference rung. Both
froze, both were rejected, and both were rejected on **gross**, which makes them a
different kind of failure from `TrendPullbackH4`.

| Metric | #12 `FxFixDriftM15` EURUSD M15 | #13 `TokyoFixDriftM5` USDJPY M5 |
|---|---:|---:|
| Trades | 5,187 | 2,596 |
| Gross | −€7,174.38 | −€4,005.01 |
| Commission / swap | −€2,588.30 / €0.00 | −€4,468.10 / €0.00 |
| Net | −€9,762.68 | −€8,473.11 |
| Gross per trade | −€1.38 | −€1.54 |
| Cost per trade | €0.50 | €1.72 |
| Year-clustered 95% CI, gross/trade | [−€2.71, −€0.06] | [−€2.80, −€0.28] |
| Gross-positive years | 0 / 10 | 1 / 10 (2017, +€86) |
| Net-positive years | 0 / 10 | 0 / 10 |
| Fees ÷ gross profit | 0.12× | 0.20× |

Three readings, in order of importance.

**The cost bill was never reachable.** Fees consumed 12% and 20% of the gross profit that
winning trades did generate. Zero commission would leave #12 at −€7,174 and #13 at
−€4,005. Contrast `TrendPullbackH4`, where swap converted a +€405 gross into a loss: that
was a cost kill. These are signal kills, and the benchmark-fix family is closed on that
basis, not on friction.

**Both intervals exclude zero on the negative side.** This is not the ambiguous outcome of
§9 — it is a measured negative expectancy. For #12 the bound is narrow ([−€2.71, −€0.06])
because one year dominates the variance; for #13 it is unambiguous.

**The decay is the actual finding.** Gross per trade by year for #12:

```
2015 −6.59   2016 −0.99   2017 −3.78   2018 −1.18   2019 −0.57
2020 −0.34   2021 −0.13   2022 −0.09   2023 −0.09   2024 −0.09
```

By 2021 the residual is a few cents per trade, and it stays there. That is the shape of an
anomaly that was arbitraged out, not of a rule that never worked. #13 shows the same decay
on M5 with a single gross-positive year.

That distinction matters for what happens next, and it cuts **against** re-opening the
family. The only window left in which the effect could plausibly be alive is pre-2015 —
and choosing that window *after* observing this decay is precisely the post-hoc selection
the protocol forbids. A decayed effect cannot be traded now regardless of what an older
window would show. Family closed; no older-data retest without an independent,
pre-registered reason that does not reference this table.

## 14. The €10,000 rung is itself a filter — what the six-symbol survey changed

Every family tested so far has been FX, where €10,000 sizes without difficulty. Moving to
indices, crypto and metals introduces a constraint that was never binding before and can
disqualify an instrument **before any signal is measured**: minimum tradable notional. The
survey in `universe.md` measured it directly through the Local MCP Server.

| Symbol | Notional at minimum volume | Margin at min volume | Widest stop for €75 risk | Verdict |
|---|---:|---:|---:|---|
| US 500 | €6,629 | 3.31% of equity | 1.13% | daily-capable |
| US TECH 100 | €24,431 | 12.19% | 0.31% (~82 pts) | intraday only |
| GERMANY 40 | €25,930 | 12.95% | 0.29% (~75 pts) | intraday only |
| BTCUSD | €459 (0.01 BTC) | 0.18% | 16.3% | sizes correctly at 0.02–0.03 BTC |
| ETHUSD | €14 (0.01 ETH) | 0.05% | 551% | sizes correctly at 0.05–0.07 ETH |
| XAUUSD | €346,613 | **34.71%** | **0.022% (~$0.83)** | not tradable at €10,000 |

Two consequences that constrain the next batch.

**Gold is excluded by arithmetic, not by opinion.** One lot is 100 oz; the smallest
possible position is 34.7× the account. Keeping the 0.5–1% rule means an $0.83 stop, which
is inside the spread. No pre-registration for XAUUSD can be written honestly at this rung.

**The declared "three families in three asset classes" does not survive the survey.** At
€10,000 the only index that carries a daily family is US 500. GERMANY 40 and US TECH 100
can only be registered with a declared stop under 0.3% of price, i.e. intraday mechanisms.
Crypto sizes correctly but its financing is still unmeasured, so it cannot be registered
until the cost probe reports.

**Recommended gate for `protocol.md`.** Before a pre-registration is written for a non-FX
instrument, compute minimum-volume risk at the reference rung: the widest stop that keeps
one minimum-size position inside €50–€100 must be *wider* than the family's typical stop.
If it is not, the row is not written — it is not written and then rejected, because a
rejection spends a frozen run to prove arithmetic.

The 2025 holdout remains untouched. No batch has been declared for the cross-asset
tranche.
