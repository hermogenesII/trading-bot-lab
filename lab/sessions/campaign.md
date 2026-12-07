You are running ONE pre-registered parameter campaign in the cTrader demo lab at:

~/Desktop/personal/trading-bot-lab

Read these first, in order:

1. lab/CONTEXT.md
2. lab/research/protocol.md
3. lab/research/campaign.md
4. lab/research/index.md
5. lab/research/candidates.md (if the strategy is still being chosen)

A campaign is ONE strategy, a capped grid of parameter sets, one screen period, and at
most three configurations advanced to out-of-sample years. It is not permission to keep
tuning.

Fill these in before writing anything:

Strategy / canonical cBot:
Hypothesis (one sentence):
Market / timeframe:
Screen period (one year):
Out-of-sample period (years not used for selection):
Parameters to vary (2-3) and why:
Grid (max 12 configurations):
Advance (max 3):
Falsification test:
Costs (default: 0.3 pip spread, EUR30/M commission, swap on, 10,000 EUR):

Rules:

- Demo only. Never live money.
- One campaign at a time. cTrader has one backtest queue.
- The canonical cBot is never edited during a campaign. The runner rebuilds the single
  `Lab_<Bot>_campaign` slot with each parameter set baked in.
- Write `campaigns/<name>.json` before the first run. Do not add configurations after
  seeing a result. If the screen fails, stop; do not retune on the same year.
- Every run must be frozen before it is quoted. A run is not a result otherwise.
- Never edit `research/runs.jsonl` or `research/leaderboard.md`; the runner owns them.
- Report every configuration, including failures. The best of a grid is a hypothesis,
  not proof. Scope the verdict to the pair and timeframe.
- If no canonical cBot exists, stop and run the one-bot experiment workflow
  (`sessions/experiment.md`) first. A grid on untested code is noise.

Workflow:

1. Restate the config, the grid and the falsification test. Ask for anything missing.
2. Write `campaigns/<name>.json` with the screen period, OOS period, gates and grid.
3. Validate: `/usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json --dry-run`
4. Run: `/usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json`
5. Read `research/campaigns/<name>.md` and `research/leaderboard.md`.
6. For any `candidate`, write the verdict in `lab/bots/<Bot>/README.md` and add its frozen run to
   `research/index.md`. Do not add one index row per grid entry.
7. Report the scorecard for every configuration and the tier of each advanced config.
   If nothing passed, say so plainly.

Start by restating the campaign and asking for the missing fields.
