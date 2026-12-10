# Runbook — Episode 02, TrendPullbackH4

> **Status: done without the desktop app.** Episode 02 was rebuilt from a
> headless backtest plus a bar export; the chart band is drawn from the run's
> own bars. No visual-mode run, no `Chart.TakeChartshot()`, no screen capture.
> The three cuts are in `out/pullback_2025_*`. This doc records what was run, so
> the next episode can repeat it in four commands instead of a click-path.

Episode 02 is one strategy and one run: `50/200 EMA pullback`, EUR/USD H4, 2025,
on a €10,000 demo. The frozen folder is
`lab/bots/TrendPullbackH4/repro/2025-eurusd-h4/`.

## What is actually needed

| | |
|---|---|
| Report | `Backtesting.Start` through the LabRunner plugin — headless |
| Chart | `bars.csv`, written by `lab/tools/barchart/BarExport.cs` in the same range |
| Settings | `params.json` from the run, re-serialised as `parameters.cbotset` by the freezer |
| Numbers | `summary.json`, re-frozen from the fresh `report.html` |

The old blocker was the picture: a capture is a screenshot of one machine and
only the GUI in visual mode can take it. `BarExport` removes that. It loads the
same range, asks the platform for the same two EMAs, and writes the rows; the
renderer draws them at the geometry a capture used to have.

## The four commands

```bash
# 1. the run itself (numbers). --build first time, restart if the bot is new
/usr/bin/python3 lab/tools/labrun.py --robot TrendPullbackH4 --symbol EURUSD \
    --timeframe h4 --start 2025-01-01 --end 2025-12-31 --balance 10000

# 2. the chart (bars + the platform's EMA values for the same range)
/usr/bin/python3 lab/tools/labrun.py --robot BarExport --symbol EURUSD \
    --timeframe h4 --start 2025-01-01 --end 2025-12-31
cp ~/BarExport/EURUSD-Hour4-*.csv lab/bots/TrendPullbackH4/repro/2025-eurusd-h4/bars.csv

# 3. freeze from the fresh report
/usr/bin/python3 lab/tools/freeze_run.py --bot TrendPullbackH4 \
    --report ~/cAlgo/Data/LabRunner/runs/<id>-TrendPullbackH4/report.html \
    --out lab/bots/TrendPullbackH4/repro/2025-eurusd-h4 --force

# 4. render + score
cd video
/usr/bin/python3 videokit/render.py --run ../lab/bots/TrendPullbackH4/repro/2025-eurusd-h4 \
    --aspect 9:16 --hook a --out ../out/pullback_2025_9x16.mp4
/usr/bin/python3 videokit/audio.py --film 01 --run ../lab/bots/TrendPullbackH4/repro/2025-eurusd-h4 \
    --video ../out/pullback_2025_9x16.mp4 --out ../out/pullback_2025_9x16_sound.mp4
```

Repeat step 4 for `4:5` and `16:9`. Muxing copies the video stream, so all three
sound cuts keep byte-identical video to their silent masters.

## Settings (these are what ran)

| | |
|---|---|
| Symbol / timeframe | EURUSD / H4 |
| Period | 2025-01-01 → 2025-12-31 |
| Balance | €10,000 |
| Prices | `m1BarsFromServer`, spread 0.3 pip, commission €30/M, swap on |
| Parameters | 50 / 200 EMA, ATR 14, 2.0× stop, risk 1%, max spread 2.0 pips |
| Source | `lab/bots/TrendPullbackH4/src/TrendPullbackH4.cs`, `283ddf78…`, `align.py --check` ok |

`LabRunner` passes no parameters: cTrader 5.9.162 ignores `parameterValues`, so
the bot's declared defaults *are* the run. That is why the settings above are
also the defaults in the source, and why a different set needs a generated
variant cBot rather than a flag.

## Numbers in the film

Net −€393.11 (−3.93%), 75 trades, 17W/58L, 22.67% win rate, PF 0.847, max DD
11.73%, fees −€798.61 (commission −€92.52, swap −€706.09), gross before costs
+€405.50, ending balance €9,606.89.

The story is the gap between gross and net: the strategy was green before costs
and the swap line ate it. Every number is read from `summary.json`.

## What changed from the old plan

- No `Chart.TakeChartshot()` and no visual-mode backtest. The bot's capture
  block is still in the source, default-off; it is no longer on the path.
- The chart is a **redraw** from the platform's bars and its own EMA values, not
  a screenshot of cTrader's window. The publish copy says so.
- The chart window slides in over the first six seconds: cTrader loaded ~201
  bars of warm-up, so the first frames have less than a full 504-bar window.
  That is the run's real history; the alternative (a longer EMA warm-up) would
  draw an EMA the bot never traded on.
