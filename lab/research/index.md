# Results index

One row per frozen run. Failures stay in the table.

See `review.md` for the cross-run analysis after the first six screens: the common
failure is edge size versus cost, not one bad parameter. The seventh row is the
`TrendBasketD1` breadth experiment: 689 trades, ten pairs, ten years, aggregate gross
negative. `review.md` §9 then calibrates that result against a random-entry control:
the breakout has no measurable edge, and the cost bill is ~3× the largest effect this
sample can resolve. `review.md` §10 then prices that cost bill directly: it is 96%
swap, and the swap schedule never pays enough to be worth trading for (`carry.md`).
The eighth row, `MeanRevBasketD1`, tests the one design the cost model allows — a
3-day hold at the same stop distance — and cuts the bill to €1.90/trade. The gross
edge is still absent (`review.md` §11).

| Bot | Pair | TF | Period | Trades | Net | Gross | PF | Max DD | Fees | Verdict | Repro |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|---|
| TrendRider (20/50 EMA cross) | EURUSD | H1 | 2024 | 114 | −€240.38 | −€161.15 | 0.675 | 28.62% | −€79.23 | Rejected — video #1 | `TrendRiderBot/repro/2024-eurusd-h1/` (mirror: `../lab/bots/TrendRiderBot/repro/2024-eurusd-h1/`) |
| ChannelBreakD1 (Donchian 20/10) | EURUSD | D1 | 2025 screen | 9 | −€413.82 | −€234.45 | 0.281 | 4.14% | −€179.37 | Rejected — negative gross; not advanced | `ChannelBreakD1/repro/2025-eurusd-d1/` |
| TrendPullbackH4 (EMA 50/200 pullback) | EURUSD | H4 | 2025 screen | 75 | −€393.11 | +€405.50 | 0.847 | 11.73% | −€798.61 | Rejected — gross edge eaten by swap; not advanced | `TrendPullbackH4/repro/2025-eurusd-h4/` |
| SessionRangeBreakH1 (Asian range 00–07 UTC) | EURUSD | H1 | 2025 screen | 235 | −€2,050.42 | −€1,178.66 | 0.86 | 25.47% | −€871.76 | Rejected — negative gross; not advanced | `SessionRangeBreakH1/repro/2025-eurusd-h1/` |
| SessionRangeBreakH1 (second market) | GBPUSD | H1 | 2025 screen | 246 | −€3,678.05 | −€2,889.43 | 0.74 | 39.61% | −€788.62 | Rejected — negative gross on both pairs; family closed | `SessionRangeBreakH1/repro/2025-gbpusd-h1/` |
| MeanRevEURGBP (Bollinger 20/2.0, ADX<25) | EURGBP | H4 | 2025 screen | 44 | −€443.50 | −€154.69 | 0.771 | 6.23% | −€288.81 | Rejected — negative gross; small sample; not advanced | `MeanRevEURGBP/repro/2025-eurgbp-h4/` |
| TrendBasketD1 (Donchian 55/20, 2×ATR trail, 0.6% risk) | 10 FX pairs (basket) | D1 | 2015–2024 | 689 | −€5,836.21 | −€2,463.27 | 0.614 | 6.09% | −€3,372.94 | Rejected — aggregate gross negative, 1/10 positive years; 2025 not run | `TrendBasketD1/repro/2015-2024-basket/` |
| MeanRevBasketD1 (Bollinger 20/2.0 + ADX<25, 3-bar cap) | 10 FX pairs (basket) | D1 | 2015–2024 | 1044 | −€2,412.56 | −€431.48 | 0.825 | 2.50% | −€1,981.08 | Rejected — gross flat, CI [−€2.28, +€1.46]/trade, 2/10 positive years; cost bar €1.90/trade | `MeanRevBasketD1/repro/2015-2024-basket/` |

Basket row note: net, gross and fees are the **sum of ten independent €10,000 silos**
(€100,000 total), not one account. Max DD is the equal-weight €10,000 portfolio
(realized −6.09%, intratrade bound −6.29%). The per-pair and yearly tables are in
`TrendBasketD1/repro/2015-2024-basket/basket.md`.

## Controls

Baselines, not strategies. A control is frozen like any run but can never be promoted.

| Bot | Pair | TF | Period | Trades | Net | Gross | PF | Max DD | Fees | Verdict | Repro |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| RandomEntryD1 (seeded coin flip, same management) | 10 FX pairs (basket) | D1 | 2015–2024 | 898 | −€5,830.47 | −€1,309.75 | 0.665 | 6.38% | −€4,520.72 | Control — gross-flat; treatment is indistinguishable from it (`review.md` §9) | `RandomEntryD1/repro/2015-2024-control/` |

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

## How to read this

- **Gross** is before commission and swap. If gross is negative, costs are not the cause.
- **PF** is net profit factor. Below 1.0 is a losing system.
- **Verdict** is one of: `promising`, `rejected`, `needs more data`.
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
