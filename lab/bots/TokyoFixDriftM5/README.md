# TokyoFixDriftM5

Status: rejected at the €10,000 reference tier after one frozen run; the capital
ladder stopped because gross P&L was negative. Batch: `SWEEP-2026-12-09-01`, order
2 of 2. This standalone test does not rank or compare currency pairs.

## Hypothesis

USDJPY may rise as dollar demand builds ahead of the 09:55 Asia/Tokyo benchmark fix.
The cited study reports U.S. dollar appreciation ahead of the Tokyo fix and
depreciation afterward. This bot tests only the pre-fix hour, with a fixed exit at the
fix time; it does not test the post-fix reversal.

## Locked configuration

- Symbol: USDJPY only. Timeframe: M5, server M1 bars.
- Scored period: 2015-01-01 through 2024-12-31. Held-out period: 2025-01-01 through
  2025-12-31, only after a candidate.
- The cBot declares `[Robot(TimeZone = TimeZones.UTC)]`, so cTrader datetime
  references, including `Bars.OpenTimes`, are UTC. Convert each bar time with
  `TimeZoneInfo.ConvertTimeFromUtc` and the IANA zone returned by
  `TimeZoneInfo.FindSystemTimeZoneById("Asia/Tokyo")`. Do not use the computer's
  local zone, broker display offset, or a hard-coded UTC offset. If the IANA zone
  cannot load, fail on start; never fall back to a fixed offset.
- Skip Saturdays and Sundays. Asia/Tokyo has no DST transition; UTC-to-zone
  conversion still avoids relying on a broker server offset that may move seasonally.
  Do not apply a Japanese holiday calendar: trade on Monday–Friday when the scheduled
  entry bar is present.
- M5 bars represent the 08:55 and 09:55 boundaries exactly. On each Monday–Friday
  with the 08:55 bar, open one long USDJPY leg. Close at the first available M5 bar
  at or after 09:55. If the entry bar is missing, skip that day's signal. If the
  scheduled exit bar is missing, keep the hard stop active and record the actual
  delayed close time. There are no other entries or re-entries.
- Each leg has a fixed 12-pip hard stop and no take-profit. This is an unoptimized,
  pre-registered intraday risk cap, not a volatility estimate and not selected to make
  a particular balance trade. It can stop a leg before its scheduled exit and truncate
  a later reversal. Use the same stop at every capital tier. Size for 0.5% of current
  equity at the stop. Normalize volume down to the broker step; if it falls below
  minimum volume, skip the signal rather than round up. A stopped leg stays flat until
  the next scheduled day.
- No news or direction filter.
- Reference evidence: Krohn, Mueller, and Whelan document U.S. dollar appreciation
  before the Tokyo, ECB, and London fixes and reversals afterward. The Tokyo fix is at
  09:55 local time. This is a narrow single-pair retail-cost test, not a reproduction
  of their multi-currency portfolio: [*Foreign Exchange Fixings and Returns around the
  Clock*](https://doi.org/10.1111/jofi.13306), [NBER working paper on FX fix times](https://www.nber.org/papers/w21518).

## Costs and account

- EUR hedging account, 1:100 leverage.
- Server M1 bars; fixed 1.0-pip spread, €30 commission per million USD volume, swap
  on.
- The 1.0-pip spread is a preregistered conservative event-cost assumption; it does
  not model time-varying spreads or slippage. Spread is applied to fills; commission
  and swap are the separately reported fees.

## Capital plan

Run identical source, dates, signals, and costs at these EUR balances, one backtest
at a time:

1. €10,000 reference first.
2. €1,000 decision tier.
3. €5,000 and €25,000 scaling checks.
4. €500 deployability-only check; it cannot qualify the strategy.

Before queueing a run, confirm `ready.txt` names a live LabRunner `algohost` PID. Check
the last lines of `plugin.log` for `OnStart` and `watching ... run.txt`. The last
`calling Backtesting.Start` must be followed by `Backtesting.Start returned` and
`done error=None`; `state.txt` names that completed run, whose `runs/<id>/done.txt`
must also contain `error=None`. There must be no unmatched start in the log. `run.txt`
is the consumed config and may not retain its `id` line.
For this already-built bot, keep cTrader and the ready plugin running; do not restart
or rebuild. Start the €10,000 reference run with `--no-start`:

```bash
/usr/bin/python3 lab/tools/labrun.py \
  --robot TokyoFixDriftM5 --symbol USDJPY --timeframe M5 \
  --start 2015-01-01 --end 2024-12-31 \
  --balance 10000 --spread 1.0 --commission 30 --no-start --freeze \
  --out lab/bots/TokyoFixDriftM5/repro/2015-2024-usdjpy-m5-eur10000
```

For later tiers, keep the plugin running, source and all settings identical; change only
`--balance` and the balance suffix in `--out`. Freeze each run in its own
balance-labelled folder and confirm `summary.json` records the requested
`starting_capital`. Compare the trade key `(symbol, side, entry time, close time)`
with the €10,000 reference. The €1,000, €5,000, €10,000, and €25,000 trade sets must
match exactly; gross and net returns as percentages of starting balance must each be
within 0.5 percentage points of the reference. At €500, record skipped signals and
the fraction of intended legs executable; never increase volume above the risk target
to force a fill. The €1,000 tier is hypothetical demo research, not a real-money
funding decision.

## Gates and stop rules

- Candidate gates apply independently at both €1,000 and €10,000:
  - complete frozen-run checks; at least 1,000 closed legs;
  - gross and net return above zero, profit factor at least 1.20, and realized maximum
    drawdown no greater than 15%;
  - at least 6 of 10 scored years net positive;
  - compute each leg's gross and separately reported fees (commission plus swap) as a
    percentage of equity immediately before entry; mean gross per leg must exceed mean
    fees per leg;
  - the three largest winning legs contribute less than 50% of gross profit;
  - the exact trade-set and normalized-return equivalence checks above pass at all
    research tiers.
- This is the second test in a two-test family sweep. Require a lower one-sided 97.5%
  year-clustered bootstrap bound for mean gross return per leg above zero, the
  pre-registered family-wise 5% correction.

For the year-clustered bound, calculate the mean gross return per leg separately for
each of the ten calendar years, using each leg's gross as a percentage of equity
immediately before entry. Bootstrap those ten annual means with replacement for
10,000 replicates; the 2.5th percentile must be above zero. Use this method at both
gate balances.

If the €10,000 reference run has gross P&L at or below zero, stop this strategy's
capital ladder and record the rejection. If positive, run the remaining tiers one at
a time even if another gate fails, so the capital behavior is recorded. A candidate,
`needs-more-data`, error, or blocked result stops the declared batch. Do not tune the
schedule, stop, or spread after seeing a result. Keep the held-out period unused unless
the full in-sample capital gates pass.

## Verdict

**Rejected at the €10,000 reference tier.** The first tooling attempt on 2026-12-09
used `--build --restart`; the build passed, but `ensure_runner.py` could not open the
Plugins settings panel and `labrun.py` exited 3 before writing a run configuration.
That tooling-only block was cleared after `ready.txt` named the live LabRunner process
and `plugin.log` showed `OnStart` and `watching run.txt`. The unchanged strategy rules
then ran with `--no-start`.

The frozen run at
`repro/2015-2024-usdjpy-m5-eur10000/` records starting capital €10,000, 2,596 trades,
gross before costs −€4,005.01, fees −€4,468.10, net −€8,473.11, profit factor 0.709,
and 85.62% maximum equity drawdown. All 10 scored calendar years had negative net
P&L (0/10 positive years). The frozen summary's report consistency checks pass and
its source hash matches the deployed and mirrored source.

Because the preregistered €10,000 reference gate requires gross P&L above zero, stop
the capital ladder. No €1,000, €5,000, €25,000, or €500 run was made. The FX
benchmark-fix order-flow family is closed after both declared tests were gross-negative.
