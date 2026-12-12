# Publish kit — TrendPullbackH4 2025 (video #2)

All numbers below are read from `lab/bots/TrendPullbackH4/repro/2025-eurusd-h4/`.
If the run is re-frozen, re-render and update this file from `summary.json` —
do not hand-type.

**Published:** not yet — record the URLs here and in
[`../published.md`](../published.md) when it goes live.

---

## The numbers (quote these exactly)

| Metric | Value |
|---|---:|
| Instrument / timeframe | EUR/USD · H4 |
| Period | 1 Jan – 31 Dec 2025 |
| Starting balance | €10,000.00 |
| Ending balance | €9,606.89 |
| Net | **−€393.11** |
| Return | **−3.93%** |
| Trades | 75 (17 W / 58 L) |
| Win rate | 22.7% |
| Profit factor | 0.85 |
| Max drawdown | −11.73% |
| Gross before costs | **+€405.50** |
| Fees (commission + swap) | **−€798.61** |
| Commission | −€92.52 |
| Swap | −€706.09 |
| Green months | 5 / 12 |
| Long side | 50 trades, +€265.37 |
| Short side | 25 trades, −€658.48 |
| Worst run | 10 losses in a row, 24 Sep → 9 Dec |
| Peak | €10,716.09 on 23 Apr |

One-line verdict: **the entries made money. Holding them overnight cost more
than they made.** Gross +€405.50, net −€393.11 — the gap is almost entirely
swap.

---

## Titles

**Primary (YouTube / Facebook):**
> This strategy made money before costs. Swap erased all of it (75 trades, 2025)

**Alternates:**
- An EMA pullback, tested for a full year — the entries worked, the holding didn't
- +€405 gross, −€393 net: one year of a 50/200 EMA pullback on EUR/USD
- I gave a 50/200 EMA pullback €10,000 and one year. Here's the result.

Keep "tested" or "backtest" in the title. "Erased" is fair because it is
arithmetic: €405.50 of gross profit against €798.61 of costs. Do not call the
strategy "profitable" or "broken" — it is one pair, one year, one parameter set.

---

## Vertical caption (Reels / TikTok / Shorts)

> Ten thousand euro. One year. Buy the pullback into the 50-EMA, but only above
> the 200. Stop at 2× ATR. Risk 1%.
>
> By April it was up 7%.
>
> Then it bled — not from bad entries. From swap.

**First comment / caption line if the platform truncates:** `The trades made
€405. Before costs.` (Only after the hook has played — it spoils the turn.)

---

## YouTube description

> A 50/200 EMA pullback on EUR/USD H4, backtested on a €10,000 starting balance over
> the full 2025 calendar year.
>
> Long only above the 200-EMA, short only below it. Entry at bar close when the
> bar traded through the 50-EMA and closed back on the trend side. Exit when the
> close crosses the 50-EMA against the position, or at the server-side ATR(14)
> × 2.0 stop. Risk 1% of equity per trade, one position at a time, spread capped
> at 2.0 pips.
>
> Result: 75 trades, 17 wins, 58 losses, 22.7% win rate, profit factor 0.85, net
> −€393.11 (−3.93%), max drawdown −11.73%. Five of twelve months were green.
> The long side made €265.37 across 50 trades; the short side lost €658.48
> across 25.
>
> Before costs the strategy made €405.50. Commission and swap took €798.61 —
> €706.09 of it swap. So this is not a story about entries being wrong. It is a
> story about what it costs to hold a position for days.
>
> Settings, data source and the full run folder are in the pinned comment.
>
> This is a historical backtest, not live trading and not financial advice. Spotware can
> revise historical M1 data, so a re-run may differ by a few euros. The result is
> one pinned run, not a promise about any other year, pair or market.

---

## Pinned comment

> **Settings and how to reproduce**
>
> • Platform: cTrader (Spotware)
> • Instrument: EUR/USD, H4
> • Period: 1 Jan – 31 Dec 2025
> • Trend filter: 200-EMA — long only above, short only below
> • Entry: bar closes back on the trend side of the 50-EMA after trading through it
> • Exit: close crosses the 50-EMA against the position, or the ATR stop
> • Stop: ATR(14) × 2.0, server-side
> • Risk: 1% of equity per trade
> • Max spread: 2.0 pips
> • Costs: 0.3 pip fixed spread · €30 per million notional · swaps on
> • Data: Spotware M1 bars from server (not custom data)
> • Starting balance: €10,000
> • No martingale, no grid, no averaging down
>
> Chart in the video: redrawn from the bars and the platform's own EMA values
> that this run loaded (`bars.csv` in the run folder) — not a screenshot of
> cTrader's window.

---

## Where a viewer checks the numbers

> **Run folder:** `lab/bots/TrendPullbackH4/repro/2025-eurusd-h4/`
> (`summary.json`, `trades.csv`, `report.html`, `bars.csv`, `SHA256SUMS`)
> **Source:** `lab/bots/TrendPullbackH4/src/TrendPullbackH4.cs`
> **Repo:** github.com/hermogenesII/trading-bot-lab

---

## Files to post

Rendered from the same run and the same cut; one aspect per post.

| Aspect | File | Frames | Length |
|---|---|---:|---:|
| 9:16 | `out/pullback_2025_9x16_sound.mp4` | 1,091 | 45.46 s |
| 4:5 | `out/pullback_2025_4x5_sound.mp4` | 1,091 | 45.46 s |
| 16:9 | `out/pullback_2025_16x9_sound.mp4` | 1,091 | 45.46 s |

Audio is the same arrangement as episode 01: the signature at the top, one
cling per order (75), silence underneath — `film-01.json` bed `none`. Loudness
−19.9 LUFS.

## Caveats to keep in the copy

- Historical runs on recorded bars. Not a live account and not a live result.
- One pair, one year, one parameter set. Not a claim about the strategy in
  general.
- Spotware revises M1 history: a re-run may differ by a few euros. The video
  quotes the frozen run, and the folder is the receipt.
- The chart is a redraw from the run's own bars, not a screen recording.
