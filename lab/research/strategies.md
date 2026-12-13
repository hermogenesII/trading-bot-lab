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
| `holdout-pass` | passed the registered historical holdout gates |
| `forward-audit` | approved demo execution audit is in progress; P&L is not a criterion |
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
| 12 | FxFixDriftM15 | FX benchmark-fix order flow | EURUSD short/long fix windows; fixed 12-pip stop, 0.5% risk | EURUSD M15, 2015–2024, €10,000 reference | 5,187 | −€9,762.68 | `rejected` — gross −€7,174.38, 0/10 positive years; capital ladder stopped | `bots/FxFixDriftM15/repro/2015-2024-eurusd-m15-eur10000/` |
| 13 | TokyoFixDriftM5 | FX benchmark-fix order flow | USDJPY long 08:55–09:55 Asia/Tokyo; fixed 12-pip stop, 0.5% risk | USDJPY M5, 2015–2024, €10,000 reference | 2,596 | −€8,473.11 | `rejected` — gross −€4,005.01, 0/10 positive years; capital ladder stopped; family closed | `bots/TokyoFixDriftM5/repro/2015-2024-usdjpy-m5-eur10000/` |

Not results: the `TrendBasketD1/repro/sandbox-2024-euraud-d1/` smoke test (6 trades),
and the carry / holding-time studies (`carry.md`, `hold-map.md`).

**Closed families:** carry/swap, mean reversion (H4 and D1), session range breakout,
volatility contraction (NR7 D1 basket; aggregate gross negative), and FX benchmark-fix
order flow (London and Tokyo tests both gross-negative).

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

### Declared batch — `SWEEP-2026-12-09-01`

Declared on 2026-12-09 after the previous batch stopped at blocked row #11. This is a
two-test family sweep of standalone, single-symbol FX benchmark-fix order-flow
strategies; it does not resume #11 or reopen a closed family. One test isolates the
London fix in EURUSD, and the other isolates the Tokyo fix in USDJPY. Each has its own
cBot and repro folder. The fixed order and rules are preregistered below; results cannot
change the later strategy. Both use the same capital ladder and are run sequentially.

| Order | Queue row | Bot | Family | Planned test | Initial status |
|---:|---:|---|---|---|---|
| 1 | #12 | FxFixDriftM15 | FX benchmark-fix order flow | EURUSD, M15; short the final hour before the London fix and long the first hour after, 2015–2024 | `pre-registered` |
| 2 | #13 | TokyoFixDriftM5 | FX benchmark-fix order flow | USDJPY, M5; long 08:55–09:55 Asia/Tokyo into the 09:55 fix, 2015–2024 | `pre-registered` |

**Capital plan and order:** €10,000 reference, €1,000 decision tier, €5,000 and
€25,000 scaling checks, then €500 deployability-only. The €1,000 tier is a
hypothetical research decision balance; no real-money funding decision is involved.
Each balance is a separate run of identical rules and costs, with its own frozen
folder. The €10,000 reference run is first for each strategy. If its gross P&L is zero
or negative, stop that strategy's capital ladder and record the rejection. If
positive, run the other tiers one at a time with `labrun.py --balance`. Keep each
frozen run in a folder labelled with its starting balance. The €1,000 and €10,000
tiers must pass the same percentage-based candidate gates and reproduce the same
trade set. The €500 tier measures deployability only. A rejected strategy may be
followed by the next declared row; a candidate, `needs-more-data`, error, or blocked
row stops the batch.

**Outcome:** #12 and #13 were both rejected at their €10,000 reference tiers because
gross P&L was negative (−€7,174.38 and −€4,005.01, respectively); both capital
ladders stopped as preregistered. #13's initial 2026-12-09 block was a tooling-only
LabRunner startup error before a run was queued. The block was cleared after the live
`ready.txt` PID and plugin watch log were verified; the unchanged rules were run with
`--no-start`. Both tests were frozen and verified. The FX benchmark-fix order-flow
family is closed.

| # | Strategy | Family | Configuration | Market / TF / period | Status | Note |
|---|---|---|---|---|---|---|
| 12 | FxFixDriftM15 | FX benchmark-fix order flow | EURUSD short 15:00–16:00 and long 16:00–17:00 Europe/London; 12-pip stop; 0.5% risk per leg | EURUSD, M15, 2015–2024 | `rejected` | Batch `SWEEP-2026-12-09-01`, order 1/2. €10,000 reference gross −€7,174.38; ladder stopped. Rules/gates: [`bots/FxFixDriftM15/README.md`](../bots/FxFixDriftM15/README.md). |
| 13 | TokyoFixDriftM5 | FX benchmark-fix order flow | Buy USDJPY 08:55–09:55 Asia/Tokyo into the 09:55 fix; fixed 12-pip stop; 0.5% risk | USDJPY, M5, 2015–2024 | `rejected` | Batch `SWEEP-2026-12-09-01`, order 2/2. Initial `ensure_runner` block was tooling-only and cleared after LabRunner ready/watch verification; unchanged rules ran with `--no-start`. €10,000 reference gross −€4,005.01, net −€8,473.11, 0/10 positive years; capital ladder stopped and family closed. Record: [`bots/TokyoFixDriftM5/README.md`](../bots/TokyoFixDriftM5/README.md). Frozen run: [`bots/TokyoFixDriftM5/repro/2015-2024-usdjpy-m5-eur10000/`](../bots/TokyoFixDriftM5/repro/2015-2024-usdjpy-m5-eur10000/). |

### Standalone registration — ETHVolTrendH4

This is one individually reviewed strategy, not a batch. The €10,000 in-sample run on
2022–2024 is complete. The reviewer authorized one 2025 holdout at €1,000. Attempt 1
produced no metrics because the demo account was disconnected and did not consume 2025.
The sizing smoke passed, then holdout attempt 2 completed once and passed its four
registered gates. 2025 is consumed. A reviewer approved a 4–8 week €1,000 demo execution
audit; P&L is not a criterion, and no capital ladder above €1,000 or batch is authorized.
Conditions and execution log are in
[`bots/ETHVolTrendH4/README.md`](../bots/ETHVolTrendH4/README.md).

| # | Strategy | Family | Configuration | Market / TF / period | Status | Note |
|---|---|---|---|---|---|---|
| 14 | ETHVolTrendH4 | Crypto volatility expansion / breakout | ATR(14) > prior-100 ATR median; 20-bar breakout; 2×ATR(14) stop; opposite 10-bar exit; 0.5% risk; min 0.02 ETH | ETHUSD, H4, 2022–2024 €10,000 + 2025 €1,000 holdout | 122 in-sample; 36 holdout | €2,448.48 in-sample; €55.52 holdout | `forward-audit` | In-sample: 122 trades, gross +€2,467.70, all three years positive, swaps €0.00; the +€974.31 three-cluster bound is degenerate. EURUSD window-end conversion was 1.0400 in-sample and 1.1745 holdout; normalise to USD across runs. Trade-time repricing: €2,405.49 in-sample and €56.50 holdout; frozen values unchanged. 2025: 36 trades, gross +€55.58, net +€55.52, PF 1.694, balance DD −2.05%, equity DD −4.18%; all four gates passed. Concentration on positive trade gross €135.61: best month 31.4%, best trade 34.5%; one trade = 84% of net. Longs net +€56.47, shorts −€0.95; short side not validated OOS. USD holdout rate was about 46% of 2024. Reviewer approved the 4–8 week €1,000 demo execution audit; P&L is not a criterion. 2025 is consumed; no ladder above €1,000 or batch. Record: [`bots/ETHVolTrendH4/README.md`](../bots/ETHVolTrendH4/README.md), [`bots/ETHVolTrendH4/repro/2022-2024-ethusd-h4-eur10000/`](../bots/ETHVolTrendH4/repro/2022-2024-ethusd-h4-eur10000/), and [`bots/ETHVolTrendH4/repro/2025-ethusd-h4-eur1000-holdout/`](../bots/ETHVolTrendH4/repro/2025-ethusd-h4-eur1000-holdout/). No batch. |

## Adding an idea

Add one row before writing code, with a hypothesis and the reason it is not a
duplicate of a completed row. The pre-registration still happens in
`lab/bots/<Bot>/README.md`; this file only carries the queue and the status.
