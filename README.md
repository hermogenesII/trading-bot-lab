# trading-bot-lab

Reproducible backtests of trading bots — including the ones that lose — and the
videos made from them.

**Demo money only.** Nothing here is financial advice, a signal service, or a
claim that any bot makes money.

```
trading-bot-lab/
  lab/     bots, frozen runs, research, session prompts
  video/   the renderer that turns a frozen run into a video
  out/     local render output (not in git)
```

## Watch

| Episode | Where |
|---|---|
| 20/50 EMA Cross · EUR/USD 2024 | Publishing soon — links will be added here |

One episode, one strategy: a film follows a single frozen run, so the folder
behind the numbers is always openable. Videos live on YouTube and Facebook, not
in this repo. Each one links back here so the run behind it can be checked.
Index of every episode, including the ones shelved, in
[`video/published.md`](video/published.md).

## The first result: "20/50 EMA Cross", EUR/USD H1, 2024

| | |
|---|---:|
| Net | **−€240.38** |
| Return | **−24.04%** |
| Trades | 114 (34 W / 80 L) |
| Win rate | 29.8% |
| Profit factor | 0.67 |
| Max drawdown | −28.62% |
| Fees | −€79.23 (33% of the loss) |
| Green months | 3 / 12 |
| Starting balance | €1,000 (demo) |

Full record:
[`lab/bots/TrendRiderBot/repro/2024-eurusd-h1/`](lab/bots/TrendRiderBot/repro/2024-eurusd-h1/)
— `summary.json`, `trades.csv`, the cTrader `report.html`, the exact
`parameters.cbotset` and a `SHA256SUMS` manifest.

The result is pinned to one frozen run. Spotware revises M1 history between
runs, so an identical configuration can produce a different number by ~€17. We
quote one run, publish its source hash, and label the caveat rather than pick
the best-looking one.

## Beyond the first result

The lab has now frozen eight runs — six single-pair screens and two ten-pair D1
baskets — plus a random-entry control. All eight ended net-negative. One
(`TrendPullbackH4`) had positive gross, but it was smaller than its swap bill.
The baskets tested whether breadth and a cheaper holding period could find an
edge; neither did, and the control showed the trend entry was statistically
indistinguishable from a coin flip. Every row, including the failures, is in
[`lab/research/index.md`](lab/research/index.md); `lab/research/review.md` is
the cross-run analysis.

## Reproduce the backtest

1. Copy `lab/bots/TrendRiderBot/src/TrendRiderBot.cs` into a cTrader cBot.
2. Build it, then load `parameters.cbotset` (or set the values by hand).
3. Run EUR/USD H1, 1 Jan – 31 Dec 2024, on Spotware demo data.
4. Freeze the report with `lab/tools/freeze_run.py` and compare `summary.json`.

Expect the numbers above, within the data-revision caveat.

## Rebuild the video

```bash
cd video
python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 9:16 --hook f
python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 16:9 --hook f
python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 4:5  --hook f
```

Output lands in `out/`. Every number on screen is read from the frozen folder;
none is typed into the renderer.

The chart frames themselves come from a cTrader chart capture. They are carried
in the run folder as `frames.mkv` — packed pixel-exact, RGB, not YUV — so the cut
can be rebuilt without a cTrader install. `videokit/run.py` unpacks it once into
`.frames/`. `video/docs/recapture-runbook.md` describes how the capture is made.

## What's where

- `lab/CONTEXT.md` — environment, costs, pitfalls, handoff rules.
- `lab/research/index.md` — every bot result, failures included.
- `lab/sessions/` — the prompts that define each kind of session.
- `video/docs/video-template.md` — how a frozen run becomes a video.
- `video/docs/audio-notes.md` — what audio fits a trading film, and why.
- `video/docs/publish-kit-2024.md` — the exact copy used for the first video.
- `video/docs/publish-kit-02-all-runs.md` — the copy for the nine-run film.

## Why publish the losses

A backtest that only shows winners is a marketing asset, not evidence. The point
of this repo is the method: fixed rules, fixed data, exact settings, a frozen
result, and the costs left in. If a bot fails, the failure is the finding.

Educational project. Use a demo account only.
