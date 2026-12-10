# Shared context — cTrader bot lab

Read this before touching a bot. Every experiment session uses the same environment,
the same costs and the same freezing procedure, so results are comparable.

The video pipeline lives in `../video/`. **Do not modify it from a bot
session.** It owns the frozen 2024 run, the capture frames and the render scripts.

> **The lab moved.** It used to live in `~/Documents/Default Project/ctrader-bots/`
> and now lives here, in this repo. If your own history tells you to edit
> `ctrader-bots/research/...` or `ctrader-bots/bots/...`, that path is dead — the
> same file is at `lab/research/...` or `lab/bots/...` in this repo. Do not recreate
> the old tree. The only stale paths left are informational columns inside frozen
> files (§5, "Frozen files are frozen"), and nothing reads them.

---

## 1. Non-negotiables

- **Demo only.** No live account, no real money, ever, in this lab.
- **One bot + one configuration family per run.** A second idea normally gets a second
  session. A declared **sweep** may run up to three independent bots sequentially in one
  session; each is pre-registered before its run, frozen before the next starts, and no
  result may change a later strategy (`sessions/sweep.md`).
- **Freeze before you analyse.** A number that is not in a `repro/` folder does not exist.
- **Judge out of sample.** Tuning data is not evidence.
- **Report failures.** A rejected bot is a result.
- **Scope the claim.** "This configuration did X on EURUSD H1 in 2024", not "this strategy works".
- **Do not redistribute broker/Spotware historical data.**

---

## 2. What the agent can and cannot do

| Can | Cannot |
|---|---|
| Build cBots/plugins with `dotnet` | Fetch Spotware history directly |
| Start and stop backtests through `LabRunner` | Change broker data or fills |
| Drive the cTrader UI through the AX driver | Run cTrader truly headless (it needs a logged-in app) |
| Read `report.html`, notes, logs, events | Use `CGEventPost` (macOS denies global synthetic clicks) |
| Run Python/shell, compute metrics, write docs | |
| Freeze a run and red-team it | |

**The loop is automated.** `tools/labrun.py` builds the bot, starts the LabRunner
plugin, queues a run, waits for the report and optionally freezes it. The cTrader app
still has to be running and logged into the Spotware **demo** account; there is no
headless CLI. A run only counts when `done.txt` says `error=None` and `report.html`
exists. Never quote a number that is not in a frozen folder.

**Parameter grids use `tools/campaign.py`, not `labrun.py`.** cTrader 5.9.162 ignores
the `parameterValues` argument to `Backtesting.Start`, so the plugin always runs the
cBot's declared defaults. A campaign bakes each configuration into a reusable
`Lab_<Bot>_campaign` variant, rebuilds it per run, and verifies that the run actually
used the requested values. The canonical cBot is never edited. See
`research/campaign.md`.

**Pair baskets use `tools/basket.py`.** One canonical bot runs unchanged on every pair
in a pre-registered universe. The runner freezes each pair in its own folder, then
writes one aggregate report: union-of-trades net/gross/PF, positive years, single-pair
dependence, trade concentration, and equal-weight portfolio drawdown. The ten runs are
independent €10,000 silos, not a margined multi-symbol account; the report says so.
See `TrendBasketD1/README.md` and `MeanRevBasketD1/README.md` for the two baskets.

`dotnet` is installed at `/usr/local/share/dotnet/dotnet` (10.0.404) and builds both
`net6.0` cBots and plugins. Compile new plugin code against cTrader's own
`cAlgo.API.dll` (see `tools/labrunner/README.md`), not only the NuGet reference.

macOS 27 grants Accessibility per destination app. This agent has
**OpenCode → cTrader → At Any Time**, which covers the AX API used by
`tools/labclick/axdrive`. If the driver fails, re-add that grant.

---

## 3. cTrader on this machine

| Thing | Path |
|---|---|
| App | `/Applications/cTrader.app` |
| Second install | `/Applications/Fusion Markets cTrader.app` |
| cBot source | `~/cAlgo/Sources/Robots/<Bot>/<Bot>/<Bot>.cs` |
| Project / solution | `~/cAlgo/Sources/Robots/<Bot>/<Bot>/<Bot>.csproj`, `~/cAlgo/Sources/Robots/<Bot>/<Bot>.sln` |
| cTrader metadata | `~/cAlgo/Sources/Robots/<Bot>.algo` |
| LabRunner plugin | `~/cAlgo/Sources/Plugins/LabRunner.algo` |
| LabRunner queue / reports | `~/cAlgo/Data/LabRunner/` |
| Backtest output (manual runs) | `~/cAlgo/Data/cBots/<Bot>/<guid>-<account>/Backtesting/` |
| Real-time log | `~/cAlgo/Data/cBots/<Bot>/<guid>-<account>/RealTime/log.txt` |

The `<guid>-<account>` folder is per bot and account, **not per run**. A new backtest
overwrites `report.html` in the same folder. There is no run history. Freeze the run
immediately, or copy the whole `Backtesting/` folder somewhere safe before the next run.

### Creating a new cBot

1. Create `~/cAlgo/Sources/Robots/<Bot>/<Bot>/<Bot>.csproj` and `<Bot>.cs` (follow an
   existing bot; keep the double-nested folder).
2. Add `<Bot>.sln` beside the project folder — cTrader needs it to find the source.
3. Build with `/usr/local/share/dotnet/dotnet build -c Release`. The `.algo` lands in
   `~/cAlgo/Sources/Robots/<Bot>.algo`.
4. Restart cTrader once so it indexes a brand-new bot (existing bots are re-read on
   build without a restart).
5. Run it through `tools/labrun.py`; do not hand-enter symbol, period or deposit.

### Running a research backtest

```bash
/usr/bin/python3 lab/tools/labrun.py \
  --robot <Bot> --symbol EURUSD --timeframe H4 \
  --start 2025-01-01 --end 2025-12-31 --build --freeze
```

The plugin runs the bot with its **default parameter values**. The pre-registered
configuration therefore lives in the source; changing a default is a new configuration
and needs a new registration. For a grid of configurations, use `tools/campaign.py`
(see `research/campaign.md`); it rebuilds a reusable `Lab_<Bot>_campaign` slot with each
parameter set baked in, so the plugin's default-only behaviour is not a limitation.

Use **non-visual** mode unless the test needs the chart. Visual mode is slower and only
the video pipeline used to need `Chart.TakeChartshot()`.

**The video no longer needs the desktop app.** `tools/barchart/BarExport.cs` runs in the
same range through the same plugin and writes `bars.csv` — the bars the run loaded plus
the two EMA values `Indicators.ExponentialMovingAverage` produced inside that run. The
renderer draws the chart band from it, so a film is reproducible without a screenshot:

```bash
/usr/bin/python3 lab/tools/labrun.py --robot BarExport --symbol EURUSD --timeframe h4 \
  --start 2025-01-01 --end 2025-12-31
cp ~/BarExport/EURUSD-Hour4-*.csv lab/bots/<Bot>/repro/<label>/bars.csv
```

New bots need one cTrader restart before the plugin can resolve them; existing bots hot
reload after a build. If a sync-conflict sheet appears on launch, it blocks every
Accessibility call until it is dismissed — the AX driver hangs rather than failing.

Record every one of these in the run:

- symbol and timeframe
- exact date range
- starting deposit and account currency
- data source (server M1 bars, tick data, custom)
- spread model and value
- commission model and value
- swap on/off
- account type and leverage
- every cBot parameter

If you change one of them, it is a new run. Freeze it separately.

---

## 4. Baseline costs

Use the same model for every candidate unless the test is explicitly about costs.

| Item | Baseline |
|---|---|
| Broker | Spotware demo (cross-broker) |
| Account | hedging, 1:100, EUR |
| Data | `m1BarsFromServer` (server-side M1 bars, not tick) |
| Spread | fixed 0.3 pip |
| Commission | €30 per million USD volume |
| Swap | on |

Deviations are allowed, but they must be recorded in `summary.json` and named in the
verdict. Comparing a 0.3-pip run with a 1.5-pip run and calling one "better" is comparing
brokers, not bots.

**About $50:** at the 0.01-lot floor, a 20-pip EUR/USD stop risks about $2 = 4% of $50.
A D1 stop can risk 10–28%. Check whether the broker offers a cent/nano account before
planning a $50 run. If not, research on a $1,000 demo at 1% risk and forward-test the
same config on $50 separately. See `research/first-experiment.md`.

---

## 5. Freezing a run

The supported path is `labrun.py --freeze`, which freezes the report the plugin just
produced:

```bash
/usr/bin/python3 lab/tools/labrun.py \
  --robot <Bot> --symbol EURUSD --timeframe H4 \
  --start 2025-01-01 --end 2025-12-31 --freeze
```

To freeze an older report explicitly:

```bash
/usr/bin/python3 lab/tools/freeze_run.py \
  --bot <Bot> --report ~/cAlgo/Data/LabRunner/runs/<id>/report.html \
  --out lab/bots/<Bot>/repro/2025-eurusd-h4
```

`freeze_run.py` can still read a manual `Backtesting/report.html` by `--bot`, but pin
the path. Plugin runs have no `.cbotset` or cTrader log; `summary.json` and `RUN.md`
record the config from `run.txt` instead.

The freezer writes:

```
repro/<year>-<pair>-<tf>/
  report.html          # cTrader's report
  source.cs            # exact code that produced the run
  params.json          # effective parameter values (plugin runs)
  trades.csv           # parsed trades
  monthly.csv          # month-by-month net
  summary.json         # machine-readable metrics + checks
  RUN.md               # human-readable verdict input
  SHA256SUMS           # hashes of everything
```

Manual runs also add `parameters.cbotset`, `log.txt` and `events.json`. Plugin runs have
no `.cbotset`/log, so the recorded config comes from `run.txt`, `params.json` and the
defaults in `source.cs`; that is still sufficient to reproduce the run.

It also cross-checks its own numbers against cTrader's report (trades, net, profit factor,
losing streak). If a check says `NO`, stop and investigate before quoting the run.

Never pick "the newest report by mtime" when several runs exist. Pin the path. The video
pipeline learned this the hard way.

---

## 6. What every verdict must report

| Metric | Why |
|---|---|
| Net and gross before costs | Is there an edge before friction? |
| Commission + swap | How much of the result is cost? |
| Profit factor | Gross wins ÷ gross losses |
| Win rate + average win/loss | Is the payoff consistent with the hit rate? |
| Expectancy per trade | What one trade is worth |
| Max drawdown | Could you sit through it? |
| Longest losing streak (all / long / short) | Sizing and psychological risk |
| Long/short split | One side often carries the whole result |
| Monthly returns | Three lucky weeks or a year? |
| Trade count | Under ~100 is provisional |
| Top-3 wins as share of gross profit | Is one trade carrying it? |
| Best / worst month | Concentration |

`summary.json` and `RUN.md` already contain these. Use them; don't retype numbers from
memory.

---

## 7. Folder conventions

```
lab/
  CONTEXT.md                 # this file
  README.md                  # the split and the workflow
  campaigns/                 # one pre-registered JSON spec per campaign
  tools/freeze_run.py        # the only supported freezer
  tools/labrun.py            # one run, optionally frozen
  tools/campaign.py          # grid runner: slot rebuild, scoring, OOS, registry
  tools/basket.py            # multi-pair runner: frozen runs + aggregate report
  tools/verify_basket.py     # independent recompute + hash check of a basket
  tools/align.py             # repo source <-> deployed source; --check/--deploy/--adopt
  research/
    protocol.md              # fair-test rules
    campaign.md              # campaign protocol + agent instruction
    index.md                 # one row per frozen run
    runs.jsonl               # append-only campaign registry
    leaderboard.md           # generated summary of the registry
    first-experiment.md      # the $50 analysis
    candidates.md            # strategy families to choose from
  sessions/
    README.md                # how to open a session
    lab-ops.md               # lab operator prompt
    experiment.md            # one-bot experiment prompt
    campaign.md              # one pre-registered parameter grid
    basket.md                # one pre-registered pair universe
    review.md                # independent reviewer prompt
  bots/<BotName>/
    README.md                # hypothesis, rules, exact settings, verdict
    src/<BotName>.cs         # copy of the exact source, mirrored from cTrader
    repro/<label>/           # frozen runs
    repro/<label>/frames.mkv # packed capture, if the run has a video
```

The canonical code lives in cTrader's `~/cAlgo/Sources/...` because that is what builds.
`lab/bots/<Bot>/src/<Bot>.cs` is a mirror of it, and `tools/align.py --check` is what keeps
the mirror honest: it prints `DRIFT` and exits 2 the moment the two disagree. Run it after
editing a bot, before freezing, and after any `--adopt`.
After every frozen run, copy the exact `.cs` into `bots/<BotName>/src/` (the freezer does this
automatically as `repro/<label>/source.cs`). If the source is missing, the run is not
reproducible.

---

## 8. Pitfalls that have already bitten this project

- **Data revision.** Spotware revises M1 history. Two runs of the same config can differ
  by a few euros. Freeze one run and quote it.
- **M1 bars, not ticks.** Intrabar path is approximated. A tick-data run can differ.
- **Demo fills are optimistic.** Live spread, slippage and gaps are worse.
- **Reports overwrite.** One `Backtesting/` folder per bot/account. Freeze immediately.
- **Visual vs non-visual.** Capture code only runs in visual mode. Research does not need it.
- **Timeframe casing.** The report stores `h1`; the UI says `H1`. Normalise in filenames.
- **Currency.** The account is EUR. A USD pair still reports in EUR. Don't mix symbols.
- **Commission model.** Read it from the report; don't assume the broker's marketing page.
- **Three copies, one truth.** A bot source exists in `~/cAlgo/Sources/Robots/` (what
  builds), `lab/bots/<Bot>/src/` (the repo mirror) and `repro/<label>/source.cs` (what that
  run was built from). The freezer writes the third and never touches the second, so a
  session that edits cTrader and forgets to mirror leaves the repo claiming a source that
  never ran. `tools/align.py --check` catches it; `--adopt` takes the deployed copy,
  `--deploy` pushes the mirror.
- **Frozen files are frozen.** A run folder records the paths that existed at freeze
  time, and those are never hand-edited afterwards — every file is covered by
  `SHA256SUMS`, so a well-meaning edit turns a verifiable run into an unverifiable one.
  Two consequences you will see in the tree:
  - `TrendBasketD1/basket.json`, `RandomEntryD1/basket.json` and
    `RandomEntryD1/pairs.csv` still carry per-pair `path` values from the
    pre-migration workspace (`~/Documents/Default Project/ctrader-bots/...`). They are
    informational columns, not inputs; nothing reads them.
  - Runs frozen before the `~` scrub (`RandomEntryD1`) record absolute
    `/Users/.../cAlgo/...` paths in `RUN.md` and `summary.json`; later runs
    (`TrendRiderBot`) record the same locations as `~/cAlgo/...`. Same information.

  Everything written since the migration is repo-relative. The next legitimate
  re-freeze regenerates the stale columns; editing them by hand is not a fix.
- **Small samples.** Under ~100 trades is an anecdote. Say so.
- **Swap is a per-day tax, and it is the cost.** Measured on 1,587 closed trades
  (`research/carry.md`, `review.md` §10): swap is 96% of the cost bill at ~11-day holds,
  linear in time, and the schedule pays a positive rate on only 3 of 20 pair-sides —
  best +0.87%/yr against a 4.80%/yr markup. Consequences worth remembering before
  proposing an experiment: a higher timeframe with the same hold time *increases* cost;
  "trade less often" only helps if the hold shortens too; and no pair-side is paid enough
  to fund the hedge leg. Commission is rounding error by comparison (€0.22/trade).
- **Cost per trade ≈ risk × 5.2%/yr × days / stop-distance%.** Measured at three points on
  the same €10,000 silo: €6.56 (1-day H4, 1.5×ATR stop), €4.90 (8.6-day D1, 2×ATR stop),
  €1.90 (3-day D1, same 2×ATR stop). Cutting the hold only cuts the bill if the stop
  distance is held: shortening the *timeframe* tightens the stop, multiplies the position
  and gives the saving back. The arithmetic predicted €1.9–2.0 for the last of those and
  the run paid €1.90 (`review.md` §11).
- **One side carries the result.** TrendRider's shorts were positive while longs lost
  €278. Always split.
- **`parameterValues` is ignored.** cTrader 5.9.162 runs `Backtesting.Start` with the
  cBot's declared defaults regardless of the array. A campaign bakes values into the reusable
  `Lab_<Bot>_campaign` slot; never trust a `param.*` override that the report cannot
  prove.
- **The campaign slot is an artefact.** Each strategy has one reusable
  `Lab_<Bot>_campaign` slot. It is rebuilt per configuration and remains installed; it is
  not a strategy. The runner aborts if a run reports parameters other than the ones it
  requested, so never bypass that check by hand-editing the slot. cTrader persists bots
  in `~/cTrader/.config/Spotware/Settings/*/Default.ctr201` and re-emits `.algo` files
  from it, so delete unwanted leftovers in Automate, not with `rm`.
- **The registry is append-only.** `research/runs.jsonl` is the record; the leaderboard
  is a view of its latest rows. Never rewrite history to make a result look better.
- **A basket is not a portfolio.** `tools/basket.py` runs each pair as an independent
  €10,000 silo at the bot's risk setting. Aggregate net is the sum of the silos; the
  equal-weight portfolio scales it by 1/N. There is no margin, no cross-pair sizing and
  no shared equity curve. Correlated pairs can lose together, so the realized drawdown
  is a lower bound and the report prints an intratrade bound. Never quote the aggregate
  as if a single margined account produced it.
- **A basket is pre-registered as a whole.** Adding or removing a pair after seeing a
  result is cherry-picking. A pair that loses stays in the aggregate.
- **A negative control is not a candidate.** `tools/basket.py --control` runs the same
  management with a random entry and labels the tier `control`. Its purpose is to bound
  what no-entry-edge looks like at the same cost; it is never promoted and never gets a
  held-out period. Compare gross per trade, not net.
- **A rebuilt `.algo` stops resolving.** `dotnet build` replaces the file under
  `~/cAlgo/Sources/Robots/`, but cTrader keeps the registration it loaded earlier; the
  next `Backtesting.Start` fails with `robot_not_found` and no report is written.
  Restart cTrader after any build before queueing a run. `tools/basket.py --build` now
  does that automatically; `labrun.py --build` alone does not.
- **An interrupted backtest can wedge the engine.** Killing the cTrader backtest child
  (or an aborted basket) can leave the next run spinning at 100% CPU forever with no
  log and no report; the run never starts. Symptom: the `cTrader.Mac backtest` child
  has minutes of CPU on a D1 run that normally finishes in under a minute, and no
  `cBots/<Bot>/<guid>/Backtesting/log.txt` appears. Fix: kill the child and the
  orchestrator, `kill -TERM` cTrader, reopen it, and rerun. A D1 ten-year run is timing
  evidence only — do not diagnose a strategy from a stall.
- **Equity points are per trade close.** cTrader's report has one equity point per
  trade, with `minEquity`/`maxEquity` for the interval. The basket uses the last closed
  balance for the realized curve and the interval minima for the bound. Do not treat the
  points as daily marks.

---

## 9. Handoff between sessions

- **Experiment session** writes the frozen run and a row in `research/index.md`.
- **Campaign session** pre-registers a grid in `campaigns/`, runs it, and reports every
  configuration. It never edits the canonical cBot. See `research/campaign.md`.
- **Basket session** pre-registers a pair universe in `<Bot>/README.md`, runs one
  canonical bot across it, and reports the aggregate before inspecting a pair. See
  `sessions/basket.md`.
- **Review session** independently recomputes from `trades.csv` and checks the frozen
  folder. It does not edit the bot.
- **Video session** (`../video/`) only consumes frozen runs. It never reads a
  live `Backtesting/report.html`.

A result is ready to quote when: the frozen folder exists, `SHA256SUMS` verifies,
`summary.json` checks pass, and a second session has reviewed it.

### Same repo, two folders

The lab and the video pipeline are one repository:

    https://github.com/hermogenesII/trading-bot-lab

`lab/` holds the experiments; `../video/` holds the renderer and
publish kit. A session opened in either folder inherits the repo root `AGENTS.md`, which
is the shared contract.

There is exactly one copy of each run: the freezer writes it into
`lab/bots/<Bot>/repro/<run>/`, and the video reads that folder directly. If a run ever
appears in two places, delete the copy — do not keep them in sync.
