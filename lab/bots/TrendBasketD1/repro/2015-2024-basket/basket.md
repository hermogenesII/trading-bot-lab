# Basket — TrendBasketD1 D1 2015-01-01 → 2024-12-31

**Tier: `rejected`**

- Pairs: EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, EURGBP, EURJPY, GBPJPY
- Configuration: EntryPeriod=55, ExitPeriod=20, AtrPeriod=20, InitialStopAtr=2.0, TrailingStopAtr=2.0, RiskPercent=0.6, MaxSpreadPips=2.0
- Costs: €10,000 per pair, 0.3 pip spread, €30/M commission, swap on
- Completed: 2026-12-06T13:15:41.132853Z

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

## Aggregate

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
| Max drawdown (realized) | — | **−6.09%** |
| Max drawdown (intratrade bound) | — | −6.29% |
| Positive years | 1 / 10 | — |
| Green months | 28 / 119 | — |
| Top-3 wins, share of gross profit | 7.9% | — |
| Largest single-pair share of net | — | — |
| Pairs with trades | 10 / 10 | — |
| Best / worst month | 2020-03 €642.12 / 2021-07 −€299.97 | — |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 341 | 348 |
| Wins | 112 | 96 |
| Losses | 229 | 252 |
| Net | −€1,514.09 | −€4,322.12 |
| Profit factor | 0.78 | 0.475 |
| Average trade | −€4.44 | −€12.42 |

## Per pair

| Pair | Trades | Net | Gross | PF | Swap | Max DD | Positive years | Share of net | Repro |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| GBPJPY | 53 | €744.29 | €954.71 | 2.206 | −€198.66 | 1.09% | 6 | — | [`gbpjpy`](gbpjpy/RUN.md) |
| USDJPY | 69 | −€281.65 | −€5.57 | 0.827 | −€253.84 | 7.65% | 4 | — | [`usdjpy`](usdjpy/RUN.md) |
| USDCAD | 65 | −€285.32 | −€131.55 | 0.796 | −€135.05 | 6.52% | 5 | — | [`usdcad`](usdcad/RUN.md) |
| EURUSD | 67 | −€482.83 | −€116.21 | 0.673 | −€351.98 | 6.92% | 4 | — | [`eurusd`](eurusd/RUN.md) |
| USDCHF | 67 | −€574.59 | −€103.33 | 0.641 | −€456.26 | 6.67% | 2 | — | [`usdchf`](usdchf/RUN.md) |
| GBPUSD | 73 | −€587.85 | −€252.08 | 0.616 | −€322.51 | 5.97% | 4 | — | [`gbpusd`](gbpusd/RUN.md) |
| EURJPY | 65 | −€608.99 | −€326.87 | 0.506 | −€265.56 | 7.99% | 3 | — | [`eurjpy`](eurjpy/RUN.md) |
| EURGBP | 70 | −€1,031.86 | −€732.04 | 0.422 | −€282.60 | 11.15% | 2 | — | [`eurgbp`](eurgbp/RUN.md) |
| NZDUSD | 77 | −€1,262.74 | −€736.98 | 0.309 | −€515.68 | 13.35% | 2 | — | [`nzdusd`](nzdusd/RUN.md) |
| AUDUSD | 83 | −€1,464.67 | −€1,013.35 | 0.271 | −€439.46 | 14.65% | 1 | — | [`audusd`](audusd/RUN.md) |

## Yearly

| Year | Trades | Wins | Win rate | Net (10 silos) | Return (€10k equal weight) |
|---|---:|---:|---:|---:|---:|
| 2015 | 64 | 22 | 34.4% | −€303.87 | −0.30% |
| 2016 | 75 | 24 | 32.0% | −€187.24 | −0.19% |
| 2017 | 60 | 15 | 25.0% | −€863.59 | −0.86% |
| 2018 | 70 | 20 | 28.6% | −€940.77 | −0.94% |
| 2019 | 73 | 19 | 26.0% | −€1,136.16 | −1.14% |
| 2020 | 63 | 29 | 46.0% | €439.69 | +0.44% |
| 2021 | 74 | 17 | 23.0% | −€847.60 | −0.85% |
| 2022 | 66 | 25 | 37.9% | −€308.97 | −0.31% |
| 2023 | 69 | 16 | 23.2% | −€924.62 | −0.92% |
| 2024 | 75 | 21 | 28.0% | −€763.08 | −0.76% |

## Method and limits

Each pair is an independent €10,000 cTrader run at 0.6% risk. Aggregate trade
metrics are computed from the union of all trades. Portfolio return and drawdown
are an equal-weight €10,000 portfolio: the mean of the ten silo balances at each
trade-close mark, starting at €10,000. This is a breadth test, not a margined
multi-symbol simulation. The intratrade bound applies every pair's interval
minimum equity at the same moment; it is a conservative upper bound, not the gate.

A rejected basket is a result. Do not drop losing pairs or tune on 2025.
