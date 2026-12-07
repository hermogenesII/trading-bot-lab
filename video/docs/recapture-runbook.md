# Re-capture runbook — entry marker fix

> **Completed 2026-12-06.** The visual run was captured with the fixed build,
> frames cleaned, both repro folders re-frozen, and all cuts re-rendered. The
> markers now sit on the actual entry bars. Kept as the procedure for any future
> capture.

The entry markers in the current encodes are painted up to 5 bars late and can
appear in reverse order when several trades fire between captures. The cause was
in the capture code: it anchored every marker to the newest bar at capture time
instead of the bar the trade opened on.

That is fixed in source. This runbook regenerates the frames so both cuts can be
re-rendered with the markers in the right place.

- **Source hash (fixed):** `391e8dfc8739dff3dc00b4d34e83363b1c63d4ceb79dac9a29868793ec546814`
- **Files that must match it:**
  - `lab/bots/TrendRiderBot/src/TrendRiderBot.cs` (the repo copy)
  - `~/cAlgo/Sources/Robots/TrendRiderBot/TrendRiderBot/TrendRiderBot.cs` (the deployed copy)
- **What changed:** `PendingMarker` now stores `Index` and `Price`; `DrawEntryMarker`
  records the entry bar; `FlushPendingMarkers` paints at that bar; `PaintEntryMarkerAtEdge`
  is gone.
- **What did not change:** entries, stops, sizing, costs, filters. The marker change
  is cosmetic and must not move the numbers.

## 1. Build

1. Open the cTrader desktop app on the **Spotware demo** account.
2. Algo panel → cBots → `TrendRiderBot`.
3. Confirm the editor content matches `lab/bots/TrendRiderBot/src/TrendRiderBot.cs`
   (hash above), then **Build**. Fix any errors before running.
4. No `dotnet` CLI is available on this machine; the build must happen in cTrader.

## 2. Clear old captures

The capture goes straight into the run folder, so there is nowhere else to
clean up:

```bash
RUN=lab/bots/TrendRiderBot/repro/2024-eurusd-h1
rm -f "$RUN"/frames/frame_*.png "$RUN"/frames.mkv
```

`frames/` is gitignored; `frames.mkv` is the committed copy.

## 3. Backtest settings (must match the frozen run)

| Setting | Value |
|---|---|
| Broker | Spotware demo |
| Account | hedging, 1:100, EUR |
| Symbol / timeframe | EURUSD / H1 |
| Period | 2024-01-01 → 2024-12-31 |
| Starting deposit | €1,000.00 |
| Data | `m1BarsFromServer` |
| Spread | fixed 0.3 pip |
| Commission | €30 per million USD volume |
| Swap | on |
| Visual mode | on, maximum speed |

Bot parameters:

| Parameter | Value |
|---|---|
| Fast EMA | 20 |
| Slow EMA | 50 |
| ATR period | 14 |
| ATR stop multiplier | 1.5 |
| Reward:risk | 2.0 |
| Risk % | 1.0 |
| Max daily loss % | 3.0 |
| Max spread (pips) | 2.0 |
| Capture frames | **true** |
| Capture every N bars | **6** |
| Capture directory | `<repo>/lab/bots/TrendRiderBot/repro/2024-eurusd-h1/frames` |

Or load the pinned `.cbotset`:

```
lab/bots/TrendRiderBot/repro/2024-eurusd-h1/parameters.cbotset
```

and only override the capture directory if needed.

## 4. Run

1. Start the visual backtest.
2. Let it finish. Expect roughly 1,040 frames at 6 H1 bars/frame.
3. Confirm `~/cAlgo/Data/cBots/TrendRiderBot/<guid>-Default/Backtesting/report.html`
   has a fresh timestamp.

## 5. Hand back

Tell me the run is done. I will:

1. Strip the watermark into the run folder, then pack it:
   ```bash
   cd video
   /usr/bin/python3 -m videokit.capture --src ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1/frames \
       --dst ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1/frames
   /usr/bin/python3 -m videokit.capture --pack ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1/frames
   ```
2. Re-freeze once, from the fresh report:
   ```bash
   /usr/bin/python3 lab/tools/freeze_run.py --bot TrendRiderBot \
     --report <fresh report.html> \
     --out lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --force
   ```
   That folder is the only copy. The renderer reads it directly.
3. Re-render each aspect you publish with the template:
   ```bash
   cd video
   /usr/bin/python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 9:16 --hook f
   /usr/bin/python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 16:9 --hook f
   /usr/bin/python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 4:5  --hook f
   ```
   Output goes to `out/` at the repo root. The commands read the re-frozen
   numbers and the cleaned frames; nothing is typed. See `docs/video-template.md`.
4. Rebuild both preview pages and re-check the marker frames

## Number drift warning

Spotware can revise M1 history between runs. If the report changes, the freezer
will report it and every card will re-derive from the new `summary.json`. Do not
hand-edit the numbers; re-render from the frozen folder.

Three runs of the identical config now differ: −€232.08, −€222.94, and
−€240.38. That is a data revision, not a code change. The 2026-12-06 run is
the one currently frozen and rendered.
