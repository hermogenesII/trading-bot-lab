# Reviewer decision — ETHVolTrendH4 2025 holdout, 2026-12-13

Run: `lab/bots/ETHVolTrendH4/repro/2025-ethusd-h4-eur1000-holdout/`
Frozen from `20261213T120000Z-ETHVolTrendH4-HOLDOUT2` · 36 trades · 2025-01-01 → 2025-12-31
ETHUSD H4 · €1,000 · spread 8.0 · commission 30.0 · `error=None` in 37 s

**Verdict: the holdout PASSED all four pre-registered gates.** This is the first
configuration in the lab to survive an out-of-sample test. That is a narrow statement and
§4 explains how narrow.

Everything below was recomputed from the frozen `summary.json`, `trades.csv`,
`ethvoltrend.json` and `SHA256SUMS`; nothing is taken from the handover note.

## 1. Integrity of the artifact

| Check | Result |
|---|---|
| `shasum -c SHA256SUMS` | 11/11 files OK |
| `source.cs` vs the in-sample run | byte-identical |
| `summary.checks` | trades / net / profit factor / losing streak all match the report |
| Spread / commission applied | fixed 8.0 pips; 30 USD per million; swaps 0 |
| `skipped_below_minimum_count` | 0 |
| Metadata present | yes — `symbol_leverage 3`, 36 positions, first and max margin |

The `--metadata-file` requirement from attempt 1 was met. This run has an observed margin
record, not a reconstructed one.

## 2. The four gates

| Gate | Required | Measured | |
|---|---|---:|---|
| Net after costs | > 0 | **+€55.52** (+5.55%) | pass |
| Profit factor | > 1.2 | **1.694** | pass |
| Max drawdown | < 15% | **−2.05%** balance / −4.18% equity | pass |
| Concentration | < 50% | best month **31.4%**, best trade **34.5%** of gross profit | pass |

Gross +€55.58, commission −€0.06, swaps €0.00 — the venue's own `usedSymbols` records
`swapLong = 0`, `swapShort = 0`, so the zero-financing assumption held for the tested
period and is not an unverified claim.

**Drawdown must be stated with its measure.** `summary.max_drawdown_pct = −2.05` is the
*balance* drawdown; the report's *equity* drawdown is 4.18% (€43.80). The in-sample
−7.34% was also balance drawdown, so the comparison is consistent. `RUN.md` currently
prints "+4.18%" — a positive sign on a drawdown; correct it to "−4.18%".

**Concentration must be stated with its denominator.** The handover used positive
*monthly* gross (€103.03) as gross profit, giving 41.31% and 45.38%. The 2024 reference of
38.2% used positive *trade* gross. On the trade-gross basis (the one consistent with
profit factor) the holdout is 31.4% and 34.5% — **better** than 2024, not worse. Both
denominators pass; the ledger should fix one. Use trade-level gross profit: €135.61.

## 3. Two record corrections

### 3a. The conversion is the end-of-window EURUSD rate, not a hardcoded 1.0400

The implied rate behind every meaningful trade in this run is **1.1745** (range
1.1738–1.1760 across trades with |gross| > €5; the outliers are rounding on €0.16 trades).
EURUSD closed at 1.17473 on 2025-12-30.

The in-sample run converted at 1.0400 because EURUSD closed at 1.0398–1.0424 on
2024-12-29/30. The engine uses **one rate per run: the rate at the end of the window**.

Consequences:

- My 2026-12-12 sign-off said "hardcoded 1.0400". The effect was right, the mechanism was
  wrong. Corrected there in place.
- The "±3% uncertainty" caveat understates the cross-run distortion. Two runs with
  different windows are converted ~13% apart (1.1745 vs 1.0400). **EUR amounts must not be
  compared across runs without normalising to USD.**
- Re-pricing this holdout at trade-time EURUSD (trade-weighted ~1.1554) gives gross
  **+€56.50** instead of +€55.58, i.e. +1.7%. The sign is never in question.
- The gates are immune: a constant multiplier cancels out of profit factor, drawdown % and
  concentration.

### 3b. The tactical risk figure is 0.46%, not 0.41%

The README says the €1,000 tier runs at ~0.41% effective risk, inferred from volume
scaling. Measured from `ethvoltrend.json` (stop distance × volume ÷ balance at entry,
converted at the trade-date rate, which is what the engine sized against):

| | Value |
|---|---:|
| Median realized risk | **0.46%** |
| Maximum | **0.50%** |
| Trades above the 0.50% cap | **0** |
| Minimum | 0.33% |

Floor rounding does cut risk, but by ~8%, not 18%. The 18% figure came from comparing
against `€10,000 volume ÷ 10`, which carries the 10k run's own rounding and a different FX
era. The correct statement is: **the €1,000 tier honours the 0.50% cap, with a median
shortfall of 0.04 points from floor rounding.** No trade can overshoot, because the
rounding is Down.

## 4. What the pass actually rests on

The gates are met; the edge is thin and badly concentrated.

| Scenario | Net |
|---|---:|
| As frozen | +€55.52 |
| Excluding the single best trade (2025-07-09 long, +€46.76) | **+€8.76** |
| Excluding the best month (July) | +€13.16 |

**One trade is 84% of the year's net.** The top three wins are 64.5% of gross profit and
157% of net. This is not a defect in the strategy — a 2.66 payoff at 38.9% win rate is
*designed* to be outlier-dependent — but it governs how the result may be read: 2025 was
not a year of steady accumulation, it was a year that paid for itself in one move.

Direction split is the other change in character:

| | Long | Short |
|---|---:|---:|
| Trades | 15 | 21 |
| Gross | +€56.51 | −€0.93 |
| Profit factor | 2.60 | 0.98 |

All of the profit came from longs; shorts finished at break-even. In 2024 both sides were
profitable, and in 2022 (a bear year) shorts carried the result. 2025 was a one-direction
year, so this holdout does **not** confirm the short side out of sample.

Against 2024 on a clean basis (USD, the only currency both runs agree on):

| | 2024 at €1,000 (smoke) | 2025 holdout |
|---|---:|---:|
| Net, USD | $140.33 | $65.21 |
| Ratio | — | **46%** |

So the holdout ran at about **46% of the 2024 rate**, with profit factor essentially
unchanged (1.69 vs 1.72 on the full in-sample window, 2.71 on 2024 alone). Expectancy
fell; the process held.

## 5. The €500 rung is not viable

Scaling the 36 realized volumes to €500 (half the risk budget) puts **17 of 36 signals
(47.2%) at the venue's 0.01 ETH minimum**. That venue floor can leave an order up to
50% under the target risk. The bot's separate 0.02 ETH floor (venue minimum 0.01)
remains unchanged; it is
an internal eligibility rule, not the venue minimum. The capital ladder cannot start at
€500 for this configuration; €1,000 remains the approved floor.

## 6. Decision

**The holdout passed. The configuration is eligible for the 4–8 week demo forward phase,
and that phase is approved on the conditions below.** It is not approved as evidence of
edge — it cannot be. At 36 trades per year the forward window will contain roughly five
trades; a strategy that earns its year in one move cannot demonstrate anything in five.

Conditions:

1. **€1,000 only.** No €500 rung. No capital ladder during this phase.
2. **The forward phase is an execution audit, not a performance test.** Its purpose is to
   verify that the backtest's assumptions hold live: realized spread against the fixed
   8 pip assumption, fill price against the signal bar, swap actually charged, margin at
   1:3, and whether the bot's 0.02 ETH floor (venue minimum 0.01) behaves as modelled.
3. **P&L is not a criterion in this phase.** A flat or slightly negative result is the
   *expected* outcome over five trades and must not be treated as a failure. Equally, a
   profit over five trades is not confirmation. The statistics only become informative at
   roughly 30 trades, which is a year.
4. **Any of these stops the phase and reopens the cost model:** realized spread
   materially above 8 pips; any nonzero swap (this voids the zero-financing assumption
   the whole result rests on); fills worse than the signal bar beyond the spread; margin
   behaviour inconsistent with 1:3.
5. **No parameter changes, no timeframe change, no symbol substitution, no second
   configuration.** A failure closes this configuration. It does not invite a variant.
6. **2025 is consumed.** Do not re-run it. Do not run 2026 on this bot under the same
   registration and call it a second holdout.

## 7. What this does not mean

Thirty-six trades, one asset, one year, 84% of the net from a single position, and a short
side that did not work out of sample. The lab now has one configuration that survived its
honest test — that is a real milestone and it is not a strategy. The next decision that
matters is not "how much capital", it is "does the live venue charge what the backtest
assumed".

Demo only. No live credentials.
