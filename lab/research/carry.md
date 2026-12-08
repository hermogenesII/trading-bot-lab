# Carry study — what the retail swap schedule pays

Trades: **1587** (treatment 689, control 898) · pairs: 10 · years: 2015–2024

Swap is charged per position, not per strategy, so the trend basket and its random-entry control are pooled: they trade the same pairs with the same costs and the same management. The mean-reversion basket is not pooled here — it has a different exit — and its own bill is priced in `review.md` §11.

**What this is.** The schedule the lab's own backtests were charged, measured from the swap actually booked on 1,587 closed trades. Every annualised figure below is that observed charge spread over the days the trade was held, so it assumes the rate did not change mid-position — §5 tests exactly that assumption and finds the schedule close to fixed.

**What this is not.** Not a survey of brokers, and not a claim about live pricing. The frozen `summary.json` leaves the `broker` field empty, so the account cannot even be named from the record. It is one demo account's table, which is the only table that matters here: it is the cost the lab actually paid. The record books swap as money, not as a per-lot rate, so every level below is inferred from what was charged; the conclusions are ratios and shares, which no scale error can flip.


## 1. Holding cost is linear in time

Median swap per day, by how long the trade was open. If this were not flat, hold time could be gamed.

| Days held | Trades | Median € / day |
|---|---:|---:|
| 0–2 | 140 | -0.446 |
| 2–5 | 265 | -0.265 |
| 5–10 | 488 | -0.306 |
| 10–20 | 441 | -0.243 |
| 20–40 | 222 | -0.310 |
| 40+ | 31 | -0.282 |

Flat across every holding period. Swap is a per-day tax with no better rate for patience: hold twice as long, pay twice as much.


## 2. Annualised carry, per pair and side

Swap as a percentage of position notional per year. Positive means the broker pays you to hold that side.

| Pair | Long | Short | Markup |
|---|---:|---:|---:|
| AUDUSD | +0.55% | -12.59% | 6.02% |
| EURGBP | -7.67% | -0.63% | 4.15% |
| EURJPY | -4.82% | -3.50% | 4.16% |
| EURUSD | -8.99% | -0.35% | 4.67% |
| GBPJPY | -1.44% | -7.29% | 4.37% |
| GBPUSD | -5.67% | -4.41% | 5.04% |
| NZDUSD | +0.87% | -16.29% | 7.71% |
| USDCAD | -1.96% | -1.43% | 1.70% |
| USDCHF | +0.43% | -12.11% | 5.84% |
| USDJPY | -1.16% | -7.61% | 4.39% |
| **mean** | **-2.99%** | **-6.62%** | **4.80%** |

The markup column is what the broker keeps from the two sides together: the midpoint that no interest differential can move. It averages **4.80%/yr** and never drops below **1.70%/yr**. That is the standing fee for being allowed to hold either side, charged whatever the differential does.


## 3. The sides that are actually paid

| Pair | Side | Carry | Trades |
|---|---|---:|---:|
| NZDUSD | buy | +0.87%/yr | 80 |
| AUDUSD | buy | +0.55%/yr | 72 |
| USDCHF | buy | +0.43%/yr | 81 |

**3 of 20** pair-sides are ever paid. All of them are the same trade — long the higher-yielding currency (NZD, AUD, and USD against CHF) — so the sign of the differential is being passed through correctly.

The best carry available is **+0.87%/yr** on NZDUSD buy: €87 a year on €10,000 of notional. The other 17 sides pay between **-16.29%** and 0%/yr to be held.


## 4. Is the payment stable, or a fluke?

The best pair-side each year, in pips per day. A structural differential should show the same names year after year.

| Year | Best pair-side | Pips / day |
|---|---|---:|
| 2015 | EURUSD sell | -0.089 |
| 2016 | NZDUSD buy | +0.195 |
| 2017 | NZDUSD buy | +0.219 |
| 2018 | NZDUSD buy | +0.145 |
| 2019 | USDCHF buy | +0.107 |
| 2020 | NZDUSD buy | +0.126 |
| 2021 | USDCHF buy | +0.126 |
| 2022 | USDCHF buy | +0.116 |
| 2023 | AUDUSD buy | +0.096 |
| 2024 | AUDUSD buy | +0.135 |

2015 is the exception: no pair-side with enough trades to rank was paid that year, and the best available still cost 0.089 pips a day.

From 2016 on the same three names recur, so this is a structural payment and not a sample artefact. The size is the problem, not the existence.


## 5. Does the swap follow interest rates?

If swap were a pass-through, `long − short` would track the policy-rate differential, and it would be the part of the schedule a carry trader could actually time. Year by year, in %/yr:

| Pair | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | Range |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AUDUSD | +12.46 | +11.50 | +12.28 | +13.70 | +14.36 | +11.54 | · | · | +18.23 | +15.15 | 6.73 |
| EURGBP | -11.46 | -5.98 | -8.56 | -6.87 | -6.55 | -5.75 | · | -8.23 | -5.11 | -6.66 | 6.35 |
| EURJPY | -0.96 | -0.60 | -1.79 | -0.14 | · | -1.16 | -1.49 | -2.37 | -2.07 | -1.87 | 2.23 |
| EURUSD | -8.80 | -10.63 | · | -7.38 | -7.69 | -8.29 | -9.87 | -8.39 | · | -8.19 | 3.25 |
| GBPJPY | +5.85 | +5.13 | +6.79 | · | +5.94 | +9.57 | +4.86 | +5.86 | +4.61 | +3.96 | 5.60 |
| GBPUSD | -1.10 | -5.30 | -2.25 | · | -0.07 | +0.11 | · | -0.79 | +0.40 | -0.84 | 5.70 |
| NZDUSD | +14.59 | +16.94 | +15.31 | +15.46 | +20.44 | +20.71 | +15.50 | +19.83 | +17.62 | +15.69 | 6.12 |
| USDCAD | -0.90 | -0.71 | · | -0.32 | · | · | -0.09 | -0.23 | -0.51 | -0.03 | 0.88 |
| USDCHF | +11.89 | +10.02 | +12.37 | +11.23 | · | +15.85 | +12.56 | +11.63 | +13.22 | +13.54 | 5.83 |
| USDJPY | · | +6.66 | · | +6.77 | · | +5.59 | +10.70 | +4.54 | +5.60 | +6.18 | 6.16 |

The widest year-to-year range is **6.73%/yr** (AUDUSD). Only GBPUSD crosses zero, and it does so where both sides are within a fraction of a percent of zero — there is no year in which a clearly expensive side becomes a clearly paid one.

Whatever pass-through exists is heavily damped and cannot be timed.


## 6. Carry versus the risk taken to collect it

The paid side is not free money — it is compensation for holding a naked position in that pair. Realised annualised volatility, from the price moves recorded on these same trades:

| Pair | Best side | Carry | Annualised vol | Carry / vol |
|---|---|---:|---:|---:|
| NZDUSD | buy | +0.87%/yr | 14.0% | 0.062 |
| AUDUSD | buy | +0.55%/yr | 12.6% | 0.044 |
| USDCHF | buy | +0.43%/yr | 14.0% | 0.031 |

The best carry is **6%** of the annualised move you have to sit through to earn it. One ordinary week in these pairs moves more than a year of carry.

And the hedge is not available either. The only position that offsets a long NZDUSD is a short NZDUSD, which pays **-16.29%/yr**. Holding both sides of the same pair nets **-15.42%/yr** before any price move: the carry and its hedge cancel in price terms and the two swap charges do not cancel at all.


## 7. What this costs a real run

In the treatment run (689 trades, 11.4 days held on average):

- swap **€-3,221.60**
- commission **€-151.34**
- swap is **95.5%** of the total cost bill
- €4.68 of swap per trade, €0.411 per trade per day

Commission is rounding error at this frequency. The cost problem in this lab is entirely a holding-time problem, and it scales with every day a position stays open.


## Verdict

The markup (**4.80%/yr**) is **5.5×** the best carry on offer (**+0.87%/yr**). A carry strategy needs to collect the differential and keep it; here the fee for holding either side is several times larger than the differential itself, and the paid side carries more risk than the payment can cover.

**Carry is not available to this account at these costs.** It is not a candidate strategy. The payment is real, correctly signed and stable across ten years — and smaller than the fee charged to collect it.

What that leaves is holding time. Every day a position is open costs roughly the same amount and no pair-side pays enough to fund it, so the only direction that reduces the bill is **shorter holds** — which makes a losing edge lose less. It cannot create one.


---

*Generated by `lab/tools/carry.py` from the frozen trades; regenerate it rather than editing it.*

