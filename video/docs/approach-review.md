# Approach review — where the models agreed

Two independent models (Claude Fable 5.2, GPT-6.2 Sol Pro) reviewed
`docs/cross-model-brief.md`. They converged on the same points.

## Consensus challenges (ranked)

1. **The floating HUD over candles is the weakest element.** It occludes the
   price action, red text on red/green candles smears under 4:2:0 chroma and
   platform re-encoding, and because it is rebuilt from the report it can read
   as a doctored overlay.
2. **16:9-first is backwards.** The source frame is 2744x848 (3.24:1), so the
   16:9 master is roughly half black band. Portrait becomes a rescue job.
   Design the strictest format (9:16) first, then re-layout for 16:9 and 4:5.
3. **The fee angle must be precise.** Gross loss before costs is -EUR 161.15;
   commission + swap add -EUR 79.23 (33% of the net loss). Say "lost EUR 161
   before costs, EUR 240 after" — do not imply fees caused the loss.
4. **The result arrives too late for short-form.** A 49s run with the verdict
   at the end loses viewers in the first two seconds. (Tension: the current
   creative rule is "plain raw chart only, no text bands".)
5. **The claim is bigger than the evidence.** One pair, one year, one parameter
   set = "this configuration lost in 2024", not "the strategy is debunked".
6. **Watermark removal is a credibility / terms-of-use risk.**
7. **Variants B (strip) and D (zoom) add work without a platform.**

## Consensus fixes

- Step the balance only at trade closes (implemented). Never interpolate.
- Keep readable text out of the bottom quarter and the right rail.
- Use a dedicated 9:16 render with a narrower rolling chart window; never crop
  the 16:9 master to vertical.
- Fold fees into the final result card.
- Publish a reproducibility pack; say "your broker's result will differ".
- Encode 30fps H.264, high profile, >= 12 Mbps; check 1px wicks after upload.

## Recommended deliverable matrix

| File | Aspect / size | Duration | Platform | Notes |
|---|---|---:|---|---|
| `trendrider_2024_16x9.mp4` | 16:9 · 1920x1080 | 45-50s | YouTube, Facebook, desktop | Chart + stats in the top band |
| `trendrider_2024_9x16.mp4` | 9:16 · 1080x1920 | 25-35s | Shorts, Reels, TikTok | Dedicated render, full year, result-first |
| `trendrider_2024_4x5.mp4` | 4:5 · 1080x1350 | 25-30s | Instagram / Facebook feed | Centre crop of the 9:16 core |
| `thumb_16x9.png`, `cover_9x16.png` | 1280x720, 1080x1920 | — | All | "-22.3%" + chart, no hype |
| `repro_pack.zip` | — | — | Description link | Source, settings, report, data note |

Drop B (strip) and D (zoom). Keep the 16:9 master clean; the finance content
does not benefit from decorative framing variants.

## One thing to change first

Take the HUD off the candles. Either float it in the top black band (keeps the
current look, off the price action) or use an opaque data panel there. This
fixes legibility, occlusion and crop clipping in one move.
