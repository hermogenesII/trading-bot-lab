# FxFixDriftM15

Status: rejected at the €10,000 reference tier after one frozen run; the capital
ladder stopped because gross P&L was negative. Batch: `SWEEP-2026-12-09-01`, order
1 of 2. This standalone test does not rank or compare currency pairs.

## Hypothesis

EURUSD may fall in the hour before the London 16:00 benchmark fix as dollar demand
builds, then rise in the first hour after the fix as that pressure reverses.

## Locked configuration

- Symbol: EURUSD only. Timeframe: M15, server M1 bars.
- Scored period: 2015-01-01 through 2024-12-31. Held-out period: 2025-01-01 through
  2025-12-31, only after a candidate.
- The cBot declares `[Robot(TimeZone = TimeZones.UTC)]`, so cTrader datetime
  references, including `Bars.OpenTimes`, are UTC. Convert each bar time with
  `TimeZoneInfo.ConvertTimeFromUtc` and the IANA zone returned by
  `TimeZoneInfo.FindSystemTimeZoneById("Europe/London")`. Do not use the computer's
  local zone, broker display offset, or a hard-coded UTC offset. If the IANA zone
  cannot load, fail on start; never fall back to a fixed offset.
- Skip Saturdays and Sundays. UK DST transitions happen on Sundays, so there are no
  trades on either transition day; Monday's UTC bars convert using the new offset.
  Do not apply a UK bank-holiday calendar: trade on Monday–Friday when the scheduled
  entry bar is present.
- On each Monday–Friday with complete bars, open one short EURUSD leg at 15:00 London
  time and close it at 16:00. Open one long leg at 16:00 and close it at 17:00. Close
  the first leg before opening the second. There are no other entries or re-entries.
- Each leg has a fixed 12-pip hard stop and no take-profit. This is an unoptimized,
  pre-registered intraday risk cap, not a volatility estimate and not selected to make
  a particular balance trade. It can stop a leg before its scheduled exit and truncate
  a later reversal. Use the same stop at every capital tier. Size for 0.5% of current
  equity at the stop. Normalize volume down to the broker step; if it falls below
  minimum volume, skip the signal rather than round up. A stopped leg stays flat until
  the next scheduled leg.
- No news or direction filter. If an entry bar is missing, skip that leg. If an exit
  bar is missing, keep the hard stop active and close at the first available M15 bar
  at or after the scheduled exit; record the actual close time.
- Reference evidence: Krohn, Mueller, and Whelan document dollar appreciation before
  major fixes and reversal afterward in G9 currency data for 1999–2019. This EURUSD
  retail-cost test is a new, narrower replication, not a reproduction of their portfolio:
  [*Foreign Exchange Fixings and Returns around the Clock*](https://doi.org/10.1111/jofi.13306).

## Costs and account

- EUR hedging account, 1:100 leverage.
- Server M1 bars; fixed 1.0-pip spread, €30 commission per million USD volume, swap on.
- The 1.0-pip spread is a preregistered conservative event-cost assumption; it does not
  model time-varying spreads or slippage. Spread is applied to fills; commission and
  swap are the separately reported fees.

## Capital plan

Run identical source, dates, signals, and costs at these EUR balances, one backtest
at a time:

1. €10,000 reference first.
2. €1,000 decision tier.
3. €5,000 and €25,000 scaling checks.
4. €500 deployability-only check; it cannot qualify the strategy.

Pass each balance through `labrun.py --balance`; for example, the first run will use:

```bash
/usr/bin/python3 lab/tools/labrun.py \
  --robot FxFixDriftM15 --symbol EURUSD --timeframe M15 \
  --start 2015-01-01 --end 2024-12-31 \
  --balance 10000 --spread 1.0 --commission 30 --build --restart --freeze \
  --out lab/bots/FxFixDriftM15/repro/2015-2024-eurusd-m15-eur10000
```

For the first run, `--build --restart` ensures the new bot is loaded. For each later
tier, keep the source and all settings identical; change only `--balance` and the
balance suffix in `--out`. Confirm the frozen `summary.json` records the requested
`starting_capital`. Compare the trade key `(symbol, side, entry time, close time)`
with the €10,000 reference. The €1,000, €5,000, €10,000, and €25,000 trade sets must
match exactly; their gross and net returns, expressed as a percentage of starting
balance, must each be within 0.5 percentage points of the reference. At €500, record
skipped signals and the fraction of intended legs executable; never increase volume
above the risk target to force a fill.

## Gates and stop rules

Candidate gates apply independently at both €1,000 and €10,000:

- complete frozen-run checks; at least 1,000 closed legs;
- gross and net return above zero, profit factor at least 1.20, and realized maximum
  drawdown no greater than 15%;
- at least 6 of 10 scored years net positive;
- compute each leg's gross and separately reported fees (commission plus swap) as a
  percentage of equity immediately before entry; the lower one-sided 97.5%
  year-clustered bootstrap bound for mean gross return per leg must exceed zero, and
  mean gross per leg must exceed mean fees per leg;
- the three largest winning legs contribute less than 50% of gross profit;
- the exact trade-set and normalized-return equivalence checks above pass at all
  research tiers. The 97.5% bound is the pre-registered family-wise 5% correction for
  the two tests in this sweep.

For the year-clustered bound, calculate the mean gross return per leg separately for
each of the ten calendar years, then bootstrap those ten annual means with replacement
for 10,000 replicates. The 2.5th percentile must be above zero. Apply the same
normalization and method at both gate balances.

If the €10,000 reference run has gross P&L at or below zero, stop this strategy's
capital ladder and record it as rejected. If gross is positive, run the remaining tiers
one at a time even if another gate fails, so the capital behavior is recorded. A
candidate, `needs-more-data`, error, or blocked result stops the declared batch. A
rejected result may continue to order 2; no result changes order 2's rules. Do not tune
the windows, stop, or spread after seeing a result. The held-out period remains unused
unless the full in-sample capital gates pass.

## Verdict

**Rejected.** The 2015–2024 EURUSD M15 reference run started at €10,000 and is frozen
at `repro/2015-2024-eurusd-m15-eur10000/`. It recorded 5,187 trades, gross P&L of
−€7,174.38, fees of −€2,588.30, net P&L of −€9,762.68, PF 0.682, and realized maximum
drawdown of 97.83%. The frozen `summary.json` records `starting_capital: 10000.0`, and
all report consistency checks and file checksums pass. The pre-registered rule stops
the capital ladder after non-positive gross P&L; no other balance was run. Row #13
remains unchanged and is next in the declared batch.
