# First experiment: what to test with a $50 start

Date: 2026-12-05
Status: recommendation, not yet built.

> This file analyses the $50 constraint and **one** candidate. It is not the only
> candidate and not a queue. See `candidates.md` for the broader menu.

## TL;DR

**The $50 account is the first problem, not the strategy.**

At the 0.01-lot floor most cTrader brokers enforce, a 20-pip stop on EUR/USD risks
**$2 = 4% of $50**. A daily-timeframe stop (50–140 pips) risks **10–28% per trade**.
Round-trip costs are roughly **$0.09 per 0.01 lot** (0.3 pip spread + €30/M), which is
**~0.18% of the account per trade** — about **20% of the account over 113 trades**.

So a $50 standard account cannot run a normal-risk swing bot. It can only run a
high-variance process test. Fix the account structure first, then test the bot.

## What the evidence says about style

From a 521-version, 96-test study of retail rules (ripbacktest.com, Oct 2026):

| Style | Positive after costs | Share of gross profit taken by costs |
|---|---:|---:|
| Trend following | 42% | 77% |
| Mean reversion | 48% | 86% |
| **Breakout** | **51%** | **73%** |

Only 5 of 521 versions passed all six robustness gates. The lesson is not "breakout
wins" — it is that **costs decide most retail strategies**, and low-frequency rules
survive them better. Mean reversion trades half as often but gives up more of its edge
to costs because the average win is smaller.

Rob Carver's summary of the trend literature points the same way: trend/breakout works
over holding periods of roughly **one month to one year**; faster crossovers break down.

## Recommendation

**Test a Donchian breakout on one major pair, daily or H4, before anything else.**

Why this one:

- **Low frequency** (~15–40 trades/year) amortises the fixed cost per trade.
- **Breakout had the best after-cost survival** in the study above.
- **Few parameters** (channel length, exit length, stop multiple) — less room to overfit.
- **Holding period matches the horizon where trend/breakout has evidence.**
- It is the clean opposite of the TrendRider H1 EMA cross, so the comparison is useful.

### Proposed configuration (pre-registered)

| Item | Value |
|---|---|
| Pair | EUR/USD (then USD/JPY as a second test) |
| Timeframe | D1 first; H4 if trade count is too low |
| Entry | close breaks the 20-day high (long) / low (short) |
| Exit | 10-day opposite channel, or 2×ATR(14) stop |
| Target | none / trail; test a 2R fixed target as a variant |
| Risk | 1% of a **$1,000 research account** (normalised) |
| Costs | 0.3 pip spread, €30/M, swap on |
| In-sample | 2015–2023 |
| Out-of-sample | 2024–2025 (untouched) |
| Second pair | USD/JPY, same rules, same period |

Do **not** tune the channel lengths on 2024–2025. If the out-of-sample years are
negative after costs, reject it and move on.

### Why not the TrendRider EMA cross

It is already the control: H1 20/50 EMA, 2024, **−€240.38**, 29.8% win rate, PF 0.67,
negative **before** costs (−€161.15). It is too fast for its cost structure. Keep it as
the "what not to do" baseline, not the next candidate.

### Why not gold, indices, or crypto at $50

0.01 lots on gold moves $1 per $1 of price; a $5 stop is 10% of the account. Index and
crypto minimums are often larger than 0.01 lots depending on the broker. They are not
$50 instruments.

## The $50 execution plan

1. **Check the broker's minimum lot and whether a cent account is available on cTrader.**
   - A cent account turns $50 into 5,000 cents and lets 0.01 cent lots trade 10 units,
     so a 50-pip stop can risk 1%.
   - If the broker only offers 0.01 standard lots, a $50 account cannot run the D1 plan
     at sane risk.
2. **If no cent account:** run the research on a **$1,000 demo** at 1% risk. That measures
   the strategy. Then forward-test the same config on $50 with 0.01 lots and a hard
   **4% risk cap**, knowing the path will be volatile. Judge the strategy on the
   normalised run, not the $50 path.
3. **Do not increase lot size to "make it grow".** At $50, 0.05 lots turns a normal
   5-loss streak into a 50% drawdown.

## Falsification

Reject the bot if any of these is true:

- out-of-sample net is negative after costs
- out-of-sample profit factor < 1.0
- the result is carried by one trade or one month
- it fails on the second pair
- max drawdown is worse than you would actually sit through

A rejection is a successful experiment. The goal is to find the rare survivor, not to
defend the first idea.

## Sources

- ripbacktest.com, "Trend Following vs Mean Reversion: 505 Backtests Compared" (521 versions)
- FX Recap, "What Lot Size Should You Use on a $50 Forex Account?"
- cTrader community: minimum lot sizes are broker-side; 0.01 is the common floor
- Rob Carver, Systematic Investor podcast #217 (trend horizons)
- ClickAlgo, "Trading Micro Lots with cTrader" (micro vs nano lots)
