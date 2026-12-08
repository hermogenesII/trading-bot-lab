# NR7BreakoutD1

Status: rejected. Batch: `SWEEP-2026-12-08-01`, order 1 of 2.

## Hypothesis

After a pair posts its narrowest true range in seven completed D1 bars, a close beyond
that bar's range on the next D1 bar selects a short volatility expansion. The test asks
whether the entry signal creates positive gross expectancy across the fixed ten-pair
universe while a five-bar maximum hold limits swap. This is one NR7 variant; a negative
aggregate gross result closes the volatility-contraction family.

## Locked rules and parameters

- Universe, in runner order: EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD,
  EURGBP, EURJPY, GBPJPY.
- Timeframe and verdict period: D1, 2015-01-01 through 2024-12-31. The held-out period
  is 2025-01-01 through 2025-12-31 and is run only if this batch stops on a candidate.
- NR7 window: 7 completed bars. For bar `i`, true range is
  `max(high-low, abs(high-previous close), abs(low-previous close))`. Bar `i` is an
  NR7 setup only when its true range is strictly below each of the previous six bars;
  ties do not qualify.
- Entry: only the immediately following completed D1 bar can trigger the setup. Buy at
  market after its close if that close is strictly above the NR7 bar's high; sell if it
  is strictly below the NR7 bar's low. If neither condition holds, the setup expires.
- Initial stop: 2.0 × ATR(20), simple moving average, using data through the trigger
  bar. No take-profit. Trail at 2.0 × ATR(20) from the highest high since entry for a
  long or lowest low for a short; only tighten the stop.
- Time exit: close after five subsequent completed D1 bars in the position. No entry on
  the time-exit bar; one position per pair; no pyramiding or recovery sizing.
- Risk: 0.6% of current equity per entry, sized from the initial ATR stop and rounded
  down to the symbol's volume step. Skip entries below the minimum permitted volume.
- Spread guard: skip entries when the current spread exceeds 2.0 pips.

## Run model and aggregation

Use Spotware demo, hedging, EUR account, 1:100 leverage, €10,000 starting balance per
pair, server M1 bars, fixed 0.3-pip spread, €30 commission per million USD volume, and
swap on. Run each pair as an independent €10,000 silo. Aggregate the ten frozen folders
as the basket runner does; report aggregate net/gross/fees/PF, yearly results, pair and
trade concentration, and equal-weight realized drawdown plus its intratrade bound. This
is not one margined ten-pair account.

## Gates

The candidate gate requires all of the following:

- all ten pair runs and frozen checks complete;
- aggregate gross and net are positive, PF ≥ 1.2, and equal-weight realized drawdown is
  ≤ 15%;
- at least 500 trades, at least 6 of 10 years positive, and trades on at least 8 of 10
  pairs;
- no one pair contributes more than 30% of aggregate net, and the top three winning
  trades contribute less than 50% of gross profit;
- gross per trade is at least €2.50 and at least the realized cost per trade;
- the lower 95% confidence bound for the mean annual gross-per-trade values is above
  zero. The trade-level interval remains diagnostic because pair trades cluster by year.

The €2.50 gross floor is fixed before the run: the measured 3-bar D1 basket paid €1.90
per trade, while this configuration permits up to five bars. If the result is positive
but misses the trade or breadth floor, it is `needs-more-data`; otherwise any failed
gate is `rejected`. A complete candidate stops this batch and receives no held-out run
in this session.

## Falsification

Negative gross closes the family. No retuning, second NR7 definition, pair removal,
long-only conversion, or parameter search is allowed. Every pair, including a loser,
stays in the basket. The cBot's defaults are the registered configuration.

## Verdict

**Rejected.** The frozen 2015–2024 aggregate failed gross, net, PF, yearly consistency,
pair-dependence and confidence-bound gates. It passed the independent verifier (exit 0).
The only valid result is [`repro/2015-2024-basket/`](repro/2015-2024-basket/); its full
generated report is [`basket.md`](repro/2015-2024-basket/basket.md). The 2025 held-out
period was not run.

### Aggregate result

| Metric | Ten independent €10,000 silos | Equal-weight €10,000 portfolio |
|---|---:|---:|
| Net | **−€5,743.05** | −€574.30 (−5.74%) |
| Gross before costs | −€783.36 | −€78.34 |
| Commission / swap / total fees | −€415.68 / −€4,544.01 / −€4,959.69 | −€41.57 / −€454.40 / −€495.97 |
| Gross per trade, trade-level 95% CI | −€0.40 [−€1.98, €1.17] | — |
| Gross per trade, year-clustered 95% CI | — | [−€3.58, €2.77] |
| Cost per trade | €2.55 | — |
| Trades | 1,945 (838 wins / 1,107 losses) | — |
| Win rate | 43.08% | — |
| Profit factor | 0.813 | — |
| Expectancy | −€2.95 per trade | — |
| Average win / loss | €29.77 / −€27.72 | — |
| Payoff ratio | 1.074 | — |
| Max drawdown, realized / intratrade bound | — | −6.34% / −6.45% |
| Positive years / green months | 3 / 10; 47 / 120 | — |
| Top-three wins' share of gross profit | 1.7% | — |
| Largest single-pair share of net | Undefined (aggregate net is negative) | — |
| Pairs with trades | 10 / 10 | — |
| Best / worst month | 2020-06: €352.68 / 2020-05: −€631.69 | — |

### Gate result

| Gate | Result | Pass |
|---|---|---|
| All runs complete and frozen checks pass | 10 / 10 | Yes |
| Aggregate gross and net positive | Gross −€783.36; net −€5,743.05 | No |
| PF ≥ 1.2 | 0.813 | No |
| Realized portfolio drawdown ≤ 15% | 6.34% | Yes |
| At least 500 trades | 1,945 | Yes |
| At least 6 positive years | 3 / 10 | No |
| Single-pair share ≤ 30% | Undefined with negative aggregate net | No |
| Top-three share < 50% | 1.7% | Yes |
| At least 8 pairs with trades | 10 / 10 | Yes |
| Gross per trade ≥ €2.50 and realized cost | −€0.40 vs €2.55 | No |
| Trade-level and year-clustered 95% lower bounds > 0 | −€1.98 and −€3.58 | No |

### Per pair

| Pair | Trades | Net | Gross | PF | Swap | Max DD | Positive years |
|---|---:|---:|---:|---:|---:|---:|---:|
| USDJPY | 197 | €151.12 | €650.24 | 1.048 | −€437.88 | 8.82% | 5 |
| GBPUSD | 192 | €120.44 | €592.24 | 1.047 | −€437.24 | 3.90% | 5 |
| USDCAD | 197 | −€174.57 | €102.06 | 0.944 | −€221.27 | 7.09% | 5 |
| GBPJPY | 193 | −€306.13 | €66.62 | 0.891 | −€334.49 | 6.88% | 3 |
| AUDUSD | 183 | −€315.87 | €214.70 | 0.892 | −€503.09 | 6.08% | 3 |
| EURJPY | 197 | −€397.16 | €93.18 | 0.867 | −€440.30 | 5.94% | 5 |
| USDCHF | 192 | −€880.29 | −€231.34 | 0.717 | −€608.69 | 10.28% | 1 |
| EURUSD | 201 | −€1,000.68 | −€479.67 | 0.700 | −€479.97 | 11.04% | 1 |
| NZDUSD | 192 | −€1,035.42 | −€355.14 | 0.689 | −€655.02 | 11.03% | 2 |
| EURGBP | 201 | −€1,904.49 | −€1,436.25 | 0.439 | −€426.06 | 19.17% | 0 |

### Yearly

| Year | Trades | Wins | Win rate | Net, all silos | Equal-weight return |
|---|---:|---:|---:|---:|---:|
| 2015 | 199 | 92 | 46.2% | €42.35 | +0.04% |
| 2016 | 229 | 85 | 37.1% | −€1,511.73 | −1.51% |
| 2017 | 187 | 86 | 46.0% | €549.16 | +0.55% |
| 2018 | 171 | 63 | 36.8% | −€1,536.27 | −1.54% |
| 2019 | 200 | 95 | 47.5% | −€445.46 | −0.45% |
| 2020 | 207 | 78 | 37.7% | −€1,401.50 | −1.40% |
| 2021 | 194 | 88 | 45.4% | −€180.47 | −0.18% |
| 2022 | 176 | 90 | 51.1% | €712.44 | +0.71% |
| 2023 | 190 | 78 | 41.1% | −€1,199.50 | −1.20% |
| 2024 | 192 | 83 | 43.2% | −€772.07 | −0.77% |

### Long versus short

| | Long | Short |
|---|---:|---:|
| Trades | 997 | 948 |
| Net | −€834.29 | −€4,908.76 |
| Profit factor | 0.942 | 0.699 |
| Average trade | −€0.84 | −€5.18 |

The single-pair gains do not change the aggregate verdict or justify selecting pairs
after the run. Negative aggregate gross closes the volatility-contraction family as
pre-registered. No NR7 variant, pair subset, or long-only follow-up is allowed. This was
one result in the declared two-row sweep; row #11 remains blocked, so the batch stops
there.
