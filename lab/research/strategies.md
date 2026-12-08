# Strategy ledger

`index.md` records what was frozen. This file is the **queue and status of every
strategy the lab has considered**, so a new session knows what to pick next and what
not to repeat.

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

Not results: the `TrendBasketD1/repro/sandbox-2024-euraud-d1/` smoke test (6 trades),
and the carry / holding-time studies (`carry.md`, `hold-map.md`).

**Closed families:** carry/swap, mean reversion (H4 and D1), session range breakout.

## Queue

Pick the top row with status `idea`; do not skip ahead. A `blocked` row stays blocked
until its dependency exists.

| # | Strategy | Family | Configuration | Market / TF / period | Status | Note |
|---|---|---|---|---|---|---|
| 10 | Volatility contraction | Volatility contraction | to be pre-registered — NR7, inside bar or squeeze, one variant only | 10 FX pairs, D1, 2015–2024 | `idea` | Cheapest untested family: single-symbol rule, no new engine, wide-stop/short-hold cost model. If gross is negative, close the family rather than trying a second variant. |
| 11 | Cross-sectional momentum | Cross-sectional momentum | to be pre-registered — rank the universe, long top / short bottom, rebalance weekly or monthly | 10 FX pairs, D1/W1, 2015–2024 | `blocked` | Needs a portfolio/ranking engine; `basket.py` runs one pair at a time. Build and review the engine before spending a run. |

## Adding an idea

Add one row before writing code, with a hypothesis and the reason it is not a
duplicate of a completed row. The pre-registration still happens in
`lab/bots/<Bot>/README.md`; this file only carries the queue and the status.
