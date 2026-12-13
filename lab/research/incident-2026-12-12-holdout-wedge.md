# Incident — authorized 2025 holdout wedged with a disconnected account

**Date:** 2026-12-12 (UTC) · **Bot:** ETHVolTrendH4 · **Run:**
`20261212T150000Z-ETHVolTrendH4-HOLDOUT` · **Reporter:** reviewer

The authorized holdout did not fail on evidence. It never got data. This file is the
post-mortem, because the first record ("runner timed out after 3600 s") is true but
misleading: the engine did not stop, the account was offline, and the runner is now
wedged in a way that silently ignores every subsequent request.

## 1. What actually happened

| Time (UTC) | Event |
|---|---|
| 13:32:45 | In-sample control run `20261212T090000Z-ETHVolTrendH4` starts |
| 13:34:19 | Same bot, same symbol, 2022–2024, €10,000 → `done error=None` in **94 s** |
| 14:49:19 | Holdout child process launched, `balance=1000`, 2025-01-01 → 2025-12-31 |
| 14:49:20 | `Backtesting.Start returned` in the parent — no `done` line ever follows |
| ~15:49 | `labrun.py` gives up (3600 s) and exits 3 |
| 16:05 | Child still alive at 88% CPU, **1 h 16 m elapsed**, spinning |

## 2. Root cause: the demo account was disconnected

```
get_balance      → connectionState: "Disconnected", leverage 100, Spotware, Hedged
get_accounts_list→ login 5983868, isLive false, isOnline false
```

Every symbol becomes unusable the moment the account session drops, even though the
symbol catalogue still lists 443 instruments:

| Call | Result |
|---|---|
| `get_symbols` | 443 symbols, ETHUSD and BTCUSD present |
| `get_spot_prices` EURUSD / US 500 / XAUUSD / BTCUSD / ETHUSD | `Symbol not available` — all five |
| `get_symbol_details` ETHUSD | `Symbol not available` |
| `get_trendbars` EURUSD d1 2024-01-02…03-01 | 0 bars — `Symbol not available` |

That last row matters: the identical EURUSD D1 range returned **810 bars** about an hour
earlier. The data layer degraded between the in-sample run and the holdout launch, not
because of anything in the request.

The TCP sockets to the broker endpoint (`99.83.135.211:443`) are still
`ESTABLISHED` in both the parent and the child, and general internet works
(`spotware.com` → 200). So this is not a network outage: the **account session** was
invalidated while the transport stayed up. Re-login is required; reconnecting the socket
will not fix it.

## 3. Why it burns a core instead of exiting

`sample` of the child (3 s, 1 ms interval, 377 threads):

- Main thread: `ThreadNative_YieldThread` → `cthread_yield` → `swtch_pri` for **1647 of
  1710 samples (~96%)**. A managed `Thread.Yield()` spin loop waiting for a condition
  that never becomes true.
- Thread-pool workers: parked in `WaitHandle.WaitOne` → `__psynch_cvwait`. Idle.
- Aggregate: 67,769 of ~86,000 samples in `__psynch_cvwait`.

So it is not computing a backtest, and it is not going to finish. It spins waiting for
data that a disconnected session will never deliver.

## 4. Three consequences that need action, not narration

**(a) The holdout is not consumed.** No report, no `done.txt`, no metadata, and — because
the account was offline — no 2025 bars were ever loaded into the engine. Nothing about
2025 was observed by anyone. The holdout remains pristine and attempt 1 is recorded as
"no metrics produced".

**(b) The timeout killed the waiter, not the engine.** `labrun.py` exited; the child
process kept running for another hour. The engine never learned it had been abandoned.

**(c) The runner is now wedged and will silently ignore every future request.**
`LabRunner.cs:133`:

```csharp
if (_process != null && !_process.IsCompleted)
    return;
```

`_process` was assigned at `Backtesting.Start` and `Completed` never fired, so this guard
returns on every timer tick, forever. `state.txt` still contains the dead holdout id. Any
new `run.txt` written now is read, compared against a stale `_lastRunId`, and dropped
without a log line or a `done.txt` — the lab would look like it was "not picking up the
job" with no explanation. Restarting the plugin is mandatory, not optional.

## 5. Required fixes before the holdout is attempted again

Tooling only. The strategy, parameters, contract, and gates are unchanged and untouchable.

1. Kill the orphaned child (`pid 15337` at the time of writing) — it will never return.
2. Restart the LabRunner plugin (or cTrader), re-login the demo account, and confirm
   `connectionState == Connected` **and** that one spot price and one historical bar
   range resolve before any run is requested.
3. Preflight inside the runner, so this cannot recur silently:
   - refuse to call `Backtesting.Start` when the account is `Disconnected`;
   - refuse when the symbol's available history does not cover the requested window;
   - watchdog the child: no progress within N minutes ⇒ kill it, clear `_process`, write
     `done.txt` with `error=stalled_no_data`. Never leave `_process` non-null on exit.
4. Prove the €1,000 sizing path on a **non-2025** window before spending the holdout.
   The €1,000 tier has never been exercised on this bot; a 0-volume order at 0.5% risk is
   plausible and would be a different failure mode from the one seen here.

## 6. Retry rule

Attempt 2 is authorized **only** after §5.1–5.3 pass and the §5.4 smoke run completes
with `error=None` on a new run id. It uses a new id
(`20261213T…-ETHVolTrendH4-HOLDOUT2`) and `--metadata-file`. Same window, same balance,
same spread and commission, same source.

If attempt 2 also stalls, stop and escalate — do not burn a third. No 2025 run on any
symbol until the holdout is settled.

Demo only. This incident produced no strategy evidence in either direction.

---

## 7. Resolution (2026-12-13)

The account re-authenticated after the restart. Verified by reviewer before the smoke:
`connectionState = Authenticated`, EURUSD spot 1.07856/1.07857, EURUSD D1 44 bars,
ETHUSD H4 bars across 2025-01, 2025-06 and 2025-12, ETHUSD M1 991 bars for
2025-06-02…03, LabRunner `isRunning: true`, `ready.txt` present. Full 2025 coverage
exists, M1 included.

### The smoke run

`SMOKE-20261213-ETH1000` — ETHUSD H4, 2024-01-01 → 2024-12-31, €1,000, spread 8.0,
commission 30.0, `dataMode m1BarsFromServer`. Completed in ~25 s, `error=None`,
`report.json` written. Not frozen, not ledgered, P&L not quoted as evidence.

| Check | Result |
|---|---|
| Trades | 38 — **identical to the frozen 2024 slice, trade for trade** |
| Entry-time + direction match | 38/38 exact |
| Volume | 0.02 – 0.09 ETH, median 0.05 |
| Orders below 0.02 ETH | 0 |
| Orders at the 0.02 floor | 1 (2024-12-10, target 0.029 → 0.02) |
| Net / gross | +€134.93 / +€135.23, commissions −€0.30, swaps €0.00 |
| Profit factor | 2.71 (long 3.11 / short 2.17) |
| Max drawdown | −6.81% |
| Worst single trade | −0.56% of balance-before |
| Period leak | none — `testingPeriod` 2024-01-01…2024-12-31, no 2025 trade |

**Censoring at €1,000 is zero, confirmed empirically rather than by scaling.** The
trade set is not merely the same size — it is the same 38 signals at the same timestamps
in the same directions. The €1,000 tier is trade-set equivalent on this evidence.

### Decision-tier effective risk (corrected 2026-12-13)

The original estimate that the €1,000 tier risks approximately 0.41% was invalid. The
measurement compared against an inappropriate scaled reference and used a different FX
era. Measured from `ethvoltrend.json` using stop distance × realized volume ÷ balance at
entry and the trade-date rate, effective risk was median **0.46%**, maximum **0.50%**,
minimum **0.33%**, and zero trades exceeded the 0.50% cap. Floor rounding reduces risk by
about 8%, not 18%. Do not use the superseded 17%/31% volume-shortfall estimate or infer
holdout EUR profit by scaling the €10,000 run. The corrected evidence and conversion
mechanism are in [`signoff-2026-12-13-holdout.md`](signoff-2026-12-13-holdout.md).

This correction does not change the registered sizing rule or the holdout gates.

### Guarding attempt 2

The hardening in §5.3 is still required, but it is now *deferred* rather than blocking:
the human procedure below stands in for it for one run, and it must exist before any
4–8 week forward test. One deliberate exception, documented so it is not mistaken for
an oversight.

- Before writing `run.txt`: re-check `connectionState == Authenticated` and re-check
  ETHUSD H4 2025 coverage. Paste both outputs.
- Hard operational deadline: **10 minutes**. The smoke took 25 s and the 3-year run
  94 s, so a 1-year holdout has a ~20× margin. If `report.json` is absent at 10
  minutes: `pkill -f "cTrader.Mac backtest"`, write `watchdog.txt` with the reason,
  stop. The plugin self-heals because `Completed` fires when the child dies — that is
  also how the false `done.txt error=None` in the holdout folder came to exist.
- `done.txt` alone is never completion. Require `report.json`.

Demo only.

## 7. 2026-12-13 follow-up: false completion marker and sizing smoke

The holdout folder `20261212T150000Z-ETHVolTrendH4-HOLDOUT` now contains
`done.txt: 2026-12-12T16:29:41Z error=None`. The timestamp was written when the orphaned
child was killed, not when the backtest finished. The folder has no `report.json` and
no metrics. A `done.txt` alone must never be read as completion; require the matching
run's `report.json` as well. The holdout remains unconsumed.

The reviewer-authorized €1,000 smoke `SMOKE-20261213-ETH1000` covered 2024 only and
completed with `error=None` in about 25 seconds with a `report.json`. It produced 38
closed trades, the same count as the 2024 trades in the frozen €10,000 reference, with
realized volume from 0.02 to 0.09 ETH and none below the 0.02 ETH minimum. This was a
tooling control only: it was not frozen, added to the strategy ledger, or treated as
performance evidence. Its P&L is not recorded. No 2025 data was touched. A separate
reviewer go is still required before holdout attempt 2.
