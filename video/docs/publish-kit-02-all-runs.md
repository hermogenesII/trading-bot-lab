# Publish kit — 7 strategies, 1 coin flip (video #2)

Every number below is read from `video/summaries/all-runs.json` and the nine
frozen run folders it names. If a run is re-frozen, re-render and update this
file from the manifest — do not hand-type.

> **SHELVED — not for publication.** The format was rejected: one episode covers
> one strategy, not a ladder of nine runs. The film, the manifest and every number
> below are still valid and still build (see *Files*); they are kept as the
> evidence behind the decision, not as an upload. Do not post it, and do not fill
> a `published.md` row for it. The cost arithmetic in this kit is reusable in any
> single-strategy film whose run lost before costs.

**Published:** never — see the note above.

---

## The numbers (quote these exactly)

| Metric | Value |
|---|---:|
| Runs in the film | 9 (7 strategies + 1 control, one strategy run twice) |
| Trades | 3,354 |
| Profitable runs | **0 of 9** |
| Runs that lost before any cost | **8 of 9** |
| Total net | −€21,298.52 |
| Total gross before costs | −€8,417.38 |
| Total costs (commission + swap) | **−€12,881.14** |
| Swap share of the bill | 80.8% |
| Cost per trade, range | €0.70 – €19.93 |
| Strategy vs coin flip | −€5,836.21 vs −€5,830.47 |
| Gap over 1,587 trades | **€5.74** |
| Best gross | +€405.50 (EMA pullback, EUR/USD H4, 2025) |
| That run's bill | −€706.09 swap − €92.52 commission |
| That run's net | −€393.11 |

One-line verdict: **the entry rules had no edge over a coin flip; the payoff
shape and the time-based bill did the damage.**

The €21,298 is a sum of nine independent runs, not one account. Say "across nine
runs", never "a return".

---

## Titles

**Primary (YouTube / Facebook / Shorts):**
> I backtested 7 strategies for 10 years. A coin flip did just as well.

**Alternates:**
- 7 strategies, 10 years, 3,354 trades, 0 profitable
- The best of my 7 strategies lost €5,836. A coin flip lost €5,830.
- 10 years of backtests, and the entry rule was worth €5.74

Keep "backtest" in the title. Do not say "debunked" — this is nine
configurations on one broker's data, not a proof about the strategies.

---

## Vertical caption (Reels / TikTok / Shorts)

> Nine backtests. Ten years. 3,354 trades.
>
> Seven strategies and one coin-flip control. Zero profitable.
>
> The best of them lost €5,836. The coin flip lost €5,830.
>
> €5.74 apart.
>
> Demo account. Every run is frozen in the repo.

**If the platform truncates:** `The strategy lost €5,836. The coin flip lost
€5,830.` Use it only after the hook has played.

---

## YouTube description

> Nine backtests over 2015–2025: seven strategies, one random-entry control, and
> 3,354 closed trades on a demo account. None of them made money.
>
> The comparison that matters: a 10-pair Donchian basket lost €5,836.21. The same
> 10 pairs, same exits, same costs, with entries replaced by a seeded coin flip,
> lost €5,830.47. That is €5.74 apart across 1,587 trades.
>
> Eight of the nine runs lost money before a single euro of cost was charged.
> The bill was €12,881.14 — 81% of it swap, charged per day held. Per trade it
> ranged from €0.70 to €19.93, because hold time, not the signal, sets it.
>
> The one exception: an EMA pullback on EUR/USD H4 in 2025 made €405.50 before
> costs. Swap took €706.09 and commission €92.52, leaving −€393.11. One pair, one
> year, 75 trades — an anecdote by the lab's own rule, not a result.
>
> Every run folder, setting and trade is in the repo (pinned comment). This is a
> demo backtest, not live trading and not financial advice. Spotware can revise
> historical data, so a re-run may differ.

---

## Pinned comment

> **The nine runs**
>
> • 20/50 EMA cross — EUR/USD H1, 2024, 114 trades → −€240.38
> • EMA pullback — EUR/USD H4, 2025, 75 trades → −€393.11
> • Donchian breakout — EUR/USD D1, 2025, 9 trades → −€413.82
> • Bollinger reversion — EUR/GBP H4, 2025, 44 trades → −€443.50
> • Session range — EUR/USD H1, 2025, 235 trades → −€2,050.42
> • Bollinger basket — 10 pairs D1, 2015–24, 1,044 trades → −€2,412.56
> • Session range — GBP/USD H1, 2025, 246 trades → −€3,678.05
> • Coin-flip control — 10 pairs D1, 2015–24, 898 trades → −€5,830.47
> • Donchian basket — 10 pairs D1, 2015–24, 689 trades → −€5,836.21
>
> **Costs:** cTrader demo, Spotware M1 bars from server, 0.3 pip spread,
> €30 per million notional, swaps on. Total bill €12,881.14, 81% swap.
>
> **Run folders / code:** https://github.com/hermogenesII/trading-bot-lab
> (see `lab/research/index.md` for every result, including the failures)
>
> **Caveat:** Spotware can revise history between runs. These are frozen runs,
> published with their exact settings. Not financial advice. Demo only.

---

## Hashtags

**Short-form (pick 5–8):**
`#trading #backtest #ctrader #forex #algotrading #tradingbot #demo #quant`

**YouTube (3–5 in description):**
`#trading #backtest #forex #algotrading #ctrader`

Avoid `#makemoney`, `#signals`, `#propfirm`, and anything that implies a live
edge.

---

## Timeline (measured from the render, 24 fps)

| Video time | Card |
|---|---|
| 0:00.0 – 0:02.5 | title — 7 strategies · 1 coin flip · 0 profitable |
| 0:02.5 – 0:08.8 | hook — €5,836 vs €5,830 |
| 0:08.8 – 0:22.8 | ladder — nine rows build; all nine by 0:18.1 |
| 0:22.8 – 0:30.8 | the bill — €12,881, 81% swap |
| 0:30.8 – 0:39.8 | the one exception — +€406 → −€393 |
| 0:39.8 – 0:47.3 | verdict |
| 0:47.3 – 0:52.8 | end card — repo URL |

---

## Posting checklist

- [ ] 9:16 master → Reels, TikTok, Shorts (one aspect ratio per post)
- [ ] Poster frame `out/stills/summary/2_hook.png` (the coin-flip comparison)
- [ ] Pinned comment posted immediately, repo link resolves
- [ ] Description carries the demo-only line and the data-revision caveat
- [ ] Audio is the generated score — no narration, no added track
- [ ] Spot-check one frame: €12,881 · 81% · 8 of 9 · €5.74 · −€393
- [ ] Do not describe €21,298 as a return — it is spend across nine runs
- [ ] URL added to `video/published.md` and the README Watch table

---

## Do not say

- "Fees caused the losses" → 8 of 9 lost before any cost; the bill made it worse.
- "This proves the strategies don't work" → nine configurations, one broker, one
  data source, one decade.
- "The coin flip is a strategy" → it is the negative control.
- Any live-account implication. This is a demo backtest.

---

## Files

| Use | File |
|---|---|
| 9:16 master, scored (upload this) | `out/summary_all_runs_9x16_sound.mp4` |
| 9:16 master, silent (source) | `out/summary_all_runs_9x16.mp4` |
| Stills for review | `out/stills/summary/1_title.png` … `7_end.png` |
| Manifest (which runs, in what order) | `video/summaries/all-runs.json` |
| Renderer | `video/videokit/summary.py` |
| Score | `video/videokit/audio.py --film 02` |
| Frozen runs | the nine folders named in the manifest |

1080×1920, 24 fps, 52.75 s, AAC stereo. The end card carries
`github.com/hermogenesII/trading-bot-lab` and "not financial advice".
