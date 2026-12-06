# Frozen run — EURGBP H4 2025-01-01 → 2025-12-31

Frozen from `~/cAlgo/Data/LabRunner/runs/20261206T115437Z-MeanRevEURGBP/report.html`.
Run folder: `20261206T115437Z-MeanRevEURGBP`.

## Result

| Metric | Value |
|---|---:|
| Start → end balance | €10,000.00 → €9,556.50 |
| Net | **−€443.50 (−4.44%)** |
| Gross before costs | −€154.69 |
| Commission / swap | −€92.88 / −€195.93 |
| Fees | −€288.81 (65.1% of abs net) |
| Trades | 44 (16 W / 28 L) |
| Win rate | 36.36% |
| Profit factor | 0.771 |
| Expectancy | −€10.08 per trade |
| Average win / loss | €93.26 / −€69.13 |
| Payoff ratio | 1.349 |
| Max balance drawdown | −6.23% |
| Max equity drawdown (report) | +6.88% |
| Green months | 4 / 12 |
| Best / worst month | 2025-11 €289.95 / 2025-01 −€227.97 |
| Top 3 wins, share of gross profit | 36.9% |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 19 | 25 |
| Wins | 6 | 10 |
| Losses | 13 | 15 |
| Net | −€271.41 | −€172.09 |
| Profit factor | 0.627 | 0.857 |
| Max losing streak | 5 | 6 |
| Largest win | €159.04 | €239.35 |
| Largest loss | −€132.95 | −€121.21 |
| Average trade | −€14.28 | −€6.88 |

## Streaks

| | Trades | Start | End | Net |
|---|---:|---|---|---:|
| Longest losing | 6 | 2025-02-18 | 2025-05-05 | −€428.28 |
| Longest winning | 5 | 2025-11-11 | 2025-11-24 | €313.80 |

## Monthly

| Month | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2025-01 | 2 | 0 | 0.0% | −€227.97 |
| 2025-02 | 4 | 2 | 50.0% | €40.51 |
| 2025-03 | 1 | 0 | 0.0% | −€132.95 |
| 2025-04 | 3 | 0 | 0.0% | −€206.95 |
| 2025-05 | 5 | 1 | 20.0% | €36.37 |
| 2025-06 | 1 | 0 | 0.0% | −€66.27 |
| 2025-07 | 5 | 3 | 60.0% | €208.29 |
| 2025-08 | 3 | 0 | 0.0% | −€53.36 |
| 2025-09 | 5 | 2 | 40.0% | −€110.59 |
| 2025-10 | 7 | 3 | 42.9% | −€50.82 |
| 2025-11 | 6 | 5 | 83.3% | €289.95 |
| 2025-12 | 2 | 0 | 0.0% | −€169.71 |

## Yearly

| Year | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2025 | 44 | 16 | 36.4% | −€443.50 |

## Parameters

| Parameter | Value |
|---|---:|
| BollingerPeriod | 20 |
| BollingerDeviation | 2 |
| AdxPeriod | 14 |
| AdxMax | 25 |
| AtrPeriod | 14 |
| AtrStopMultiplier | 1.5 |
| MaxBarsInTrade | 6 |
| RiskPercent | 1 |
| MaxSpreadPips | 2 |

## Configuration

| Item | Value |
|---|---|
| Broker |  |
| cBot | MeanRevEURGBP |
| Symbol / timeframe | EURGBP / h4 |
| Account | hedging, 1:100, EUR |
| Data | m1BarsFromServer (custom=False) |
| Spread | fixed 0.3 pip |
| Commission | usdPerMillionUsdVolume 30 |
| Source file | `~/cAlgo/Sources/Robots/MeanRevEURGBP/MeanRevEURGBP/MeanRevEURGBP.cs` |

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
