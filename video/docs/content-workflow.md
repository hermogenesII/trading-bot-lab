# Recording year-by-year backtests for content

> **Superseded.** This describes the pipeline before `videokit/` and the
> scripts it calls were retired. Kept as history; `docs/video-template.md` is the
> current contract.

Goal: turn a cTrader backtest into a short, watchable video — one strategy, one
calendar year, animated chart, honest verdict.

---

## 1. The format

Each video = **one strategy**, **one year**, one clear verdict.

```
Hook (10s)      "This '95% win rate' scalper is everywhere. Let's test 2024."
Rules (30s)     What the strategy actually does.
Run (2-5 min)   Animated backtest of Jan 1 → Dec 31.
Results (30s)   Net profit, max drawdown, trade count, win rate.
Verdict (30s)   Does it survive? Would you trade it?
```

Keep it honest: show drawdown, not just profit. That is what makes the channel
credible instead of another "1,800,000% ROI" channel.

---

## 2. cTrader setup for a clean recording

1. **Algo → cBots →** select the strategy bot.
2. Open the **Backtesting** tab.
3. **Symbol + timeframe.** For "day by day" feel:
   - `H1` = detailed, many bars per day
   - `D1` = one candle per day (best for a year-long overview)
4. **Date range = one calendar year**, e.g. `01/01/2024 → 31/12/2024`.
   - cTrader shows dates as **DD/MM/YYYY**.
5. **Visual Mode = ON.** This is what animates the chart.
6. **Speed.** Start around `10x–50x`, watch 10 seconds, adjust.
   - Too slow = boring; too fast = unreadable.
   - You can also record slower and speed it up in editing.
7. **Clean the frame.** Collapse panels you don't want on camera:
   - Left Algo panel (optional)
   - Right info panel
   - Bottom Parameters (keep Equity / Trade statistics if you want them visible)
8. Leave **Equity** and **Trade statistics** tabs open if the video will show them.

> The large cTrader logo may appear on the chart during visual backtests. Crop it
> in the recording frame, or design your overlay/branding around it.

---

## 3. Recording on macOS

Pick one:

| Tool | Best for | How |
|---|---|---|
| **Built-in** | quickest | `Cmd+Shift+5` → *Record Selected Portion* → drag over the cTrader chart → Record |
| **QuickTime** | simple full window | QuickTime Player → File → New Screen Recording |
| **OBS Studio** (free) | real content | Scenes, webcam overlay, mic, better bitrate/quality |

Tips:
- Record at **1080p or higher**, 30–60 fps.
- Do a **10-second test clip** first and check the text is readable.
- Record the **chart area only** if you'll add your own intro/outro.
- Keep the cursor out of frame or move it deliberately.

---

## 4. Editing

- **iMovie** (free, Mac) or **DaVinci Resolve** (free, more control).
- Speed up dead/flat sections; cut loading screens.
- Add: title card, strategy rules on screen, result numbers, disclaimer.
- Background music at low volume; captions for mobile viewers.
- End with the verdict + "not financial advice" disclaimer.

---

## 4b. Frame capture → clean clip (no screen recording)

`Chart.TakeChartshot()` in Content Mode writes one PNG per captured bar, so the
clip is frame-accurate instead of a laggy screen grab.

```bash
python3 tools/remove_watermark.py      # strip the cTrader logo from every frame
bash tools/build_plain.sh              # raw chart + closing card -> MP4
```

`remove_watermark.py` relies on one property of the platform: the watermark is
drawn **behind** the chart, so it only ever shows through empty background.
Every logo pixel lands in the narrow band `R≈47, G≤10, B≤10`, while grid lines
are grey and candles/EMAs/text are bright. Zeroing that band removes the logo
exactly, with no blurring and no change to any real chart pixel.

---

## 5. Making the chart explain itself (important)

A raw backtest is hard to follow. For good videos the bot should **draw on the chart**:

- EMA / indicator lines
- **Entry arrows** (buy/sell)
- **Stop-loss and take-profit** levels
- Optional: mark wins/losses in green/red

The current `TrendRiderBot` does **not** draw anything — it only trades. A
"content mode" version can add `Chart.DrawTrendLine`, `Chart.DrawIcon`, etc.
Ask and this can be added.

---

## 6. Testing "hyped" strategies honestly

Many viral strategies are vague or untestable. Before recording, write down:

1. **Exact entry rule** (what triggers a trade?)
2. **Exact exit rule** (stop, target, trailing?)
3. **Position sizing** (fixed lot? % risk?)
4. **Filters** (session, spread, news?)

If the creator never states these, the "strategy" cannot be tested faithfully.
Say so on camera — that is itself good content.

Also:
- Replicate the **rules**, not the **results**.
- Use the **same risk model** across strategies so comparisons are fair.
- Test **more than one year** before declaring a winner.

---

## 7. Repeatable checklist per video

- [ ] Strategy rules written down (entry, exit, sizing, filters)
- [ ] Coded as a cBot, builds cleanly
- [ ] Backtest year set (Jan 1 → Dec 31)
- [ ] Visual Mode ON, speed tuned
- [ ] Panels cleaned, test clip recorded
- [ ] Full run recorded
- [ ] Results captured (profit, drawdown, trades, win rate)
- [ ] Edited: intro, rules, run, results, verdict, disclaimer
- [ ] Uploaded + title/description with the year and symbol

---

## 8. Honesty rules for the channel

- Backtest ≠ live. Say it every video.
- Demo fills are optimistic; live has spread, slippage, gaps.
- Never hide drawdown or losing years.
- Don't cherry-pick the one year that worked.
- "Past performance does not guarantee future results."

That positioning is what separates a trustworthy channel from a hype channel.
