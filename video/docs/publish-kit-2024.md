# Publish kit — TrendRider 2024 (video #1)

Click-by-click for a human doing the upload by hand:
[`upload-sheet-2024.md`](upload-sheet-2024.md).

All numbers below are read from `lab/bots/TrendRiderBot/repro/2024-eurusd-h1/`. If the run is
re-frozen, re-render and update this file from `summary.json` — do not hand-type.

**Published:** not yet — record the URLs here and in
[`../published.md`](../published.md) when it goes live.

---

## The numbers (quote these exactly)

| Metric | Value |
|---|---:|
| Instrument / timeframe | EUR/USD · H1 |
| Period | 1 Jan – 31 Dec 2024 |
| Starting balance | €1,000.00 |
| Ending balance | €759.62 |
| Net | **−€240.38** |
| Return | **−24.04%** |
| Trades | 114 (34 W / 80 L) |
| Win rate | 29.8% |
| Profit factor | 0.67 |
| Max drawdown | −28.6% |
| Gross before costs | −€161.15 |
| Fees (commission + swap) | −€79.23 |
| Fees as share of loss | 33% |
| Green months | 3 / 12 |
| Long side | 56 trades, −€296.02 |
| Short side | 58 trades, +€55.64 |
| Worst run | 20 long trades lost in a row, 23 Jan → 2 May |

One-line verdict: **it lost before costs, and fees made it worse — they did not
cause it.**

---

## Titles

**Primary (YouTube / Facebook):**
> 20/50 EMA Cross: I tested it for a full year (114 trades, 2024)

**Alternates:**
- The 20/50 EMA strategy, tested on 114 trades — here's every one
- 20/50 EMA Cross on EUR/USD: −24% in one year (full 2024 backtest)
- I gave a 20/50 EMA cross €1,000 and one year. Here's the result.

Keep the word "tested" or "backtest" in the title. Do not say "debunked" — one
pair, one year, one parameter set is not proof the strategy is dead.

---

## Vertical caption (Reels / TikTok / Shorts)

> €1,000. One year. A 20/50 EMA cross with a 1.5×ATR stop and a 2:1 target.
>
> It was up 5% by 23 January.
>
> Then the year happened.
>
> Spotware data. Every setting is in the pinned comment.

**First comment / caption line if the platform truncates:** `It started up 5%.
Then came 20 losses in a row.` (Only use this after the hook has played — it
spoils the turn.)

---

## YouTube description

> A 20/50 EMA cross on EUR/USD H1, backtested on a €1,000 starting balance over the
> full 2024 calendar year.
>
> Entry: EMA(20) crosses EMA(50) on the last closed bar. Stop: ATR(14) × 1.5.
> Target: 2:1 reward:risk. Risk: 1% of equity per trade. Max daily loss: 3%.
>
> Result: 114 trades, 34 wins, 80 losses, 29.8% win rate, profit factor 0.67,
> net −€240.38 (−24.0%), max drawdown −28.6%. Three of twelve months were green.
> The long side lost €296.02 across 56 trades; the short side made €55.64 across
> 58.
>
> The strategy lost €161.15 before costs. Commission and swap added €79.23 —
> 33% of the final loss. So costs made a losing strategy worse; they were not the
> cause.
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
> • Instrument: EUR/USD, H1
> • Period: 1 Jan – 31 Dec 2024
> • Entry: EMA(20) crosses EMA(50) on the last closed bar
> • Stop: ATR(14) × 1.5
> • Target: 2:1 reward:risk
> • Risk: 1% of equity per trade
> • Max daily loss: 3%
> • Max spread: 2.0 pips
> • Costs: 0.3 pip fixed spread · €30 per million notional · swaps on
> • Data: Spotware M1 bars from server (not custom data)
> • Starting balance: €1,000
>
> **Result:** 114 trades · 34W / 80L · 29.8% win rate · PF 0.67 · net −€240.38
> (−24.0%) · max DD −28.6% · 3/12 green months.
>
> **Run folder / code:** https://github.com/hermogenesII/trading-bot-lab
>
> **Caveat:** Spotware can revise M1 history between runs. Identical-config
> runs of this bot have differed by up to €17. This is one frozen run, published
> with its exact data and settings. It is not a guarantee, and it is not
> financial advice.

The link goes to `trading-bot-lab`, which holds the bot source, the frozen run
(`lab/bots/TrendRiderBot/repro/2024-eurusd-h1/`) and the renderer. A viewer can reproduce the run and
re-render the video from that folder alone. If the repo ever goes private, replace
the line with: *"Full settings above; the run folder is available on request."*

---

## Hashtags

**Short-form (pick 5–8):**
`#trading #backtest #ctrader #forex #eurusd #algotrading #tradingbot #quant`

**YouTube (3–5 in description):**
`#trading #backtest #forex #eurusd #ctrader`

Avoid `#makemoney`, `#signals`, `#propfirm`, and anything that implies a live
edge.

---

## Posting checklist

- [ ] 9:16 master → Reels, TikTok, Shorts (one aspect ratio per post)
- [ ] 4:5 master → Instagram feed, Facebook feed
- [ ] 16:9 master → YouTube, Facebook video
- [ ] Poster frame set to the hook (`hooks/f_cut.png` / `wide_full/hook.png`)
- [ ] Pinned comment posted immediately, repo link resolves
- [ ] Description includes the data-revision caveat
- [ ] Description opens on what was tested and says "not live trading" before the caveat
- [ ] Audio is the generated score — no narration, no added track
- [ ] Spot-check one frame: net −€240.38, 114 trades, 29.8%, PF 0.67
- [ ] Captions land at 0:16, 0:38 and 0:41 and never cover the result cards
- [ ] URL added to `video/published.md` and the README Watch table

---

## Do not say

- "This strategy is debunked" → say "this configuration lost in 2024".
- "Fees caused the loss" → say "it lost before costs; fees made it worse".
- "Guaranteed", "proven", "profitable system".
- Any live-account implication. These are historical runs on recorded bars.

---

## Files

| Use | File |
|---|---|
| 9:16 primary (hook F, scored) | `trendrider_2024_9x16_cut_sound.mp4` |
| 4:5 feed (hook F, scored) | `trendrider_2024_4x5_cut_sound.mp4` |
| 16:9 primary (hook F, scored) | `trendrider_2024_16x9_cut_sound.mp4` |
| 9:16 alternate (hook C, silent) | `trendrider_2024_9x16_streak.mp4` |
| 9:16 result-first (hook A, silent) | `trendrider_2024_9x16.mp4` |
| 4:5 feed alternate (hook C, silent) | `trendrider_2024_4x5_streak.mp4` |
| 4:5 feed result-first (hook A, silent) | `trendrider_2024_4x5.mp4` |
| 16:9 result-first (hook A, silent) | `trendrider_2024_16x9.mp4` |
| Preview page | `out/final.html` |
| Frozen run | `lab/bots/TrendRiderBot/repro/2024-eurusd-h1/` |

All are 1080×1920, 1080×1350 or 1920×1080, 24 fps, 56.5 s. The `_sound` files add
the generated score (`videokit/audio.py --film 01`); the others are silent
masters. Every cut ends on the same card:
`github.com/hermogenesII/trading-bot-lab`, the run's result, and "not financial
advice".

Three captions play over the chart run, so the story lands before the result
cards. Measured from the rendered cut, not estimated:

| Video time | Caption |
|---|---|
| 0:16.4 – 0:20.3 | `20 long losses in a row` · `23 JAN → 2 MAY` |
| 0:37.8 – 0:40.3 | `28.6% drawdown` · `€1,050.01 peak → €749.50` |
| 0:40.8 – 0:43.8 | `−€161.15 before costs` · `fees €79.23 on top` |

The windows are fractions of the *chart* period (`videokit/beats.py`), not fixed
seconds, so they move with the run: a re-freeze with a different drawdown or
streak moves the caption, and a run with no streak or no drawdown gets fewer
captions rather than an invented one.
