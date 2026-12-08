# Sessions

The lab is designed to run in parallel: one session per bot (or one declared sweep of
up to three bots), plus one lab-ops session and one review session. Each session works in
the same folder but owns a different bot, so the cTrader report folders do not collide.

## The thread types

| File | Session | Job |
|---|---|---|
| `lab-ops.md` | Lab operator | Environment, freezer, index, scaffolding. No single bot. |
| `experiment.md` | One bot | Hypothesis → code → run → frozen result → verdict. |
| `campaign.md` | One parameter grid | Pre-registered configs → screen → OOS → scorecard. |
| `basket.md` | One pair universe | One canonical bot across many pairs → aggregate verdict. |
| `queue.md` | Next from the ledger | Take the next queued strategy, run it, update `research/strategies.md`. |
| `sweep.md` | A declared batch | Run up to three independent strategies sequentially in one session. |
| `review.md` | Independent reviewer | Recompute a frozen run and try to break the claim. |

Another thread type lives next door: the **video session**, in
`../video/`. It owns one frozen run and turns it into published cuts. It
never writes bot code and never reads a live `report.html` — it only consumes what the
experiment thread froze. Both folders are one repo (`trading-bot-lab`), so a session
opened in either place picks up the same root `AGENTS.md`.

The main threads are pre-created in the app. To start another experiment, create a new
session and paste `experiment.md`; for a grid, paste `campaign.md` and fill in the
strategy, screen year and grid; for a basket, paste `basket.md` and fill in the bot,
pair universe, verdict period and gates.

## How to open a new session

1. New session in the desktop app.
2. Working directory: `~/Desktop/personal/trading-bot-lab`.
3. Paste the whole contents of the relevant file.
4. Fill every placeholder before the agent writes code.

Do not reuse an experiment session for a second bot. The whole point is that each bot's
context, code and report folder stay separate.

## Parallel safety

- Two **different** bots can run in parallel: cTrader writes to
  `~/cAlgo/Data/cBots/<Bot>/...`, so the folders are separate.
- Two runs of the **same** bot cannot: each run overwrites
  `Backtesting/report.html`. Freeze immediately, or serialise those runs.
- The video pipeline (`../video/`) is off-limits to bot sessions. It consumes
  frozen runs only.

## What the agent needs from you

The loop is automated, but cTrader must be open and logged into the demo account. The
agent will:

1. write the `.cs`,
2. build it and queue the run through `tools/labrun.py` (a campaign through
   `tools/campaign.py`, or a basket through `tools/basket.py`),
3. freeze and analyse the report,
4. write the verdict and the index row.

If the run is not frozen, there is no result. If you change a setting, say so; it is a
new run.
