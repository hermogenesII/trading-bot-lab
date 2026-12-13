# Candidate menu

This is a menu, not a queue. The lab is not committed to any one family, and no family
gets a pass because it is popular. Pick one per session, pre-register it, and try to
falsify it. The live queue and the status of each idea are in [`strategies.md`](strategies.md).

## How to choose

1. **Check the account constraint first.** At $50 with a 0.01-lot floor, most normal-risk
   swing bots are uninvestable. See `first-experiment.md` before choosing.
2. **Prefer the cheapest falsification.** A one-pair, one-year test that can kill the idea
   is better than a six-month engineering project.
3. **Match the frequency to the cost that dominates.** Commission is per trade, so a
   slower system pays less of it. Swap is per *day*, so a slower system pays **more** of
   it. In this lab swap was 96% of the cost at ~11-day holds (`review.md` §10, which
   measures the schedule directly), so
   "trade less often" is not a cost fix here — it makes the dominant cost bigger. Prefer
   shorter holds, or a side that is paid to be held. The caveat, measured in §11: cutting
   days only cuts the bill if the stop distance is held constant. Shortening the
   timeframe tightens the stop, multiplies the position and gives the saving back.
4. **Keep the parameter count small.** Two or three is a test; ten is a curve-fit.
5. **If gross is negative, stop.** Costs did not cause the loss, and tuning the entry will
   not fix a missing edge.
6. **One in-sample period, one out-of-sample period.** The verdict comes from the second.

## What the lab has already tried

The first six screens are in `index.md`: TrendRider, ChannelBreakD1, TrendPullbackH4,
SessionRangeBreakH1 (EURUSD and GBPUSD) and MeanRevEURGBP. Five of six had negative gross
before costs; the one positive gross (TrendPullbackH4) was smaller than its swap bill.
`review.md` explains the common failure: edge size versus cost, one pair, one year.

The seventh and eighth tests were baskets, not another one-off indicator rule.
`TrendBasketD1` ran a time-series momentum basket on ten pairs over ten years, with the
verdict on the aggregate. It was **rejected**: 689 trades, aggregate gross −€2,463.27,
net −€5,836.21, PF 0.614, 1/10 positive years. `MeanRevBasketD1` then tested the only
holding period the cost model allows — a 3-day cap at the same stop distance — and was
**rejected** too: 1,044 trades, gross −€0.41/trade (CI [−€2.28, +€1.46]), 2/10 positive
years, at a €1.90/trade bill. Breadth did not rescue the trend rule, and the cheaper hold
did not create a reversion edge. See `review.md` §8–§11 before proposing the next
experiment.

The latest sweep tested volatility contraction as `NR7BreakoutD1` on the same ten pairs
over 2015–2024 and rejected it: 1,945 trades, gross −€0.40/trade (trade-level CI
[−€1.98, +€1.17]; year-clustered CI [−€3.58, +€2.77]), net −€5,743.05, PF 0.813,
3/10 positive years, and €2.55 cost per trade. The family is closed; selecting only the
six gross-positive pairs or switching to long-only would violate its pre-registration.

Cross-sectional momentum (§6) remains blocked and is not part of the new sweep. The new
batch tests two standalone, single-symbol configurations from the FX benchmark-fix
order-flow family: the London fix in EURUSD, then the Tokyo fix in USDJPY. They have
separate bots and no cross-pair ranking. The family-wise confidence gate is adjusted
for these two declared tests; neither is assumed to survive this lab's retail costs.

## The menu

| # | Family | Core hypothesis | Typical market / TF | Why it might work | Main failure mode | Cost sensitivity |
|---|---|---|---|---|---|---|
| 1 | Channel breakout | Prices continue after clearing a multi-day extreme | EURUSD, USDJPY / D1, H4 | Trend/breakout survives costs better in retail studies; low frequency | Whipsaw in ranges; false breaks | Low–medium |
| 2 | Trend pullback | In a trend, a pullback to value resumes | EURUSD, XAUUSD / H4, D1 | Better entry price than a breakout; fewer chase entries | Misses runaway moves; more rules | Medium |
| 3 | Mean reversion | Short-term extremes revert in a range | EURUSD, EURGBP / H1, H4 | High win rate; mean reversion is common in FX crosses | Trend days; small average win eaten by costs | High |
| 4 | Session range breakout | The Asian range breaks in London/NY direction | EURUSD, GBPUSD / M15, H1 | Time-of-day structure; clear stop | News spikes; spread; session/timezone handling | Medium–high |
| 5 | Volatility contraction | A quiet range resolves into a trend | EURUSD, XAUUSD / D1 | Asymmetry: small stop, large expansion | Rare setups; small sample; false expansion | Low |
| 6 | Cross-sectional momentum | Rank a basket; long strong, short weak | 8–20 FX pairs / D1, W1 | Diversification; academic support | Needs a multi-symbol engine, correlation and rebalancing costs | Medium |
| 7 | Carry / swap study | Interest differentials pay over time | High-yield vs low-yield pairs / W1 | Structural return | Retail swap is usually negative both sides; crashes | High (it is the cost) |
| 8 | Negative controls | What does "no edge" look like? | Same as the test | Calibrates the result; catches fake edges | They can look good in a trend and blow up later | Varies |
| 9 | Time-series momentum basket | A pair that trended over the past N days keeps trending; breadth and time make the sample | 8–12 FX pairs / D1 | The edge is measured across regimes, not one year; D1 moves are large versus cost | Correlated drawdowns; swap on long holds; needs a basket harness | Low–medium |
| 10 | FX benchmark-fix order flow | Scheduled dollar demand may create a drift into a published fix and a reversal after | EURUSD / M15; USDJPY / M5 | Fixes concentrate currency conversion at predictable times | Retail costs may erase the intraday effect; DST handling | High |
| 11 | Weekend closure-gap event | Extreme Friday-to-reopen gaps may overreact to weekend information and reverse | EURUSD / M15 | Published work reports reversals after large weekend gaps | Reopening spread, quantile sample size, multi-day swap | High |

### 1. Channel breakout

Entry when the close clears the N-day high/low; exit on the opposite channel or an ATR
stop. Low trade count, few parameters, easy to audit. The honest question is not "does
breakout work?" but "does this pair, on this timeframe, in this period, pay for its
whipsaws?"

### 2. Trend pullback

A trend filter (e.g. price above a slow EMA) plus a pullback trigger (e.g. close back
above a fast EMA, or a limit at an ATR band). Better fills than a breakout, but more
decisions and a real risk of missing the move you were trying to catch.

### 3. Mean reversion

Bollinger/RSI extremes with a regime filter. The win rate will look good; the average win
will be small. Costs and one trend day can erase a month. Test it on a genuinely ranging
cross, not on EURUSD in a trending year, and report the tail.

**Tested and closed.** EURGBP H4 2025 (44 trades, gross −€3.5/trade) and then ten pairs D1
2015–2024 with a 3-bar cap (`MeanRevBasketD1`): 1,044 trades, gross −€0.41/trade
(CI [−€2.28, +€1.46]), 46% win rate, 0.96 payoff, 2/10 positive years. The 3-day cap that
makes the cost affordable is also what removes the reversion. See `review.md` §11.

### 4. Session range breakout

Define the Asian range, then trade a break during London or New York with a time stop.
Needs clean session handling and a news filter. This is the family most likely to be
destroyed by spread and slippage, so model costs conservatively.

### 5. Volatility contraction

NR7, inside bars, or a squeeze. Few trades, so the sample-size floor bites quickly. Good
as a second test after a breakout, not as a first claim.

**Tested and closed.** `NR7BreakoutD1` used a strict NR7(7) setup, next-bar close
breakout, 2×ATR(20) stop/trail and five-bar cap across ten FX pairs. Aggregate gross was
−€783.36 (−€0.40/trade), net −€5,743.05, PF 0.813, and only 3/10 years were positive.
The rules and complete pair/year tables are in its [pre-registration and verdict](../bots/NR7BreakoutD1/README.md).

### 6. Cross-sectional momentum

Rank a basket, go long the top and short the bottom, rebalance weekly/monthly. This needs
a portfolio backtester, correlation control and realistic rebalancing costs. It is a
bigger engineering project; only start it if the single-pair tests show the lab can
produce a clean, reproducible result.

### 7. Carry / swap study

Not a standalone bot. Measure how much swap helps or hurts a holding period, and whether
a "carry" idea survives the retail swap schedule. Useful as a cost study even if it never
becomes a bot.

**Measured, 2015–2024, on the 1,587 trades the trend basket and its control already froze: closed.**
See `carry.md` and `review.md` §10. Three of twenty pair-sides are ever paid, the best is
+0.87%/yr, the markup on the two sides together is 4.80%/yr, and the hedge leg costs
16.29%/yr. The payment is real and correctly signed; it is simply smaller than the fee
charged to collect it, and about 6% of the volatility you take to earn it. Do not
re-open this family without a different cost model — the answer is a property of the
account, not of the idea.

### 8. Negative controls

Run a random-entry version, an always-long version, and a fixed grid/martingale version on
the same data and costs. If the "strategy" cannot beat random entry after costs, it is not
a strategy. Label these clearly; never present them as products.

### 9. Time-series momentum basket

Trade each pair on its own trend signal (e.g. a Donchian breakout with an ATR trailing
stop) and judge the **aggregate** across a pre-registered universe and a long period.
The point is not that any one pair works; it is that the edge is positive after costs
across breadth and regimes. Requires a basket harness (`tools/basket.py`), aggregate
concentration gates, and a held-out forward period. Tested as `TrendBasketD1` on ten FX
pairs 2015–2024 and **rejected** (gross negative). The harness works; this rule did not.
A retest needs a different signal or a volatility-scaled universe, pre-registered as a
new basket — not a re-run of the same parameters.

### 10. FX benchmark-fix order flow

Published FX fixes create a scheduled source of currency-conversion demand. Krohn,
Mueller, and Whelan document U.S. dollar appreciation before the Tokyo, ECB, and London
fixes and reversals afterward across G9 currencies over 1999–2019. This declared family
sweep tests the EURUSD hour before and after the 16:00 London fix, then a USDJPY long
from 08:55 to 09:55 Tokyo time ahead of the Tokyo fix. The second bot uses M5 because
both event times align to five-minute bars. Each is a single-symbol event-time test, not a
cross-pair ranking strategy or a retest of session range breakouts. The falsification
is whether each pattern survives a 1.0-pip fixed spread and commission in retail
cTrader data. These are new replications, not the paper's institutional strategy.
Source: [*Foreign Exchange Fixings and Returns around the Clock*](https://doi.org/10.1111/jofi.13306).

### 11. Weekend closure-gap event

Dao, McGroarty, and Urquhart report reversals after extreme weekend gaps in spot FX and
use rolling five-year quantiles to define the events. A possible future single-pair
replication would define extreme gaps from the prior five years and fade them. It is
not part of the current declared batch. This market-closure event is distinct from the
closed Bollinger/ADX configuration. Reopening spread and swap would need explicit
measurement. Source: [*A calendar effect: Weekend overreaction (and subsequent reversal) in spot FX rates*](https://doi.org/10.1016/j.mulfin.2016.11.001).

## What each test needs

| Need | Families |
|---|---|
| Single symbol, single timeframe | 1, 2, 3, 5 |
| Session/time filter | 4 |
| Multi-symbol portfolio engine | 6 |
| Swap/carry data | 7 |
| A baseline run | 8 |
| Event-time schedule and timezone handling | 10 |
| Weekend reopen gap and rolling quantiles | 11 |

## A reasonable first three

Those three were run and rejected (see `index.md` and `review.md`): channel breakout on
EURUSD D1, session range breakout on EURUSD/GBPUSD H1, and mean reversion on EURGBP H4.
The lesson was not "try the fourth indicator"; it was "stop testing one pair for one
year."

The breadth sequence is now `TrendBasketD1` (rejected, gross-negative), `RandomEntryD1`
(gross-flat control), `MeanRevBasketD1` (gross-flat at a €1.90/trade bill), and
`NR7BreakoutD1` (negative aggregate gross). Family 7 above is also closed; the retail
swap schedule offers no carry edge. Cross-sectional momentum remains blocked pending a
reviewed multi-symbol engine. The new event strategies test different return mechanisms
without changing completed rows. Before choosing any future family, read `review.md`
§§10–12: costs are measured, and no aggregate entry test has shown positive gross. The
open problem is the payoff shape, not the parameters.

For a future single-pair idea, the cheapest useful spread is still:

1. A low-frequency trend rule on a pair with a large D1 range relative to spread.
2. An intraday structure with a time stop, on a market where the spread is small.
3. The opposite regime (mean reversion) on a genuinely ranging cross.

Item 3 is now closed at both frequencies (`MeanRevBasketD1`), and item 1 was closed by
`TrendBasketD1` across ten pairs. What has not been tested at breadth is a rule whose
winners are allowed to run *while the cost stays near €2/trade* — a payoff above ~1.3,
not another indicator.

Run them in separate sessions, with the same costs, and let the out-of-sample period
decide. If the gross edge is negative, stop; do not tune the entry.
