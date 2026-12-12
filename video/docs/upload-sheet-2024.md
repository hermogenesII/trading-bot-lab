# Upload sheet — Episode 01, TrendRider 2024

The click-by-click for a human doing the upload by hand. Every string below is
copy-paste ready; every number comes from
`lab/bots/TrendRiderBot/repro/2024-eurusd-h1/`, and the long-form source is
[`publish-kit-2024.md`](publish-kit-2024.md). If the run is re-frozen, the kit
changes first and this sheet follows — never the other way round.

Target: **Private draft**, so nothing goes public until a posting time is chosen.

---

## 0. Files (absolute paths)

| Use | Path |
|---|---|
| Profile picture | `~/Desktop/personal/trading-bot-lab/out/brand/avatars/bot-800.png` |
| Banner | `~/Desktop/personal/trading-bot-lab/out/brand/banners/banner-bot-lockup-2560x1440.png` |
| Video (9:16, scored) | `~/Desktop/personal/trading-bot-lab/out/trendrider_2024_9x16_cut_sound.mp4` |

In any file dialog: **⌘⇧G**, paste the path, Enter.

---

## 1. Branding — studio.youtube.com → Customisation → Branding

1. **Picture** → upload `bot-800.png`. 800×800, 6.8 KB, mark fills 82 % so it
   still reads at 48 px.
2. **Banner image** → upload `banner-bot-lockup-2560x1440.png`. Everything
   meaningful sits inside the 1546×423 phone safe area; the rest is grid texture.
3. **Publish** (top right). Nothing changes on the public page until this is hit.

## 2. Basic info — same Customisation page → Basic info

Handle and display name are already `@bot_autopsy` / **Bot Autopsy**.

**Description:**

```
I backtest trading bots and publish the verdict — wins and losses, with the receipts.

Every film is one strategy, one instrument, one year of recorded data. The settings are on screen and in the description, and the frozen run behind every number is in the repo — you can re-run it and get the same trade list back.

Nothing here is a signal service, a course, or financial advice. These are historical runs on recorded bars, not live results.

Code, frozen runs and the video renderer: https://github.com/hermogenesII/trading-bot-lab
```

Links: add `https://github.com/hermogenesII/trading-bot-lab` (label: *Frozen runs & code*).
Contact email: optional; a burner address is fine, it is not shown publicly.

## 3. Upload — studio.youtube.com → Create → Upload videos

Drag `trendrider_2024_9x16_cut_sound.mp4` (9.0 MB, 1080×1920, 56.5 s).

**Title:**

```
20/50 EMA Cross: I tested it for a full year (114 trades, 2024)
```

**Description** (paste as one block — it opens on what was tested, and the
"not live trading" line sits before the caveat):

```
A 20/50 EMA cross on EUR/USD H1, backtested on a €1,000 starting balance over the full 2024 calendar year.

Entry: EMA(20) crosses EMA(50) on the last closed bar. Stop: ATR(14) × 1.5. Target: 2:1 reward:risk. Risk: 1% of equity per trade. Max daily loss: 3%.

Result: 114 trades, 34 wins, 80 losses, 29.8% win rate, profit factor 0.67, net −€240.38 (−24.0%), max drawdown −28.6%. Three of twelve months were green. The long side lost €296.02 across 56 trades; the short side made €55.64 across 58.

The strategy lost €161.15 before costs. Commission and swap added €79.23 — 33% of the final loss. So costs made a losing strategy worse; they were not the cause.

Settings, data source and the full run folder are in the pinned comment.

This is a historical backtest, not live trading and not financial advice. Spotware can revise historical M1 data, so a re-run may differ by a few euros. The result is one pinned run, not a promise about any other year, pair or market.

https://github.com/hermogenesII/trading-bot-lab

#trading #backtest #forex #eurusd #ctrader
```

**Tags** (Show more → Tags, comma-separated):

```
backtest, trading bot, 20/50 ema, ema crossover, eurusd, ctrader, algorithmic trading, historical data, forex backtest, trading strategy test
```

**Thumbnail:** vertical Shorts use the frame, not a thumbnail — skip.
If YouTube shows the Shorts/regular toggle, leave it as a Short.

## 4. Audience and visibility

| Setting | Value |
|---|---|
| Audience | **No, it's not made for kids** |
| Age restriction | No |
| Altered content | No (programmatically drawn, not realistic synthetic media) |
| Category | Education |
| Language | English (US) |
| Comments | On, sort by top |
| Visibility | **Private** |
| Playlist | optional: `Backtests` |

Save. YouTube mangles nothing at this stage; the draft can sit Private for weeks.

## 5. Pinned comment (post it as soon as the video exists)

```
Settings and how to reproduce

• Platform: cTrader (Spotware)
• Instrument: EUR/USD, H1
• Period: 1 Jan – 31 Dec 2024
• Entry: EMA(20) crosses EMA(50) on the last closed bar
• Stop: ATR(14) × 1.5
• Target: 2:1 reward:risk
• Risk: 1% of equity per trade
• Max daily loss: 3%
• Max spread: 2.0 pips
• Costs: 0.3 pip fixed spread · €30 per million notional · swaps on
• Data: Spotware M1 bars from server (not custom data)
• Starting balance: €1,000

Result: 114 trades · 34W / 80L · 29.8% win rate · PF 0.67 · net −€240.38 (−24.0%) · max DD −28.6% · 3/12 green months.

Run folder / code: https://github.com/hermogenesII/trading-bot-lab

Caveat: Spotware can revise M1 history between runs. Identical-config runs of this bot have differed by up to €17. This is one frozen run, published with its exact data and settings. It is not a guarantee, and it is not financial advice.
```

Then ⋮ on your own comment → **Pin**.

## 6. Hand back

Send the private or public URL. It gets recorded in
[`../published.md`](../published.md) and the README Watch table in one commit —
the repo never holds the video, only the link.

---

## Sanity check before saving

- 114 trades, 29.8 %, PF 0.67, net −€240.38, −24.0 % — all five appear on screen.
- The description says "not live trading" and carries the data-revision caveat.
- The data-revision caveat is present, not paraphrased away.
- Nothing claims the strategy is dead, and nothing implies live money.
