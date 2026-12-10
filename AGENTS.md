# trading-bot-lab

One repo for two connected workstreams: **testing trading bots** and **turning a
tested bot into a video**. Demo/virtual money only — never real money.

```
trading-bot-lab/
  lab/            bots, frozen runs, research, campaigns, session prompts
  video/          videokit renderer, docs, publish kit
  out/            generated videos and stills (gitignored)
```

## Hard rules

1. **Demo only.** No live credentials, no real-money results, ever.
2. **A frozen run is the only source of truth.** Numbers are quoted from
   `lab/bots/<Bot>/repro/<symbol>-<tf>-<year>/` (`summary.json`, `trades.csv`,
   `report.html`), never from a live `Backtesting/report.html` — cTrader
   overwrites that file on every run, and history gets revised underneath you.
3. **One copy of each run.** The freezer writes it into the bot's `repro/`
   folder; the video reads that same folder. Never duplicate a run to make it
   convenient for a renderer.
4. **The video never reads a live report.** `video/` consumes frozen folders
   only. If the numbers change, re-freeze and re-render; never edit them by hand.
5. **Failures are published too.** A losing year is a valid result and gets an
   entry in `lab/research/index.md` like any other.
6. **Don't commit media.** `out/` is ignored; videos are rebuilt with
   `videokit`. Keep stills and docs.
7. **The bot source in the repo is a mirror, and it must match.** cTrader builds
   from `~/cAlgo/Sources/Robots/`; `lab/bots/<Bot>/src/` copies it. Run
   `lab/tools/align.py --check` before freezing — drift means the repo is
   claiming a source that never ran.

## How the two sides connect

```
cTrader run → lab/tools/freeze_run.py → lab/bots/<Bot>/repro/<run>/
                                     → video/videokit/render.py → out/<video>.mp4
                                     → video/docs/publish-kit-<year>.md
```

The lab freezes and interprets; the video renders and publishes. The run folder
is the handoff — it is the only thing that crosses between them.

## Threads talk through files, not memory

Sessions are independent and do not share chat context. The handoff is:

| File | Purpose |
|---|---|
| `lab/CONTEXT.md` | environment, paths, costs, pitfalls, handoff rules |
| `lab/research/index.md` | every bot result, including failures |
| `lab/sessions/` | the prompts that define each session type |
| `video/docs/video-template.md` | the run-folder contract and CLI |
| `video/docs/publish-kit-2024.md` | ready-to-post copy |
| `video/docs/channel.md` | channel name, handle, and how the art is generated |
| `video/published.md` | index of published videos and where they live |

Before starting work in either folder, read the relevant file above. Before
ending a session, write your result where the next session will look.

## Reproduce the first video

```bash
cd video
python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 9:16 --hook f
python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 16:9 --hook f
python3 videokit/render.py --run ../lab/bots/TrendRiderBot/repro/2024-eurusd-h1 --aspect 4:5  --hook f
```

Expected: 114 trades, 29.8% win rate, PF 0.67, net −€240.38 (−24.0%).
If any of those differ, the run was re-frozen — update the docs from
`summary.json`, don't force the old numbers.
