# cTrader bot lab

Demo money only. This folder is for finding out **whether a bot actually works** — not
for making videos. The video pipeline stays in `../video/` so its audit,
frozen run and render scripts keep their context.

Both folders are one repo, **trading-bot-lab**, with a shared contract in the root
`AGENTS.md`. A session opened in either folder sees it, so the lab and the video stay
connected without copy-pasting context between chats.

## The split

| Work | Where | Why |
|---|---|---|
| Video pipeline | `../video/` | Linear, context-heavy, one frozen run |
| Bot experiments | `lab/bots/<BotName>/` | Independent, parallel, one config family per session |
| Parameter campaigns | `lab/campaigns/` + `tools/campaign.py` | A pre-registered grid, scored and advanced automatically |
| Pair baskets | `lab/tools/basket.py` | One canonical bot run across a pre-registered pair universe, aggregated |
| Cost studies | `lab/tools/carry.py` | Prices the swap schedule from trades already frozen — no new runs |
| Lab operations | `lab/` + a lab-ops session | Shared tools, protocol, index |
| Verification | any frozen `repro/` folder + a review session | Independent check before a claim |

One run = one bot + one configuration family. A second idea normally gets a second
session. A **sweep session** (`sessions/sweep.md`) may run up to three independent bots
sequentially in one thread, but each bot is separate, pre-registered before its run,
frozen before the next starts, and no result may change a later strategy. Don't run five
bots in one chat ad hoc: cTrader overwrites a bot's `report.html` on every run, and mixed
context is how stale numbers get quoted. A parameter grid is one campaign, not five
sessions; the runner keeps the provenance.

## Start here

1. Read `CONTEXT.md` — environment, paths, costs, freezer, pitfalls.
2. Read `research/protocol.md` — the fair-test rules.
3. Open a session from `sessions/` and paste the prompt.
4. Freeze the first clean run into `repro/` **before** drawing any conclusion.
5. Add the result to `research/index.md`, including failures.
6. For a parameter grid, read `research/campaign.md` and write a spec in `campaigns/`
   before the first run.

```
lab/
  CONTEXT.md                 # shared environment brief
  tools/labrun.py            # run a backtest, optionally freeze it
  tools/freeze_run.py        # freeze a report into a repro folder
  tools/campaign.py          # grid runner: slot rebuild, gates, OOS, registry
  tools/basket.py            # multi-pair runner: ten frozen runs + aggregate report
  tools/verify_basket.py     # independent recompute + hash check of a basket
  tools/carry.py             # price the swap schedule from frozen trades
  tools/align.py             # repo mirror <-> cTrader's deployed source
  tools/labrunner/           # LabRunner plugin + auto-start helper
  campaigns/_template.json   # copy for a pre-registered parameter grid
  research/
    protocol.md              # fair-test rules
    campaign.md              # campaign protocol + ChatGPT/Codex instruction
    index.md                 # one row per frozen run
    strategies.md            # queue + status of every strategy idea
    review.md                # what eight rejected runs taught the lab
    carry.md                 # what the swap schedule actually pays (generated)
    hold-map.md              # every frozen run on the holding-time axis (generated)
    runs.jsonl               # append-only registry
    leaderboard.md           # generated view of the registry
    first-experiment.md      # the $50 constraint and one candidate
    candidates.md            # strategy families, not a queue
  sessions/
    README.md                # how to open a session
    lab-ops.md               # lab operator
    experiment.md            # one bot, one config
    campaign.md              # one pre-registered parameter grid
    basket.md                # one pre-registered pair universe
    queue.md                 # take the next strategy from the ledger
    sweep.md                 # run a declared batch of independent strategies
    review.md                # independent reviewer
  bots/<BotName>/
    README.md                # hypothesis, rules, settings, verdict
    src/<BotName>.cs
    repro/<year>-<pair>-<tf>/
      report.html
      source.cs
      params.json
      trades.csv
      monthly.csv
      summary.json
      RUN.md
      SHA256SUMS
      frames.mkv             # packed capture, only for runs with a video
```

## How a run happens

The loop is automated; the app still has to be open and logged into the demo account.

1. **Agent** writes or edits the `.cs` in `~/cAlgo/Sources/Robots/<Bot>/`.
2. **Agent** runs `labrun.py --build --freeze`, which builds the bot, starts the
   LabRunner plugin, queues one backtest and freezes the report.
3. **Agent** analyses the frozen folder, writes the verdict, adds the index row.
4. **A review session** recomputes the result from `trades.csv` before it is quoted.

If the run is not frozen, it is not a result. `CONTEXT.md` §5 has the exact commands.

## How a campaign happens

1. Write `campaigns/<name>.json` — bot, market, costs, screen year, OOS years,
   `max_configs`, `advance`, gates, and the grid. Do this before the first run.
2. `python3 tools/campaign.py --spec campaigns/<name>.json --dry-run` validates it.
3. `python3 tools/campaign.py --spec campaigns/<name>.json` bakes each configuration
   into the strategy's reusable `Lab_<Bot>_campaign` slot, runs the screen, freezes every
   run, scores it, and advances at most `advance` screen-passers to OOS.
4. Read `research/campaigns/<name>.md` and `research/leaderboard.md`. The registry is
   `research/runs.jsonl`; the runner owns both files.

A campaign is capped at 12 configurations and 3 advances. The full protocol, gate
thresholds and the paste-ready agent instruction are in `research/campaign.md`.

## How a basket happens

A basket is for a hypothesis that needs breadth, not a parameter grid. One canonical bot
runs unchanged on every pair in a pre-registered universe; each run is frozen; one
aggregate report answers whether the edge survives the basket.

1. Write `<Bot>/README.md` with the universe, rules, period, costs, aggregation method
   and gates **before the first run**. Do not add or drop pairs after seeing a result.
2. `/usr/bin/python3 tools/basket.py --bot <Bot> --out <Bot>/repro/<label> --build`
   runs every pair, freezes each one, and writes `basket.json`, `basket.md`,
   `pairs.csv`, `yearly.csv`, `portfolio_equity.csv` and `SHA256SUMS`.
3. Read `basket.md`: it reports aggregate gross/net/PF, positive years, single-pair
   dependence, trade concentration, realized portfolio drawdown and an intratrade bound.
4. Verify it independently:
   `/usr/bin/python3 tools/verify_basket.py --basket <Bot>/repro/<label>`
   recomputes the aggregate from the per-pair `trades.csv` and re-checks every
   `SHA256SUMS`. A claim that fails this does not go in `index.md`.
5. A failed basket is rejected as a whole. Do not remove losing pairs or tune on the
   held-out period.

`TrendBasketD1` is the first basket: D1 Donchian trend following on ten FX pairs,
2015–2024, with 2025 held out. It ran and was **rejected** — aggregate gross negative,
net −€5,836.21 over 689 trades, 1/10 positive years. See `TrendBasketD1/README.md`.

`MeanRevBasketD1` is the second: Bollinger mean reversion with the same stop distance
and a 3-day cap, the cheapest holding period the cost model allows. It was **rejected**
too — gross −€0.41/trade, 1,044 trades, at a €1.90/trade bill (€1.90 predicted before
the run). See `MeanRevBasketD1/README.md` and `review.md` §11.

`RandomEntryD1` is the negative control for `TrendBasketD1`: same pairs, costs and
management, random seeded entry, run with `--control`. It answers the question a
rejection raises — is −€3.57 per trade the rule losing, or just what D1 costs? See
`RandomEntryD1/README.md`.

## The one rule that matters

**Do not pick the winner on the same data you used to tune it.** A bot that is positive
on 2024 after you optimised it on 2024 is not evidence. Test on a different year, a
different pair, or both. Report the out-of-sample result, not the best backtest.

See `research/protocol.md` for the full checklist.

## Baseline costs

Spotware demo, EUR, 1:100, server M1 bars, fixed 0.3 pip spread, €30/M commission, swap
on. Every candidate uses the same model unless the experiment is about costs. Record any
deviation. See `CONTEXT.md` §4.

## What this lab is not

- Not financial advice.
- Not a promise that a backtest survives live.
- Not a place for martingale/grid "recovery" bots presented as strategies. They can be
  tested as **negative controls**, clearly labelled.
- Not a redistribution channel for broker/Spotware historical data.
