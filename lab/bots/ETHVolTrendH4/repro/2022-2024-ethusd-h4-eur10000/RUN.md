# Frozen run — ETHUSD H4 2022-01-01 → 2024-12-31

Frozen from `/Users/hermogenesii/cAlgo/Data/LabRunner/runs/20261212T090000Z-ETHVolTrendH4/report.html`.
Run folder: `20261212T090000Z-ETHVolTrendH4`.

## Result

| Metric | Value |
|---|---:|
| Start → end balance | €10,000.00 → €12,448.48 |
| Net | **€2,448.48 (+24.48%)** |
| Gross before costs | €2,467.70 |
| Commission / swap | −€19.22 / €0.00 |
| Fees | −€19.22 (0.8% of abs net) |
| Trades | 122 (50 W / 72 L) |
| Win rate | 40.98% |
| Profit factor | 1.716 |
| Expectancy | €20.07 per trade |
| Average win / loss | €117.35 / −€47.49 |
| Payoff ratio | 2.471 |
| Max balance drawdown | −7.34% |
| Max equity drawdown (report) | +8.94% |
| Green months | 23 / 36 |
| Best / worst month | 2024-03 €745.66 / 2023-05 −€197.79 |
| Top 3 wins, share of gross profit | 33.2% |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 63 | 59 |
| Wins | 25 | 25 |
| Losses | 38 | 34 |
| Net | €1,834.53 | €613.95 |
| Profit factor | 2.06 | 1.363 |
| Max losing streak | 4 | 12 |
| Largest win | €766.25 | €311.47 |
| Largest loss | −€71.78 | −€92.18 |
| Average trade | €29.12 | €10.41 |

## Streaks

| | Trades | Start | End | Net |
|---|---:|---|---|---:|
| Longest losing | 6 | 2023-04-26 | 2023-06-06 | −€268.22 |
| Longest winning | 5 | 2024-01-12 | 2024-03-11 | €1,197.38 |

## Monthly

| Month | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2022-01 | 4 | 2 | 50.0% | €91.62 |
| 2022-02 | 5 | 2 | 40.0% | −€86.34 |
| 2022-03 | 4 | 2 | 50.0% | €87.62 |
| 2022-04 | 4 | 1 | 25.0% | −€143.35 |
| 2022-05 | 2 | 1 | 50.0% | €163.15 |
| 2022-06 | 2 | 1 | 50.0% | €177.81 |
| 2022-07 | 3 | 1 | 33.3% | €88.66 |
| 2022-08 | 4 | 2 | 50.0% | €97.43 |
| 2022-09 | 3 | 2 | 66.7% | €126.66 |
| 2022-10 | 2 | 0 | 0.0% | −€100.89 |
| 2022-11 | 4 | 2 | 50.0% | €93.90 |
| 2022-12 | 3 | 1 | 33.3% | −€67.57 |
| 2023-01 | 4 | 1 | 25.0% | €448.76 |
| 2023-02 | 6 | 1 | 16.7% | −€156.96 |
| 2023-03 | 4 | 1 | 25.0% | −€173.54 |
| 2023-04 | 3 | 1 | 33.3% | −€7.73 |
| 2023-05 | 4 | 0 | 0.0% | −€197.79 |
| 2023-06 | 4 | 2 | 50.0% | €36.77 |
| 2023-07 | 3 | 1 | 33.3% | −€111.57 |
| 2023-08 | 4 | 1 | 25.0% | €107.28 |
| 2023-09 | 3 | 0 | 0.0% | −€132.10 |
| 2023-10 | 2 | 2 | 100.0% | €85.16 |
| 2023-11 | 3 | 1 | 33.3% | €470.19 |
| 2023-12 | 4 | 1 | 25.0% | −€54.06 |
| 2024-01 | 3 | 2 | 66.7% | €192.63 |
| 2024-02 | 2 | 2 | 100.0% | €215.63 |
| 2024-03 | 3 | 2 | 66.7% | €745.66 |
| 2024-04 | 1 | 1 | 100.0% | €38.97 |
| 2024-05 | 5 | 3 | 60.0% | €119.32 |
| 2024-06 | 3 | 0 | 0.0% | −€190.00 |
| 2024-07 | 3 | 2 | 66.7% | €61.89 |
| 2024-08 | 3 | 1 | 33.3% | €199.87 |
| 2024-09 | 3 | 2 | 66.7% | €88.50 |
| 2024-10 | 5 | 2 | 40.0% | −€128.07 |
| 2024-11 | 3 | 1 | 33.3% | €185.52 |
| 2024-12 | 4 | 3 | 75.0% | €75.45 |

## Yearly

| Year | Trades | Wins | Win rate | Gross | Net |
|---|---:|---:|---:|---:|---:|
| 2022 | 40 | 17 | 42.5% | €533.06 | €528.70 |
| 2023 | 44 | 12 | 27.3% | €324.77 | €314.41 |
| 2024 | 38 | 21 | 55.3% | €1,609.87 | €1,605.37 |

## Parameters

Defaults from the source (no `params.json` in the run folder).

## Configuration

| Item | Value |
|---|---|
| Broker |  |
| cBot | ETHVolTrendH4 |
| Symbol / timeframe | ETHUSD / h4 |
| Account | hedging, 1:100, EUR |
| Data | m1BarsFromServer (custom=False) |
| Spread | fixed 8 pip |
| Commission | usdPerMillionUsdVolume 30 |
| Source file | `/Users/hermogenesii/cAlgo/Sources/Robots/ETHVolTrendH4/ETHVolTrendH4/ETHVolTrendH4.cs` |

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
- `run.txt`
- `params.json`
- `source.cs`
- `trades.csv`
- `monthly.csv`
- `summary.json`
- `RUN.md` — this file
- `SHA256SUMS` — file hashes
