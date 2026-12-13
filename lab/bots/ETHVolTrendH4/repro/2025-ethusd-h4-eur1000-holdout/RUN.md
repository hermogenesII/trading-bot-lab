# Frozen run — ETHUSD H4 2025-01-01 → 2025-12-31

Frozen from `/Users/hermogenesii/cAlgo/Data/LabRunner/runs/20261213T120000Z-ETHVolTrendH4-HOLDOUT2/report.html`.
Run folder: `20261213T120000Z-ETHVolTrendH4-HOLDOUT2`.

## Result

| Metric | Value |
|---|---:|
| Start → end balance | €1,000.00 → €1,055.52 |
| Net | **€55.52 (+5.55%)** |
| Gross before costs | €55.58 |
| Commission / swap | −€0.06 / €0.00 |
| Fees | −€0.06 (0.1% of abs net) |
| Trades | 36 (14 W / 22 L) |
| Win rate | 38.89% |
| Profit factor | 1.694 |
| Expectancy | €1.54 per trade |
| Average win / loss | €9.68 / −€3.64 |
| Payoff ratio | 2.662 |
| Max balance drawdown | −2.05% |
| Max equity drawdown (report) | −4.18% |
| Green months | 7 / 12 |
| Best / worst month | 2025-07 €42.56 / 2025-06 −€16.01 |
| Top 3 wins, share of gross profit | 64.5% |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 15 | 21 |
| Wins | 6 | 8 |
| Losses | 9 | 13 |
| Net | €56.47 | −€0.95 |
| Profit factor | 2.599 | 0.979 |
| Max losing streak | 4 | 7 |
| Largest win | €46.76 | €10.95 |
| Largest loss | −€5.05 | −€5.67 |
| Average trade | €3.76 | −€0.05 |

## Streaks

| | Trades | Start | End | Net |
|---|---:|---|---|---:|
| Longest losing | 5 | 2025-05-25 | 2025-06-23 | −€21.02 |
| Longest winning | 2 | 2025-02-11 | 2025-03-02 | €7.55 |

## Monthly

| Month | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2025-01 | 3 | 1 | 33.3% | −€2.31 |
| 2025-02 | 1 | 1 | 100.0% | €7.09 |
| 2025-03 | 4 | 1 | 25.0% | −€10.60 |
| 2025-04 | 5 | 3 | 60.0% | €2.87 |
| 2025-05 | 2 | 1 | 50.0% | €24.67 |
| 2025-06 | 4 | 0 | 0.0% | −€16.01 |
| 2025-07 | 3 | 2 | 66.7% | €42.56 |
| 2025-08 | 4 | 1 | 25.0% | €2.70 |
| 2025-09 | 1 | 0 | 0.0% | −€4.35 |
| 2025-10 | 3 | 2 | 66.7% | €3.16 |
| 2025-11 | 2 | 2 | 100.0% | €19.92 |
| 2025-12 | 4 | 0 | 0.0% | −€14.18 |

## Yearly

| Year | Trades | Wins | Win rate | Gross | Net |
|---|---:|---:|---:|---:|---:|
| 2025 | 36 | 14 | 38.9% | €55.58 | €55.52 |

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

**Drawdown measures:** report equity drawdown is −4.18%; `summary.json` max drawdown is
−2.05% balance drawdown. The in-sample −7.34% was also balance drawdown.

**Concentration denominator:** use positive trade-level gross profit (€135.61).
The best month is 31.4% and the best trade is 34.5% of that denominator.

**Conversion caveat:** EUR amounts use the EURUSD rate at the end of the backtest
window: 1.0400 for the 2022-2024 in-sample run, 1.1745 for the 2025 holdout. The engine
uses one rate per run, so EUR amounts are comparable only within a run. Do not compare
EUR figures across runs with different windows without normalising to USD.

Spotware's server-side M1 history is revised over time. Re-running the same
code and `.cbotset` later can produce a slightly different trade path and a
result a few euros away. This folder is the canonical run: quote its numbers,
and say that another broker's data and costs will differ.

## Files

- `report.html`
- `parameters.cbotset`
- `cbot-log.txt`
- `run.txt`
- `params.json`
- `source.cs`
- `trades.csv`
- `monthly.csv`
- `summary.json`
- `ethvoltrend.json`
- `RUN.md` — this file
- `SHA256SUMS` — file hashes
