#!/usr/bin/env python3
"""
Compares three HUD placements for the 16:9 master, same frame:

  A. Floating over candles (current)
  B. Floating in the top black band (no panel, off the candles)
  C. Opaque data panel in the top band (the reviewers' pick)

Output: ~/TrendRiderCaptures/cards/hud_placement_compare.png
"""

import os

from PIL import Image, ImageDraw, ImageFont

CLEAN = os.path.expanduser("~/TrendRiderCaptures_clean")
OVER = os.path.expanduser("~/TrendRiderCaptures/overlay")
OUT_DIR = os.path.expanduser("~/TrendRiderCaptures/cards")

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")

TEXT = (229, 231, 235)
MUTED = (148, 158, 172)
RED = (239, 68, 68)
GREEN = (34, 197, 94)
ORANGE = (245, 158, 11)

W, H = 1920, 1080
IDX = 390
eq, pnl, done, date = 819.49, -180.51, 46, "17 May 2024"


def font(p, s):
    return ImageFont.truetype(p, s)


def base_frame():
    native = Image.open(os.path.join(CLEAN, f"frame_{IDX:06d}.png")).convert("RGB")
    img = native.crop((0, 0, native.width, native.height - 32))
    img = img.resize((W, round(W * img.height / img.width)), Image.LANCZOS)
    out = Image.new("RGB", (W, H), (11, 15, 20))
    out.paste(img, (0, (H - img.height) // 2))
    return out


def stats_layer(img, y, panel):
    d = ImageDraw.Draw(img, "RGBA")
    x = (W - 720) // 2
    shadow = (0, 0, 0, 210)
    if panel:
        d.rounded_rectangle((x, y, x + 720, y + 124), 18,
                            fill=(13, 18, 26, 232), outline=(45, 55, 70, 255), width=2)

    def txt(xy, s, f, fill, stroke=0):
        d.text(xy, s, font=f, fill=fill,
               stroke_width=stroke, stroke_fill=shadow if stroke else None)

    txt((x + 26, y + 14), "BALANCE", font(F_BOLD, 18), MUTED, 3)
    txt((x + 22, y + 34), f"\u20ac{eq:,.2f}", font(F_BOLD, 52), RED, 4)
    txt((x + 388, y + 14), "P&L", font(F_BOLD, 18), MUTED, 3)
    txt((x + 386, y + 34), f"\u2212\u20ac{abs(pnl):,.2f}", font(F_BOLD, 52), RED, 4)
    txt((x + 388, y + 100), f"{done} trades  \u00b7  {date}", font(F_REG, 19), MUTED, 2)
    return img


def main():
    charts = []
    for label, y, panel, note in [
        ("A  \u00b7  floating over candles (current)", 272, False,
         "what we have now \u00b7 sits on price action"),
        ("B  \u00b7  floating in the top band", 60, False,
         "same look, no background \u00b7 off the candles"),
        ("C  \u00b7  opaque panel in the top band", 60, True,
         "reviewers' pick \u00b7 most readable, least 'floating'"),
    ]:
        img = stats_layer(base_frame(), y, panel)
        charts.append((label, img, note))

    cap = 70
    sheet = Image.new("RGB", (W, (H + cap) * len(charts)), (8, 10, 14))
    d = ImageDraw.Draw(sheet)
    for i, (label, img, note) in enumerate(charts):
        y = i * (H + cap)
        sheet.paste(img, (0, y))
        d.text((40, y + H + 8), label, font=font(F_BOLD, 26),
               fill=ORANGE if label.startswith("C") else TEXT)
        d.text((40, y + H + 40), note, font=font(F_REG, 22), fill=MUTED)

    sheet = sheet.resize((W * 3 // 4, sheet.height * 3 // 4), Image.LANCZOS)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "hud_placement_compare.png")
    sheet.save(path)
    print(path)
    print(f"{sheet.width} x {sheet.height}")


if __name__ == "__main__":
    main()
