# ETHVolTrendH4 forward audit pre-start handoff — 2026-12-13

This is an execution audit on the Spotware demo account only: account 5983868,
EUR 1,000, ETHUSD H4. The 2025 holdout is consumed. There is no new batch, backtest,
capital step, or strategy configuration authorized.

## Pre-start checklist

| Item | State | Evidence / next action |
|---|---|---|
| Consumed 2025 request cannot replay | **Done** | `~/cAlgo/Data/LabRunner/run.txt` now contains `id=FORWARD-AUDIT-SENTINEL-DO-NOT-RUN` and `robot=__NO_ROBOT__`. `state.txt` still contains the consumed `20261213T120000Z-ETHVolTrendH4-HOLDOUT2` ID. |
| LabRunner stopped | **Done** | cTrader showed `Running plugins: 0`; its Installed Plugins and LabRunner switches were both off. `ready.txt` is absent while the plugin is stopped. Leave it off for the audit. |
| “Allow trading via MCP” disabled | **Unverified; blocks start** | The visible settings page remained on Plugins, and the MCP Server category could not be opened through the exposed AX controls. No MCP setting was changed. Verify this toggle directly in cTrader Settings before attaching the bot. |
| Existing ETHVolTrendH4 instance configured | **Not ready** | The app observation supplied for this handoff showed the one local instance on EURUSD H1. Set that existing instance to ETHUSD / H4 only after the remaining safeguards are confirmed; the scheduled instance starts automatically at market open after its symbol and timeframe are changed. Do not start another instance. |
| EXEC_AUDIT retrieval | **Procedure documented; ETH instance not yet verified** | Expected cTrader log: `~/cAlgo/Data/cBots/ETHVolTrendH4/<instance-guid>-Default/RealTime/log.txt`. The general folder pattern and read access were checked against existing local cBot real-time logs; the ETH real-time folder does not exist before attach. On attach, locate it with `find "$HOME/cAlgo/Data/cBots/ETHVolTrendH4" -path '*/RealTime/log.txt' -type f -print`, follow with `tail -F "$LOG"`, and verify the initial `started` event (account 5983868, EUR, balance 1000, symbol leverage 3, bot floor 0.02 ETH). If the file or event is absent, stop the instance and leave the audit incomplete. At close, preserve the raw log with `cp "$LOG" lab/research/ethvoltrendh4-forward-realtime.log` and export records with `grep 'EXEC_AUDIT ' "$LOG" > lab/research/ethvoltrendh4-forward-audit.jsonl`. |

## Bot floor and venue minimum

The venue minimum is 0.01 ETH. The bot's registered 0.02 ETH floor (venue minimum 0.01)
is a separate eligibility rule and remains unchanged. At EUR 500 the venue floor could leave an order
up to 50% under the target risk; do not start at EUR 500 or lower the bot floor. The
approved audit tier remains EUR 1,000 only.

## Start boundary

No cBot instance was started, no order was placed, and no backtest was run during this
pre-start work. Do not change the existing instance to ETHUSD / H4 until the MCP trading
permission has been verified off and the log retrieval procedure is ready. Because the
instance is scheduled, changing those dropdowns will arm it to start automatically when
the market opens. Do not change source, strategy rules, timeframe, symbol after setup,
or the 0.02 ETH bot floor.
