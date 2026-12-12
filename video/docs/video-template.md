# Video template — one run folder in, one video out

The renderer is now data-driven. A video is a **frozen run** plus an optional
**presentation file**. There is no per-video Python.

```bash
cd video

# 9:16 (primary)
python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 9:16 --hook f

# 16:9 companion
python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 16:9 --hook f

# 4:5 feed portrait
python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 4:5 --hook f

# stills only, for review
python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 9:16 --hook f --stills
```

Output defaults to `<brand>_<year>_<aspect><hook suffix>.mp4` into `out/` at the
repo root, so the commands above write `trendrider_2024_9x16_cut.mp4`,
`trendrider_2024_16x9_cut.mp4` and `trendrider_2024_4x5_cut.mp4`. Hook A is the
default cut and keeps the bare name; the rest are suffixed (`_cut` for f,
`_streak` for c, `_peak` for b, `_title` for d, `_poster` for e). Without a
suffix, `--hook a` and `--hook c` would overwrite each other.

---

## The contract

A run folder must contain the freezer's output:

| File | Used for |
|---|---|
| `summary.json` | every headline number (net, ROI, trades, win rate, PF, DD, fees, long/short, spread, commission) |
| `trades.csv` | the equity path per trade, the loss streak, the peak date, monthly P&L |
| `report.html` | the frame-by-frame equity curve (the only place it exists) |
| `parameters.cbotset` | EMA periods, ATR, R:R, risk — so the settings line is never typed |
| `video.json` | presentation only: brand, label, instrument spelling, hook |
| `bars.csv` | the bars and the platform's EMA values — the chart, without a screenshot |

The chart band comes from either of two sources, and a run folder needs one:

| Source | What it is |
|---|---|
| `frames/` or `frames.mkv` | a visual-mode capture, cropped and scrubbed |
| `bars.csv` | the same chart, drawn from the bars the run loaded |

`bars.csv` is `time,open,high,low,close,ema_fast,ema_slow`, written by
`lab/tools/barchart/BarExport.cs` inside the same backtest range. It is the
default now: no GUI, no screenshot of one machine, and the numbers on the chart
are the platform's own `Indicators.ExponentialMovingAverage` values rather than
a re-implementation of them. The film says the chart is a redraw of the run,
not a screenshot of cTrader's window.

Nothing else. If a value is not in one of those files, it does not go in the
video.

### `video.json`

```json
{
  "brand": "TrendRider",
  "strategy_label": "20/50 EMA CROSS",
  "poster_title": "EMA CROSS",
  "instrument": "EUR/USD",
  "run_label": "BACKTEST",
  "source_label": "Spotware",
  "hook": "f",
  "verdict": {
    "cost_line": "Fees made it worse \u2014 they didn't cause it."
  }
}
```

Every field is optional. Defaults come from the run:

| Field | Default |
|---|---|
| `brand` | `STRATEGY` |
| `strategy_label` | `<fast>/<slow> EMA CROSS` from `parameters.cbotset` |
| `poster_title` | `strategy_label` |
| `instrument` | `EURUSD` → `EUR/USD` |
| `run_label` | `BACKTEST` |
| `source_label` | `Spotware` |
| `hook` | `f` for 16:9, `a` for 9:16 |
| `frames` | `./frames/`, then the packed `./frames.mkv` |
| `verdict.cost_line` | the default cost sentence |

`video.json` is copy and spelling, not result data. It is listed in
`SHA256SUMS` when present, but the numbers still come from the frozen report.

Run folders frozen before 2026-12 carry `"demo_label"` instead of `run_label`,
some of them still set to `"DEMO"`. The renderer accepts either key and prints
`BACKTEST` for both (`Run.run_label` in `videokit/run.py`). The folder is never
edited to relabel a card: `video.json` is inside `SHA256SUMS`, and rewriting it
would break the check that proves which run was frozen.

---

## What is derived, not typed

| Card element | Derived from |
|---|---|
| `−€240.38`, `−24.0%` | `summary.net`, `summary.roi_pct` |
| `114 trades · 29.8% · PF 0.67` | `summary` |
| `PF —` in the live ticker before trade 20 | `stats.pf_text` (`PF_MIN_TRADES`) |
| `20 long trades lost in a row` | longest losing run of `buy` trades in `trades.csv` |
| `23 Jan → 2 May` | close dates of the first and last trade in that run |
| `3 / 12` green months | monthly P&L from `trades.csv` |
| `€75` fees, `33%`, `€0.66 / trade` | `summary.fees`, `summary.net`, trade count |
| `€148 before costs → €223 after` | `summary.gross_before_costs`, `summary.net` |
| `0.3 pip spread · €30/M` | `summary.spread`, `summary.commission_model` |
| `ATR(14)×1.5 · 2:1 · 1%` | `parameters.cbotset` |
| equity axis ticks | padded min/max of the balance series |
| month labels | calendar months of the testing period |
| chart captions (streak, drawdown, gross) | `trades.csv` + `summary` |

Two consequences:

- A re-freeze with revised data changes **every** number automatically. No
  string editing.
- If a run has no long losing streak, the streak cards and the cut hook adapt
  instead of printing a false claim.
- Profit factor is withheld (`PF —`) until 20 trades have closed. Over three
  trades the 2024 run reads PF 3.06 — two wins and a loss, correct arithmetic and
  no evidence — and a single frame of that is quotable in a way the run is not.
  The trade count sits beside the dash, so nothing is hidden. `PF_MIN_TRADES`
  lives in `videokit/stats.py` and applies to the live ticker and the cards
  alike; it is not a per-video setting.

---

## Hooks

| Key | Idea | 9:16 | 16:9 | 4:5 |
|---|---|---|---|---|
| `a` | result first, then the streak | ✅ | ✅ | ✅ |
| `b` | January peak, then the streak | ✅ | — | — |
| `c` | giant streak count | ✅ | — | ✅ |
| `d` | name + year only | ✅ | — | — |
| `e` | poster | ✅ | — | — |
| `f` | real path to the high-water mark, then a hard cut | ✅ | ✅ | ✅ |

Hook `f` is the chosen primary. It needs an **early** high-water mark: the
renderer warns if the peak lands after 60% of the period, because a peak at
the end has nothing to cut.

The 4:5 feed layout is a compact redesign, not a crop: a 3-column stat grid and
its own hook geometry, over the same chart band as 9:16. It supports the three
hooks that carry the story (`a`, `c`, `f`); add others in `videokit/feed.py` if
needed.

Every cut ends on the same card: the repo URL, the run's headline result and a
"not financial advice" line. The URL is `theme.REPO`, so it is edited in one
place.

---

## Captions over the chart

The chart run is ~43 s of silent price action. Three captions carry the story so
someone who never reaches the result cards still gets it. They are built in
`videokit/beats.py` and drawn by every layout at the bottom-left of the chart
band, as a lower third over the candles.

| Caption | Placed at | Text |
|---|---|---|
| losing streak | close of the last trade in the longest losing run | `20 long losses in a row` / `23 JAN → 2 MAY` |
| drawdown | worst close-to-close trough | `28.6% drawdown` / `€1,050.01 peak → €749.50` |
| cost | 90% through the period | `−€161.15 before costs` / `fees €79.23 on top` |

Rules that keep them honest:

- **Windows are fractions of the testing period, not seconds of video.** The
  chart clock advances about a week per frame, so a five-second caption would
  cover a month of chart time. `hold` is `span × 0.06–0.09`, which reads as
  3–7 s of video at 24 fps for a one-year run.
- The streak caption lands at the **end** of the run, not the start: it names
  what the chart has just shown. At the first loss it would announce a result
  the viewer has not watched happen.
- A run with no losing streak of 5+ trades, no drawdown worse than 5%, or no
  gross figure gets **fewer captions**, never an invented one.
- Overlapping captions are dropped in favour of the earlier one.
- `--stills` writes `beat_1.png`, `beat_2.png`, … at the middle of each window,
  so the captions are reviewable without scrubbing the mp4.

TikTok, Reels and Shorts put their own UI over the bottom ~20% of a 9:16 frame,
which is why the captions sit **on the chart**, not in the empty space below it.

---

## Adding the next video

1. Freeze the run into `repro/<year>-<symbol>-<timeframe>/` (or a bot folder
   under `lab/`).
2. Clean the capture frames into a folder, then either put them in
   `<run>/frames/` or set `"frames"` in `video.json`.
3. Add `video.json` if the brand or instrument spelling differs.
4. Render each aspect you need (9:16, 16:9, 4:5).
5. Check the stills before publishing.

No new renderer, no duplicated coordinates, no typed numbers.

For a film about several runs at once, skip 2–4: `videokit/summary.py` takes a
manifest of frozen folders (below) and has no chart band to crop.

---

## The multi-run film (`summary.py`) — prototype, not a format

**Not a publishing shape.** The publishing rule is one episode, one strategy: the
viewer must be able to open the frozen run behind the numbers on screen, and a
ladder of nine runs has no such folder. This renderer and its film exist as a
prototype for the cost argument (and its numbers are still quoted, with the source
named, when a single run's bill is the story). Do not build an upload from it.

Episode 01 follows one run frame by frame. The second shape is a card sequence
over the whole record, for a film whose subject is the comparison rather than one
equity curve:

```bash
cd video
python3 videokit/summary.py --manifest summaries/all-runs.json \
    --out ../out/summary_all_runs_9x16.mp4 --stills
```

`summaries/all-runs.json` lists the runs; the loader reads `summary.json` from a
single run or `basket.json` from a basket run, and nothing else. The ladder
re-sorts by net, so manifest order only decides ties. Both `compare` paths must
also appear in `runs`, because the hook is the difference of two frozen numbers
and the loader refuses to render if either is missing.

| Card element | Derived from |
|---|---|
| `€12,881 in costs` | `sum(abs(fees))` across the manifest |
| `81% of it is swap` | `sum(abs(swaps)) / sum(abs(fees))` |
| `€0.70 – €19.93 per trade` | min/max of `abs(fees) / trades` |
| `8 of 9 lost before costs` | count of `gross_before_costs < 0` |
| `€5,836` vs `€5,830`, `€5.74 apart` | the two `compare` entries' `net` |
| `−€706 swap`, `−€93 commission` | the best-gross entry's `swaps`, `commissions` |
| `= −€393 net` | `gross + commissions + swaps` |

Two rules this module keeps:

- **The exception card shows the whole bill.** `fees` already contains `swaps`,
  so printing swap alone and jumping to net drops the commission and the sum is
  visibly wrong (406 − 706 ≠ −393). Commission gets its own line, and the three
  terms add to net exactly.
- **No aggregate per-trade average.** Cost per trade spans 28× across runs with
  different position sizes and holds, so one mean is arithmetically true and
  rhetorically useless. The card shows the total and the range instead.

The film is 9:16 only. There is no chart band, so the three-aspect layouts do not
apply; a 16:9 cut needs its own composition, not a crop.

---

## Audio

Both films carry a generated score (`videokit/audio.py`), not a licensed track.
The cues are the card boundaries and the caption beats, so a re-timed film gets a
re-timed score:

```bash
python3 videokit/audio.py --film 01 --video ../out/trendrider_2024_9x16_cut.mp4 \
    --out ../out/trendrider_2024_9x16_cut_sound.mp4
python3 videokit/audio.py --film 02 --video ../out/summary_all_runs_9x16.mp4 \
    --out ../out/summary_all_runs_9x16_sound.mp4
```

| Film | Length | Cue points (s) |
|---|---:|---|
| 01 | 56.50 | chart cut 1.83 · caption beats 18.35 / 39.08 / 42.33 · hold 45.17 · result 46.0 · end 53.0 |
| 02 | 52.75 | hook 2.46 · ladder 8.75 (one row every 1.167) · bill 22.75 · exception 30.75 · verdict 39.75 · end 47.25 |

**The score is two sounds.** Nothing else ships in film 01: the signature and the
clings, over silence. Film 02 keeps the signature, the surf and its own row notes,
because nine events in 52 seconds needs a floor; film 01 has 114 events in 43
seconds and needs nothing.

1. **The signature.** Three struck notes — C3, G3, C5 — over a 55 Hz hit, at the
   top of the hook. 1.1 s. It is the same in every film, which is what makes it a
   signature rather than a cue. Measured: the sting's envelope in film 01 and
   film 02 correlates at 0.999, so the two films really do open on the same mark.
2. **The order clings.** One per order, at the frame the order appears, found by
   bisecting the frame clock against `trade.entry` — not by assuming a holding
   time. Placing a position is G6 (1,568 Hz); closing one is the same cling a
   fifth lower at C6 (1,046 Hz). Both are a 6 ms broadband click into a struck
   disc — inharmonic partials at 2.52 and 4.18, not a string — decaying in 75 ms,
   which is the shape of the till/coin sound every app and terminal already uses
   for "that went through". Buys lean left, sells lean right (amplitude, not
   delay, so the channels cannot comb-filter). Measured on the rendered file:
   adds peak at 1,570 Hz, closes at 1,049 Hz; only 2 of 56 add windows and 6 of
   58 close windows read as the wrong pitch. `--orders single` and
   `--orders drum` keep the rejected alternatives.
**A bed is optional, and for film 01 it is off.** What sits under the clings is
now a per-film decision written as JSON, `video/audio/film-01.json` — a
placeholder that can be filled later without touching the renderer:

| `bed` | What it is | Ships in |
|---|---|---|
| `none` | the clings over silence | film 01 |
| `air` | the near-silent noise floor, about −44 dB | — |
| `waves` | the surf: an irregular swell every 7.5 s, foam on the crest, a low rumble | film 02 |
| `track` | any file ffmpeg can read, mixed under the clings | — |

A `track` is refused unless it is at least as long as the film and has a
`track_credit` set, so nothing uncredited or looped can ship by accident. Edit the
JSON, re-run `videokit/audio.py`, re-mux. `video/audio/README.md` has the fields
and the three commands.

Film 01 has 114 events in 43 seconds, so `none` is the honest answer: a swell is a
slow rhythm and the film already has a fast one. Film 02 has nine events in 52
seconds and needs a floor, so it keeps the surf.

**Everything else is off, and deliberately.** The score can still make the 52 BPM
chart clock, the month woodblocks, the caption and card hits and the riser — they
are behind `layers=LAYERS_FULL` — but they are not in the film. At 114 orders in
43 seconds the events already provide a fast rhythm; adding a 52 BPM pulse under
that was a second rhythm competing with the first, and the clock is what a
listener hears as "a drum". The month woodblocks measured 16 dB under everything,
so they were never audible anyway.

`--outcomes` adds a note on each *close* as well, C5 for a winner and C3 for a
loser. It is off by default, because it doubles the event count and blurs which
sound belongs to which decision. Turn it on when the film has to make a losing
streak audible:

```bash
python3 videokit/audio.py --film 01 --outcomes \
    --video ../out/trendrider_2024_9x16_cut.mp4 \
    --out ../out/trendrider_2024_9x16_cut_sound.mp4
```

Film 02 gets one note per ladder row as the row lands, keyed to whether that run
lost before costs — the single gross-positive run is the only bright note in the
film — plus four high dry ticks as the bill adds up.

Both films read their cue points from the renderer modules, and `film01_cues()`
refuses to build if the card lengths no longer add up to the file on disk, so the
score cannot drift from the picture.

The mapping is not a taste call; it follows the sonification literature and the
conventions of trading content. The reasoning, the sources, and what was rejected
are in `docs/audio-notes.md`. The three decisions that matter here:

- **C3–C6, because of phone speakers.** A phone cannot reproduce much below C3,
  so the lowest note sits at the bottom of the range rather than under it. The
  clings live at 1,046–1,568 Hz, well above it.
- **Struck bars, not sines.** Pure sines test as unpleasant and are exactly what
  hums. The notes are marimba bars with inharmonic partials, so they decay to
  nothing and read as an instrument.
- **No pulse of our own, and no music.** The rhythm should be the trades, not the
  edit. A 52 BPM pulse made the film read as a drum part; a music bed measured
  0.068 median against a cling that peaks at 0.09 and decays in 75 ms, so the
  clings would have to be pushed up ~6 dB to survive it — and 114 of them that
  loud in 43 seconds is an alarm, not a score.

To hear any layer alone, or to settle "which sound is that", render the stems:
`python3 videokit/stems.py` writes one file per layer, at the balance it has in
the film, plus `out/stems.html`.

Two mix notes:

- **Nothing sustains and nothing repeats.** Detuned pads beat against each other
  and their tails overlapped at every section boundary; that is the echo the
  first version was accused of. In film 01 the only continuous element is the
  noise floor at about −44 dB, which is below the threshold of "a thing"; in film
  02 the surf moves in level so it reads as a room rather than a drone.
- **Gain to about −18 LUFS, peaks limited only above 0.72.** Loudnorm pumps a
  sparse bed. The script measures with `ebur128`, applies one gain, and curves
  only the peaks into the ceiling so the notes stay linear. A sparse score lands
  around −18 to −20 LUFS at −1 dBFS; that is the material, not a miss.

The WAV is written to `out/` (ignored), never committed. Re-running the script
reproduces it. The mux copies the video stream, so the picture is unchanged —
verified by comparing the video stream md5 of the silent and scored files.

---

## Verification of the refactor

The template was accepted only after a pixel comparison against the old
renderers on the frozen 2024 run. That comparison used the 2026-12-05 freeze;
the run was re-captured on 2026-12-06, so the parity below is a record of the
refactor, not of the current numbers.

| Check | Result |
|---|---|
| All 1,040 chart frames, 9:16 | 0 differing pixels |
| All 1,040 chart frames, 16:9 | 0 differing pixels |
| Hooks `a`–`e`, 9:16 | 0 differing pixels |
| Hook `f`, both aspects, progress 0–20 | 0 differing pixels |
| Results and cost cards, both aspects | 0 differing pixels |
| Full 9:16 encode vs old encode | PSNR 61.8 dB, SSIM 0.99989 |

The tiny full-encode difference is x264 threading noise: the old renderer and
the new renderer produce the same residual against each other, and their first
decoded frames are bit-identical. The frame content is exact.

---

## Known limits

- **Capture geometry is fixed.** Crops assume the 2744×848 cTrader capture and
  ~4.33 px/bar. A different window size needs new crop constants in
  `videokit/vertical.py` / `videokit/feed.py` / `videokit/wide.py`, not new copy
  code.
- **Chrome is removed by colour, not by re-capture.** `videokit/chart.py` crops
  to the plot border (dropping the price axis and its pipette subscripts) and
  erases the measure bracket, the quick-trade widget and the bot's own HUD. The
  masks key on flat grey/white glyphs, so they assume cTrader's dark theme. A
  different theme means re-measuring the rectangles at the top of that file.
- **The crop is wide on purpose.** cTrader scales the y-axis to the whole
  capture window, not to the part a narrow crop keeps. A ~1,450 px 9:16 crop
  left the candles in a third of the band; 2,184 px keeps ~73% fill. Widening
  further pulls in the left-side order panel.
- **Frames are frozen, the mp4 is not.** The frames live in the run folder as
  `frames.mkv` (pixel-exact, RGB, 33 MB for 1,040 frames) and unpack on demand; the
  `frames/` PNG folder beside it is local scratch and gitignored. The rendered `.mp4`
  is **not bit-reproducible**: x264 is not deterministic across runs, and two renders of
  identical code differ in about a third of the frames by a mean of 0.2/765 per pixel —
  invisible, but enough to change the file hash. Verify a rebuild by decoding frames and
  checking the numbers on the hold frame, never by comparing hashes.
- **Data revisions are real.** Spotware M1 history can change between runs.
  Publish one pinned run and say so.
- **Cost framing branches on sign.** A losing run gets "where the loss came
  from"; a winning run gets "where the gain went". The copy is not written for
  a break-even run.
- **`report.html` is required** for the equity curve. A folder with only
  `summary.json` and `trades.csv` is not enough to render.
- **The multi-run film is a prototype.** 1,266 frames, 52.75 s, cards that fade in
  and a ladder that builds one row at a time. It carries the same score shape as
  episode 01 — signature, one note per row, surf — because it was built before the
  one-strategy rule was set. It is not an upload.
- **Sums across runs are spend, not a portfolio.** The €12,881 cost total is what
  nine independent runs paid in commission and swap. They use different balances
  and overlapping periods, so it is not one account's P&L and is never described
  as a return.

---

## Capturing the frames

Two ways to give a run folder a chart. Prefer the first.

### From bars (`bars.csv`) — no GUI

```bash
# once per bot version, so the plugin can see the new build
python3 lab/tools/labrun.py --robot BarExport --symbol EURUSD \
    --timeframe h4 --start 2025-01-01 --end 2025-12-31 --build
cp ~/BarExport/EURUSD-Hour4-*-*.csv <run>/bars.csv
```

`BarExport` loads the range, computes the two EMAs with
`Indicators.ExponentialMovingAverage` inside the run, and writes the rows at
every checkpoint and on stop. `videokit/barchart.py` then draws 2744x848 frames
at the same geometry a capture had, so every layout works unchanged. 775 frames
for a year of H4 at every 2 bars — 45 s of film, no screen recording.

The rows start at the first bar cTrader loaded, which for a 50/200 bot is ~201
bars of warm-up. The window therefore slides in over the first six seconds
instead of being full at frame zero. That is the run's real history, not a
cropping choice.

### From a capture — when a screenshot is the point

| Form | Use |
|---|---|
| `frames/frame_*.png` | what a capture produces; gitignored, local scratch |
| `frames.mkv` | the same frames packed pixel-exact (`libx264rgb -qp 0`, RGB not YUV); committed, so the repo stays cloneable |

`videokit/run.py` uses `frames/` when it exists and otherwise unpacks
`frames.mkv` once into `.frames/`. There is no fallback to a folder outside the
repo — a video that depends on a path on the author's disk cannot be rebuilt by
anyone else.

```bash
cd video
python3 -m videokit.capture --src CAPTURE --dst <run>/frames   # strip the logo
python3 -m videokit.capture --pack <run>/frames                # -> <run>/frames.mkv
```
