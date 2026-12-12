#!/usr/bin/env python3
"""Channel art for the video channel, drawn from the films' own palette.

    python3 video/tools/brand.py            # -> out/brand/

Why a script instead of an image tool: the banner is mostly type, and type has
to be placed against YouTube's safe area, not against "looks about right". The
safe area is the only rectangle every device shows, so it is computed here and
the mark, name and tagline are laid out inside it; everything outside is
decoration that may be cropped.

What YouTube actually takes and shows:

| Upload | Size | What it becomes |
|---|---|---|
| banner | 2560x1440 | TV shows all of it, desktop shows a 2560x423 strip through the middle, phone shows the 1546x423 safe area |
| avatar | 800x800 | always drawn as a circle; the comment avatar is 48 px, the channel avatar 98 px |

So everything important is inside x 507..2053, y 508..931, and the avatar is
judged at 48 px, not at 800.
"""

import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "video"))

from videokit import theme  # noqa: E402

OUT = os.path.join(REPO, "out", "brand")
AVATARS = os.path.join(OUT, "avatars")
BANNERS = os.path.join(OUT, "banners")
UPLOAD = os.path.join(OUT, "upload")

BG = theme.BG               # (11, 15, 20)
TEXT = theme.TEXT
MUTED = theme.MUTED
ORANGE = theme.ORANGE
FAINT = (22, 29, 39)        # gridline, just above the background

BLACK = os.path.join(theme.FONT_DIR, "Arial Black.ttf")
BANNER_W, BANNER_H = 2560, 1440
SAFE_W, SAFE_H = 1546, 423
SAFE_X = (BANNER_W - SAFE_W) // 2      # 507
SAFE_Y = (BANNER_H - SAFE_H) // 2      # 508

NAME = "BOT AUTOPSY"
TAG = "TRADING BOTS, DISSECTED"
SUB = "every number has a frozen run"

AVATAR_SIZES = (800, 512, 256, 150, 128, 48)
BANNER_SIZES = ((2560, 1440), (2048, 1152), (1280, 720), (640, 360))

# The avatar is judged at 48 px, where only a silhouette survives. Fill is the
# head width as a fraction of the canvas: at 0.72 the rounded corners still sit
# inside the circle YouTube masks, at 0.78 they clip.
VARIANTS = {
    "tile": lambda: candle_tile(800),
    "candle": lambda: candle_mark(800),
    "bot": lambda: bot_mark(800, fill=0.82),
    "monogram": lambda: monogram(800),
}


# ------------------------------------------------------------------ helpers

def font(path, size):
    return ImageFont.truetype(path, size)


def tracked(draw, xy, text, fnt, fill, tracking=0):
    """Draw text with letter tracking. PIL has no tracking, and a spaced
    all-caps line is most of what makes a banner read as a title rather than
    a sentence."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + tracking


def tracked_width(draw, text, fnt, tracking=0):
    return sum(draw.textlength(c, font=fnt) + tracking for c in text) - tracking


def fit(draw, text, path, max_size, max_width, tracking=0, floor=24):
    """Largest font size at which `text` still fits `max_width`.

    A banner is type: it has to fit the safe area of every crop, and a title
    that runs under the mark is the one failure that cannot be fixed after
    upload. Integer sizes, so the result is reproducible.
    """
    size = max_size
    while size > floor:
        fnt = font(path, size)
        if tracked_width(draw, text, fnt, tracking) <= max_width:
            return fnt
        size -= 2
    return font(path, floor)


# -------------------------------------------------------------------- marks

def bot_mark(size, accent=ORANGE, ink=BG, cut=True, fill=0.60):
    """A bot head with a section cut through it.

    Filled, not outlined: at 48 px an outline turns to mush, a solid amber
    silhouette with two dark eyes survives. The diagonal dashed line is the
    autopsy - the only detail that still reads when the circle is small.
    """
    img = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(img)

    head_w = size * fill
    head_h = head_w * 0.85
    x0 = (size - head_w) / 2
    y0 = (size - head_h) / 2 - 10 * (size / 800.0)
    r = 86 * (size / 800.0)
    d.rounded_rectangle((x0, y0, x0 + head_w, y0 + head_h), radius=r, fill=accent)

    eye = 58 * (size / 800.0) / 0.5875 * fill
    eye_y = y0 + head_h * 0.30
    for cx in (x0 + head_w * 0.32, x0 + head_w * 0.68):
        d.rounded_rectangle((cx - eye / 2, eye_y, cx + eye / 2, eye_y + eye * 1.15),
                            radius=12 * (size / 800.0), fill=ink)

    if cut:
        # The section line is clipped to the head. Unclipped it leaves a
        # dotted tail floating in the background, which reads as a rendering
        # bug rather than as a cut.
        head_mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(head_mask).rounded_rectangle(
            (x0, y0, x0 + head_w, y0 + head_h), radius=r, fill=255)

        line_mask = Image.new("L", (size, size), 0)
        ld = ImageDraw.Draw(line_mask)
        xa, ya = x0 - 40 * (size / 800.0), y0 + head_h
        xb, yb = x0 + head_w + 40 * (size / 800.0), y0
        dash, gap = 26 * (size / 800.0), 16 * (size / 800.0)
        total = ((xb - xa) ** 2 + (yb - ya) ** 2) ** 0.5
        ux, uy = (xb - xa) / total, (yb - ya) / total
        t = 0.0
        while t < total:
            e = min(t + dash, total)
            ld.line((xa + ux * t, ya + uy * t, xa + ux * e, ya + uy * e),
                    fill=255, width=int(16 * (size / 800.0)))
            t = e + gap

        img.paste(Image.new("RGB", (size, size), ink), (0, 0),
                  ImageChops.multiply(head_mask, line_mask))

    return img


def monogram(size):
    """Fallback mark: BA on the palette, with the rule under it."""
    img = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(img)
    f = font(BLACK, int(size * 0.36))
    text = "BA"
    w = d.textlength(text, font=f)
    d.text(((size - w) / 2, size * 0.28), text, font=f, fill=ORANGE)
    d.rectangle((size * 0.30, size * 0.72, size * 0.70, size * 0.72 + size * 0.028),
                fill=TEXT)
    return img


def candle_mark(size):
    """One candle, sliced corner to corner.

    The other two marks say "bot" or say the initials; this one says the
    subject at 48 px - a bar on a chart, with the diagonal making it an
    examination rather than a logo for a broker.
    """
    img = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(img)
    s = size / 800.0
    cx = size / 2
    wick = int(34 * s)
    d.line((cx, size * 0.10, cx, size * 0.28), fill=ORANGE, width=wick)
    d.line((cx, size * 0.72, cx, size * 0.90), fill=ORANGE, width=wick)
    d.rectangle((cx - 118 * s, size * 0.28, cx + 118 * s, size * 0.72), fill=ORANGE)
    d.line((size * 0.20, size * 0.80, size * 0.80, size * 0.20), fill=BG,
           width=wick)
    return img


def candle_tile(size):
    """The candle on an amber tile: an app icon, not a line drawing.

    A bare candle is tall and thin, so in a lockup next to a 136 px wordmark it
    carries no weight, and at 48 px its wick is a hairline. Reversed out of the
    accent, the same shape becomes a solid block that reads at any size.
    """
    img = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(img)
    s = size / 800.0
    d.rounded_rectangle((30 * s, 30 * s, size - 30 * s, size - 30 * s),
                        radius=int(150 * s), fill=ORANGE)
    cx = size / 2
    wick = int(34 * s)
    d.line((cx, size * 0.20, cx, size * 0.36), fill=BG, width=wick)
    d.line((cx, size * 0.64, cx, size * 0.80), fill=BG, width=wick)
    d.rectangle((cx - 108 * s, size * 0.36, cx + 108 * s, size * 0.64), fill=BG)
    d.line((size * 0.24, size * 0.76, size * 0.76, size * 0.24), fill=ORANGE,
           width=wick)
    return img


# ------------------------------------------------------------------- banner

def banner(mark=None, style="lockup"):
    """One upload, three arrangements.

    "lockup" puts the mark before the wordmark like a logo, "right" puts it
    after the type, "type" drops it - the avatar under the banner already
    carries the mark, and repeating it can look like two brands fighting for
    the same 1546 px.
    """
    img = Image.new("RGB", (BANNER_W, BANNER_H), BG)
    d = ImageDraw.Draw(img)

    # Decoration outside the safe area: a chart grid, faint enough that a crop
    # through it looks deliberate on a TV and invisible on a phone. No bright
    # element out here - the desktop crop is the full 2560 wide, so anything
    # loud at the edge reads as a glitch rather than as design.
    for y in range(BANNER_H // 12, BANNER_H, BANNER_H // 12):
        d.line((0, y, BANNER_W, y), fill=FAINT, width=2)
    for x in range(BANNER_W // 16, BANNER_W, BANNER_W // 16):
        d.line((x, 0, x, BANNER_H), fill=FAINT, width=2)

    # A vignette, so the edges of the TV crop fall away instead of stopping.
    v = Image.new("L", (BANNER_W, BANNER_H), 0)
    vd = ImageDraw.Draw(v)
    for i in range(60):
        t = i / 59.0
        box = (int(-BANNER_W * 0.25 * (1 - t)), int(-BANNER_H * 0.25 * (1 - t)),
               int(BANNER_W * (1 + 0.25 * (1 - t))),
               int(BANNER_H * (1 + 0.25 * (1 - t))))
        vd.ellipse(box, fill=int(26 * t))
    img = Image.composite(Image.new("RGB", (BANNER_W, BANNER_H), BG), img, v)
    d = ImageDraw.Draw(img)

    pad = 46
    pad_right = 40
    mark_size = 300 if style == "right" else 240
    gap = 60 if style == "right" else 42

    # Type first, placement after: the block is only as wide as its widest
    # line, and centring it on the canvas is what makes the lockup look
    # designed rather than pushed to one side.
    if style == "lockup":
        avail = SAFE_W - (pad + 20) * 2 - mark_size - gap
    elif style == "type":
        avail = SAFE_W - pad * 2
    else:
        avail = SAFE_W - pad - mark_size - pad_right - gap

    title_font = fit(d, NAME, BLACK, 180, avail, tracking=2)
    title_h = title_font.getbbox(NAME)[3]
    tag_font = fit(d, TAG, BLACK, 58, avail * 0.94, tracking=7)
    sub_font = font(theme.F_BOLD, 40)

    text_w = int(max(d.textlength(NAME, font=title_font),
                     tracked_width(d, TAG, tag_font, 7),
                     d.textlength(SUB, font=sub_font)))

    if style == "lockup":
        block_w = mark_size + gap + text_w
        left = SAFE_X + (SAFE_W - block_w) // 2 + mark_size + gap
    elif style == "type":
        left = SAFE_X + (SAFE_W - text_w) // 2
    else:
        left = SAFE_X + pad

    # Centre on the ink, not on the font boxes: `size` is line height, and
    # centring on it pushes the last line into the bottom edge of the crop.
    block_h = (title_h + 30 + 8 + 30 + tag_font.getbbox(TAG)[3] + 28
               + sub_font.getbbox(SUB)[3])
    top = SAFE_Y + (SAFE_H - block_h) // 2
    mid = SAFE_Y + SAFE_H // 2

    d.text((left, top), NAME, font=title_font, fill=TEXT)

    rule_y = top + title_h + 30
    d.rectangle((left, rule_y, left + 108, rule_y + 8), fill=ORANGE)

    tag_y = rule_y + 30
    tracked(d, (left, tag_y), TAG, tag_font, ORANGE, tracking=7)

    d.text((left, tag_y + tag_font.size + 28), SUB, font=sub_font, fill=MUTED)

    if style != "type":
        mark_x = (left - gap - mark_size if style == "lockup"
                  else SAFE_X + SAFE_W - mark_size - pad_right)
        mv = mark if mark is not None else bot_mark(mark_size, fill=0.62)
        img.paste(mv.resize((mark_size, mark_size), Image.LANCZOS),
                  (mark_x, mid - mark_size // 2))

    return img


def crops(master):
    """The two crops worth exporting: what a desktop and a phone show."""
    return {
        "desktop": master.crop((0, SAFE_Y, BANNER_W, SAFE_Y + SAFE_H)),
        "mobile": master.crop((SAFE_X, SAFE_Y, SAFE_X + SAFE_W, SAFE_Y + SAFE_H)),
    }


def circle(img, size=800, ring=True):
    """What YouTube shows: a circle, with a hairline so a dark mark does not
    dissolve into a dark page."""
    out = Image.new("RGB", (size, size), BG)
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    out.paste(img.resize((size, size), Image.LANCZOS), (0, 0), mask)
    if ring:
        d = ImageDraw.Draw(out)
        d.ellipse((1, 1, size - 2, size - 2), outline=(38, 46, 58), width=3)
    return out


# ------------------------------------------------------------------ exports

def export_avatars(marks):
    os.makedirs(AVATARS, exist_ok=True)
    for name, img in marks.items():
        for px in AVATAR_SIZES:
            img.resize((px, px), Image.LANCZOS).save(
                os.path.join(AVATARS, f"{name}-{px}.png"))
            circle(img, px).save(os.path.join(AVATARS, f"{name}-{px}-round.png"))


def export_banners(masters):
    os.makedirs(BANNERS, exist_ok=True)
    for tag, master in masters.items():
        for w, h in BANNER_SIZES:
            master.resize((w, h), Image.LANCZOS).save(
                os.path.join(BANNERS, f"{tag}-{w}x{h}.png"))
        c = crops(master)
        c["desktop"].save(os.path.join(BANNERS, f"{tag}-desktop-2560x423.png"))
        c["mobile"].save(os.path.join(BANNERS, f"{tag}-mobile-1546x423.png"))


def export_upload_bundle(marks, primary):
    """The three files a person actually uploads, in a folder of their own.

    The OS file picker cannot be searched by intent: thirty banner variants look
    alike at that size, and the one that belongs in the banner field does not
    announce itself. This folder holds nothing else, and the names say which
    field each file goes in.
    """
    os.makedirs(UPLOAD, exist_ok=True)
    marks["bot"].resize((800, 800), Image.LANCZOS).save(
        os.path.join(UPLOAD, "1-profile-picture-800.png"))
    primary.save(os.path.join(UPLOAD, "2-banner-2560x1440.png"))
    marks["bot"].resize((150, 150), Image.LANCZOS).save(
        os.path.join(UPLOAD, "3-watermark-150.png"))


def contact_sheet(marks, primary_banner):
    """The art at the sizes it is actually seen, not at 800 px."""
    avatars = list(marks.items())
    sheet = Image.new("RGB", (1640, 700), BG)
    d = ImageDraw.Draw(sheet)
    label = font(theme.F_BOLD, 22)
    small = (90, 100, 114)
    for i, (name, img) in enumerate(avatars):
        x = 40 + i * 400
        d.text((x, 34), name, font=label, fill=MUTED)
        cx = x
        for px in (48, 98):
            sheet.paste(circle(img, px), (cx, 78))
            d.text((cx, 200), f"{px} px", font=label, fill=small)
            cx += px + 40

    d.text((40, 300), "banner: mobile crop (what a phone shows), 760 px wide",
           font=label, fill=MUTED)
    mob = crops(primary_banner)["mobile"].resize((760, 208), Image.LANCZOS)
    sheet.paste(mob, (40, 336))

    d.text((860, 300), "banner: desktop crop, 740 px wide", font=label, fill=MUTED)
    desk = crops(primary_banner)["desktop"].resize((740, 122), Image.LANCZOS)
    sheet.paste(desk, (860, 336))
    sheet.save(os.path.join(OUT, "preview.png"))


def preview_html(marks, banners):
    """A page to open, so the composition can be judged without uploading."""
    rows = []
    for tag, m in banners.items():
        rows.append(
            f'<h3>{tag}</h3>'
            f'<img class="wide" src="banners/{tag}-desktop-2560x423.png">'
            f'<img class="phone" src="banners/{tag}-mobile-1546x423.png">')
    avs = "".join(
        f'<figure><img class="av" src="avatars/{name}-256-round.png">'
        f'<figcaption>{name}</figcaption></figure>' for name in marks)
    html = f"""<!doctype html>
<meta charset="utf-8">
<title>channel art</title>
<style>
  body {{ background: #0b0f14; color: #e5e7eb; font: 15px/1.5 -apple-system, Arial, sans-serif;
         margin: 0; padding: 32px 40px 80px; }}
  h1 {{ font-size: 20px; letter-spacing: .14em; text-transform: uppercase; color: #f59e0b; }}
  h3 {{ font-size: 12px; letter-spacing: .12em; text-transform: uppercase; color: #949eac;
        margin: 34px 0 10px; }}
  img {{ display: block; border: 1px solid #232c39; border-radius: 6px; }}
  .wide {{ width: 100%; max-width: 1200px; }}
  .phone {{ width: 480px; margin-top: 12px; }}
  .av {{ width: 96px; border-radius: 50%; }}
  .row {{ display: flex; gap: 36px; align-items: flex-end; }}
  figcaption {{ color: #949eac; font-size: 12px; margin-top: 6px; text-align: center; }}
</style>
<h1>Bot Autopsy &mdash; channel art</h1>
<p>The wide strip is the desktop crop; the smaller one is exactly what a phone
shows. If the type is legible in the small one, the upload is safe.</p>
<div class="row">{avs}</div>
{''.join(rows)}
"""
    with open(os.path.join(OUT, "preview.html"), "w") as f:
        f.write(html)


def readme():
    text = """# Channel art

Generated by `video/tools/brand.py` — re-run it instead of editing a PNG.

## Upload these

Everything in `upload/` is there for one field in YouTube Studio and nothing
else, so the file picker has nothing to choose between:

| File | Field |
|---|---|
| `upload/1-profile-picture-800.png` | Customisation → Picture |
| `upload/2-banner-2560x1440.png` | Customisation → Banner image |
| `upload/3-watermark-150.png` | Customisation → Video watermark (optional) |

| File | Where | Size |
|---|---|---|
| `banners/banner-bot-lockup-2560x1440.png` | YouTube banner | 2560x1440 |
| `avatars/bot-800.png` | YouTube profile picture | 800x800 |

Everything else in `banners/` and `avatars/` is the same art at another size,
for a platform that asks for one, plus the crops YouTube derives itself:

| File | What it is |
|---|---|
| `*-desktop-2560x423.png` | the strip a desktop browser shows (full width, 423 tall) |
| `*-mobile-1546x423.png` | the safe area a phone shows — the only rectangle every device keeps |
| `*-2048x1152.png` … | the master at the sizes Facebook, X and LinkedIn ask for |

## Alternates

| Mark | Why |
|---|---|
| `candle` | a bar on a chart, sliced — says "trading" and "examination" at 48 px |
| `bot` | a bot head with the section cut, says "bot" but reads as a device at 48 px |
| `monogram` | BA + rule, neutral, says nothing on its own |

Banner styles: `lockup` (mark then wordmark), `right` (mark after), `type`
(no mark — the avatar already carries it).

## Rules the layout keeps

- Nothing important outside x 507..2053, y 508..931. The desktop crop is the
  full 2560 wide, so the outer area is only grid and vignette.
- The title is fitted to the space left of the mark, not set to a fixed size:
  a title that runs under the mark cannot be fixed after upload.
- The avatar is drawn as a circle and checked at 48 px, because that is the size
  a comment shows.
"""
    with open(os.path.join(OUT, "README.md"), "w") as f:
        f.write(text)


# --------------------------------------------------------------------- main

def main():
    os.makedirs(OUT, exist_ok=True)

    marks = {name: make() for name, make in VARIANTS.items()}
    export_avatars(marks)

    masters = {
        "banner-bot-lockup": banner(marks["bot"], "lockup"),
        "banner-tile-lockup": banner(marks["tile"], "lockup"),
        "banner-candle-lockup": banner(marks["candle"], "lockup"),
        "banner-candle-right": banner(marks["candle"], "right"),
        "banner-type": banner(None, "type"),
    }
    export_banners(masters)

    primary = masters["banner-bot-lockup"]
    primary.save(os.path.join(OUT, "banner-2560x1440.png"))
    marks["bot"].save(os.path.join(OUT, "avatar-800.png"))

    export_upload_bundle(marks, primary)
    contact_sheet(marks, primary)
    preview_html(marks, masters)
    readme()

    print(OUT)


if __name__ == "__main__":
    main()
