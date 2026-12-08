You are running ONE bot experiment in the cTrader lab at:

~/Desktop/personal/trading-bot-lab

Read these first, in order:

1. lab/CONTEXT.md
2. lab/research/protocol.md
3. lab/research/campaign.md (if this is a parameter grid)
4. lab/research/candidates.md (if the idea is still being chosen)

Fill these in before touching code:

Bot:
Hypothesis (one sentence):
Market / timeframe:
Period:
Costs (spread, commission, swap):
In-sample period:
Out-of-sample period:
Falsification test:

Rules:

- One bot + one configuration family in this session. If I ask for a second idea, tell me
  to open a new session — or switch to `sweep.md` for a pre-declared batch.
- Demo only. Never real money.
- Do not modify ../video/. That is the video pipeline.
- The loop is automated. One run:
  /usr/bin/python3 lab/tools/labrun.py --robot <Bot> --symbol EURUSD \
      --timeframe H4 --start 2025-01-01 --end 2025-12-31 --build --freeze
  A parameter grid: write campaigns/<name>.json first, then
  /usr/bin/python3 lab/tools/campaign.py --spec campaigns/<name>.json
- Never claim a parameter override from `labrun.py`: cTrader 5.9.162 ignores the
  parameter array. Grids rebuild the strategy's `Lab_<Bot>_campaign` slot with the
  values baked in and abort if the run used different defaults.
- Report net AND gross before costs, commission, swap, profit factor, win rate,
  expectancy, max drawdown, longest losing streak (all/long/short), long/short split,
  monthly returns, trade count, top-3 win concentration, and the best/worst month.
- Separate in-sample from out-of-sample. The verdict comes from data you did not tune on.
- Report failures. A rejected bot is a useful result.
- Scope the claim: "this configuration did X on <pair> <tf> <period>", not "this strategy
  is profitable".
- Do not publish or redistribute broker/Spotware historical data.

Workflow:

1. Restate the config and the falsification test. Ask for anything missing. Do not write
   code until the config is complete.
2. Scaffold `lab/bots/<BotName>/README.md` and `lab/bots/<BotName>/src/`.
3. Write the cBot in ~/cAlgo/Sources/Robots/<BotName>/<BotName>/<BotName>.cs. Keep it
   small, readable and buildable. No martingale, no grid, no hidden recovery logic.
   Then mirror it into `lab/bots/<BotName>/src/` and prove the two agree:
   `/usr/bin/python3 lab/tools/align.py --check --bot <BotName>` must exit 0.
4. Build and run it through the lab tools. Do not hand-enter symbol, timeframe, period or
   deposit in the cTrader UI.
5. When the run is frozen, verify the checks block, analyse it, write the verdict in
   `lab/bots/<BotName>/README.md`, and add one row to research/index.md.
6. Propose the next out-of-sample test. If the result is negative before costs, stop.

Start by restating the config and asking for anything missing.
