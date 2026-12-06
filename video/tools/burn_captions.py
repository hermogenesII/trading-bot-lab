#!/usr/bin/env python3
"""
Burns captions into the draft video.

This ffmpeg build has no libass/drawtext, so each caption is rendered as a
transparent PNG and composited with timed overlay filters.

Outputs:
  ~/TrendRiderCaptures/trendrider_2024_captioned.mp4
  ~/TrendRiderCaptures/cards/captions/captions.srt   (for upload)
"""

import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

VIDEO_IN = os.path.expanduser("~/TrendRiderCaptures/trendrider_2024_draft.mp4")
VIDEO_OUT = os.path.expanduser("~/TrendRiderCaptures/trendrider_2024_captioned.mp4")
CAP_DIR = os.path.expanduser("~/TrendRiderCaptures/cards/captions")

W, H = 1920, 1080
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

# (start, end, text)
CAPTIONS = [
    (0.4, 2.3, "Everyone recommends the 20/50 EMA cross"),
    (2.3, 4.9, "In 2024 it lost 22.7%"),
    (5.3, 8.4, "Exact rules: 20/50 EMA cross, last closed bar"),
    (8.4, 11.8, "ATR stop  \u00b7  2:1 target  \u00b7  1% risk"),
    (12.4, 16.5, "Every trade of the year"),
    (20.0, 24.5, "Jan\u2013Apr: it bleeds"),
    (24.5, 28.5, "April alone: \u221211.3%"),
    (35.0, 39.5, "Green = buy  \u00b7  Red = sell"),
    (39.5, 43.5, "Always in the market"),
    (48.0, 54.0, "\u20ac1,000 \u2192 \u20ac772 by December"),
    (55.6, 57.6, "116 trades  \u00b7  30% win rate"),
    (57.6, 59.3, "Profit factor 0.70"),
    (59.3, 62.0, "Longs \u2212\u20ac287  \u00b7  Shorts +\u20ac60"),
    (62.6, 65.8, "5 green months out of 12"),
    (65.8, 69.6, "\u20ac76 of the \u20ac227 lost was fees"),
]


def render(i, text):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 46)

    box = d.textbbox((0, 0), text, font=f)
    tw, th = box[2] - box[0], box[3] - box[1]
    pad_x, pad_y = 34, 18
    x = (W - tw) / 2
    y = H - 44 - th - pad_y  # keep the box fully inside the frame

    d.rounded_rectangle(
        (x - pad_x, y - pad_y, x + tw + pad_x, y + th + pad_y),
        16,
        fill=(0, 0, 0, 165),
    )
    d.text((x - box[0], y - box[1]), text, font=f, fill=(255, 255, 255, 255))

    path = os.path.join(CAP_DIR, f"cap_{i:02d}.png")
    img.save(path)
    return path


def write_srt():
    def ts(t):
        ms = int(round(t * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    lines = []
    for i, (a, b, text) in enumerate(CAPTIONS, 1):
        lines += [str(i), f"{ts(a)} --> {ts(b)}", text, ""]
    path = os.path.join(CAP_DIR, "captions.srt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return path


def main():
    os.makedirs(CAP_DIR, exist_ok=True)
    files = [render(i, text) for i, (_, _, text) in enumerate(CAPTIONS)]
    srt = write_srt()

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", VIDEO_IN]
    for f in files:
        cmd += ["-i", f]

    parts = []
    prev = "[0:v]"
    for i, (a, b, _) in enumerate(CAPTIONS, 1):
        out = f"[v{i}]"
        parts.append(
            f"{prev}[{i}:v]overlay=0:0:enable='between(t,{a},{b})'{out}"
        )
        prev = out

    cmd += [
        "-filter_complex", ";".join(parts),
        "-map", prev,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart",
        VIDEO_OUT,
    ]

    subprocess.run(cmd, check=True)
    print(f"video: {VIDEO_OUT}")
    print(f"srt:   {srt}")


if __name__ == "__main__":
    main()
