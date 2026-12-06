#!/usr/bin/env python3
"""
Renders device previews: the same chart frame as it appears on a phone, an
iPad and a desktop, for both framing options (A and D).

Everything is drawn at true logical size, so the phone panel really is as
small as the chart will be on a phone.

Outputs (in ~/TrendRiderCaptures/cards/):
  device_preview.png     all six, side by side
  device_phone_A.png     single-device sheets
  device_phone_D.png
  device_ipad_A.png  ... etc
"""

import os

from PIL import Image, ImageDraw, ImageFont

CLEAN = os.path.expanduser("~/TrendRiderCaptures_clean/frame_000480.png")
OUT_DIR = os.path.expanduser("~/TrendRiderCaptures/cards")

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")

BG = (8, 10, 14)
PANEL = (16, 21, 28)
TEXT = (229, 231, 235)
MUTED = (148, 158, 172)
ACCENT = (245, 158, 11)

W, H = 1920, 1080

DEVICES = [
    ("phone", "iPhone", 390, 844, "390 x 844"),
    ("ipad", "iPad", 1024, 768, "1024 x 768"),
    ("desktop", "Desktop", 1280, 720, "1280 x 720"),
]


def font(p, s):
    return ImageFont.truetype(p, s)


def frame_a(native):
    img = native.crop((0, 0, native.width, native.height - 32))
    img = img.resize((W, round(W * img.height / img.width)), Image.LANCZOS)
    out = Image.new("RGB", (W, H), (11, 15, 20))
    out.paste(img, (0, (H - img.height) // 2))
    return out, img.height


def frame_d(native):
    img = native.crop((1104, 0, 2744, 816))
    img = img.resize((W, round(W * img.height / img.width)), Image.LANCZOS)
    out = Image.new("RGB", (W, H), (11, 15, 20))
    out.paste(img, (0, (H - img.height) // 2))
    return out, img.height


def fit(img, w, h):
    s = min(w / img.width, h / img.height)
    nw, nh = round(img.width * s), round(img.height * s)
    canvas = Image.new("RGB", (w, h), (0, 0, 0))
    canvas.paste(img.resize((nw, nh), Image.LANCZOS),
                 ((w - nw) // 2, (h - nh) // 2))
    return canvas


def cell(shot, dw, dh):
    """Device screen with the video letterboxed inside."""
    img = Image.new("RGB", (dw + 20, dh + 20), PANEL)
    img.paste(fit(shot, dw, dh), (10, 10))
    return img


def main():
    native = Image.open(CLEAN).convert("RGB")
    variants = [("A", "16:9 with black bands", frame_a(native)),
                ("D", "Zoomed 1.17x", frame_d(native))]

    # ---- individual sheets -------------------------------------------------
    for key, desc, (shot, strip_h) in variants:
        for slug, name, dw, dh, dims in DEVICES:
            cap = 62
            sheet = Image.new("RGB", (dw + 20, dh + 20 + cap), BG)
            d = ImageDraw.Draw(sheet)
            sheet.paste(cell(shot, dw, dh), (0, 0))
            strip_px = round(strip_h * dw / W) if dw < W else strip_h
            d.text((10, dh + 26), f"{name} {dims}  \u00b7  {key}",
                   font=font(F_BOLD, 15), fill=TEXT)
            d.text((10, dh + 45), f"chart strip {strip_px}px tall",
                   font=font(F_REG, 14), fill=MUTED)
            sheet.save(os.path.join(OUT_DIR, f"device_{slug}_{key}.png"))

    # ---- combined sheet ----------------------------------------------------
    margin, gap = 54, 46
    col_w = [d[2] for d in DEVICES]
    sheet_w = margin * 2 + sum(col_w) + gap * (len(DEVICES) - 1)

    body = []
    for key, desc, (shot, strip_h) in variants:
        body.append(max(d[3] for d in DEVICES))
    row_h = [b + 120 for b in body]

    sheet_h = 150 + sum(row_h) + 20 * len(row_h) + 70
    sheet = Image.new("RGB", (sheet_w, sheet_h), BG)
    d = ImageDraw.Draw(sheet)

    d.text((margin, 34), "HOW IT LOOKS ON EACH DEVICE",
           font=font(F_BOLD, 32), fill=TEXT)
    d.text((margin, 76),
           "Same frame, drawn at true screen size. Video is 16:9, so phones "
           "and iPads letterbox it.",
           font=font(F_REG, 23), fill=MUTED)

    y = 150
    for i, (key, desc, (shot, strip_h)) in enumerate(variants):
        d.text((margin, y), f"{key}  \u00b7  {desc}",
               font=font(F_BOLD, 30), fill=ACCENT if key == "D" else TEXT)
        y += 50
        x = margin
        for slug, name, dw, dh, dims in DEVICES:
            sheet.paste(cell(shot, dw, dh), (x, y))
            strip_px = round(strip_h * dw / W) if dw < W else strip_h
            d.text((x + 10, y + dh + 30), f"{name}  {dims}",
                   font=font(F_BOLD, 20), fill=TEXT)
            d.text((x + 10, y + dh + 56),
                   f"chart strip {strip_px}px tall",
                   font=font(F_REG, 19), fill=MUTED)
            x += dw + gap
        y += row_h[i] + 20

    path = os.path.join(OUT_DIR, "device_preview.png")
    sheet.save(path)
    print(path)
    print(f"{sheet_w} x {sheet_h}")


if __name__ == "__main__":
    main()
