#!/usr/bin/env python3
"""
Compares chart framing for the 16:9 master.

The native capture is 2744x848 (3.24:1). Scaling it to 1920 wide leaves the
chart ~571px tall with big black bands. These variants crop the sides instead
so the chart fills more of the frame.

  A  current: full-width strip, letterboxed
  B  2:1 crop: chart ~924px tall, small bands
  C  16:9 fill: chart fills 1080, no bands (right-anchored to keep latest price)

Output: ~/TrendRiderCaptures/cards/chart_framing_compare.png
"""

import glob
import importlib.util
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.expanduser("~/TrendRiderCaptures_clean")
OUT_DIR = os.path.expanduser("~/TrendRiderCaptures/cards")

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")

TEXT = (229, 231, 235)
MUTED = (148, 158, 172)
ACCENT = (245, 158, 11)

W, H = 1920, 1080
IDX = 520


def font(p, s):
    return ImageFont.truetype(p, s)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def hud_layer(rows, paths):
    m = load_module("meo", os.path.join(HERE, "make_equity_overlay.py"))
    t, eq, done = rows[IDX]
    ov = m.render(IDX / max(len(paths) - 1, 1), t, eq, done)
    return ov


def compose(native, crop_w, right_anchor=True):
    n = native.crop((0, 0, native.width, native.height - 32))
    if crop_w is None:
        img = n.resize((W, round(W * n.height / n.width)), Image.LANCZOS)
        canvas = Image.new("RGB", (W, H), (11, 15, 20))
        canvas.paste(img, (0, (H - img.height) // 2))
        return canvas, img.height
    x = n.width - crop_w if right_anchor else (n.width - crop_w) // 2
    c = n.crop((x, 0, x + crop_w, n.height))
    img = c.resize((W, H), Image.LANCZOS)
    return img, H


def main():
    paths = sorted(glob.glob(os.path.join(CLEAN, "frame_*.png")))
    m = load_module("meo", os.path.join(HERE, "make_equity_overlay.py"))
    rows = m.series(m.load_report(), len(paths))
    native = Image.open(paths[IDX]).convert("RGB")
    hud = hud_layer(rows, paths)

    ch = native.height - 32  # 816
    cases = [
        ("A  \u00b7  current \u00b7 full-width strip", None,
         "chart ~571px tall \u00b7 ~254px black bands"),
        ("B  \u00b7  2:1 crop \u00b7 right-anchored", round(ch * 2),
         "chart ~924px tall \u00b7 small bands \u00b7 fewer bars"),
        ("C  \u00b7  16:9 fill \u00b7 right-anchored", round(ch * 16 / 9),
         "chart fills 1080 \u00b7 no bands \u00b7 fewest bars"),
    ]

    shots = []
    for label, crop_w, note in cases:
        img, chart_h = compose(native, crop_w)
        img = img.convert("RGBA")
        img.alpha_composite(hud)
        shots.append((label, img.convert("RGB"), note, chart_h))

    cap = 68
    sheet = Image.new("RGB", (W, (H + cap) * len(shots)), (8, 10, 14))
    d = ImageDraw.Draw(sheet)
    for i, (label, img, note, chart_h) in enumerate(shots):
        y = i * (H + cap)
        sheet.paste(img, (0, y))
        d.text((40, y + H + 6), label, font=font(F_BOLD, 26),
               fill=ACCENT if label.startswith("C") else TEXT)
        d.text((40, y + H + 38), note, font=font(F_REG, 22), fill=MUTED)

    sheet = sheet.resize((W * 3 // 4, sheet.height * 3 // 4), Image.LANCZOS)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "chart_framing_compare.png")
    sheet.save(path)
    print(path)
    print(f"{sheet.width} x {sheet.height}")


if __name__ == "__main__":
    main()
