# Fair-test protocol

The goal is to avoid the two ways backtests lie: **overfitting** and **cost blindness**.

## 1. Pre-register the configuration

Write the rules and settings down before the first run:

- entry and exit logic, indicators and parameters
- stop, target, trailing, time exit
- position sizing and risk cap
- spread, commission, swap, leverage, account type
- data source and period

If you change a parameter after seeing the result, that is a new configuration and needs a
new frozen run. Don't quietly edit the winner.

## 2. Separate in-sample from out-of-sample

- Tune on one period (e.g. 2022–2023).
- Judge on a period you did not touch (e.g. 2024–2025).
- If you only have one year, judge on a different pair or a different broker feed.

A positive in-sample result is a hypothesis, not a finding.

## 3. Use the same costs everywhere

Every candidate gets the same spread, commission and swap model. Otherwise you are
comparing brokers, not bots. Record them in `summary.json`.

## 4. Freeze one run

Spotware's server-side M1 history is revised. Re-running later can move the result by a
few euros. Archive the report, `.cbotset`, log, trades CSV and hashes, and quote that run.
Say "your broker's data and costs will differ."

## 5. Report the whole distribution

Minimum:

| Metric | Why |
|---|---|
| Net and gross | Is the edge real before costs? |
| Commissions + swap | How much of the result is friction? |
| Profit factor | Gross wins ÷ gross losses |
| Win rate + average win/loss | Is the payoff consistent with the hit rate? |
| Max drawdown | Can you actually sit through it? |
| Longest losing streak | Psychological and sizing risk |
| Long/short split | One side often carries the whole result |
| Monthly returns | Is it three lucky weeks or a year? |
| Trade count | 12 trades is an anecdote, not a sample |

## 6. Sample-size floor

Treat anything under ~100 trades as provisional. One pair, one year, one config is a
case study, not proof. A serious claim needs multiple years and, ideally, multiple pairs.

## 7. Decide with a rule, not a vibe

A bot is **promising** only if:

- positive gross and net in the out-of-sample test
- profit factor > 1.2 after costs
- max drawdown you would actually tolerate (e.g. < 15%)
- the result is not carried by one trade or one month
- it survives a second pair or a second year

Anything else is **rejected** or **needs more data**. Both are fine outcomes.

## 8. Parameter grids are campaigns

A grid of parameter sets is a separate pre-registered experiment, not a licence to keep
tuning. Cap it at 12 configurations, advance at most 3 to out-of-sample, record every
configuration including failures, and never re-tune after the OOS period is seen. The
runner, the gates and the registry are in `research/campaign.md`.

## 9. Baskets are aggregate experiments

When the hypothesis is about breadth, not a parameter value, pre-register a **pair
universe** and run one canonical bot unchanged on every pair:

- Fix the pair list, rules, period, costs and gates before the first run. Do not add or
  drop a pair after seeing a result.
- Judge the aggregate first: net, gross, PF, positive years, single-pair dependence and
  trade concentration. Only then inspect a pair.
- The pair runs are independent silos, not a margined portfolio. Say so; report the
  realized drawdown and the intratrade bound separately.
- A held-out period is run once, only if the main basket passes, and never used to tune.
- A failed basket is rejected as a whole. Removing the losing pairs is not a fix.

The runner is `tools/basket.py`; the first basket is `TrendBasketD1`. The session prompt
is `sessions/basket.md`. The first basket was rejected on aggregate gross; a rejected
basket is still a frozen result and stays in `research/index.md`.

## 10. Negative controls come before the next family

A rejected basket is only interpretable against a baseline. Before the lab tests another
entry rule, it runs the **same mechanics with a random entry** on the same universe,
period and costs:

- Keep the stop, trail, exit, sizing and spread cap identical; change only the signal,
  so the difference in gross per trade belongs to the entry rule.
- Make the control deterministic (a seeded, stateless draw) and pre-register the seed and
  the entry probability. Never adjust either after seeing the result.
- Compare **gross before costs per trade**. Both runs pay the same bill, so net
  differences are not the comparison.
- A control is not a strategy: it is recorded with tier `control` and cannot be promoted.

The runner supports this with `--control`; the first control is `RandomEntryD1`.

## 11. Never promote a backtest to real money

Demo first, then a small live-forward test if the out-of-sample result holds. A backtest
is a filter, not a promise.
