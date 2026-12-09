# Capture — Episode 02, TrendPullbackH4

> **Status: waiting on the visual run.** Everything else is ready. The run
> folder has the numbers but no frames, and the chart band is a picture of the
> cTrader chart, so it cannot be rendered until a visual backtest writes the
> frames. This is the one step that needs the desktop app.

Episode 02 is one strategy and one run: `50/200 EMA pullback`, EUR/USD H4, 2025,
on the same €10,000 demo. The frozen folder is
`lab/bots/TrendPullbackH4/repro/2025-eurusd-h4/`.

## Why the run has to be re-made

`lab/tools/freeze_run.py` freezes whatever the report says, and the renderer
reads only that folder. The old folder was frozen from a headless LabRunner run:
correct numbers, no chart capture, and no `parameters.cbotset`. A visual run
produces the frames *and* a fresh report; we then re-freeze from that report, so
the numbers on screen and the picture on screen come from the same run.

**Expect the numbers to move a little.** Spotware revises M1 history, so the
trade path may differ by a few euros from the old folder (the same caveat
`RUN.md` already carries). The episode quotes whatever the fresh run says — the
copy is written after the re-freeze, not before. If the fresh run is no longer
green before costs, the story changes and the kit is rewritten; nothing pretends.

## 1. Source (already done, do not re-edit)

| | |
|---|---|
| Repo mirror | `lab/bots/TrendPullbackH4/src/TrendPullbackH4.cs` |
| Deployed | `~/cAlgo/Sources/Robots/TrendPullbackH4/TrendPullbackH4/TrendPullbackH4.cs` |
| Hash | `283ddf78370dd34c97c90b994f6302f5bc59f722dde3bb84c4535a501cd6ea06` |

The capture block is cosmetic and default-off: three `Content` parameters, an
`OnBar()` hook that only saves frames, entry markers, an EMA window redraw and a
scroll fix. Nothing on the order path changed. Confirm the two files match:

```bash
/usr/bin/python3 lab/tools/align.py --check
```

## 2. Build

1. cTrader desktop → **Spotware demo** account.
2. Algo panel → cBots → `TrendPullbackH4`.
3. Confirm the editor shows the hash above, then **Build**.
4. There is no `dotnet` CLI on this machine; the build must happen in cTrader.

## 3. Backtest settings

| Setting | Value |
|---|---|
| Symbol / timeframe | EURUSD / H4 |
| Period | 2025-01-01 → 2025-12-31 |
| Starting deposit | €10,000.00 |
| Data | `m1BarsFromServer` |
| Spread | fixed 0.3 pip |
| Commission | €30 per million USD volume |
| Swap | on |
| Visual mode | **on**, maximum speed |

Bot parameters:

| Parameter | Value |
|---|---|
| Fast EMA | 50 |
| Slow EMA | 200 |
| ATR period | 14 |
| ATR stop multiplier | 2.0 |
| Risk per trade | 1.0 % |
| Max spread | 2.0 pips |
| **Capture Frames** | **true** |
| **Capture Every N Bars** | **2** |
| **Capture Folder** | blank → `~/TrendPullbackCaptures` |

## 4. Chart window

The band is a crop of the capture, so the chart area has to match the 2024 one:

- Chart area **2744 × 848** (the same window layout as the 2024 capture — do not
  detach or resize the chart pane).
- Zoom out until about **500 H4 bars** are visible (roughly 3½ months). The
  renderer assumes the same bar spacing as episode 01 (4.33 px/bar).
- Nothing else on the chart: no volume pane, no trade panel over the plot.

If the first frame comes out at a different size, send me `frame_000000.png` and
I will re-derive the crop — do not try to fix it by resizing the window again.

## 5. Run

1. Start the visual backtest.
2. Expect roughly **780 frames** (1,560 H4 bars ÷ 2). The chart run is then about
   32 s, and the finished film about 45 s.
3. Wait for it to finish. `~/TrendPullbackCaptures/frame_000000.png` … should be
   there, and the console should say `Frame capture ON -> … (every 2 bars)`.

## 6. Hand back

Tell me the run is done. Then I will, without further input:

1. Clean the watermark and pack the capture into the run folder:
   ```bash
   cd video
   /usr/bin/python3 -m videokit.capture --src ~/TrendPullbackCaptures \
       --dst ../lab/bots/TrendPullbackH4/repro/2025-eurusd-h4/frames
   /usr/bin/python3 -m videokit.capture --pack \
       ../lab/bots/TrendPullbackH4/repro/2025-eurusd-h4/frames
   ```
2. Re-freeze from the fresh report (this rewrites `summary.json`, `trades.csv`,
   `video.json` into the hashes):
   ```bash
   /usr/bin/python3 lab/tools/freeze_run.py --bot TrendPullbackH4 \
     --report ~/cAlgo/Data/cBots/TrendPullbackH4/<guid>-Default/Backtesting/report.html \
     --out lab/bots/TrendPullbackH4/repro/2025-eurusd-h4 --force
   ```
3. Re-render three aspects and score them:
   ```bash
   /usr/bin/python3 videokit/render.py --run ../lab/bots/TrendPullbackH4/repro/2025-eurusd-h4 --aspect 9:16 --hook a
   /usr/bin/python3 videokit/render.py --run ../lab/bots/TrendPullbackH4/repro/2025-eurusd-h4 --aspect 4:5  --hook a
   /usr/bin/python3 videokit/render.py --run ../lab/bots/TrendPullbackH4/repro/2025-eurusd-h4 --aspect 16:9 --hook a
   ```
4. Write the publish kit from the fresh `summary.json`, and only then the copy.
