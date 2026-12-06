# Frozen run — EURUSD H1 2024-01-01 → 2024-12-31

Frozen from `~/cAlgo/Data/cBots/TrendRiderBot/ab8b6482-8beb-465f-8315-1b3281843ad6-Default/Backtesting/report.html`.
Run folder: `Backtesting`.

## Result

| Metric | Value |
|---|---:|
| Start → end balance | €1,000.00 → €759.62 |
| Net | **−€240.38 (−24.04%)** |
| Gross before costs | −€161.15 |
| Commission / swap | −€35.46 / −€43.77 |
| Fees | −€79.23 (33.0% of abs net) |
| Trades | 114 (34 W / 80 L) |
| Win rate | 29.82% |
| Profit factor | 0.675 |
| Expectancy | −€2.11 per trade |
| Average win / loss | €14.67 / −€9.24 |
| Payoff ratio | 1.588 |
| Max balance drawdown | −28.62% |
| Max equity drawdown (report) | +29.14% |
| Green months | 3 / 12 |
| Best / worst month | 2024-09 €14.93 / 2024-04 −€105.42 |
| Top 3 wins, share of gross profit | 11.9% |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 56 | 58 |
| Wins | 11 | 23 |
| Losses | 45 | 35 |
| Net | −€296.02 | €55.64 |
| Profit factor | 0.321 | 1.184 |
| Max losing streak | 20 | 10 |
| Largest win | €17.40 | €20.18 |
| Largest loss | −€21.88 | −€15.54 |
| Average trade | −€5.29 | €0.96 |

## Streaks

| | Trades | Start | End | Net |
|---|---:|---|---|---:|
| Longest losing | 13 | 2024-04-18 | 2024-05-09 | −€129.18 |
| Longest winning | 4 | 2024-08-28 | 2024-09-13 | €52.40 |

## Monthly

| Month | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2024-01 | 11 | 4 | 36.4% | −€0.67 |
| 2024-02 | 10 | 2 | 20.0% | −€62.98 |
| 2024-03 | 8 | 3 | 37.5% | −€2.87 |
| 2024-04 | 13 | 1 | 7.7% | −€105.42 |
| 2024-05 | 9 | 3 | 33.3% | −€15.55 |
| 2024-06 | 14 | 4 | 28.6% | −€22.78 |
| 2024-07 | 6 | 3 | 50.0% | €11.07 |
| 2024-08 | 10 | 3 | 30.0% | −€20.63 |
| 2024-09 | 9 | 4 | 44.4% | €14.93 |
| 2024-10 | 8 | 2 | 25.0% | −€33.95 |
| 2024-11 | 7 | 2 | 28.6% | −€4.07 |
| 2024-12 | 9 | 3 | 33.3% | €2.54 |

## Configuration

| Item | Value |
|---|---|
| Broker | Spotware |
| cBot | TrendRiderBot |
| Symbol / timeframe | EURUSD / h1 |
| Account | hedging, 1:100, EUR |
| Data | m1BarsFromServer (custom=False) |
| Spread | fixed 0.3 pip |
| Commission | usdPerMillionUsdVolume 30 |
| Source file | `~/cAlgo/Sources/Robots/TrendRiderBot/TrendRiderBot/TrendRiderBot.cs` |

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
- `log.txt`
- `events.json`
- `source.cs`
- `trades.csv`
- `monthly.csv`
- `summary.json`
- `RUN.md` — this file
- `SHA256SUMS` — file hashes
