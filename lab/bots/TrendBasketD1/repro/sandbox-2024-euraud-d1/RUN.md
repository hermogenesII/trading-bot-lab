# Frozen run — EURAUD D1 2024-01-01 → 2024-12-31

Frozen from `~/cAlgo/Data/LabRunner/runs/20261206T121211Z-TrendBasketD1/report.html`.
Run folder: `20261206T121211Z-TrendBasketD1`.

## Result

| Metric | Value |
|---|---:|
| Start → end balance | €10,000.00 → €9,809.61 |
| Net | **−€190.39 (−1.90%)** |
| Gross before costs | −€157.42 |
| Commission / swap | −€1.80 / −€31.17 |
| Fees | −€32.97 (17.3% of abs net) |
| Trades | 6 (0 W / 6 L) |
| Win rate | 0.00% |
| Profit factor | 0.0 |
| Expectancy | −€31.73 per trade |
| Average win / loss | — / −€31.73 |
| Payoff ratio | — |
| Max balance drawdown | −1.90% |
| Max equity drawdown (report) | +2.19% |
| Green months | 0 / 5 |
| Best / worst month | 2024-07 −€16.62 / 2024-08 −€66.11 |
| Top 3 wins, share of gross profit | 0.0% |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 3 | 3 |
| Wins | 0 | 0 |
| Losses | 3 | 3 |
| Net | −€113.89 | −€76.50 |
| Profit factor | 0.0 | 0.0 |
| Max losing streak | 3 | 3 |
| Largest win | — | — |
| Largest loss | −€66.11 | −€35.24 |
| Average trade | −€37.96 | −€25.50 |

## Streaks

| | Trades | Start | End | Net |
|---|---:|---|---|---:|
| Longest losing | 6 | 2024-03-07 | 2024-08-08 | −€190.39 |
| Longest winning | — | — | — | — |

## Monthly

| Month | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2024-03 | 1 | 0 | 0.0% | −€42.66 |
| 2024-04 | 1 | 0 | 0.0% | −€35.24 |
| 2024-05 | 1 | 0 | 0.0% | −€29.76 |
| 2024-07 | 2 | 0 | 0.0% | −€16.62 |
| 2024-08 | 1 | 0 | 0.0% | −€66.11 |

## Yearly

| Year | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2024 | 6 | 0 | 0.0% | −€190.39 |

## Parameters

| Parameter | Value |
|---|---:|
| EntryPeriod | 55 |
| ExitPeriod | 20 |
| AtrPeriod | 20 |
| InitialStopAtr | 2 |
| TrailingStopAtr | 2 |
| RiskPercent | 0.6 |
| MaxSpreadPips | 2 |

## Configuration

| Item | Value |
|---|---|
| Broker |  |
| cBot | TrendBasketD1 |
| Symbol / timeframe | EURAUD / D1 |
| Account | hedging, 1:100, EUR |
| Data | m1BarsFromServer (custom=False) |
| Spread | fixed 0.3 pip |
| Commission | usdPerMillionUsdVolume 30 |
| Source file | `~/cAlgo/Sources/Robots/TrendBasketD1/TrendBasketD1/TrendBasketD1.cs` |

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
