#!/usr/bin/env python3
"""
Shows a vertical 9:16 post and a 16:9 post on four device screens.

The point: a social post has one aspect ratio. The platform pads that same file
on every device. Vertical is native on a phone but a narrow column on a tablet
or desktop; 16:9 is the reverse.

Output: preview_frames/device_formats.png
"""

import os

from PIL import Image, ImageDraw, ImageFont

OUT = "~/Documents/Default Project/video/preview_frames/device_formats.png"

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")

BG = (8, 10, 14)
PANEL = (16, 21, 28)
TEXT = (229, 231, 235)
MUTED = (148, 158, 172)
ORANGE = (245, 158, 11)

VERT = Image.open("/tmp/vert_still.png").convert("RGB")
WIDE = Image.open("/tmp/wide_still.png").convert("RGB")

DEVICES = [
    ("Phone", 390, 844),
    ("Tablet portrait", 768, 1024),
    ("Tablet landscape", 1024, 768),
    ("Desktop", 1280, 720),
]


def font(p, s):
    return ImageFont.truetype(p, s)


def fit(img, w, h):
    s = min(w / img.width, h / img.height)
    nw, nh = round(img.width * s), round(img.height * s)
    canvas = Image.new("RGB", (w, h), (0, 0, 0))
    canvas.paste(img.resize((nw, nh), Image.LANCZOS),
                 ((w - nw) // 2, (h - nh) // 2))
    return canvas


def cell(shot, dw, dh):
    img = Image.new("RGB", (dw + 20, dh + 20), PANEL)
    img.paste(fit(shot, dw, dh), (10, 10))
    return img


def main():
    margin, gap = 54, 40
    row_labels = 46
    col_w = [d[1] for d in DEVICES]
    col_h = [d[2] for d in DEVICES]
    sheet_w = margin * 2 + sum(col_w) + gap * (len(DEVICES) - 1)

    row_heights = [max(col_h) + 24 for _ in range(2)]
    title_h = 130
    sheet_h = title_h + sum(row_heights) + row_labels * 2 + 60

    sheet = Image.new("RGB", (sheet_w, sheet_h), BG)
    d = ImageDraw.Draw(sheet)
    d.text((margin, 30), "ONE POST, ONE ASPECT RATIO",
           font=font(F_BOLD, 34), fill=TEXT)
    d.text((margin, 74),
           "The platform pads the same file on every screen. It does not "
           "serve a different crop per device.",
           font=font(F_REG, 22), fill=MUTED)

    y = title_h
    for row, (label, shot) in enumerate([
        ("VERTICAL 9:16 POST", VERT),
        ("16:9 POST", WIDE),
    ]):
        d.text((margin, y), label, font=font(F_BOLD, 22),
               fill=ORANGE if row == 0 else TEXT)
        y += row_labels
        x = margin
        for slug, dw, dh in DEVICES:
            sheet.paste(cell(shot, dw, dh), (x, y))
            d.text((x + 10, y + dh + 24), f"{slug}  {dw}x{dh}",
                   font=font(F_BOLD, 17), fill=TEXT)
            x += dw + gap
        y += row_heights[row] + 20

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT)
    print(OUT)
    print(f"{sheet.width} x {sheet.height}")


if __name__ == "__main__":
    main()
