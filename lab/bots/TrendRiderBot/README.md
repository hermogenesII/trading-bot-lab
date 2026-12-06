# TrendRiderBot

EMA-crossover trend follower on EURUSD H1. This is the lab's negative control and the
baseline behind the first video: it is the configuration to beat, not a candidate.

- **Status:** rejected (negative before costs)
- **Frozen run:** `repro/2024-eurusd-h1/`
- **Source:** `src/TrendRiderBot.cs` (mirror of `~/cAlgo/Sources/Robots/TrendRiderBot/TrendRiderBot/TrendRiderBot.cs`)
- **Video pipeline:** `../../lab/bots/TrendRiderBot/repro/2024-eurusd-h1/` (read-only; do not
  modify that folder from a bot session)

## Hypothesis

A fast/slow EMA cross captures intraday trends on EURUSD H1 when filtered by an ATR stop
and a fixed reward:risk target. The hypothesis to falsify: the crossover edge is larger
than the cost of 113 round trips.

## Rules

- **Entry:** fast EMA (20) crosses slow EMA (50) on the last **closed** bar. Up cross buys,
  down cross sells.
- **One position at a time** per bot/symbol.
- **Stop:** ATR(14) × 1.5, in pips.
- **Target:** stop distance × 2.0 (2R).
- **Sizing:** fixed-fractional, 1% of equity per trade, snapped down to the symbol's
  volume step.
- **Guards:** skip the entry if spread > 2.0 pips; halt for the day after a 3% intraday
  equity loss.
- **No** trailing stop, no time exit, no martingale/grid/recovery.

## Exact settings (frozen run)

| Item | Value |
|---|---|
| Broker | Spotware demo |
| Account | hedging, 1:100, EUR |
| Symbol / timeframe | EURUSD / H1 |
| Period | 2024-01-01 → 2024-12-31 |
| Starting deposit | €1,000.00 |
| Data | `m1BarsFromServer` (server M1 bars, not tick) |
| Spread | fixed 0.3 pip |
| Commission | €30 per million USD volume |
| Swap | on |
| Fast EMA / Slow EMA | 20 / 50 |
| ATR period / stop multiplier | 14 / 1.5 |
| Reward:risk | 2.0 |
| Risk per trade | 1% |
| Max daily loss | 3% |
| Max spread | 2.0 pips |
| Draw on chart / capture frames | True / True (every 6 bars, video run) |

## Frozen result — EURUSD H1, 2024

| Metric | Value |
|---|---:|
| Net | **−€240.38** (−24.04%) |
| Gross before costs | −€161.15 |
| Commission / swap | −€35.46 / −€43.77 |
| Fees | −€79.23 (33% of abs net) |
| Trades | 114 (34 W / 80 L) |
| Win rate | 29.82% |
| Profit factor | 0.675 |
| Expectancy | −€2.11 per trade |
| Average win / loss | €14.67 / −€9.24 |
| Payoff ratio | 1.588 |
| Max balance drawdown | −28.62% |
| Max equity drawdown (report) | 29.14% |
| Longest losing streak | 13 (all), 20 (long), 10 (short) |
| Long side | 56 trades, −€296.02, PF 0.321 |
| Short side | 58 trades, +€55.64, PF 1.184 |
| Green months | 3 / 12 |
| Best / worst month | 2024-09 +€14.93 / 2024-04 −€105.42 |
| Top-3 wins, share of gross profit | 11.9% |

## Verdict

**Rejected.** Gross is negative (−€161.15), so costs are not the cause — the entry has no
edge on this pair/timeframe/period. The loss is carried by the long side (−€296.02 over 56
trades, including a 20-trade losing streak from 2024-01-23 to 2024-05-02), while shorts were
mildly positive. This is the "what not to do" baseline for the lab; do not tune it and call
the tuned version a finding.

Scope of the claim: *this configuration lost €240.38 on EURUSD H1 in 2024 under the baseline
costs above.* It says nothing about EURUSD in another year, another pair, or live trading.

## Reproducibility

- **Run:** `repro/2024-eurusd-h1/` — frozen folder with `report.html`, `parameters.cbotset`,
  `log.txt`, `events.json`, `source.cs`, `trades.csv`, `monthly.csv`, `summary.json`,
  `RUN.md`, `SHA256SUMS`.
- **Internal checks:** all four true (trades, net, profit factor, losing streak vs report).
- **Data note:** Spotware revises server-side M1 history. The frozen folder is canonical;
  re-running later can move the result by a few euros.

## Next test

Do not re-run this config. Move to a lower-frequency family (see
`../research/first-experiment.md`) and judge it out of sample.
