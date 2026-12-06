# SessionRangeBreakH1 — Asian range breakout, EURUSD H1

Status: **stage 1 (2025 screen) rejected — negative gross.**

## Hypothesis

The Asian session is a quiet accumulation range. When EURUSD clears that range during
London or New York, the continuation lasts long enough to pay the 0.3-pip spread and the
€30/million commission. The hold is intraday, so swap should be small.

This is the third family in `research/candidates.md`. It is deliberately different from
the two rejected trend bots: the entry is time-of-day driven, not indicator driven.

## Rules

- **Range:** the high and low of the H1 bars opening between `RangeStartHour` (0) and
  `RangeEndHour` (7) UTC. Only closed bars are used.
- **Entry, at bar close:** inside the trading window (`RangeEndHour` → `TradeEndHour`),
  buy when the close is above the range high; sell when it is below the range low.
- **Exit:** server-side `AtrStopMultiplier × ATR(AtrPeriod)` stop, an optional
  `TargetR × stop` take-profit, or a time exit at `ExitHour` (or the first bar of the
  next UTC day).
- One position at a time; at most one entry per day; spread cap.
- **Sizing:** fixed-fractional, 1% of equity, sized from the ATR stop.
- No martingale, no grid, no averaging down, no recovery logic.
- Only closed bars are read (`OnBarClosed`), so nothing repaints.

### Time semantics

Bars are keyed by their open time. A bar opening at 06:00 closes at 07:00, so it is the
last bar in the range window when `RangeEndHour = 7`. The first bar that can signal opens
at 07:00 and closes at 08:00; entries therefore begin at 08:00 UTC. The time exit closes
on the bar whose close is at `ExitHour` (e.g. `ExitHour = 20` → flat at 20:00 UTC).

## Pre-registration

| Field | Value |
|---|---|
| Market / timeframe | EURUSD H1 |
| Screen (stage 1) | 2025-01-01 → 2025-12-31 — smoke test only, **not a verdict** |
| Campaign out-of-sample | 2015-01-01 → 2024-12-31 |
| Deposited capital | **€10,000**, hedging, 1:100, EUR |
| Data | `m1BarsFromServer`, non-visual |
| Spread | fixed 0.3 pip |
| Commission | €30 per million USD volume |
| Swap | on |
| Parameters | Range 0–7 UTC, entry until 16, exit 20, ATR 14, stop 1.5×, target 2R, risk 1.0%, max spread 2.0 |
| Source | `src/SessionRangeBreakH1.cs` (mirror of the cTrader file) |

### Why €10,000

An H1 `1.5 × ATR(14)` stop on EURUSD is roughly 15–30 pips. At 1% risk:

- €10,000 → ~€100 risk → ~35,000–65,000 units. Above the 1,000-unit lot floor.
- €1,000 → ~€10 risk → ~3,500–6,500 units. Still above the floor, but the H1 stop is
  small enough that a small account is viable here in a way it was not on D1.

The campaign uses €10,000 to match the rest of the lab.

## Falsification test

Stage 1 (2025) is a gate, not a verdict:

- 0 trades, errors, or a run that does not finish → stop and fix the build.
- One year's P&L is recorded but treated as noise if the trade count is small.

The campaign out-of-sample period is the verdict:

- OOS **gross ≤ 0** → rejected outright; costs are not the cause.
- OOS net ≤ 0 or PF < 1.0 → **rejected**.
- OOS PF < 1.2 → **needs more data**.
- Fewer than ~100 OOS trades → provisional, not proof.
- One side carrying the result, or one month carrying the year → say so.

## Known limitations

- **No news filter.** Session breakout is exposed to scheduled releases. A news calendar
  is a data dependency the lab does not have yet; a losing news day is part of this test.
- **Fixed UTC window.** London and New York shift with daylight saving. A fixed UTC range
  is a simplification; a DST-aware window is a different configuration.
- **One pair, one timeframe.** Even a clean OOS result is a hypothesis for EURUSD H1,
  not a general claim about session breakouts.

## Verdict — stage 1 screen (2025)

**Rejected (235 trades).** Frozen run: `repro/2025-eurusd-h1/`.

| Metric | Value |
|---|---:|
| Net | **−€2,050.42 (−20.50%)** |
| Gross before costs | **−€1,178.66** |
| Commission / swap | −€871.76 / €0.00 |
| Profit factor | 0.86 |
| Win rate | 37.45% (88W / 147L) |
| Expectancy | −€8.73 per trade |
| Average win / loss | €143.63 / −€99.93 |
| Payoff ratio | 1.437 |
| Max balance drawdown | −25.47% |
| Green months | 3 / 12 |
| Best / worst month | 2025-07 +€552.99 / 2025-01 −€854.48 |
| Top-3 wins, share of gross profit | 7.9% |

### Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 121 | 114 |
| Wins | 50 | 38 |
| Net | +€523.64 | −€2,574.06 |
| Profit factor | 1.073 | 0.657 |
| Average trade | +€4.33 | −€22.58 |

**Why rejected:** gross is negative **before costs**, so friction is not the cause
(`candidates.md` rule 5 — if gross is negative, stop). The short side is the damage:
−€2,574.06 at PF 0.657, while the long side was modestly positive. Swap is €0.00,
confirming the time exit kept every trade intraday as designed. Commission was
−€871.76, but removing it would still leave the strategy behind.

**No parameter campaign was run.** The campaign screen gate requires positive gross
and net; this configuration fails both. Sweeping the session window after seeing this
result would be tuning a missing edge on the same year, which the protocol forbids. A
long-only variant is a *new* hypothesis and would need a fresh pre-registration and a
period that has not already been used for selection.

**Scope:** this fixed 00:00–07:00 UTC range definition, without a news filter, did not
work on EURUSD H1 in 2025. It says nothing about other session definitions, DST-aware
windows, other pairs, or other years.

### Second-market check (GBPUSD H1, 2025)

The EURUSD screen rejected the family on its home pair. To separate "EURUSD 2025 was
unusually bad for this rule" from "the rule has no edge", the same bot, defaults and costs
are run once on GBPUSD H1 2025. This is a new market, not a parameter change. It was
registered after the EURUSD result, so it is exploratory confirmation, not an independent
verdict. A pass would justify a campaign; a fail closes the family for now.

**Result: also rejected.** Frozen run: `repro/2025-gbpusd-h1/`.

| Metric | EURUSD | GBPUSD |
|---|---:|---:|
| Trades | 235 | 246 |
| Net | −€2,050.42 | **−€3,678.05** |
| Gross before costs | −€1,178.66 | **−€2,889.43** |
| Profit factor | 0.86 | 0.74 |
| Max drawdown | −25.47% | −39.61% |
| Long net | +€523.64 | −€525.34 |
| Short net | −€2,574.06 | −€3,152.71 |

The short leg is the consistent failure on both pairs (PF 0.657 and 0.573). Since gross is
negative on both markets before costs, the fixed 00:00–07:00 UTC breakout rule has no edge
here. The family is closed for now; a DST-aware window or a news filter would be a new
hypothesis on a new registration, not a fix to this one.
