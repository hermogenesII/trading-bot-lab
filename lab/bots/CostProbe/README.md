# CostProbe

This is a cost inventory cBot, not a strategy candidate. It is guarded to run
only in backtests. On start it opens one long position at the chart symbol's
minimum volume and reads the symbol fields into `CostProbe.json`. It makes no
subsequent trading decisions. At the backtest end it closes only that probe
position so the frozen report records realized commissions and swaps.

The cTrader 5.9.162 API exposes commission as `Symbol.Commission` (with
`Symbol.CommissionType`), rather than `Symbol.Info.Commission`. The JSON also
records `Symbol.Leverage` as requested; that API property builds with an
obsolescence warning and cTrader recommends `DynamicLeverage` for newer code.

## Probe runs

Run each row separately through LabRunner, and freeze it before starting the
next row. All runs use a €10,000 backtest balance, H1 bars, 2024-12-03 through
2024-12-05 (two calendar days), and the LabRunner commission assumption of
USD 30 per USD 1 million volume. `spread` in the CLI is in cTrader pips; the
listed price-unit value is the intended spread and the CLI value is its
conversion using the measured pip size.

| Exact symbol | Snapshot in `research/universe.md` | Probe spread assumption | CLI spread |
|---|---:|---:|---:|
| `US 500` | 0.3 index points | 0.5 index points | 0.5 |
| `US TECH 100` | 0.7 index points | 1.0 index point | 1.0 |
| `GERMANY 40` | 0.4 index points | 0.5 index points | 0.5 |
| `BTCUSD` | no quote; snapshot not measurable | USD 500 fixed stress spread; no snapshot comparison is possible | 5000 |
| `ETHUSD` | 0.61 price units | 0.80 price units | 8.0 |

Each run writes `CostProbe.json` under the cBot's data folder at
`~/cAlgo/Data/cBots/CostProbe/CostProbe.json`.
LabRunner clears the previous JSON before it queues a run, then the freezer
copies and validates the new file into that run's frozen folder. The frozen
`summary.json` values `commissions` and `swaps` are the costs realized by the
backtest. The commission amount uses the LabRunner USD 30/million setting;
the symbol's commission value and model are separately preserved in
`costprobe.json`.

`XAUUSD` is not included in this five-symbol probe request. No strategy batch
or strategy backtest is part of this cBot.
