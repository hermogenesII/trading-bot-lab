# ChannelBreakD1 — Donchian channel breakout, EURUSD D1

Status: **stage 1 (2025 screen) rejected — negative gross.**

## Hypothesis

A 20-day Donchian breakout on EURUSD D1 keeps enough of the move to pay its
whipsaws after costs.

## Rules

- **Entry, at bar close:** buy when the close is above the highest high of the
  prior `EntryPeriod` (20) bars; sell when it is below the lowest low of those bars.
- **Exit:** the close crosses back through the opposite `ExitPeriod` (10) channel,
  or the server-side `2 × ATR(14)` stop is hit.
- One position at a time. No entry on the same bar as an exit.
- **Sizing:** fixed-fractional, 1% of equity, sized from the ATR stop.
- No martingale, no grid, no averaging down, no recovery logic.
- Only closed bars are read (`OnBarClosed`), so nothing repaints.

## Pre-registration

| Field | Value |
|---|---|
| Market / timeframe | EURUSD D1 |
| Screen (stage 1) | 2025-01-01 → 2025-12-31 — smoke test only, **not a verdict** |
| Verdict run (stage 2) | 2015-01-01 → 2024-12-31 |
| In-sample | 2015–2021 (sanity only, not the verdict) |
| Out-of-sample | 2022–2024 (the verdict comes from here) |
| Deposited capital | **€10,000**, hedging, 1:100, EUR |
| Data | `m1BarsFromServer`, non-visual |
| Spread | fixed 0.3 pip |
| Commission | €30 per million USD volume |
| Swap | on |
| Parameters | Entry 20, Exit 10, ATR 14, stop 2.0×, risk 1.0%, max spread 2.0 |
| Source | `src/ChannelBreakD1.cs` (mirror of the cTrader file) |

### Why €10,000 and not €1,000

A D1 `2 × ATR(14)` stop on EURUSD is roughly 100–140 pips. At 1% risk:

- €10,000 → ~€100 risk → ~8,000–9,000 units. Above the 1,000-unit lot floor.
- €1,000 → ~€10 risk → ~800 units → **below the 1,000-unit minimum**, so the bot
  would skip nearly every trade.

A €1,000 (or €50) run is still useful — but as a **sizing-floor stress test**,
run and frozen separately, not as the edge test. The real lot floor is the
reason the $50 account is not a research vehicle.

## Staged plan

- **Stage 1 — screen, 2025 only.** A fast look at whether the bot runs, takes
  trades and stays sane, plus the sign of one year. A D1 year is ~5–15 trades,
  so this is **not** evidence of an edge.
- **Stage 2 — verdict, 2015–2024.** Run it if stage 1 is technically sound
  (trades > 0, no errors). Using stage 1 as a *profitability* gate is allowed,
  but it conditions stage 2 on the screen and weakens the claim — say so in the
  verdict if that is the route taken.
- **No parameter changes between stages.** A change is a new configuration and
  a new registration, not a tweak to this one.
- **2025 is excluded from stage 2** so the screen year cannot contaminate the
  verdict.

## Falsification test

Stage 1 is a gate, not a verdict:

- 0 trades, errors, or a run that does not finish → stop and fix the build.
- One year's P&L is recorded but treated as noise (sample-size floor).

Stage 2 (2022–2024 out-of-sample) is the verdict:

- OOS **gross ≤ 0** → rejected outright; costs are not the cause.
- OOS net ≤ 0 or PF < 1.0 → **rejected**.
- OOS PF < 1.2 → **needs more data**.
- Fewer than ~100 OOS trades → **provisional**, not proof.

## Verdict — stage 1 screen (2025)

**Rejected (provisional, 9 trades).** Frozen run: `repro/2025-eurusd-d1/`.

| Metric | Value |
|---|---|
| Net | **−€413.82** (−4.14%) |
| Gross before costs | **−€234.45** |
| Commission / swap | −€3.48 / −€175.89 |
| Profit factor | 0.281 |
| Win rate | 33.3% (3W / 6L) |
| Expectancy | −€45.98 |
| Max balance drawdown | −4.14% (equity 5.17%) |
| Longest losing streak | 3 (13 Aug → 3 Dec, −€263.01) |
| Longs | 5 trades, 3W/2L, −€109.04, PF 0.60 |
| Shorts | 4 trades, 0W/4L, −€304.78, PF 0.00 |
| Monthly | 3/8 green; best Mar +€48.88, worst Oct −€138.66 |
| Top-3 wins | 100% of gross profit |

**Why rejected:** gross is negative **before costs**, so friction is not the
cause (`candidates.md` rule 5 — if gross is negative, stop). The short side is
0/4 and carries −€304.78; the long side lost less. Swap was −€175.89, 43% of
|net|, but even without it the strategy lost.

**Stage 2 (2015–2024) was not run**, per the pre-registered gate. Tuning the
entry after seeing 2025 would be a new configuration and a new registration,
not a fix to this one.

**Scope:** this configuration did not work on EURUSD D1 in 2025. It says nothing
about Donchian breakouts in general, other pairs, or other periods.
