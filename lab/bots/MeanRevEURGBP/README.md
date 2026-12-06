# MeanRevEURGBP — Bollinger mean reversion in a range, EURGBP H4

Status: **stage 1 (2025 screen) rejected — negative gross.**

## Hypothesis

EURGBP is a range-prone cross. A close outside a Bollinger band is a short-term
extreme; when ADX says the market is not trending, the close tends to revert to the
middle band. The middle-band exit captures that reversion, while an ATR stop and a
1-day time stop cap the trend days that make mean reversion fail.

This is the opposite regime to the three rejected trend bots. The known enemy is cost:
0.3-pip spread, €30/million commission, and swap. The 1-day time stop is there to keep
swap from dominating a small average win.

## Rules

- **Regime filter:** `ADX(14) < AdxMax` (25). A strong trend makes "oversold" keep
  falling, so no trade when ADX is high.
- **Entry, at bar close:** buy when the close is below the lower Bollinger band
  (`BollingerPeriod` 20, `BollingerDeviation` 2.0); sell when it is above the upper band.
- **Exit:** close at the middle band (the mean), the server-side
  `AtrStopMultiplier × ATR(AtrPeriod)` stop, or after `MaxBarsInTrade` (6 H4 bars = 1 day).
- One position at a time; no entry on the bar we exit; spread cap.
- **Sizing:** fixed-fractional, 1% of equity, sized from the ATR stop.
- No martingale, no grid, no averaging down, no recovery logic.
- Only closed bars are read (`OnBarClosed`), so nothing repaints.

## Pre-registration

| Field | Value |
|---|---|
| Market / timeframe | EURGBP H4 |
| Screen (stage 1) | 2025-01-01 → 2025-12-31 — smoke test only, **not a verdict** |
| Campaign out-of-sample | 2015-01-01 → 2024-12-31 |
| Deposited capital | **€10,000**, hedging, 1:100, EUR |
| Data | `m1BarsFromServer`, non-visual |
| Spread | fixed 0.3 pip |
| Commission | €30 per million USD volume |
| Swap | on |
| Parameters | Bollinger 20 / 2.0, ADX 14 < 25, ATR 14, stop 1.5×, max 6 bars, risk 1.0%, max spread 2.0 |
| Source | `src/MeanRevEURGBP.cs` (mirror of the cTrader file) |

### Why €10,000

An H4 `1.5 × ATR(14)` stop on EURGBP is roughly 15–35 pips. At 1% risk:

- €10,000 → ~€100 risk → ~30,000–65,000 units. Above the 1,000-unit lot floor.
- €1,000 → ~€10 risk → ~3,000–6,500 units. Also above the floor, but the campaign
  uses €10,000 to match the rest of the lab.

## Falsification test

Stage 1 (2025) is a gate, not a verdict:

- 0 trades, errors, or a run that does not finish → stop and fix the build.
- One year's P&L is recorded but treated as noise if the trade count is small.

The campaign out-of-sample period is the verdict:

- OOS **gross ≤ 0** → rejected outright; costs are not the cause.
- OOS net ≤ 0 or PF < 1.0 → **rejected**.
- OOS PF < 1.2 → **needs more data**.
- Fewer than ~100 OOS trades → provisional, not proof.
- Swap should be reported separately. A gross edge that swap eats is not an edge.

## Known limitations

- **Swap is the main risk.** Mean reversion holds losers longer than winners; a 1-day
  cap limits but does not remove swap. The verdict must show swap separately.
- **ADX lags.** The regime filter reacts after a trend starts, so the first trend day
  can still be traded. That is part of this test.
- **One cross, one timeframe.** EURGBP H4 is a hypothesis, not a general claim about
  mean reversion. A second market is a later confirmation, not a fix.

## Verdict — stage 1 screen (2025)

**Rejected (44 trades; small sample).** Frozen run: `repro/2025-eurgbp-h4/`.

| Metric | Value |
|---|---:|
| Net | **−€443.50 (−4.44%)** |
| Gross before costs | **−€154.69** |
| Commission / swap | −€92.88 / −€195.93 |
| Profit factor | 0.771 |
| Win rate | 36.36% (16W / 28L) |
| Expectancy | −€10.08 per trade |
| Average win / loss | €93.26 / −€69.13 |
| Payoff ratio | 1.349 |
| Max balance drawdown | −6.23% |
| Green months | 4 / 12 |
| Best / worst month | 2025-11 +€289.95 / 2025-01 −€227.97 |
| Top-3 wins, share of gross profit | 36.9% |

### Long vs short

| | Long | Short |
|---|---:|---:|
| Trades | 19 | 25 |
| Net | −€271.41 | −€172.09 |
| Profit factor | 0.627 | 0.857 |
| Average trade | −€14.28 | −€6.88 |

**Why rejected:** gross is negative **before costs** (`candidates.md` rule 5). Swap was
−€195.93 — larger than the gross loss, which confirms the cost warning — but even with
zero swap and zero commission the system would have lost €154.69. Both sides lost. The
44-trade sample is below the ~100 floor, so the size of the loss is provisional; the sign
is not encouraging.

**No parameter campaign was run.** The screen gate requires positive gross and net; this
configuration fails both. A grid on a negative-gross base would be tuning a missing edge.

**Scope:** Bollinger 20 / 2.0 with ADX(14) < 25, a 1.5× ATR stop and a 6-bar time stop did
not work on EURGBP H4 in 2025. It says nothing about other bands, regimes, pairs, or
periods.
