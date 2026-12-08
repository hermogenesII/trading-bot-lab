# Strategy ledger

[`index.md`](index.md) records what was frozen and carries the tested-strategy tally
and source-code links. This file is the **queue and status of every strategy the lab
has considered**, so a new session knows what to pick next and what not to repeat.

## Status

| Status | Meaning |
|---|---|
| `idea` | proposed; no pre-registration yet |
| `pre-registered` | rules and gates written in `lab/bots/<Bot>/README.md`, not run |
| `running` | at least one run in flight; do not open a second session on it |
| `frozen` | result frozen; verdict not yet written |
| `rejected` | failed a pre-registered gate; closed for this configuration |
| `needs-more-data` | positive but under the sample floor |
| `candidate` | passed the aggregate gates; held-out period not yet seen |
| `forward-pass` / `forward-fail` | held-out result |
| `control` | baseline; never promoted |
| `closed` | family closed; do not reopen without a new cost model or a new reason |
| `blocked` | needs tooling or data that does not exist yet |

**Rules.**

- One `running` row per bot. Parallel runs are allowed only on different bots.
- A **sweep** may mark up to three queued rows as one batch and run them in order; the
  batch and order are fixed before the first run and results do not change later rows.
- Move a row to `running` only after the pre-registration exists with gates.
- Append; never rewrite a completed row. Every attempt stays, including failures.
- Only a `candidate` may see the held-out period.
- A family that has already failed twice needs a stated reason and a stronger gate
  before a third test. The ledger records attempts; it does not license rolling
  configurations until one looks good.

## Completed

Numbers are copied from `index.md`; if they disagree, `index.md` wins. Record paths are
relative to `lab/`. To run the next row, use `lab/sessions/queue.md`.

| # | Strategy | Family | Exact configuration | Market / TF / period | Trades | Net | Status | Record |
|---|---|---|---:|---|---:|---:|---|---|
| 1 | TrendRiderBot | EMA cross | 20/50 EMA cross | EURUSD H1 2024 | 114 | −€240.38 | `rejected` | `bots/TrendRiderBot/repro/2024-eurusd-h1/` |
| 2 | ChannelBreakD1 | Donchian breakout | Donchian 20/10 | EURUSD D1 2025 | 9 | −€413.82 | `rejected` | `bots/ChannelBreakD1/repro/2025-eurusd-d1/` |
| 3 | TrendPullbackH4 | Trend pullback | EMA 50/200 + pullback | EURUSD H4 2025 | 75 | −€393.11 | `rejected` — positive gross (+€405.50) eaten by swap | `bots/TrendPullbackH4/repro/2025-eurusd-h4/` |
| 4 | SessionRangeBreakH1 | Session breakout | Asian range 00–07 UTC break | EURUSD H1 2025 | 235 | −€2,050.42 | `rejected` | `bots/SessionRangeBreakH1/repro/2025-eurusd-h1/` |
| 5 | SessionRangeBreakH1 | Session breakout | same rule, second market | GBPUSD H1 2025 | 246 | −€3,678.05 | `rejected` — family `closed` | `bots/SessionRangeBreakH1/repro/2025-gbpusd-h1/` |
| 6 | MeanRevEURGBP | Mean reversion | Bollinger 20/2.0 + ADX(14)<25 | EURGBP H4 2025 | 44 | −€443.50 | `rejected` | `bots/MeanRevEURGBP/repro/2025-eurgbp-h4/` |
| 7 | TrendBasketD1 | Time-series momentum | Donchian 55/20, 2×ATR(20) trail, 0.6% risk | 10 FX pairs, D1, 2015–2024 | 689 | −€5,836.21 | `rejected` — gross −€2,463.27 | `bots/TrendBasketD1/repro/2015-2024-basket/` |
| 8 | MeanRevBasketD1 | Mean reversion | Bollinger 20/2.0 + ADX<25, 3-bar cap, 2×ATR stop, 0.6% risk | 10 FX pairs, D1, 2015–2024 | 1,044 | −€2,412.56 | `rejected` — gross −€431.48, cost €1.90/trade | `bots/MeanRevBasketD1/repro/2015-2024-basket/` |
| 9 | RandomEntryD1 | Control | random seeded entry, same management | 10 FX pairs, D1, 2015–2024 | 898 | −€5,830.47 | `control` — never promoted | `bots/RandomEntryD1/repro/2015-2024-control/` |
| 10 | NR7BreakoutD1 | Volatility contraction | NR7(7), 2×ATR(20) stop/trail, 5-bar cap, 0.6% risk | 10 FX pairs, D1, 2015–2024 | 1,945 | −€5,743.05 | `rejected` — gross −€783.36, PF 0.813, 3/10 positive years | `bots/NR7BreakoutD1/repro/2015-2024-basket/` |

Not results: the `TrendBasketD1/repro/sandbox-2024-euraud-d1/` smoke test (6 trades),
and the carry / holding-time studies (`carry.md`, `hold-map.md`).

**Closed families:** carry/swap, mean reversion (H4 and D1), session range breakout,
volatility contraction (NR7 D1 basket; aggregate gross negative).

## Queue

Pick the top row with status `idea`; do not skip ahead. A `blocked` row stays blocked
until its dependency exists.

### Declared batch — `SWEEP-2026-12-08-01`

Declared on 2026-12-08 before any backtest. The batch has two rows (2 of the three-row
limit). Both are the only open candidate families and both test breadth over the same
ten-pair FX universe with distinct mechanisms: volatility contraction on each pair,
then cross-sectional ranking across pairs. The order is fixed, and neither row is
optional.

| Order | Queue row | Bot | Family | Planned test | Initial status |
|---:|---:|---|---|---|---|
| 1 | #10 | NR7BreakoutD1 | Volatility contraction | NR7(7) close breakout, 10 FX pairs, D1, 2015–2024 | `idea` |
| 2 | #11 | CrossSectionalMomentumD1 | Cross-sectional momentum | 63-day return rank, long top 2 / short bottom 2, weekly, 10 FX pairs, 2015–2024 | `blocked` — non-optional; stop if still blocked |

**Outcome:** #10 was rejected after its complete basket was frozen and verified. #11
remains blocked, so the non-optional batch stops at row 2 without building or running it.

| # | Strategy | Family | Configuration | Market / TF / period | Status | Note |
|---|---|---|---|---|---|---|
| 11 | CrossSectionalMomentumD1 | Cross-sectional momentum | 63-day return rank; long top 2 / short bottom 2; 5-session rebalance | 10 FX pairs, D1, 2015–2024 | `blocked` | Batch `SWEEP-2026-12-08-01`, order 2/2, non-optional. Requires a multi-symbol ranking engine and independent review; stop the sweep if still blocked. Rules/gates: [`bots/CrossSectionalMomentumD1/README.md`](../bots/CrossSectionalMomentumD1/README.md). |

## Adding an idea

Add one row before writing code, with a hypothesis and the reason it is not a
duplicate of a completed row. The pre-registration still happens in
`lab/bots/<Bot>/README.md`; this file only carries the queue and the status.
