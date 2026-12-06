# Frozen run — GBPUSD H1 2025-01-01 → 2025-12-31

Frozen from `~/cAlgo/Data/LabRunner/runs/20261206T114319Z-SessionRangeBreakH1/report.html`.
Run folder: `20261206T114319Z-SessionRangeBreakH1`.

## Result

| Metric | Value |
|---|---:|
| Start → end balance | €10,000.00 → €6,321.95 |
| Net | **−€3,678.05 (−36.78%)** |
| Gross before costs | −€2,889.43 |
| Commission / swap | −€788.62 / €0.00 |
| Fees | −€788.62 (21.4% of abs net) |
| Trades | 246 (84 W / 162 L) |
| Win rate | 34.15% |
| Profit factor | 0.74 |
| Expectancy | −€14.95 per trade |
| Average win / loss | €124.81 / −€87.42 |
| Payoff ratio | 1.428 |
| Max balance drawdown | −39.61% |
| Max equity drawdown (report) | +40.06% |
| Green months | 4 / 12 |
| Best / worst month | 2025-08 €328.89 / 2025-01 −€1,305.18 |
| Top 3 wins, share of gross profit | 6.3% |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 123 | 123 |
| Wins | 45 | 39 |
| Losses | 78 | 84 |
| Net | −€525.34 | −€3,152.71 |
| Profit factor | 0.922 | 0.573 |
| Max losing streak | 9 | 11 |
| Largest win | €250.18 | €203.66 |
| Largest loss | −€437.27 | −€216.14 |
| Average trade | −€4.27 | −€25.63 |

## Streaks

| | Trades | Start | End | Net |
|---|---:|---|---|---:|
| Longest losing | 11 | 2025-01-09 | 2025-01-23 | −€1,430.67 |
| Longest winning | 4 | 2025-02-03 | 2025-02-06 | €642.05 |

## Monthly

| Month | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2025-01 | 22 | 4 | 18.2% | −€1,305.18 |
| 2025-02 | 19 | 10 | 52.6% | €260.79 |
| 2025-03 | 21 | 9 | 42.9% | €18.92 |
| 2025-04 | 18 | 7 | 38.9% | −€21.40 |
| 2025-05 | 18 | 6 | 33.3% | −€5.69 |
| 2025-06 | 20 | 5 | 25.0% | −€936.91 |
| 2025-07 | 23 | 10 | 43.5% | €46.61 |
| 2025-08 | 20 | 8 | 40.0% | €328.89 |
| 2025-09 | 21 | 6 | 28.6% | −€505.23 |
| 2025-10 | 22 | 7 | 31.8% | −€577.81 |
| 2025-11 | 20 | 6 | 30.0% | −€434.84 |
| 2025-12 | 22 | 6 | 27.3% | −€546.20 |

## Yearly

| Year | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2025 | 246 | 84 | 34.1% | −€3,678.05 |

## Parameters

| Parameter | Value |
|---|---:|
| RangeStartHour | 0 |
| RangeEndHour | 7 |
| TradeEndHour | 16 |
| ExitHour | 20 |
| AtrPeriod | 14 |
| AtrStopMultiplier | 1.5 |
| TargetR | 2 |
| RiskPercent | 1 |
| MaxSpreadPips | 2 |

## Configuration

| Item | Value |
|---|---|
| Broker |  |
| cBot | SessionRangeBreakH1 |
| Symbol / timeframe | GBPUSD / h1 |
| Account | hedging, 1:100, EUR |
| Data | m1BarsFromServer (custom=False) |
| Spread | fixed 0.3 pip |
| Commission | usdPerMillionUsdVolume 30 |
| Source file | `~/cAlgo/Sources/Robots/SessionRangeBreakH1/SessionRangeBreakH1/SessionRangeBreakH1.cs` |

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
- `params.json`
- `source.cs`
- `trades.csv`
- `monthly.csv`
- `summary.json`
- `RUN.md` — this file
- `SHA256SUMS` — file hashes
