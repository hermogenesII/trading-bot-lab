#!/usr/bin/env python3
"""
Renders how the HUD video looks on a phone.

Shows three cases at true logical phone size, then scales the whole sheet 2x
so it is comfortable to inspect:

  1. 16:9 master, phone held portrait  (letterboxed)
  2. 16:9 master, phone held landscape (fills width)
  3. 1080x1920 vertical cut, portrait  (fills the screen)

Output: ~/TrendRiderCaptures/cards/phone_hud_preview.png

Usage: /usr/bin/python3 tools/preview_phone_hud.py
"""

import glob
import importlib.util
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))

CLEAN = os.path.expanduser("~/TrendRiderCaptures_clean")
OVER = os.path.expanduser("~/TrendRiderCaptures/overlay")
OUT_DIR = os.path.expanduser("~/TrendRiderCaptures/cards")

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")

BG = (8, 10, 14)
PANEL = (16, 21, 28)
TEXT = (229, 231, 235)
MUTED = (148, 158, 172)
ACCENT = (245, 158, 11)

IDX = 390


def font(p, s):
    return ImageFont.truetype(p, s)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def master_hud_frame():
    """The 16:9 HUD master frame (chart + floating balance) at 1920x1080."""
    native = Image.open(
        os.path.join(CLEAN, f"frame_{IDX:06d}.png")
    ).convert("RGB")
    img = native.crop((0, 0, native.width, native.height - 32))
    img = img.resize((1920, round(1920 * img.height / img.width)), Image.LANCZOS)
    out = Image.new("RGB", (1920, 1080), (11, 15, 20))
    out.paste(img, (0, (1080 - img.height) // 2))
    ov = Image.open(os.path.join(OVER, f"overlay_{IDX:06d}.png")).convert("RGBA")
    out = out.convert("RGBA")
    out.alpha_composite(ov)
    return out.convert("RGB")


def vertical_frame():
    """The 1080x1920 vertical cut frame at the same point in the run."""
    m = load_module("mvs", os.path.join(HERE, "make_vertical_sample.py"))
    paths = sorted(glob.glob(os.path.join(CLEAN, "frame_*.png")))
    rows = m.series(m.load_report(), paths)
    balances = [r[1] for r in rows]
    native = Image.open(paths[IDX]).convert("RGB")
    _, eq, done = rows[IDX]
    return m.compose(native, balances[:IDX + 1], eq, done,
                     IDX / max(len(paths) - 1, 1))


def fit(img, w, h):
    s = min(w / img.width, h / img.height)
    nw, nh = round(img.width * s), round(img.height * s)
    canvas = Image.new("RGB", (w, h), (0, 0, 0))
    canvas.paste(img.resize((nw, nh), Image.LANCZOS),
                 ((w - nw) // 2, (h - nh) // 2))
    return canvas


def device(shot, dw, dh):
    inner = Image.new("RGB", (dw + 24, dh + 24), PANEL)
    inner.paste(fit(shot, dw, dh), (12, 12))
    return inner


def main():
    wide = master_hud_frame()
    vert = vertical_frame()

    cases = [
        ("16:9 master \u00b7 phone portrait", wide, 390, 844,
         "chart strip 219px of 844 \u00b7 HUD ~10px"),
        ("16:9 master \u00b7 phone landscape", wide, 844, 390,
         "chart fills width \u00b7 HUD ~23px"),
        ("Vertical cut \u00b7 phone portrait", vert, 390, 844,
         "chart + HUD fill the screen"),
    ]

    gap = 46
    margin = 56
    top = 150
    cap = 76
    widths = [c[2] + 24 for c in cases]
    body_h = max(c[3] for c in cases) + 24
    sheet_w = margin * 2 + sum(widths) + gap * (len(cases) - 1)
    sheet_h = top + body_h + cap + 40

    sheet = Image.new("RGB", (sheet_w, sheet_h), BG)
    d = ImageDraw.Draw(sheet)
    d.text((margin, 34), "HOW THE HUD LOOKS ON A PHONE",
           font=font(F_BOLD, 34), fill=TEXT)
    d.text((margin, 80),
           "Drawn at true phone size, then the whole sheet is scaled 2x so you can inspect it.",
           font=font(F_REG, 24), fill=MUTED)

    x = margin
    for title, shot, dw, dh, note in cases:
        sheet.paste(device(shot, dw, dh), (x, top))
        d.text((x + 12, top + dh + 24), title,
               font=font(F_BOLD, 21),
               fill=ACCENT if "Vertical" in title else TEXT)
        d.text((x + 12, top + dh + 50), note, font=font(F_REG, 18), fill=MUTED)
        x += dw + 24 + gap

    # 2x for comfortable viewing, proportions preserved
    sheet = sheet.resize((sheet_w * 2, sheet_h * 2), Image.LANCZOS)

    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "phone_hud_preview.png")
    sheet.save(path)
    print(path)
    print(f"{sheet.width} x {sheet.height}")


if __name__ == "__main__":
    main()
