# Cross-model review brief — TrendRider video packaging

You are reviewing a short-video production pipeline for a trading-bot channel.
Be direct. Challenge assumptions. Do not just agree.

## What we are making
- A demo-only cTrader cBot ("TrendRiderBot", EURUSD H1) backtested over 2024.
- Purpose: a YouTube / Facebook / Instagram video that tests a "hyped" strategy
  and shows the real result with reproducible settings.
- Tone: debunk / realistic, not hype. Plain raw chart, no intro, no rules card.
- Result of this run (re-captured 2026-12-06): EUR 1,000 start, net
  **-EUR 240.38 (-24.04%)**, 114 trades, 34W / 80L, profit factor 0.67.
  Commission + swap = -EUR 79.23 (33% of the loss). Longs lost -EUR 296.02,
  shorts made +EUR 55.64. Fees are the closing angle.

## Current pipeline
1. cTrader visual-mode backtest captures PNG frames via Chart.TakeChartshot().
2. Frames are 2744x848, 1040 of them, one per 6 bars.
3. Watermark removed by exact-colour threshold.
4. ffmpeg assembles the MP4 and appends a cost card.
5. The bot's own on-chart HUD could not be captured (TakeChartshot skips
   static-text overlays), so we rebuild balance/P&L from the report's equity
   curve and composite it as a floating overlay at the top-centre of the chart.
   It updates every frame: balance, P&L, trade count, date. 52pt bold, red when
   below EUR 1,000, thin dark outline for legibility, no background box.

## Current deliverables
- 16:9 master: 1920x1080, 49.3s, HUD floating over candles.
- Variants: A (16:9), B (1920x570 strip), D (zoomed 1.17x).
- Vertical sample: 1080x1920, 10s, different layout (big equity below chart).
- Cost card appended at the end.

## The problem we are solving
How should a landscape chart video be presented on phones?
Measured facts from our frames:
- 16:9 letterboxed in a 390x844 phone: chart is a 219px strip, HUD text ~10px.
- 16:9 on landscape phone (844x390): HUD ~23px, readable.
- 4:5 crop (390x488 card): HUD still inside the crop.
- 9:16 cover/crop: only ~26% of frame width survives; the 720px-wide HUD gets
  clipped on the left (the "BALANCE" label and part of the euro figure).
- A dedicated vertical render (narrower chart window, ~5 weeks instead of
  5 months) keeps the chart readable and uses the space above/below.

## Platform research (condensed)
- Reels / TikTok / Shorts require a true 1080x1920 file; a 1920x1080 upload is
  treated as landscape / long-form.
- Black bars read as "uploaded from desktop"; blurred-fill or crop-to-fill is
  the norm.
- Fit-with-blurred-background preserves the whole frame but the picture fills
  only ~32% of screen height.
- Crop-to-fill is best when the subject is centred and edges are expendable.
- Safe zones: keep readable text out of the bottom ~quarter and away from the
  right edge (platform buttons/captions).
- For charts, screen recordings, and anything with text at the edges, blur-fit
  is usually recommended over crop, because cropping removes information.

## Our current lean (challenge it)
- 16:9 master for YouTube / Facebook / desktop.
- 4:5 crop for Instagram feed.
- Dedicated vertical 1080x1920 render for Reels / TikTok / Shorts (not a crop).
- Keep the floating HUD but make a narrower variant that survives 9:16 crop.

## Questions for you
1. Is the floating balance/P&L over candles the right choice, or does it hurt
   credibility / readability? Should it be burned in at all, or shown as a
   bottom-third graphic only at key moments?
2. For a finance/chart video, is blur-fill actually good, or does it make the
   chart too small to read? Is crop-to-fill of a narrower chart window better?
3. Should we go vertical-first (design at 1080x1920) and letterbox for YouTube,
   instead of 16:9-first and adapt?
4. What exact deliverable set should we "give back" — which files, aspect
   ratios, durations, and platform mapping? Be concrete.
5. What are the biggest risks in this approach that we are not seeing? Include
   credibility, platform compression, safe zones, and reproducibility claims.
6. Anything we should cut entirely to keep the video short and honest?

## Output format
Return:
- **Challenges** — where our approach is weak, ranked.
- **Recommendations** — specific, actionable, with target dimensions/durations.
- **Deliverable matrix** — file name, aspect, duration, platform, notes.
- **One thing to change first.**
Keep it under ~600 words. No fluff.
