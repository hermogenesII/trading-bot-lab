# Holding-time map — where the lab has already tested

Every frozen run, ordered by median holding time. Swap is charged per day and commission per trade, so the axis has two ends and they fail differently.

| Bot | Run | Trades | Median hold | Gross | Swap | Commission | Net | Swap share of cost |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| SessionRangeBreakH1 | 2025-gbpusd-h1 | 246 | 3.5 h | €-2,889 | €0 | €-789 | €-3,678 | 0% |
| SessionRangeBreakH1 | 2025-eurusd-h1 | 235 | 3.9 h | €-1,179 | €0 | €-872 | €-2,050 | 0% |
| TrendRiderBot | 2024-eurusd-h1 | 114 | 6.1 h | €-161 | €-44 | €-35 | €-240 | 55% |
| TrendPullbackH4 | 2025-eurusd-h4 | 75 | 20.0 h | €406 | €-706 | €-93 | €-393 | 88% |
| MeanRevEURGBP | 2025-eurgbp-h4 | 44 | 1.00 d | €-155 | €-196 | €-93 | €-443 | 68% |
| MeanRevBasketD1 | 2015-2024-basket | 1044 | 4.05 d | €-431 | €-1,740 | €-241 | €-2,413 | 88% |
| TrendBasketD1 | sandbox-2024-euraud-d1 | 6 | 6.31 d | €-157 | €-31 | €-2 | €-190 | 95% |
| TrendBasketD1 | 2015-2024-basket | 689 | 8.64 d | €-2,463 | €-3,222 | €-151 | €-5,836 | 96% |
| RandomEntryD1 | 2015-2024-control | 898 | 8.69 d | €-1,310 | €-4,329 | €-192 | €-5,830 | 96% |
| ChannelBreakD1 | 2025-eurusd-d1 | 9 | 21.96 d | €-234 | €-176 | €-3 | €-414 | 98% |

**3 runs hold under half a day.** At the fastest (2025-eurusd-h1, 2025-gbpusd-h1) swap is exactly zero and commission is the whole bill; they are gross-negative before any cost is charged. **5 runs hold over four days**, where swap is 88–98% of the bill and gross per trade is within a few euro of zero.

One row is the exception and the reason not to give up on the middle: TrendPullbackH4 2025-eurusd-h4 has the lab's only positive gross (€406 over 75 trades at 20 h holds) and loses to a swap bill of €706. That is one pair, one year, 75 trades — an anecdote by this lab's own rule — but it is the only row where the cost model is the sole difference between profit and loss.

Two rows on this map are the same idea with two different cost models. `MeanRevEURGBP` (H4) shortened the hold by tightening the stop, which multiplied the position size and paid €6.56/trade in costs. `MeanRevBasketD1` (D1, 3-bar cap) shortened the hold at the same stop distance and paid €1.90/trade — under two-fifths of the trend basket's bill. Shortening the hold is a cost lever only if the stop distance is held; shortening the timeframe tightens the stop and cancels the saving.

