# Negative control — RandomEntryD1 D1 2015-01-01 → 2024-12-31

**Tier: `control`**

- Pairs: EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, EURGBP, EURJPY, GBPJPY
- Configuration: ExitPeriod=20, AtrPeriod=20, InitialStopAtr=2.0, TrailingStopAtr=2.0, EntryProbability=0.05, Seed=20261207, RiskPercent=0.6, MaxSpreadPips=2.0
- Costs: €10,000 per pair, 0.3 pip spread, €30/M commission, swap on
- Completed: 2026-12-07T06:43:54.041852Z

## Gates

| Gate | Result | Pass |
|---|---|---|
| `runs_complete` | yes | ✅ |
| `gross_positive` | NO | ❌ |
| `net_positive` | NO | ❌ |
| `pf_ge_1_2` | NO | ❌ |
| `drawdown_le_15` | yes | ✅ |
| `trades_ge_100` | yes | ✅ |
| `positive_years_ge_6` | NO | ❌ |
| `single_pair_le_30` | NO | ❌ |
| `top3_lt_50` | yes | ✅ |
| `breadth_ge_8` | yes | ✅ |

This is a **negative control**: entries are a seeded coin flip and every other mechanic is identical to the treatment. It is expected to lose roughly its cost bill. The gates are printed as diagnostics; the tier is `control` by construction and cannot be promoted.

## Aggregate

| Metric | 10 × €10,000 silos | Equal-weight €10,000 portfolio |
|---|---:|---:|
| Net | **−€5,830.47** | −€583.05 (−5.83%) |
| Gross before costs | −€1,309.75 | −€130.97 |
| Commission / swap | −€191.52 / −€4,329.20 | −€19.15 / −€432.92 |
| Trades | 898 (286 W / 612 L) | — |
| Win rate | 31.85% | — |
| Profit factor | 0.665 | — |
| Expectancy | −€6.49 per trade | — |
| Average win / loss | €40.39 / −€28.40 | — |
| Payoff ratio | 1.422 | — |
| Max drawdown (realized) | — | **−6.38%** |
| Max drawdown (intratrade bound) | — | −6.57% |
| Positive years | 0 / 10 | — |
| Green months | 36 / 120 | — |
| Top-3 wins, share of gross profit | 8.1% | — |
| Largest single-pair share of net | — | — |
| Pairs with trades | 10 / 10 | — |
| Best / worst month | 2016-01 €548.56 / 2024-03 −€361.93 | — |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 434 | 464 |
| Wins | 145 | 141 |
| Losses | 289 | 323 |
| Net | −€2,481.39 | −€3,349.08 |
| Profit factor | 0.699 | 0.633 |
| Average trade | −€5.72 | −€7.22 |

## Per pair

| Pair | Trades | Net | Gross | PF | Swap | Max DD | Positive years | Share of net | Repro |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| GBPUSD | 86 | €18.40 | €493.42 | 1.014 | −€458.78 | 4.13% | 5 | — | [`gbpusd`](gbpusd/RUN.md) |
| USDCHF | 97 | −€336.63 | €380.46 | 0.828 | −€695.59 | 10.17% | 3 | — | [`usdchf`](usdchf/RUN.md) |
| AUDUSD | 85 | −€373.64 | €158.99 | 0.799 | −€519.33 | 7.90% | 4 | — | [`audusd`](audusd/RUN.md) |
| GBPJPY | 102 | −€436.46 | €15.98 | 0.77 | −€431.02 | 8.59% | 6 | — | [`gbpjpy`](gbpjpy/RUN.md) |
| EURUSD | 104 | −€595.37 | €12.84 | 0.682 | −€586.07 | 8.15% | 4 | — | [`eurusd`](eurusd/RUN.md) |
| NZDUSD | 90 | −€727.10 | −€260.91 | 0.593 | −€454.81 | 7.94% | 3 | — | [`nzdusd`](nzdusd/RUN.md) |
| EURJPY | 95 | −€800.60 | −€384.21 | 0.56 | −€392.09 | 8.44% | 2 | — | [`eurjpy`](eurjpy/RUN.md) |
| USDCAD | 81 | −€811.19 | −€648.57 | 0.509 | −€141.90 | 10.59% | 1 | — | [`usdcad`](usdcad/RUN.md) |
| USDJPY | 75 | −€814.66 | −€531.23 | 0.453 | −€261.09 | 8.43% | 1 | — | [`usdjpy`](usdjpy/RUN.md) |
| EURGBP | 83 | −€953.22 | −€546.52 | 0.462 | −€388.52 | 10.72% | 1 | — | [`eurgbp`](eurgbp/RUN.md) |

## Yearly

| Year | Trades | Wins | Win rate | Net (10 silos) | Return (€10k equal weight) |
|---|---:|---:|---:|---:|---:|
| 2015 | 98 | 31 | 31.6% | −€159.32 | −0.16% |
| 2016 | 97 | 35 | 36.1% | −€47.76 | −0.05% |
| 2017 | 77 | 26 | 33.8% | −€84.29 | −0.08% |
| 2018 | 92 | 24 | 26.1% | −€1,087.63 | −1.09% |
| 2019 | 92 | 34 | 37.0% | −€693.00 | −0.69% |
| 2020 | 96 | 26 | 27.1% | −€1,085.28 | −1.09% |
| 2021 | 87 | 28 | 32.2% | −€377.38 | −0.38% |
| 2022 | 82 | 25 | 30.5% | −€907.39 | −0.91% |
| 2023 | 84 | 28 | 33.3% | −€383.24 | −0.38% |
| 2024 | 93 | 29 | 31.2% | −€1,005.18 | −1.01% |

## Method and limits

Each pair is an independent €10,000 cTrader run at 0.6% risk. Aggregate trade
metrics are computed from the union of all trades. Portfolio return and drawdown
are an equal-weight €10,000 portfolio: the mean of the ten silo balances at each
trade-close mark, starting at €10,000. This is a breadth test, not a margined
multi-symbol simulation. The intratrade bound applies every pair's interval
minimum equity at the same moment; it is a conservative upper bound, not the gate.

A control is not a candidate. Its job is to bound what no-entry-edge looks like at this cost, so a future basket can be compared against it.
