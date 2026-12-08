# Basket — NR7BreakoutD1 D1 2015-01-01 → 2024-12-31

**Tier: `rejected`**

- Pairs: EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, EURGBP, EURJPY, GBPJPY
- Configuration: Nr7Period=7, AtrPeriod=20, InitialStopAtr=2.0, TrailingStopAtr=2.0, MaxBarsInTrade=5, RiskPercent=0.6, MaxSpreadPips=2.0
- Costs: €10,000 per pair, 0.3 pip spread, €30/M commission, swap on
- Completed: 2026-12-08T05:17:54.860185Z

## Gates

| Gate | Result | Pass |
|---|---|---|
| `runs_complete` | yes | ✅ |
| `gross_positive` | NO | ❌ |
| `net_positive` | NO | ❌ |
| `pf_ge_1_2` | NO | ❌ |
| `drawdown_le_15` | yes | ✅ |
| `trades_ge_min` | yes | ✅ |
| `positive_years_ge_6` | NO | ❌ |
| `single_pair_le_30` | NO | ❌ |
| `top3_lt_50` | yes | ✅ |
| `breadth_ge_8` | yes | ✅ |
| `gross_per_trade_ge_min` | NO | ❌ |
| `gross_ci_excludes_zero` | NO | ❌ |
| `gross_year_ci_excludes_zero` | NO | ❌ |

## Aggregate

| Metric | 10 × €10,000 silos | Equal-weight €10,000 portfolio |
|---|---:|---:|
| Net | **−€5,743.05** | −€574.30 (−5.74%) |
| Gross before costs | −€783.36 | −€78.34 |
| Gross per trade (95% CI) | **−€0.40** [−€1.98, €1.17] | — |
| Gross per trade, year-clustered 95% CI | — | [−€3.58, €2.77] |
| Cost per trade (commission + swap) | €2.55 | — |
| Commission / swap | −€415.68 / −€4,544.01 | −€41.57 / −€454.40 |
| Trades | 1945 (838 W / 1107 L) | — |
| Win rate | 43.08% | — |
| Profit factor | 0.813 | — |
| Expectancy | −€2.95 per trade | — |
| Average win / loss | €29.77 / −€27.72 | — |
| Payoff ratio | 1.074 | — |
| Max drawdown (realized) | — | **−6.34%** |
| Max drawdown (intratrade bound) | — | −6.45% |
| Positive years | 3 / 10 | — |
| Green months | 47 / 120 | — |
| Top-3 wins, share of gross profit | 1.7% | — |
| Largest single-pair share of net | — | — |
| Pairs with trades | 10 / 10 | — |
| Best / worst month | 2020-06 €352.68 / 2020-05 −€631.69 | — |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 997 | 948 |
| Wins | 454 | 384 |
| Losses | 543 | 564 |
| Net | −€834.29 | −€4,908.76 |
| Profit factor | 0.942 | 0.699 |
| Average trade | −€0.84 | −€5.18 |

## Per pair

| Pair | Trades | Net | Gross | PF | Swap | Max DD | Positive years | Share of net | Repro |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| USDJPY | 197 | €151.12 | €650.24 | 1.048 | −€437.88 | 8.82% | 5 | — | [`usdjpy`](usdjpy/RUN.md) |
| GBPUSD | 192 | €120.44 | €592.24 | 1.047 | −€437.24 | 3.90% | 5 | — | [`gbpusd`](gbpusd/RUN.md) |
| USDCAD | 197 | −€174.57 | €102.06 | 0.944 | −€221.27 | 7.09% | 5 | — | [`usdcad`](usdcad/RUN.md) |
| GBPJPY | 193 | −€306.13 | €66.62 | 0.891 | −€334.49 | 6.88% | 3 | — | [`gbpjpy`](gbpjpy/RUN.md) |
| AUDUSD | 183 | −€315.87 | €214.70 | 0.892 | −€503.09 | 6.08% | 3 | — | [`audusd`](audusd/RUN.md) |
| EURJPY | 197 | −€397.16 | €93.18 | 0.867 | −€440.30 | 5.94% | 5 | — | [`eurjpy`](eurjpy/RUN.md) |
| USDCHF | 192 | −€880.29 | −€231.34 | 0.717 | −€608.69 | 10.28% | 1 | — | [`usdchf`](usdchf/RUN.md) |
| EURUSD | 201 | −€1,000.68 | −€479.67 | 0.7 | −€479.97 | 11.04% | 1 | — | [`eurusd`](eurusd/RUN.md) |
| NZDUSD | 192 | −€1,035.42 | −€355.14 | 0.689 | −€655.02 | 11.03% | 2 | — | [`nzdusd`](nzdusd/RUN.md) |
| EURGBP | 201 | −€1,904.49 | −€1,436.25 | 0.439 | −€426.06 | 19.17% | 0 | — | [`eurgbp`](eurgbp/RUN.md) |

## Yearly

| Year | Trades | Wins | Win rate | Net (10 silos) | Return (€10k equal weight) |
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

## Method and limits

Each pair is an independent €10,000 cTrader run at 0.6% risk. Aggregate trade
metrics are computed from the union of all trades. Portfolio return and drawdown
are an equal-weight €10,000 portfolio: the mean of the ten silo balances at each
trade-close mark, starting at €10,000. This is a breadth test, not a margined
multi-symbol simulation. The intratrade bound applies every pair's interval
minimum equity at the same moment; it is a conservative upper bound, not the gate.

A rejected basket is a result. Do not drop losing pairs or tune on 2025.
