# Results index

One row per frozen run. Failures stay in the table. The forward queue and the
status of every strategy idea is [`strategies.md`](strategies.md).
Execution attempts that never produced a frozen result are recorded separately below.
For the browser UI, see the [strategy dashboard](dashboard/) and its
[local / GitHub Pages instructions](dashboard/README.md).

## Tested strategy tally

As of 2026-12-13:

- **11 distinct strategy cBots tested**, across **13 frozen strategy records**: 8 single-pair
  FX screens, 2 ETHVolTrendH4 crypto records (2022–2024 in-sample and the 2025 holdout),
  and 3 ten-pair basket experiments (40 demo backtests).
- **1 separate control** (`RandomEntryD1`): one ten-pair record (10 demo backtests).
- **1 registered strategy not yet tested**: `CrossSectionalMomentumD1` remains blocked.

`SessionRangeBreakH1` accounts for two strategy records because it was screened on
EURUSD and GBPUSD. There are **50 underlying demo backtests** total when the control
is included.

The **Code** links point to each bot's source mirror on GitHub's default branch.
The exact source used for a result remains in its frozen repro folder. The
`NR7BreakoutD1`, `FxFixDriftM15`, and `TokyoFixDriftM5` sources have not been
published to GitHub yet; their local source mirrors are linked until that happens.

`review.md` is the cross-run analysis. The first six rows are single-pair screens: five
had negative gross, and the one positive gross (`TrendPullbackH4`, +€5.41/trade) was
smaller than its swap bill (−€9.41/trade). The next three rows are ten-pair D1 baskets over
2015–2024. `TrendBasketD1` was rejected at gross −€3.57/trade; `review.md` §9 calibrates
it against a random-entry control and finds no measurable edge, and §10 prices the cost
bill (96% swap). `MeanRevBasketD1` then tested the one holding period the cost model
allows — a 3-day cap at the same stop distance — and cut the bill to €1.90/trade; the
gross edge still did not appear (`review.md` §11). `NR7BreakoutD1` was rejected at
gross −€0.40/trade and net −€5,743.05 (`review.md` §12); the volatility-contraction
family is closed. The FX benchmark-fix order-flow family is also closed: `FxFixDriftM15`
and `TokyoFixDriftM5` were both gross-negative at their €10,000 reference tiers
(−€7,174.38 and −€4,005.01) with 0/10 positive years each, so both preregistered
capital ladders stopped.
`ETHVolTrendH4` passed in-sample review with 122 trades and positive gross in all three
years. Its +€974.31 three-cluster bound is degenerate, not independent evidence. The
engine converts each run at the EURUSD rate at the end of that window: 1.0400 for the
2022–2024 in-sample run and 1.1745 for the 2025 holdout. EUR amounts are comparable only
within each run; normalise to USD before comparing runs. Historical trade-time repricing
gives in-sample gross €2,405.49 and holdout gross €56.50; frozen figures remain unchanged.
The reviewer-authorized €1,000 holdout completed once and passed all four gates: 36
trades, gross +€55.58, net +€55.52, PF 1.694, balance DD −2.05%, equity DD −4.18%.
Concentration uses positive trade-level gross €135.61: best month 31.4%, best trade
34.5%. One trade is 84% of net; excluding it leaves +€8.76. Longs netted +€56.47,
shorts −€0.95, so the short side is not validated out of sample. The holdout ran at
about 46% of the 2024 rate in USD. After reviewer approval, a 4–8 week €1,000 demo
execution audit is in progress; P&L is not a criterion. No capital ladder above €1,000
or batch is authorized. 2025 is consumed.

| Bot | Pair | TF | Period | Trades | Net | Gross | PF | Max DD | Fees | Verdict | Code | Repro |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|---|---|
| TrendRider (20/50 EMA cross) | EURUSD | H1 | 2024 | 114 | −€240.38 | −€161.15 | 0.675 | 28.62% | −€79.23 | Rejected — video #1 | [GitHub](https://github.com/hermogenesII/trading-bot-lab/blob/main/lab/bots/TrendRiderBot/src/TrendRiderBot.cs) | `TrendRiderBot/repro/2024-eurusd-h1/` (mirror: `../lab/bots/TrendRiderBot/repro/2024-eurusd-h1/`) |
| ChannelBreakD1 (Donchian 20/10) | EURUSD | D1 | 2025 screen | 9 | −€413.82 | −€234.45 | 0.281 | 4.14% | −€179.37 | Rejected — negative gross; not advanced | [GitHub](https://github.com/hermogenesII/trading-bot-lab/blob/main/lab/bots/ChannelBreakD1/src/ChannelBreakD1.cs) | `ChannelBreakD1/repro/2025-eurusd-d1/` |
| TrendPullbackH4 (EMA 50/200 pullback) | EURUSD | H4 | 2025 screen | 75 | −€393.11 | +€405.50 | 0.847 | 11.73% | −€798.61 | Rejected — gross edge eaten by swap; not advanced | [GitHub](https://github.com/hermogenesII/trading-bot-lab/blob/main/lab/bots/TrendPullbackH4/src/TrendPullbackH4.cs) | `TrendPullbackH4/repro/2025-eurusd-h4/` |
| SessionRangeBreakH1 (Asian range 00–07 UTC) | EURUSD | H1 | 2025 screen | 235 | −€2,050.42 | −€1,178.66 | 0.86 | 25.47% | −€871.76 | Rejected — negative gross; not advanced | [GitHub](https://github.com/hermogenesII/trading-bot-lab/blob/main/lab/bots/SessionRangeBreakH1/src/SessionRangeBreakH1.cs) | `SessionRangeBreakH1/repro/2025-eurusd-h1/` |
| SessionRangeBreakH1 (second market) | GBPUSD | H1 | 2025 screen | 246 | −€3,678.05 | −€2,889.43 | 0.74 | 39.61% | −€788.62 | Rejected — negative gross on both pairs; family closed | [GitHub](https://github.com/hermogenesII/trading-bot-lab/blob/main/lab/bots/SessionRangeBreakH1/src/SessionRangeBreakH1.cs) | `SessionRangeBreakH1/repro/2025-gbpusd-h1/` |
| MeanRevEURGBP (Bollinger 20/2.0, ADX<25) | EURGBP | H4 | 2025 screen | 44 | −€443.50 | −€154.69 | 0.771 | 6.23% | −€288.81 | Rejected — negative gross; small sample; not advanced | [GitHub](https://github.com/hermogenesII/trading-bot-lab/blob/main/lab/bots/MeanRevEURGBP/src/MeanRevEURGBP.cs) | `MeanRevEURGBP/repro/2025-eurgbp-h4/` |
| TrendBasketD1 (Donchian 55/20, 2×ATR trail, 0.6% risk) | 10 FX pairs (basket) | D1 | 2015–2024 | 689 | −€5,836.21 | −€2,463.27 | 0.614 | 6.09% | −€3,372.94 | Rejected — aggregate gross negative, 1/10 positive years; 2025 not run | [GitHub](https://github.com/hermogenesII/trading-bot-lab/blob/main/lab/bots/TrendBasketD1/src/TrendBasketD1.cs) | `TrendBasketD1/repro/2015-2024-basket/` |
| MeanRevBasketD1 (Bollinger 20/2.0 + ADX<25, 3-bar cap) | 10 FX pairs (basket) | D1 | 2015–2024 | 1044 | −€2,412.56 | −€431.48 | 0.825 | 2.50% | −€1,981.08 | Rejected — gross flat, CI [−€2.28, +€1.46]/trade, 2/10 positive years; cost bar €1.90/trade | [GitHub](https://github.com/hermogenesII/trading-bot-lab/blob/main/lab/bots/MeanRevBasketD1/src/MeanRevBasketD1.cs) | `MeanRevBasketD1/repro/2015-2024-basket/` |
| NR7BreakoutD1 (NR7(7), 2×ATR(20) stop/trail, 5-bar cap) | 10 FX pairs (basket) | D1 | 2015–2024 | 1945 | −€5,743.05 | −€783.36 | 0.813 | 6.34% | −€4,959.69 | Rejected — negative gross, 3/10 positive years; 2025 not run | [local source — pending GitHub](../bots/NR7BreakoutD1/src/NR7BreakoutD1.cs) | `NR7BreakoutD1/repro/2015-2024-basket/` |
| FxFixDriftM15 (London fix: short before, long after) | EURUSD | M15 | 2015–2024, €10,000 reference | 5187 | −€9,762.68 | −€7,174.38 | 0.682 | 97.83% | −€2,588.30 | Rejected — negative gross, 0/10 positive years; capital ladder stopped | [local source — pending GitHub](../bots/FxFixDriftM15/src/FxFixDriftM15.cs) | `FxFixDriftM15/repro/2015-2024-eurusd-m15-eur10000/` |
| TokyoFixDriftM5 (Tokyo fix: long into 09:55) | USDJPY | M5 | 2015–2024, €10,000 reference | 2596 | −€8,473.11 | −€4,005.01 | 0.709 | 85.62% | −€4,468.10 | Rejected — negative gross, 0/10 positive years; capital ladder stopped; family closed | [local source — pending GitHub](../bots/TokyoFixDriftM5/src/TokyoFixDriftM5.cs) | `TokyoFixDriftM5/repro/2015-2024-usdjpy-m5-eur10000/` |
| ETHVolTrendH4 (ATR expansion + 20-bar breakout) | ETHUSD | H4 | 2022–2024, €10,000 | 122 | +€2,448.48 | +€2,467.70 | 1.716 | 7.34% | −€19.22 | In-sample passed; 2025 holdout now separately recorded; conversion caveat, degenerate bootstrap, and exposure audit documented | [local source — pending GitHub](../bots/ETHVolTrendH4/src/ETHVolTrendH4.cs) | `ETHVolTrendH4/repro/2022-2024-ethusd-h4-eur10000/` |
| ETHVolTrendH4 (ATR expansion + 20-bar breakout) | ETHUSD | H4 | 2025 holdout, €1,000 | 36 | +€55.52 | +€55.58 | 1.694 | 2.05% balance / 4.18% equity | −€0.06 | Holdout passed; 4–8 week €1,000 demo execution audit approved and in progress; one trade = 84% of net; short side not validated OOS | [local source — pending GitHub](../bots/ETHVolTrendH4/src/ETHVolTrendH4.cs) | `ETHVolTrendH4/repro/2025-ethusd-h4-eur1000-holdout/` |

Basket row note: net, gross and fees are the **sum of ten independent €10,000 silos**
(€100,000 total), not one account. Max DD is the equal-weight €10,000 portfolio
(realized: −6.09% for `TrendBasketD1`, −2.50% for `MeanRevBasketD1`, −6.34% for
`NR7BreakoutD1`); the per-pair, yearly, drawdown and intratrade-bound tables are in each
basket's `basket.md`.

## Controls

Baselines, not strategies. A control is frozen like any run but can never be promoted.

| Bot | Pair | TF | Period | Trades | Net | Gross | PF | Max DD | Fees | Verdict | Code | Repro |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| RandomEntryD1 (seeded coin flip, same management) | 10 FX pairs (basket) | D1 | 2015–2024 | 898 | −€5,830.47 | −€1,309.75 | 0.665 | 6.38% | −€4,520.72 | Control — gross-flat; treatment is indistinguishable from it (`review.md` §9) | [GitHub](https://github.com/hermogenesII/trading-bot-lab/blob/main/lab/bots/RandomEntryD1/src/RandomEntryD1.cs) | `RandomEntryD1/repro/2015-2024-control/` |

The control's gross is −€1.46 per trade with a 95% CI of [−€4.48, +€1.57]; the treatment
was −€3.58, a difference of −€2.12 that is not significant (Welch t = −0.91). Cost per
trade is €5.03, 96% swap.

## Cost studies

Not strategies. Measurements of what the account is charged, made from the trades the
runs above already froze. They produce no new run folder, so they have no row above.

| Study | Question | Answer | Artifact |
|---|---|---|---|
| Carry | What does the retail swap schedule actually pay? | 3 of 20 pair-sides pay, best **+0.87%/yr** against a **4.80%/yr** markup. Swap is linear in days and 96% of the cost bill. Not available to this account. | [`carry.md`](carry.md) + [`carry.csv`](carry.csv), from `lab/tools/carry.py` |
| Holding time | Which parts of the cost axis has the lab tested? | Every regime from 3.5-hour to 22-day holds, and both ends lose: intraday runs have no gross edge, multi-day runs have none either but pay 95–98% of the bill in swap. | [`hold-map.md`](hold-map.md), from `lab/tools/carry.py --hold-map` |

## In flight

Use this table to avoid two sessions testing the same thing. Delete a row when it lands
in the results table above.

| Bot | Session | Config | Status | Next check |
|---|---|---|---|---|
| — | — | — | — | — |

## Execution attempts without a frozen result

These are operational records, not strategy results. They do not add to the tested
strategy tally or satisfy a strategy gate.

| Bot | Run ID | Requested configuration | Outcome | Record |
|---|---|---|---|---|
| ETHVolTrendH4 | `20261212T150000Z-ETHVolTrendH4-HOLDOUT` | ETHUSD H4, 2025-01-01–2025-12-31, €1,000, spread 8.0, commission 30.0 | No report or metrics were produced because the demo account was disconnected; the 2025 window was not loaded and this attempt did not consume the holdout. The false `done.txt error=None` later written on child termination is not completion. Connection recovered, the sizing smoke passed, and attempt 2 is separately listed as a frozen result above. | [`README.md`](../bots/ETHVolTrendH4/README.md) · [incident post-mortem](incident-2026-12-12-holdout-wedge.md) |

## How to read this

- **Gross** is before commission and swap. If gross is negative, costs are not the cause.
- **PF** is net profit factor. Below 1.0 is a losing system.
- **Verdict** is one of: `promising`, `rejected`, `needs more data` for a single run. A
  basket adds `candidate`, `forward-pass` / `forward-fail`, and `control` — a baseline
  that is never promoted.
- A row is only valid if the `Repro` folder exists and contains `SHA256SUMS`.

## Adding a row

1. Freeze the run first:
   `/usr/bin/python3 lab/tools/freeze_run.py --bot <Bot>`
2. Copy the numbers from `repro/<label>/summary.json`, not from memory.
3. Put the frozen folder in **Repro**. A path to a live
   `~/cAlgo/Data/.../Backtesting/` folder is not acceptable.
4. Add the row even if the bot lost money. A missing failure is a biased table.

## Verdict rules

| Verdict | Meaning |
|---|---|
| `promising` | Positive net and gross out of sample, PF > 1.2, tolerable drawdown, not carried by one trade or month, survives a second pair/year. |
| `rejected` | Negative net or gross out of sample, PF < 1.0, or a failure that costs cannot explain. |
| `needs more data` | Positive but under ~100 trades, one pair, one period, or an unresolved data/cost question. |
