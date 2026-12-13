# Reviewer sign-off — ETHVolTrendH4 in-sample, 2026-12-12

Run: `lab/bots/ETHVolTrendH4/repro/2022-2024-ethusd-h4-eur10000/`
Frozen 2026-12-10T16:33Z · 122 trades · 2022-01-01 → 2024-12-31 · €10,000 · ETHUSD H4

This is the first frozen run in the lab that is gross-positive across a full
multi-year in-sample window. It is signed off for the 2025 holdout **with the
conditions in §5 below**. Everything here was recomputed from the frozen
`summary.json`, `trades.csv` and `source.cs`; nothing is taken from the handover note.

## 1. Gates, verified

| Gate | Required | Measured | |
|---|---|---:|---|
| Closed trades | ≥ 100 | 122 | pass |
| Gross > 0 | — | +€2,467.70 | pass |
| Gross positive in **all three** years | required by reviewer condition | 2022 +€533.06 · 2023 +€324.77 · 2024 +€1,609.87 | pass |
| 97.5% cluster bound > 0 | — | +€974.31 | pass, but degenerate — §3 |
| Profit factor | > 1.2 (holdout gate) | 1.716 | pass |
| Max drawdown | < 15% (holdout gate) | −7.34% | pass |
| Single trade / month ≤ 50% of gross profit | — | best trade 13.0%; best month 16.7% | pass |

Net after recorded costs: **+€2,448.48** (+24.5%). Commission −€19.22, swaps €0.00,
which matches the registered zero-financing assumption for this venue.

## 2. Execution integrity — no look-ahead found

- Handler is `OnBarClosed()`. Signals are evaluated on the completed bar only.
- `HighestHigh` / `LowestLow` loop `i = last - lookback; i < last` — the current bar is
  **excluded** from the breakout channel. This is the exact place look-ahead usually
  hides and it is correct.
- Entry is a market order at the next tick. Verified empirically on trade #2:
  signal bar 2022-01-05 18:00 close 3552.622 → entry 2022-01-05 22:00 at **3552.622**,
  matching that bar's open, with the breakout condition true on the signal bar.
- No overlapping entries: 0 of 122. The "one position maximum" rule held.
- Spread is applied as fixed 8 pips (0.80 price units), i.e. the registered assumption,
  visible in `summary.json` `spread.value = 8`.

## 3. Two measurement defects, neither of which changes the verdict

### 3a. Superseded claim: the USD→EUR conversion was not a hardcoded 1.0400

> **Correction, 2026-12-13.** The *effect* described below is right, the *mechanism* was
> not. The engine does not hardcode 1.0400; it converts every trade at the **EURUSD rate
> at the end of the backtest window**. For this run, EURUSD closed at 1.0398–1.0424 on
> 2024-12-29/30, which is where 1.0400 comes from. The 2025 holdout, ending 2025-12-30 at
> 1.17473, converted at **1.1745**. So the constant changes per run: comparing EUR amounts
> across runs with different windows is distorted by up to **13%**, not 3%. The ±3% band
> in §6.1 understates it and should be replaced. The arithmetic and the verdict below are
> unaffected — a constant multiplier cancels out of profit factor, drawdown % and
> concentration, and leaves net positive either way.


The in-sample run's end-of-window EURUSD conversion was 1.0400. EURUSD actually ranged
**0.9593–1.1454** over the window. Re-pricing all 122 trades at the historical daily
rate on each close date:

| | Frozen (1.04) | Historical FX | Delta |
|---|---:|---:|---:|
| Gross | €2,467.70 | €2,405.49 | **−€62.21 (−2.5%)** |
| 2022 | +€533.06 | +€544.58 | +€11.52 |
| 2023 | +€324.77 | +€313.36 | −€11.41 |
| 2024 | +€1,609.87 | +€1,547.55 | −€62.32 |

This historical repricing remains an analysis of the frozen figure, but the earlier
conversion-mechanism description and ±3% caveat are superseded by the correction in
[`signoff-2026-12-13-holdout.md`](signoff-2026-12-13-holdout.md). The engine uses one
EURUSD rate at the end of each run window; do not compare EUR amounts across runs without
normalising to USD. Do not re-freeze or change the frozen in-sample metrics.

### 3b. The 97.5% bootstrap bound is degenerate with three clusters

+€974.31 is exactly `3 × 324.77`, i.e. the smallest year drawn three times. With three
clusters the resampled sum has an atom at `3 × min(year)` with probability 1/27 = 3.7%,
so the 2.5th percentile lands inside that atom. The "confidence interval" is therefore a
restatement of "all three years are positive", carrying no additional information about
dispersion.

It is not a false claim — the number is what the registered procedure produces — but it
must be **labelled as degenerate** in the README and the report. The binding evidence for
this strategy is: 122 trades, every year gross-positive, 2.48 payoff at 41% win rate,
loss control intact. Not the interval.

## 4. Exposure audit — recovered, so the gap is closed

The run was made without `--metadata-file`, so the recorded first-trade margin is missing.
It does not need a re-run: `trades.csv` carries `volume` and `entry_price`, and the
CostProbe established ETH margin at **1:3**.

| Measure | Median | Maximum |
|---|---:|---:|
| Notional per trade | €1,543 | €3,955 |
| Margin at 1:3 | €514 (4.7% of equity) | €1,318 (12.5% of equity) |

12.5% of equity in margin on a single position is high in absolute terms and is a direct
consequence of the 1:3 ETH leverage. It is survivable because the stop is ≤0.85% of
equity, but it must be recorded, and it should be re-checked at the €1,000 tier where
sizing floors differently.

Note for the next cBot: the source *does* print `margin used` and `symbol leverage`
(`source.cs:144`), but nothing reached `plugin.log`. That in-run assertion should be made
to land, because a computed audit is weaker than an observed one.

## 5. Robustness

| Scenario | Net |
|---|---:|
| As frozen | +€2,448.48 |
| Excluding the single best trade | +€1,682.07 |
| Excluding the single best month (2024-02) | +€1,466.06 |
| Excluding both | +€699.65 |

Direction split is balanced — 63 buys / 59 sells, and both sides are gross-positive
(+€1,845 / +€623). 2022, a bear year for ETH, was profitable on shorts (+€570) while longs
lost (−€37). That is the profile of a trend follower, not of long crypto beta, which is the
single strongest thing about this result.

The weakness is concentration in time: 2024 supplies 65% of gross. The holdout must report
the year and direction split so a single strong year cannot masquerade as a stable edge.

## 6. Conditions of sign-off for the 2025 holdout

1. **Disclose the fixed conversion.** State the 1.0400 constant and the ±3% band in the
   README and in the holdout report. Do not re-freeze the in-sample run.
2. **Label the bootstrap as degenerate** in both documents; keep the number, stop
   presenting it as an independent gate.
3. **Holdout runs once, at the €1,000 decision tier**, exactly as registered. Before the
   run, record the expected trade-set equivalence; if more than 10% of signals are
   capital-censored at €1,000, stop and escalate instead of accepting a censored holdout.
4. **Report the holdout split by year and direction**, with realized margin at 1:3, and
   the conversion caveat.
5. Holdout pass still requires: positive net after costs, PF > 1.2, max DD < 15%, no single
   trade or month above half of gross profit. Any failure closes the configuration — no
   retuning, no adjusted stop, no replacement rule.

The 2024 concentration and the 1:3 margin are the two things most likely to break the
holdout. Neither is a reason to change the rules now.

## 7. What this does not mean

One crypto configuration, 122 trades, three years, one asset class, and a degenerate
interval. This is the first result that has earned the right to be tested out of sample —
it is not evidence of an edge, and it does not authorise a capital ladder, a batch, or a
second configuration of the same family. The 2025 holdout is the first unbiased
observation this lab has ever had.

Demo only. No live credentials. 2025 remains untouched until this sign-off is accepted.
