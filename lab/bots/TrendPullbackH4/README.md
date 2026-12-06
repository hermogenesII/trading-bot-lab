# TrendPullbackH4 — EMA pullback in an EMA trend, EURUSD H4

Status: **stage 1 (2025 screen) rejected — net negative after costs.**

## Hypothesis

On EURUSD H4, a pullback into the 50-EMA inside a 200-EMA trend is a cheaper
entry than a breakout: the trend is already established, and the pullback gives
a better price and a tighter invalidation. The question is whether the resumed
move pays for the whipsaws and the 0.3-pip spread.

## Rules

- **Trend filter:** slow EMA (200) on closed H4 bars.
  - Longs only when `close > slow EMA`.
  - Shorts only when `close < slow EMA`.
- **Pullback trigger:** the closed bar must have traded through the fast EMA
  (50) and closed back on the trend side of it.
  - Long: `low <= fast EMA` **and** `close > fast EMA`.
  - Short: `high >= fast EMA` **and** `close < fast EMA`.
- **Exit:** the close crosses back through the fast EMA against the position, or
  the server-side `2 × ATR(14)` stop is hit. One position at a time; no entry on
  the bar that exits.
- **Sizing:** fixed-fractional, 1% of equity, sized from the ATR stop.
- No martingale, no grid, no averaging down, no recovery logic.
- Only closed bars are read (`OnBarClosed`), so nothing repaints.

## Pre-registration

| Field | Value |
|---|---|
| Market / timeframe | EURUSD H4 |
| Screen (stage 1) | 2025-01-01 → 2025-12-31 — smoke test only, **not a verdict** |
| Verdict run (stage 2) | 2015-01-01 → 2024-12-31 |
| In-sample | 2015–2021 (sanity only, not the verdict) |
| Out-of-sample | 2022–2024 (the verdict comes from here) |
| Deposited capital | **€10,000**, hedging, 1:100, EUR |
| Data | `m1BarsFromServer`, non-visual |
| Spread | fixed 0.3 pip |
| Commission | €30 per million USD volume |
| Swap | on |
| Parameters | Fast 50, Slow 200, ATR 14, stop 2.0×, risk 1.0%, max spread 2.0 |
| Source | `src/TrendPullbackH4.cs` (mirror of the cTrader file) |

Parameters were fixed before the first run. A change after seeing 2025 is a new
configuration and a new registration, not a tweak to this one.

## Staged plan

- **Stage 1 — screen, 2025 only.** Confirms the bot runs, takes trades and stays
  sane, plus the sign of one year. An H4 year is ~1,500 bars, so this is a
  small-sample screen, **not evidence of an edge**.
- **Stage 2 — verdict, 2015–2024.** Run only if stage 1 is technically sound and
  does not lose money before costs. Using stage 1 as a profitability gate is
  allowed, but it conditions stage 2 on the screen and weakens the claim — say
  so in the verdict if that is the route taken.
- **No parameter changes between stages.**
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

**Rejected (provisional, 75 trades).** Frozen run: `repro/2025-eurusd-h4/`.

| Metric | Value |
|---|---:|
| Net | **−€393.11** (−3.93%) |
| Gross before costs | **+€405.50** |
| Commission / swap | −€92.52 / −€706.09 |
| Fees | −€798.61 (203% of \|net\|) |
| Profit factor | 0.847 |
| Win rate | 22.7% (17W / 58L) |
| Expectancy | −€5.24 per trade |
| Average win / loss | €128.35 / −€44.40 (payoff 2.89) |
| Max balance drawdown | −11.73% (equity 15.4%) |
| Longest losing streak | 10 (24 Sep → 21 Oct, −€386.73) |
| Longs | 50 trades, +€265.37, PF 1.152 |
| Shorts | 25 trades, −€658.48, PF 0.206 |
| Monthly | 5/12 green; best Apr +€632.01, worst Oct −€437.80 |
| Top-3 wins | 70.1% of gross profit |
| Largest win / loss | €877.40 / −€113.67 |

**Why rejected:** net is negative and PF is below 1.0, which fails the screen rule
outright. Unlike `ChannelBreakD1`, the raw edge is **not** missing: gross before
costs was **+€405.50 (+4.1%)**. The problem is friction — **−€798.61**, of which
swap is **−€706.09** (88% of fees) because the H4 trades hold overnight. Under the
baseline (swap on) the edge is not investable.

The result is also fragile and one-sided: shorts lose €658.48 at PF 0.206 while
longs make €265.37, the top three wins are 70% of gross profit, and the largest
single win (€877.40) is more than twice the whole gross edge. A 10-trade losing
streak produced a −€437.80 October. That is not a distribution worth sizing.

**Stage 2 (2015–2024) was not run.** The written pre-registration allowed it when
the screen did not lose before costs; the lab's standing rule is stricter —
**extend only if the screen is profitable** — and the screen is not. This verdict
applies the stricter rule. It is a deliberate choice, recorded here rather than
edited out of the pre-registration.

Changing the exit to cut overnight holds, or trading only the long side, after
seeing this result would be a new configuration and a new registration — not a
fix to this one.

**Scope:** this configuration did not work on EURUSD H4 in 2025 under the baseline
costs. It says nothing about pullbacks in general, other pairs, or other periods.
