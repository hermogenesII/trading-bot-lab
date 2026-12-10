# barchart — the run's chart as data, not a screenshot

`BarExport` is a cBot that trades nothing. It loads one range through the normal
backtest engine and writes the bars, plus the two EMA values the strategy itself
used:

```
time,open,high,low,close,ema_fast,ema_slow
2024-11-13T14:00:00,1.06366,1.06379,1.05558,1.05689,1.05689,1.05689
```

The EMAs come from `Indicators.ExponentialMovingAverage(Bars.ClosePrices, n)` —
the platform's own indicator, evaluated inside the run. A renderer that computed
its own EMA would draw a chart the bot never traded on.

## Run it

```bash
cp lab/tools/barchart/BarExport.cs ~/cAlgo/Sources/Robots/BarExport/BarExport/
sed 's/TrendPullbackH4/BarExport/' \
  ~/cAlgo/Sources/Robots/TrendPullbackH4/TrendPullbackH4/TrendPullbackH4.csproj \
  > ~/cAlgo/Sources/Robots/BarExport/BarExport/BarExport.csproj
cd ~/cAlgo/Sources/Robots/BarExport/BarExport && /usr/local/share/dotnet/dotnet build -c Release

/usr/bin/python3 lab/tools/labrun.py --robot BarExport --symbol EURUSD \
    --timeframe h4 --start 2025-01-01 --end 2025-12-31
```

Output lands in `~/BarExport/`. Files are rewritten every 250 bars and on stop,
so a run that ignores `OnStop` still leaves a complete file.

## Things that cost time

- **A new bot needs one cTrader restart.** The plugin resolves robots from the
  algo list loaded at launch; a rebuild of an existing bot hot-reloads, a brand
  new one does not. `labrun.py --restart` handles it.
- **A leftover sync-conflict sheet blocks everything.** After a restart cTrader
  may ask whether to replace the local or cloud copy of an edited bot. While it
  is up, every Accessibility call hangs. Dismiss it with
  `axdrive press <path-to-DeleteCloudButton>` then `Confirm`, or
  `AXDRIVE_TIMEOUT=3` to make the driver fail fast instead of hanging.
- **String parameters arrive as `cTrader.Automate...SerializableAlgoParameterValue\`1[System.String]`**
  in 5.9.162, not as `""`. That is why the output folder is not a parameter; the
  first version created a directory with that name inside the run's data folder.
- **The EMA columns stop where the run stopped.** Bars loaded past the testing
  period are real but never processed, so `Result[i]` is NaN there. The renderer
  clips to the last valid EMA bar, which is the last bar the run actually tested.

## Who uses it

`video/videokit/barchart.py` reads `bars.csv` from a frozen run folder and draws
2744x848 frames at the geometry a capture used to have, so every layout module
works unchanged. See `video/docs/video-template.md`.
