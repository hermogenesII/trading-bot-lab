# Basket — MeanRevBasketD1 D1 2015-01-01 → 2024-12-31

**Tier: `rejected`**

- Pairs: EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, EURGBP, EURJPY, GBPJPY
- Configuration: BollingerPeriod=20, BollingerDeviation=2.0, AdxPeriod=14, AdxMax=25.0, AtrPeriod=14, AtrStopMultiplier=2.0, MaxBarsInTrade=3, RiskPercent=0.6, MaxSpreadPips=2.0
- Costs: €10,000 per pair, 0.3 pip spread, €30/M commission, swap on
- Completed: 2026-12-07T13:23:21.565113Z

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

## Aggregate

| Metric | 10 × €10,000 silos | Equal-weight €10,000 portfolio |
|---|---:|---:|
| Net | **−€2,412.56** | −€241.26 (−2.41%) |
| Gross before costs | −€431.48 | −€43.15 |
| Gross per trade (95% CI) | **−€0.41** [−€2.28, €1.46] | — |
| Gross per trade, year-clustered 95% CI | — | [−€2.75, €1.92] |
| Cost per trade (commission + swap) | €1.90 | — |
| Commission / swap | −€240.62 / −€1,740.46 | −€24.06 / −€174.05 |
| Trades | 1044 (482 W / 562 L) | — |
| Win rate | 46.17% | — |
| Profit factor | 0.825 | — |
| Expectancy | −€2.31 per trade | — |
| Average win / loss | €23.60 / −€24.53 | — |
| Payoff ratio | 0.962 | — |
| Max drawdown (realized) | — | **−2.50%** |
| Max drawdown (intratrade bound) | — | −2.66% |
| Positive years | 2 / 10 | — |
| Green months | 53 / 119 | — |
| Top-3 wins, share of gross profit | 2.9% | — |
| Largest single-pair share of net | — | — |
| Pairs with trades | 10 / 10 | — |
| Best / worst month | 2018-11 €233.25 / 2020-06 −€393.61 | — |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 511 | 533 |
| Wins | 244 | 238 |
| Losses | 267 | 295 |
| Net | −€732.15 | −€1,680.41 |
| Profit factor | 0.888 | 0.769 |
| Average trade | −€1.43 | −€3.15 |

## Per pair

| Pair | Trades | Net | Gross | PF | Swap | Max DD | Positive years | Share of net | Repro |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| EURGBP | 106 | €344.84 | €576.32 | 1.312 | −€202.86 | 2.01% | 7 | — | [`eurgbp`](eurgbp/RUN.md) |
| USDJPY | 94 | €189.85 | €455.84 | 1.14 | −€230.91 | 2.42% | 5 | — | [`usdjpy`](usdjpy/RUN.md) |
| AUDUSD | 106 | €32.09 | €218.35 | 1.025 | −€169.92 | 3.83% | 4 | — | [`audusd`](audusd/RUN.md) |
| EURUSD | 107 | −€64.30 | €180.61 | 0.949 | −€220.31 | 2.54% | 6 | — | [`eurusd`](eurusd/RUN.md) |
| GBPUSD | 126 | −€256.14 | −€44.59 | 0.844 | −€187.99 | 4.43% | 3 | — | [`gbpusd`](gbpusd/RUN.md) |
| USDCHF | 103 | −€297.78 | −€69.03 | 0.795 | −€205.61 | 4.49% | 3 | — | [`usdchf`](usdchf/RUN.md) |
| NZDUSD | 89 | −€477.82 | −€284.88 | 0.577 | −€181.16 | 4.89% | 3 | — | [`nzdusd`](nzdusd/RUN.md) |
| USDCAD | 107 | −€535.83 | −€432.40 | 0.617 | −€73.35 | 5.36% | 3 | — | [`usdcad`](usdcad/RUN.md) |
| EURJPY | 103 | −€604.44 | −€440.42 | 0.586 | −€138.64 | 6.12% | 2 | — | [`eurjpy`](eurjpy/RUN.md) |
| GBPJPY | 103 | −€743.03 | −€591.28 | 0.564 | −€129.71 | 8.20% | 3 | — | [`gbpjpy`](gbpjpy/RUN.md) |

## Yearly

| Year | Trades | Wins | Win rate | Net (10 silos) | Return (€10k equal weight) |
|---|---:|---:|---:|---:|---:|
| 2015 | 98 | 41 | 41.8% | −€328.74 | −0.33% |
| 2016 | 103 | 47 | 45.6% | −€271.95 | −0.27% |
| 2017 | 103 | 42 | 40.8% | −€420.50 | −0.42% |
| 2018 | 107 | 47 | 43.9% | −€407.05 | −0.41% |
| 2019 | 93 | 45 | 48.4% | −€237.24 | −0.24% |
| 2020 | 110 | 43 | 39.1% | −€700.62 | −0.70% |
| 2021 | 119 | 60 | 50.4% | €169.35 | +0.17% |
| 2022 | 101 | 48 | 47.5% | −€186.97 | −0.19% |
| 2023 | 112 | 66 | 58.9% | €498.80 | +0.50% |
| 2024 | 98 | 43 | 43.9% | −€527.64 | −0.53% |

## Method and limits

Each pair is an independent €10,000 cTrader run at 0.6% risk. Aggregate trade
metrics are computed from the union of all trades. Portfolio return and drawdown
are an equal-weight €10,000 portfolio: the mean of the ten silo balances at each
trade-close mark, starting at €10,000. This is a breadth test, not a margined
multi-symbol simulation. The intratrade bound applies every pair's interval
minimum equity at the same moment; it is a conservative upper bound, not the gate.

A rejected basket is a result. Do not drop losing pairs or tune on 2025.
