# Channel: identity and art

The films are hosted on a channel that is deliberately not a signal service.
This file records the identity and how the art is made, so a future session does
not re-litigate the name or hand-draw a banner in an image editor.

| | |
|---|---|
| Display name | **Bot Autopsy** |
| Handle | **@bot_autopsy** (youtube.com/@bot_autopsy) |
| Banner line | **TRADING BOTS, DISSECTED** |
| Sub-line | every number has a frozen run |
| About, first line | I backtest trading bots and publish the verdict — wins and losses, with the receipts. |

The display name carries the format; the banner and the About carry the
category. "Trading" does not need to be in the name — YouTube ranks videos, not
channels — but it has to be in the first line a stranger reads.

## The art

```bash
python3 video/tools/brand.py        # -> out/brand/
```

`out/` is gitignored, so the art is a build product like the films: re-run the
script, do not edit a PNG. It draws from `videokit/theme.py`, so the channel and
the videos share one palette (near-black `#0b0f14`, amber `#f59e0b`).

**Upload these three:**

| File | Where |
|---|---|
| `out/brand/upload/2-banner-2560x1440.png` | YouTube banner |
| `out/brand/upload/1-profile-picture-800.png` | YouTube profile picture |
| `out/brand/upload/3-watermark-150.png` | video watermark (150×150, optional) |

`out/brand/upload/` holds those three and nothing else, because the OS file
picker shows every PNG in a folder at once and the other thirty are unmarked
variants of the same art. The numbered names are the field order in Studio.

Everything else in `out/brand/` is the same art at another size, or the crop
YouTube derives on its own:

| File | What it is |
|---|---|
| `*-desktop-2560x423.png` | the strip a desktop browser shows (full width, 423 tall) |
| `*-mobile-1546x423.png` | the safe area a phone shows |
| `*-2048x1152.png`, `*-1280x720.png`, `*-640x360.png` | other platforms' banner sizes |

`out/brand/preview.png` shows the avatar at 48 px and 98 px and both banner
crops side by side — that is the page to judge, not the 2560 px master.
`out/brand/preview.html` does the same in a browser.

The wider check — art, every card of both episodes, and the exact copy — is one
generated page:

```bash
/usr/bin/python3 video/tools/audit_page.py     # -> out/audit.html
```

It renders nothing itself: it collects `out/brand/`, the review stills and the
scored cuts, and reads the words out of
[`upload-sheet-2024.md`](upload-sheet-2024.md), so the page cannot show copy the
uploader is not pasting.

## Why the layout is computed, not eyeballed

YouTube shows one 2560×1440 upload three ways: the whole thing on a TV, a
2560×423 strip through the middle on desktop, and the 1546×423 safe area
(x 507–2053, y 508–931) on a phone. So:

- Everything meaningful lives inside the safe area; outside it there is only a
  faint chart grid and a vignette, which read as texture when cropped.
- The title is fitted to the space left of the mark by measuring it, not set to
  a size that happened to look right once. A title that runs under the mark is
  the one mistake that cannot be fixed after upload.
- The avatar is drawn as a circle and checked at 48 px, the size a comment
  shows. The bot head fills 82 % of the circle for that reason.

## Marks

| Mark | File prefix | Why it exists |
|---|---|---|
| bot head, section cut | `bot-*` | the primary: says "bot", and the diagonal says "examination" |
| candle on a tile | `tile-*` | strongest silhouette, but at 48 px it can read as a plug |
| bare candle | `candle-*` | thinnest; needs the full 98 px to read |
| BA monogram | `monogram-*` | neutral fallback, says nothing on its own |

Banner styles: `lockup` (mark then wordmark, the one to use), `right` (mark
after the type), `type` (no mark — the avatar already sits under the banner).

## Not in the name

No *profits*, *pips*, *signals*, *wealth*, *alerts*, and no "AI" until an ML bot
is actually tested — the films are deterministic rules on historical bars, and
the channel's whole claim is that everything on screen has a frozen run behind
it.
