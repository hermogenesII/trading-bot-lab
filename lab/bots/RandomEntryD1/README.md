# RandomEntryD1 — a negative control for the D1 basket

Status: **control complete.** 898 trades, ten frozen runs, verified. Frozen in
[`repro/2015-2024-control/`](repro/2015-2024-control/) (tier `control`, not a strategy).
The headline: random entry is **gross-flat**, and the trend basket is statistically
indistinguishable from it.

## Why this exists

`TrendBasketD1` was rejected with **negative gross** (−€3.57 per trade over 689 trades).
That result only means something if the lab knows what "no entry edge" looks like at the
same frequency and cost. A random entry, managed exactly the same way, supplies that
baseline.

Without it, the next basket that loses €3 per trade is uninterpretable: is that the
strategy failing, or is that just what D1 trading costs after swap?

## What is held fixed

Everything except the signal:

- **Universe:** EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, EURGBP, EURJPY,
  GBPJPY — the same ten pairs, in the same order, as `TrendBasketD1`.
- **Period:** 2015-01-01 → 2024-12-31.
- **Costs:** €10,000 per pair silo, 0.3 pip spread, €30/M commission, swap on.
- **Management:** initial 2.0 × ATR(20) stop, trailing 2.0 × ATR(20) from the extreme
  since entry (ratchet only), exit on the opposite 20-day channel, 0.6% risk per trade,
  2.0 pip spread cap, one position per pair, no re-entry on an exit bar.
- **Runner:** `tools/basket.py`, same aggregation, same reported metrics.

Because the stop, trail, exit and sizing are byte-for-byte the treatment logic, any
difference in gross P&L per trade is attributable to the **entry rule**, not to exits.

## What is different

- **Entry:** at each D1 close, when flat and the bar is not an exit bar, one deterministic
  draw is taken. If it is below `EntryProbability` (0.05) a position opens; a second draw
  picks long or short with equal probability. There is no channel, no filter, no trend
  condition.
- **Determinism:** the draws are a stateless hash of `(Seed, SymbolName, bar open time)`,
  not a stateful generator, so a rerun reproduces the same trade list exactly and a
  resumed run cannot desynchronise.
- **Seed:** 20261207, fixed before the run. It is never changed after seeing a result.
- **Parameters:** `ExitPeriod=20`, `AtrPeriod=20`, `InitialStopAtr=2.0`,
  `TrailingStopAtr=2.0`, `EntryProbability=0.05`, `Seed=20261207`, `RiskPercent=0.6`,
  `MaxSpreadPips=2.0`.

`EntryProbability` is set from the observed trade frequency of the treatment
(689 trades ≈ 69 per pair over ~2,600 bars, with roughly 20–30 bar holds), not tuned.
The realised trade count is reported; it will not match 689 exactly, and it does not
need to.

## Result — 2015-01-01 → 2024-12-31

898 trades across ten pairs, all runs frozen and parameter-checked. Tier `control`.

| Metric | 10 × €10,000 silos | Equal-weight €10,000 portfolio |
|---|---:|---:|
| Net | **−€5,830.47** | −€583.05 (−5.83%) |
| Gross before costs | −€1,309.75 | −€130.97 |
| Commission / swap | −€191.52 / −€4,329.20 | −€19.15 / −€432.92 |
| Trades | 898 (286 W / 612 L) | — |
| Win rate | 31.85% | — |
| Profit factor | 0.665 | — |
| Expectancy | −€6.49 per trade | — |
| Average win / loss | €40.39 / −€28.40 | — |
| Payoff ratio | 1.422 | — |
| Max drawdown (realized / bound) | — | −6.38% / −6.57% |
| Positive years / green months | 0 / 10, 36 / 120 | — |
| Top-3 wins, share of gross profit | 8.1% | — |
| Pairs with trades | 10 / 10 | — |

Per pair, gross before costs ranged from **+€493.42** (GBPUSD) and +€380.46 (USDCHF)
down to −€648.57 (USDCAD) and −€546.52 (EURGBP). Five pairs were gross-positive on
nothing but coin flips. Yearly net was negative in all ten years.

### Treatment vs control

| | Treatment (`TrendBasketD1`) | Control (`RandomEntryD1`) |
|---|---:|---:|
| Trades | 689 | 898 |
| Gross per trade | −€3.58 | −€1.46 |
| 95% CI of gross/trade | [−€7.01, −€0.14] | [−€4.48, +€1.57] |
| Net per trade | −€8.47 | −€6.49 |
| Cost per trade (commission + swap) | −€4.90 | −€5.03 |
| Win rate / payoff | 30.19% / 1.419 | 31.85% / 1.422 |
| Average hold | 11.4 days | 11.9 days |
| Profit factor | 0.614 | 0.665 |
| Positive years | 1 / 10 | 0 / 10 |

Difference in gross per trade: **−€2.12**, Welch t = −0.91 (df ≈ 1,484) — not
distinguishable from zero.

## What the control establishes

1. **Random entry at D1 is gross-flat.** −€1.46 ± €1.54 per trade, CI includes zero.
   The stop, trail and channel exit do not create a detectable gross edge, and they do
   not destroy one either. What makes the control lose is the cost bill.
2. **The trend entry is statistically indistinguishable from a coin flip.** The
   treatment's −€3.58 per trade is barely below zero on its own (upper bound −€0.14) and
   the −€2.12 gap to the control is inside noise. The lab cannot claim the 55/20 breakout
   adds value; it also cannot claim it actively destroys value. It adds **nothing
   measurable**.
3. **The entry rule barely changes the trade distribution.** Win rate 30.2% vs 31.9%,
   payoff 1.419 vs 1.422, hold 11.4 vs 11.9 days. The shape of the results is set by the
   management and the costs, not by the signal. That is what a missing edge looks like.
4. **The cost floor is the binding constraint.** €5.03 per trade, **96% of it swap**,
   ≈14 pips at the average 3,840-unit position, 8.4% of the €60 risk unit. Any D1 rule
   holding for ~11 days must find more than ~€5 per trade gross before it can break even
   — roughly three times the largest gross effect this sample can resolve.
5. **Pair-level gross is noise at this sample size.** Random entry produced +€493 gross
   on GBPUSD. The treatment's best pair (GBPJPY, +€955 gross) is larger, but a few
   hundred euros of pair-level gross over ten years is inside null variation, which is
   why the pre-registration forbade selecting it.

## What this changes about the TrendBasketD1 verdict

The rejection stands, but the reason sharpens. It is not "the breakout is anti-edge"; it
is **"no measurable entry edge, and the swap bill is larger than any edge this design
could detect."** The next experiment should attack the cost side of the ratio — shorter
holds (swap is 96% of the cost and scales with time), or a carry-positive side — and
should be pre-registered with a required gross-per-trade floor derived from this number.

Both of those were then measured rather than guessed: `research/carry.md` prices the
swap schedule directly and closes the carry side (best available +0.87%/yr against a
4.80%/yr markup), so "shorter holds" is the only lever left — and it lowers the bill
without creating an edge.

## What the control cannot tell you

- **One seed is one realisation.** The ten pairs are ten independent streams and the
  aggregate is several hundred trades, but this is not a distribution over seeds. If the
  control lands suspiciously close to zero, a second seed is a *new* pre-registered run,
  not a retry of this one.
- **It is not a strategy test.** A control that makes money would mean the management
  mechanics have an edge (or the period was kind), not that random entry works.

## Pre-registered interpretation

Compare **gross before costs per trade**, because both runs pay the same cost bill.

| Control result | Reading |
|---|---|
| Control gross/trade ≈ 0 | The treatment's −€3.57 is the entry rule actively losing, not noise. |
| Control gross/trade also clearly negative | The management machinery (trail + channel exit) loses value on any entry at D1, and the entry rule is not the whole story. |
| Control gross/trade clearly positive | The treatment underperformed a coin flip; that is a finding about the breakout rule and needs a fresh look before any new trend test. |

The control's net will be negative in every case where swap and commission are non-zero.
That is expected and is not a rejection.

**Outcome, and a gap in this pre-registration.** The control landed at −€1.46 per trade
with a 95% CI of [−€4.48, +€1.57]. By the table above that is the "≈ 0" branch, which
would read as *the treatment's −€3.57 is the entry rule actively losing*. But the table
never defined a noise band, and the direct comparison says the two are not
distinguishable (t = −0.91). Reporting the stronger claim would be overreading the
sample, so the lab adopts the weaker one: **no measurable entry edge**.

Lesson for the next pre-registration: state the noise band and the comparison test
*before* the run, not just the direction of the expected sign. A row that says "≈ 0"
without a width is not a rule.

## Gates

The honest gates for a control are:

- All ten runs complete, frozen, and parameter-checked (`EntryProbability` and `Seed`
  included).
- Breadth: at least 8 of 10 pairs traded.
- Trade count reported, not gated.

The runner records the tier as `control`, not `candidate` or `rejected`, and the report
says so. The strategy gates are printed as diagnostics only.

## Falsification / what would make this useless

- If the realised trade count is far below the treatment's (say < 300), the comparison is
  weak and the probability is re-set **before** rerunning, with the change recorded here.
- If the control's own trades turn out to be non-random in a way we cannot explain (for
  example, a bug that makes only one direction enter), the run is discarded and the bug
  documented.

## Do not

- Do not promote a control.
- Do not tune `Seed` or `EntryProbability` to produce a nicer baseline.
- Do not compare net figures without saying both sides paid the same costs.
- Do not run 2025 for the control; a control has no held-out period.
