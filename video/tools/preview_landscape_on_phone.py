#!/usr/bin/env python3
"""
Compares how a 16:9 landscape video can be positioned on a phone screen.

This is a layout study, not the final edit. It takes one HUD frame and shows
the common mobile presentations:

  1. Letterbox, centred      - YouTube / most players in portrait
  2. Top-aligned             - video at top, empty space below for caption
  3. Blurred fill            - blurred copy fills the screen, sharp video centred
  4. 4:5 crop                - Instagram feed card (sides cropped)
  5. 9:16 cover              - Reels / Stories (sides cropped hard)

Output: ~/TrendRiderCaptures/cards/landscape_on_phone.png

Usage: /usr/bin/python3 tools/preview_landscape_on_phone.py
"""

import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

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
DW, DH = 390, 844  # iPhone logical portrait


def font(p, s):
    return ImageFont.truetype(p, s)


def master_hud_frame():
    native = Image.open(os.path.join(CLEAN, f"frame_{IDX:06d}.png")).convert("RGB")
    img = native.crop((0, 0, native.width, native.height - 32))
    img = img.resize((1920, round(1920 * img.height / img.width)), Image.LANCZOS)
    out = Image.new("RGB", (1920, 1080), (11, 15, 20))
    out.paste(img, (0, (1080 - img.height) // 2))
    ov = Image.open(os.path.join(OVER, f"overlay_{IDX:06d}.png")).convert("RGBA")
    out = out.convert("RGBA")
    out.alpha_composite(ov)
    return out.convert("RGB")


def fit(img, w, h):
    s = min(w / img.width, h / img.height)
    nw, nh = round(img.width * s), round(img.height * s)
    canvas = Image.new("RGB", (w, h), (0, 0, 0))
    canvas.paste(img.resize((nw, nh), Image.LANCZOS), ((w - nw) // 2, (h - nh) // 2))
    return canvas


def cover(img, w, h):
    s = max(w / img.width, h / img.height)
    nw, nh = round(img.width * s), round(img.height * s)
    resized = img.resize((nw, nh), Image.LANCZOS)
    x = (nw - w) // 2
    y = (nh - h) // 2
    return resized.crop((x, y, x + w, y + h))


def screen_letterbox(shot):
    return fit(shot, DW, DH)


def screen_top(shot):
    canvas = Image.new("RGB", (DW, DH), (0, 0, 0))
    s = DW / shot.width
    nh = round(shot.height * s)
    canvas.paste(shot.resize((DW, nh), Image.LANCZOS), (0, 0))
    return canvas


def screen_blur(shot):
    bg = cover(shot, DW, DH).filter(ImageFilter.GaussianBlur(26))
    fg = fit(shot, DW, DH)
    # only paste the sharp video band, not its black letterbox
    s = DW / shot.width
    nh = round(shot.height * s)
    band = bg.copy()
    top = (DH - nh) // 2
    band.paste(shot.resize((DW, nh), Image.LANCZOS), (0, top))
    return band


def screen_4x5(shot):
    card_w, card_h = DW, round(DW * 5 / 4)  # 390 x 488
    canvas = Image.new("RGB", (DW, DH), (0, 0, 0))
    card = cover(shot, card_w, card_h)
    canvas.paste(card, (0, (DH - card_h) // 2))
    return canvas


def screen_9x16(shot):
    return cover(shot, DW, DH)


def wrap_device(shot, label, note):
    frame = Image.new("RGB", (DW + 24, DH + 24), PANEL)
    frame.paste(shot, (12, 12))
    cap = 74
    sheet = Image.new("RGB", (DW + 24, DH + 24 + cap), BG)
    d = ImageDraw.Draw(sheet)
    sheet.paste(frame, (0, 0))
    d.text((14, DH + 34), label, font=font(F_BOLD, 21),
           fill=ACCENT if label.startswith("9:16") else TEXT)
    d.text((14, DH + 58), note, font=font(F_REG, 18), fill=MUTED)
    return sheet


def main():
    shot = master_hud_frame()

    cases = [
        ("Letterbox, centred", screen_letterbox,
         "most players \u00b7 full video, black bars top+bottom"),
        ("Top-aligned", screen_top,
         "video at top, space below for caption \u00b7 sides same"),
        ("Blurred fill", screen_blur,
         "blurred copy fills screen \u00b7 sharp video centred"),
        ("4:5 crop", screen_4x5,
         "Instagram feed \u00b7 sides cropped, 390 x 488 card"),
        ("9:16 cover", screen_9x16,
         "Reels / Stories \u00b7 sides cropped hard"),
    ]

    rendered = [wrap_device(fn(shot), label, note) for label, fn, note in cases]

    gap = 40
    margin = 56
    top = 150
    w = rendered[0].width
    h = rendered[0].height
    sheet_w = margin * 2 + w * len(rendered) + gap * (len(rendered) - 1)
    sheet_h = top + h + 40

    sheet = Image.new("RGB", (sheet_w, sheet_h), BG)
    d = ImageDraw.Draw(sheet)
    d.text((margin, 34), "HOW A 16:9 VIDEO SITS ON A PHONE",
           font=font(F_BOLD, 34), fill=TEXT)
    d.text((margin, 80),
           "Same frame, five common mobile presentations. Drawn at true phone "
           "size, then scaled 2x to inspect.",
           font=font(F_REG, 24), fill=MUTED)

    x = margin
    for r in rendered:
        sheet.paste(r, (x, top))
        x += w + gap

    sheet = sheet.resize((sheet_w * 2, sheet_h * 2), Image.LANCZOS)

    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "landscape_on_phone.png")
    sheet.save(path)
    print(path)
    print(f"{sheet.width} x {sheet.height}")


if __name__ == "__main__":
    main()
