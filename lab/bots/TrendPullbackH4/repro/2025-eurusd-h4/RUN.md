# Frozen run — EURUSD H4 2025-01-01 → 2025-12-31

Frozen from `/Users/hermogenesii/cAlgo/Data/LabRunner/runs/20261210T025819Z-TrendPullbackH4/report.html`.
Run folder: `20261210T025819Z-TrendPullbackH4`.

## Result

| Metric | Value |
|---|---:|
| Start → end balance | €10,000.00 → €9,606.89 |
| Net | **−€393.11 (−3.93%)** |
| Gross before costs | €405.50 |
| Commission / swap | −€92.52 / −€706.09 |
| Fees | −€798.61 (203.2% of abs net) |
| Trades | 75 (17 W / 58 L) |
| Win rate | 22.67% |
| Profit factor | 0.847 |
| Expectancy | −€5.24 per trade |
| Average win / loss | €128.35 / −€44.40 |
| Payoff ratio | 2.891 |
| Max balance drawdown | −11.73% |
| Max equity drawdown (report) | +15.40% |
| Green months | 5 / 12 |
| Best / worst month | 2025-04 €632.01 / 2025-10 −€437.80 |
| Top 3 wins, share of gross profit | 70.1% |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 50 | 25 |
| Wins | 12 | 5 |
| Losses | 38 | 20 |
| Net | €265.37 | −€658.48 |
| Profit factor | 1.152 | 0.206 |
| Max losing streak | 10 | 8 |
| Largest win | €877.40 | €76.99 |
| Largest loss | −€113.67 | −€100.26 |
| Average trade | €5.31 | −€26.34 |

## Streaks

| | Trades | Start | End | Net |
|---|---:|---|---|---:|
| Longest losing | 10 | 2025-09-24 | 2025-10-21 | −€386.73 |
| Longest winning | 2 | 2025-08-14 | 2025-08-18 | €23.31 |

## Monthly

| Month | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2025-01 | 7 | 1 | 14.3% | −€156.08 |
| 2025-02 | 9 | 2 | 22.2% | −€370.79 |
| 2025-03 | 2 | 1 | 50.0% | €420.48 |
| 2025-04 | 6 | 1 | 16.7% | €632.01 |
| 2025-05 | 4 | 1 | 25.0% | −€129.44 |
| 2025-06 | 3 | 1 | 33.3% | €38.70 |
| 2025-07 | 4 | 1 | 25.0% | €75.14 |
| 2025-08 | 10 | 2 | 20.0% | −€274.56 |
| 2025-09 | 9 | 2 | 22.2% | −€187.68 |
| 2025-10 | 11 | 1 | 9.1% | −€437.80 |
| 2025-11 | 5 | 2 | 40.0% | −€106.46 |
| 2025-12 | 5 | 2 | 40.0% | €103.37 |

## Yearly

| Year | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2025 | 75 | 17 | 22.7% | −€393.11 |

## Parameters

| Parameter | Value |
|---|---:|
| FastEmaPeriod | 50 |
| SlowEmaPeriod | 200 |
| AtrPeriod | 14 |
| AtrStopMultiplier | 2 |
| RiskPercent | 1 |
| MaxSpreadPips | 2 |
| CaptureFrames | False |
| CaptureEveryNBars | 2 |
| CaptureFolder |  |

## Configuration

| Item | Value |
|---|---|
| Broker |  |
| cBot | TrendPullbackH4 |
| Symbol / timeframe | EURUSD / h4 |
| Account | hedging, 1:100, EUR |
| Data | m1BarsFromServer (custom=False) |
| Spread | fixed 0.3 pip |
| Commission | usdPerMillionUsdVolume 30 |
| Source file | `/Users/hermogenesii/cAlgo/Sources/Robots/TrendPullbackH4/TrendPullbackH4/TrendPullbackH4.cs` |

## Internal checks

| Check | Pass |
|---|---|
| trades_match_report | yes |
| net_match_report | yes |
| profit_factor_match_report | yes |
| losing_streak_match_report | yes |

## Reproducibility note

Spotware's server-side M1 history is revised over time. Re-running the same
code and `.cbotset` later can produce a slightly different trade path and a
result a few euros away. This folder is the canonical run: quote its numbers,
and say that another broker's data and costs will differ.

## Files

- `report.html`
- `parameters.cbotset`
- `params.json`
- `source.cs`
- `trades.csv`
- `monthly.csv`
- `summary.json`
- `RUN.md` — this file
- `SHA256SUMS` — file hashes
