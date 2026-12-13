# ETHVolTrendH4 — pre-registration

**Status:** `holdout PASSED; forward phase approved; execution audit at EUR 1,000`. The reviewer approved a 4–8 week demo forward phase as an execution audit only. It is not a performance test. Attempt 1 produced no metrics and did not consume 2025. The €1,000 2024 sizing smoke passed its tooling gates and is not strategy evidence. Holdout attempt 2 completed and froze once on 2026-12-13; 2025 is consumed. No capital ladder above EUR 1,000 and no batch are authorized.

At EUR 1,000, measured from `ethvoltrend.json` using stop distance × realized volume ÷ balance at entry and the trade-date rate, effective risk was median 0.46%, maximum 0.50%, minimum 0.33%, and zero trades exceeded the 0.50% cap. Floor rounding reduces risk by about 8%, not 18%. The tier can never overshoot. This forward phase records execution quality only; P&L is not a criterion.

## Run attempt log

- **2026-12-11:** `labrun.py --build --restart --freeze` built successfully, then exited 3 before writing a LabRunner request because `ensure_runner.py` reported `plugin row not found: LabRunner`. The cTrader restart left a `Synchronisation: version conflict` sheet for the unrelated `CostProbe` algorithm, offering **Local** and **Cloud** choices. The previous `ready.txt` and `state.txt` were stale, and the plugin log had no ETH run. No ETH run ID was queued, no backtest started, and no frozen result was produced. The modal was later cleared; a subsequent request using the rejected `Hour4` token is documented below and was not a backtest.
- After the user cleared the CostProbe sync sheet, cTrader showed a fresh LabRunner start (`OnStart`, watching `run.txt`, auto-run enabled). The prior request `20261210T163353Z-ETHVolTrendH4` used `timeframe=Hour4` and ended with `done.txt: error=bad_timeframe`; the plugin log stopped after `robot resolved: ETHVolTrendH4`, before logging a timeframe or calling `Backtesting.Start`. The folder has only `done.txt`, no report/trades/summary, and is not a strategy result or run tally entry. The adjacent CostProbe run succeeded with `timeframe=Hour`, which is a valid token.

The cause is recorded verbatim: “LabRunner timeframe token must be one of d1|daily|h4|h1|hour|m30|m15|m5. 'Hour4' is rejected before execution. Hardcode the token in labrun.py and document the display-name vs token difference.” `labrun.py` now maps display labels to these accepted tokens, rejects unknown values before writing `run.txt`, and rejects consumed IDs. The corrected request used new ID `20261212T090000Z-ETHVolTrendH4` and wrote `timeframe=h4`.

- **2026-12-12:** One request used ID `20261212T090000Z-ETHVolTrendH4`, `timeframe=h4`, ETHUSD, 2022-01-01 through 2024-12-31, €10,000 balance, spread 8.0, and commission 30.0. It resolved `ETHVolTrendH4`, called `Backtesting.Start`, completed with `error=None`, and was frozen at [`repro/2022-2024-ethusd-h4-eur10000/`](repro/2022-2024-ethusd-h4-eur10000/). The frozen `summary.json` records 122 trades, gross +€2,467.70, commissions −€19.22, swaps €0.00, net +€2,448.48, profit factor 1.716, max drawdown −7.34%, and a three-year cluster-bootstrap 97.5% lower bound of +€974.31. Annual gross was +€533.06 (2022), +€324.77 (2023), and +€1,609.87 (2024). The trade-count, zero-swap, and annual-sign checks passed. The lower bound is degenerate by construction (see below), not independent evidence. The request omitted `--metadata-file`, so the summary has no `execution_metadata`; the exposure audit was reconstructed from frozen `trades.csv` as recorded below. No 2025 holdout was run.
- **2026-12-12:** Reviewer authorized one holdout with ID `20261212T150000Z-ETHVolTrendH4-HOLDOUT`: ETHUSD H4, 2025-01-01 through 2025-12-31, €1,000, spread 8.0, commission 30.0. The request used `--metadata-file` and the exact `h4` token. LabRunner resolved the robot, logged `calling Backtesting.Start` and `Backtesting.Start returned`, but wrote no `done.txt`, report, or metadata within the 3600-second wait; `labrun.py` exited 3. At that timeout the run folder contained only `run.txt` and `params.json`; no freeze or `repro/` folder was created. A read-only status check found neither installed cTrader app running. This is an incomplete execution, not a strategy result: no holdout metrics or pass gates can be assessed. Keep 2025 locked and do not retry or run another 2025 test until reviewer direction. The later false-positive `done.txt` is documented below.
- **2026-12-13 recovery:** The orphaned backtest child PID 15337 was confirmed absent after termination. cTrader was relaunched, but the visible account state remained `Reconnecting` / `Connecting to a/c 5983868`; the Automate toolbar showed `Running plugins: 0`, and `~/cAlgo/Data/LabRunner/ready.txt` was absent. The connection and market-data preflight therefore failed before the smoke step. No smoke `run.txt` was written, no new backtest started, and no 2025 data was loaded. Attempt 1 remains unconsumed; wait for the connection/data preflight, then complete the €1,000 sizing smoke before requesting reviewer go for attempt 2.
- **2026-12-13 sizing smoke:** Reviewer-authorized run `SMOKE-20261213-ETH1000` used ETHVolTrendH4 / ETHUSD / H4, 2024-01-01 through 2024-12-31, €1,000, spread 8.0, and commission 30.0. `run.txt` was overwritten with this config before starting. LabRunner completed with `error=None` in about 25 seconds and produced `report.json`. The report contains 38 closed trades, matching the 38 2024 trades in the frozen €10,000 reference run; realized volume was 0.02–0.09 ETH, with zero trades below the bot's 0.02 ETH floor (venue minimum 0.01). This is a tooling-only smoke: it was not frozen, is not strategy evidence, and its P&L is not recorded here. 2025 was not touched by the smoke. Reviewer go for holdout attempt 2 followed after the separate preflight.
- **2026-12-13 false-positive completion marker:** The holdout folder `20261212T150000Z-ETHVolTrendH4-HOLDOUT` now contains `done.txt` with `2026-12-12T16:29:41Z error=None`. That marker was written when the orphaned child was killed, not when a backtest completed. The folder has no `report.json` and no metrics. A `done.txt` alone must never be read as completion; require the matching run's `report.json` as well. This false positive does not consume the holdout.
- **2026-12-13 holdout attempt 2:** Reviewer-authorized run `20261213T120000Z-ETHVolTrendH4-HOLDOUT2` used ETHVolTrendH4 / ETHUSD / H4, 2025-01-01 through 2025-12-31, €1,000, spread 8.0, and commission 30.0. The reviewer preflight is recorded in [`preflight-2026-12-13-holdout2.md`](../../research/preflight-2026-12-13-holdout2.md). LabRunner logged `Backtesting.Start`, completed with `error=None` in about 38 seconds, produced the matching runtime `report.json`, and froze the result at [`repro/2025-ethusd-h4-eur1000-holdout/`](repro/2025-ethusd-h4-eur1000-holdout/). The frozen summary records 36 trades, gross +€55.58, commissions −€0.06, swaps €0.00, net +€55.52, profit factor 1.694, balance drawdown −2.05%, and report equity drawdown −4.18%. Longs: 15 trades, gross +€56.51, net +€56.47. Shorts: 21 trades, gross −€0.93, net −€0.95. Realized volume was 0.02–0.08 ETH; 5/36 (13.9%) were at the bot's 0.02 ETH floor (venue minimum 0.01), and no signals were censored. From frozen execution metadata at 1:3 leverage, first-trade margin was €33.77 and maximum single-position margin was €67.55.

Monthly gross is grouped by trade close month, as in the frozen trade history:

| Month | Gross |
|---|---:|
| 2025-01 | −€2.31 |
| 2025-02 | +€7.09 |
| 2025-03 | −€10.60 |
| 2025-04 | +€2.91 |
| 2025-05 | +€24.69 |
| 2025-06 | −€16.01 |
| 2025-07 | +€42.56 |
| 2025-08 | +€2.70 |
| 2025-09 | −€4.35 |
| 2025-10 | +€3.16 |
| 2025-11 | +€19.92 |
| 2025-12 | −€14.18 |

Positive trade-level gross sums to €135.61. The best month (July, €42.56) was 31.4% of that amount; the largest single trade (+€46.76 on 2025-07-22) was 34.5%. This consistent trade-gross denominator is used for both concentration figures; each is below the 50% ceiling. All four registered gates passed. One trade accounts for 84% of net; excluding it leaves +€8.76. Shorts netted −€0.95 while longs netted +€56.47, so the short side is not validated out of sample. The holdout ran at about 46% of the 2024 rate in USD. The corrected conversion note is in the section below.

## Fixed hypothesis and configuration

ETHUSD may produce directional continuation after volatility expands from a quieter range. The exact cTrader symbol is **ETHUSD**. This is one fixed configuration, not a parameter search.

- Bars: H4, UTC; server M1 bars aggregated by cTrader.
- In-sample: 2022-01-01 through 2024-12-31, based on the measured earliest D1 bar of 2021-12-28. The first 100 bars are warm-up only. This leaves three complete annual clusters; the reported cluster-bootstrap bound is degenerate as described below.
- Volatility condition: ATR(14) on the completed bar is greater than the median of the previous 100 ATR(14) values.
- Entry: buy on a completed close above the prior 20-bar high or sell below the prior 20-bar low when the volatility condition is true. Enter at the next available bar.
- Initial stop: 2 × ATR(14) from entry. Exit on the opposite 10-bar channel or the stop, whichever occurs first. One position maximum; no target or add-on.
- Sizing: target 0.5% of balance at the initial stop. Normalize down to the 0.01 ETH step. The bot's 0.02 ETH floor (venue minimum 0.01) is the eligibility threshold. A valid order must meet the bot's floor, and its initial-stop risk must not exceed 1% of balance. Otherwise skip the signal; do not round up.

## Reviewer caveats and exposure audit

**Conversion caveat:** EUR amounts use the EURUSD rate at the end of the backtest window: 1.0400 for the 2022-2024 in-sample run, 1.1745 for the 2025 holdout. The engine uses one rate per run, so EUR amounts are comparable only within a run. Do not compare EUR figures across runs with different windows without normalising to USD. Repricing the in-sample trades at historical daily rates gives gross €2,405.49 instead of the frozen €2,467.70 (−2.5%); all three years remain gross-positive. Repricing the holdout at trade-time rates gives gross €56.50 instead of the frozen €55.58 (+1.7%). Keep both frozen figures unchanged. The constant multiplier does not alter PF, percentage drawdown, or concentration gates.

**Bootstrap caveat:** the frozen lower bound is +€974.31. The 97.5% three-cluster bound is degenerate by construction; it restates year-sign consistency and is not independent evidence of dispersion. The lower bound is retained as a reported number, not a separate independent gate.

**Exposure reconstruction from frozen `trades.csv`:** each position's notional is reconstructed from `volume × entry_price`, converted from USD with the engine's 1.0400 rate, then divided by the CostProbe-measured ETH symbol leverage of 3.

| Measure | Median | Maximum |
|---|---:|---:|
| Notional | €1,543 | €3,955 |
| Margin at 1:3 | €514 (4.7% of equity) | €1,318 (12.5% of equity) |

These are computed estimates, not observed margin values. The cBot source prints `margin used` and `symbol leverage` (`source.cs:144–146`), but those lines did not appear in `plugin.log`. This closes the in-sample exposure audit without changing or re-running the frozen bot. Do not rebuild or rerun the in-sample result. The separately approved forward build adds a demo-account guard and execution-audit logging only; its registered entry, exit, stop, sizing, and timeframe rules remain unchanged.

## Costs and financing

The one 2026-12-10 universe snapshot measured a **0.61 price-unit** spread. The pre-registered assumption is **0.80 price units**, which is wider than that single snapshot but has not been validated as typical. The frozen CostProbe summary records that 8 pips was applied; its `costprobe.json` records pip size `0.1`, so 8 pips equals 0.80 price units. This confirms the test setting only, not its market realism. See the [universe survey](../../research/universe.md), [frozen summary](../CostProbe/repro/2024-cost-probe-ethusd-h1/summary.json), and [captured symbol fields](../CostProbe/repro/2024-cost-probe-ethusd-h1/costprobe.json).

The sampled symbol fields report commission 0 under the USD-per-million model and zero long/short swaps with calculation type Pips. The two-day frozen summary also records commissions €0.00 and swaps €0.00; its run metadata records the LabRunner USD 30 per million setting. Pre-registered financing assumption: zero long and short financing at the measured demo schedule, with the LabRunner commission setting unchanged and financing left enabled. If a strategy summary records nonzero swaps or a different commission model, stop for cost review; do not substitute a new assumption after seeing performance.

The venue minimum size is 0.01 ETH. The bot's 0.02 ETH floor (venue minimum 0.01) is a separate eligibility rule; eligible orders use risk calculated from the actual stop, contract size, and cTrader EUR conversion. The survey's sample-price 5% stop estimates €0.68 risk for 0.01 ETH at €10,000; this is only a sizing reference, not a reason to change the 2 × ATR stop.

## Holdout registration and current status

The reviewer authorized one 2025 holdout at the €1,000 decision tier. Attempt 1 produced no metrics and did not consume 2025; attempt 2 completed once and is frozen above. The holdout passed and 2025 is consumed. The reviewer has now approved a 4–8 week demo execution audit at EUR 1,000 under the conditions below. No capital ladder above EUR 1,000, parameter grid, replacement configuration, or batch is authorized.

**Reviewer pre-run trade-set check (2026-12-12):** Scaling the 122 in-sample volumes to €1,000 and flooring to the 0.01 ETH step gives a minimum of 0.02, median 0.07, and maximum 0.29 ETH; 0/122 orders (0.0%) fall below the bot's 0.02 ETH floor (venue minimum 0.01), below the 10% escalation threshold. The margin is thin: the smallest in-sample volume corresponds to ATR around USD 118, and censoring begins near 2 × ATR > USD 130, only about 10% above the highest volatility observed in 2022–2024. 15.6% of in-sample trades are at or below 0.03 ETH.

At €1,000, 0.5% risk is €5 and the bot's 0.02 ETH floor (venue minimum 0.01) sets the minimum eligible order. Expected trade-set equivalence is the same rule-generated signals as the €10,000 reference, except signals censored by the bot's floor/sizing rule. The pre-run check estimated 0/122 censored signals; the completed 2025 holdout also recorded zero censored signals. Five of 36 closed trades (13.9%) used the 0.02 ETH floor, below the 20% material-under-risk flag.

The completed holdout report includes the 2025 result, direction split, realized margin at 1:3, and the conversion caveat verbatim: “EUR amounts use the EURUSD rate at the end of the backtest window: 1.0400 for the 2022-2024 in-sample run, 1.1745 for the 2025 holdout. The engine uses one rate per run, so EUR amounts are comparable only within a run. Do not compare EUR figures across runs with different windows without normalising to USD.”

Holdout pass requires positive net after costs, profit factor > 1.2, maximum drawdown < 15%, and no single trade or month above half of trade-level gross profit (€135.61). Attempt 2 passed all four gates. Report realized swap and financing separately; the frozen swaps were €0.00, consistent with the registered zero-financing assumption.

## Approved demo forward execution audit

- Account size: EUR 1,000 only; do not start at EUR 500. Scaling the 36 realized holdout volumes to EUR 500 puts 17/36 signals (47.2%) at the venue's 0.01 ETH minimum. That venue floor can leave an order up to 50% under the target risk; the bot's 0.02 ETH floor is a separate internal eligibility rule and remains unchanged. EUR 1,000 is the floor for this phase.
- Keep the registered ETHUSD H4 rules, 0.5% risk, 2×ATR stop, 20-bar breakout, opposite 10-bar exit, and the bot's 0.02 ETH floor (venue minimum 0.01) unchanged. Do not substitute a symbol, timeframe, or configuration.
- For every trade, record realized spread against the fixed 8.0-pip assumption, fill price against the signal bar, actual swap (must be zero), margin versus the 1:3 model, and whether the bot's 0.02 ETH floor (venue minimum 0.01) behaves as in the backtest.
- The forward build retains the same signal, sizing, stop, and exit logic. It refuses non-backtest starts unless the account is the approved demo account 5983868 in EUR. Each `EXEC_AUDIT` JSON log line records the entry quote/spread, signal-bar close, fill price, volume/floor flag, actual margin, converted notional and expected 1:3 margin; swap changes and final swap, commission, and net are recorded per position. The expected path is `~/cAlgo/Data/cBots/ETHVolTrendH4/<instance-guid>-Default/RealTime/log.txt`. Existing real-time logs for other cBots confirm this cTrader folder pattern; the ETH instance-specific log is not created until attach.
- To locate and follow it after attach, use `find "$HOME/cAlgo/Data/cBots/ETHVolTrendH4" -path '*/RealTime/log.txt' -type f -print` and then `tail -F "$LOG"`. Confirm the initial `EXEC_AUDIT` event with account 5983868, EUR, balance 1000, symbol leverage 3, and `minimum_eligible_volume_eth` 0.02 before treating the audit as recording. At phase close, preserve the raw log and export the structured lines with `cp "$LOG" lab/research/ethvoltrendh4-forward-realtime.log` and `grep 'EXEC_AUDIT ' "$LOG" > lab/research/ethvoltrendh4-forward-audit.jsonl`. Keep both files in the demo audit record.
- This 4–8 week phase is an execution audit, not a performance test. P&L is not a criterion; about five trades are expected. A flat or slightly negative result is expected and is not a failure. A profit is not confirmation.
- Stop the phase and reopen the cost model if realized spread is materially above 8 pips, any nonzero swap is charged, fills are worse than the signal bar beyond the spread, or margin is inconsistent with 1:3.
- Do not change parameters, timeframe, symbol, or configuration. A failure closes this configuration; it does not invite a variant. 2025 is consumed; do not rerun it or call a 2026 test under this registration a holdout.

The in-sample run had 122 closed trades and positive gross in each of 2022, 2023, and 2024. Its originally registered bootstrap lower bound remains +€974.31, but reviewer analysis found it degenerate by construction; it restates year-sign consistency and is not independent evidence of dispersion. No in-sample re-run or re-freeze is permitted.

Freeze each backtest before another starts. The in-sample and holdout records remain unchanged. No further backtest, parameter grid, replacement rule, capital ladder above EUR 1,000, or batch is authorized by this registration.
