# Frozen run — US TECH 100 H1 2024-12-03 → 2024-12-05

Frozen from `/Users/hermogenesii/cAlgo/Data/LabRunner/runs/20261210T105128Z-CostProbe/report.html`.
Run folder: `20261210T105128Z-CostProbe`.

## Result

| Metric | Value |
|---|---:|
| Start → end balance | €10,000.00 → €10,228.21 |
| Net | **€228.21 (+2.28%)** |
| Gross before costs | €236.52 |
| Commission / swap | −€1.22 / −€7.09 |
| Fees | −€8.31 (3.6% of abs net) |
| Trades | 1 (1 W / 0 L) |
| Win rate | 100.00% |
| Profit factor | — |
| Expectancy | €228.21 per trade |
| Average win / loss | €228.21 / — |
| Payoff ratio | — |
| Max balance drawdown | +0.00% |
| Max equity drawdown (report) | +1.29% |
| Green months | 1 / 1 |
| Best / worst month | 2024-12 €228.21 / 2024-12 €228.21 |
| Top 3 wins, share of gross profit | 100.0% |

## Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 1 | 0 |
| Wins | 1 | 0 |
| Losses | 0 | 0 |
| Net | €228.21 | €0.00 |
| Profit factor | None | None |
| Max losing streak | 0 | 0 |
| Largest win | €228.21 | — |
| Largest loss | — | — |
| Average trade | €228.21 | — |

## Streaks

| | Trades | Start | End | Net |
|---|---:|---|---|---:|
| Longest losing | — | — | — | — |
| Longest winning | 1 | 2024-12-05 | 2024-12-05 | €228.21 |

## Monthly

| Month | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2024-12 | 1 | 1 | 100.0% | €228.21 |

## Yearly

| Year | Trades | Wins | Win rate | Net |
|---|---:|---:|---:|---:|
| 2024 | 1 | 1 | 100.0% | €228.21 |

## Parameters

Defaults from the source (no `params.json` in the run folder).

## Configuration

| Item | Value |
|---|---|
| Broker |  |
| cBot | CostProbe |
| Symbol / timeframe | US TECH 100 / h1 |
| Account | hedging, 1:100, EUR |
| Data | m1BarsFromServer (custom=False) |
| Spread | fixed 1 pip |
| Commission | usdPerMillionUsdVolume 30 |
| Source file | `/Users/hermogenesii/cAlgo/Sources/Robots/CostProbe/CostProbe/CostProbe.cs` |

## Internal checks

| Check | Pass |
|---|---|
| trades_match_report | yes |
| net_match_report | yes |
| profit_factor_match_report | NO |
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
- `costprobe.json`
- `RUN.md` — this file
- `SHA256SUMS` — file hashes
