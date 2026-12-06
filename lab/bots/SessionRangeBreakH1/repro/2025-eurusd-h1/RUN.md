# Frozen run — EURUSD H1 2025-01-01 → 2025-12-31

Frozen from `~/cAlgo/Data/LabRunner/runs/20261206T113716Z-SessionRangeBreakH1/report.html`.
Run folder: `20261206T113716Z-SessionRangeBreakH1`.

## Result

| Metric | Value |
|---|---:|
| Start → end balance | €10,000.00 → €7,949.58 |
| Net | **−€2,050.42 (−20.50%)** |
| Gross before costs | −€1,178.66 |
| Commission / swap | −€871.76 / €0.00 |
| Fees | −€871.76 (42.5% of abs net) |
| Trades | 235 (88 W / 147 L) |
| Win rate | 37.45% |
| Profit factor | 0.86 |
| Expectancy | −€8.73 per trade |
| Average win / loss | €143.63 / −€99.93 |
| Payoff ratio | 1.437 |
| Max balance drawdown | −25.47% |
| Max equity drawdown (report) | +25.73% |
| Green months | 3 / 12 |
| Best / worst month | 2025-07 €552.99 / 2025-01 −€854.48 |
| Top 3 wins, share of gross profit | 7.9% |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 121 | 114 |
| Wins | 50 | 38 |
| Losses | 71 | 76 |
| Net | €523.64 | −€2,574.06 |
| Profit factor | 1.073 | 0.657 |
| Max losing streak | 7 | 8 |
| Largest win | €449.60 | €329.88 |
| Largest loss | −€497.39 | −€255.03 |
| Average trade | €4.33 | −€22.58 |

## Streaks

| | Trades | Start | End | Net |
|---|---:|---|---|---:|
| Longest losing | 7 | 2025-01-15 | 2025-01-24 | −€760.47 |
| Longest winning | 4 | 2025-05-13 | 2025-05-19 | €377.12 |

## Monthly

| Month | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2025-01 | 21 | 6 | 28.6% | −€854.48 |
| 2025-02 | 19 | 9 | 47.4% | €231.95 |
| 2025-03 | 21 | 8 | 38.1% | −€175.68 |
| 2025-04 | 19 | 7 | 36.8% | −€154.27 |
| 2025-05 | 18 | 8 | 44.4% | −€105.77 |
| 2025-06 | 17 | 6 | 35.3% | −€373.23 |
| 2025-07 | 18 | 8 | 44.4% | €552.99 |
| 2025-08 | 19 | 8 | 42.1% | −€23.68 |
| 2025-09 | 21 | 8 | 38.1% | €80.13 |
| 2025-10 | 22 | 8 | 36.4% | −€420.21 |
| 2025-11 | 19 | 7 | 36.8% | −€25.34 |
| 2025-12 | 21 | 5 | 23.8% | −€782.83 |

## Yearly

| Year | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2025 | 235 | 88 | 37.4% | −€2,050.42 |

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
| Symbol / timeframe | EURUSD / h1 |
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
