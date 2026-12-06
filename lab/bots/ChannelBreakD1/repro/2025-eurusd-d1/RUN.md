# Frozen run — EURUSD D1 2025-01-01 → 2025-12-31

Frozen from `~/cAlgo/Data/cBots/ChannelBreakD1/e939f1bd-cfd6-4b38-9180-43c3303b65a8-Default/Backtesting/report.html`.
Run folder: `Backtesting`.

## Result

| Metric | Value |
|---|---:|
| Start → end balance | €10,000.00 → €9,586.18 |
| Net | **−€413.82 (−4.14%)** |
| Gross before costs | −€234.45 |
| Commission / swap | −€3.48 / −€175.89 |
| Fees | −€179.37 (43.3% of abs net) |
| Trades | 9 (3 W / 6 L) |
| Win rate | 33.33% |
| Profit factor | 0.281 |
| Expectancy | −€45.98 per trade |
| Average win / loss | €53.81 / −€95.88 |
| Payoff ratio | 0.561 |
| Max balance drawdown | −4.14% |
| Max equity drawdown (report) | +5.17% |
| Green months | 3 / 8 |
| Best / worst month | 2025-03 €48.88 / 2025-10 −€138.66 |
| Top 3 wins, share of gross profit | 100.0% |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 5 | 4 |
| Wins | 3 | 0 |
| Losses | 2 | 4 |
| Net | −€109.04 | −€304.78 |
| Profit factor | 0.597 | 0.0 |
| Max losing streak | 1 | 4 |
| Largest win | €85.22 | — |
| Largest loss | −€138.66 | −€96.09 |
| Average trade | −€21.81 | −€76.19 |

## Streaks

| | Trades | Start | End | Net |
|---|---:|---|---|---:|
| Longest losing | 3 | 2025-08-13 | 2025-12-03 | −€263.01 |
| Longest winning | 2 | 2025-03-26 | 2025-05-01 | €134.10 |

## Monthly

| Month | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2025-01 | 1 | 0 | 0.0% | −€96.09 |
| 2025-02 | 1 | 0 | 0.0% | −€131.81 |
| 2025-03 | 1 | 1 | 100.0% | €48.88 |
| 2025-05 | 2 | 1 | 50.0% | €0.88 |
| 2025-07 | 1 | 1 | 100.0% | €27.33 |
| 2025-08 | 1 | 0 | 0.0% | −€91.20 |
| 2025-10 | 1 | 0 | 0.0% | −€138.66 |
| 2025-12 | 1 | 0 | 0.0% | −€33.15 |

## Configuration

| Item | Value |
|---|---|
| Broker | Spotware |
| cBot | ChannelBreakD1 |
| Symbol / timeframe | EURUSD / D1 |
| Account | hedging, 1:100, EUR |
| Data | m1BarsFromServer (custom=False) |
| Spread | fixed 0.3 pip |
| Commission | usdPerMillionUsdVolume 30 |
| Source file | `~/cAlgo/Sources/Robots/ChannelBreakD1/ChannelBreakD1/ChannelBreakD1.cs` |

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
