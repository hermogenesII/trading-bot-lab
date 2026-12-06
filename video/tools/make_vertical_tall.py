#!/usr/bin/env python3
"""
Builds a 10-second vertical (1080x1920) sample showing ~3.5 weeks of chart.

Layout:
    0-8      progress bar
    46-210   date + balance / P&L + trades
    230-1210 chart band (~3.5 weeks, right-anchored)
    1240-1780 equity curve
    1830     footer

Output: sample_vertical_tall.mp4 (project root, so the browser can open it)
"""

import datetime
import glob
import importlib.util
import os
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.expanduser("~/TrendRiderCaptures_clean")
OUT = "~/Documents/Default Project/video/sample_vertical_tall.mp4"

W, H = 1080, 1920
START, COUNT, FPS = 360, 240, 24
CROP_W = 1800          # ~415 H1 bars, about 3.5 weeks
BAND_Y, BAND_H = 230, 980

BG = (11, 15, 20)
TEXT = (229, 231, 235)
MUTED = (148, 158, 172)
ORANGE = (245, 158, 11)
RED = (239, 68, 68)
GREEN = (34, 197, 94)
LINE = (45, 55, 70)

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")


def font(p, s):
    return ImageFont.truetype(p, s)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def compose(native, curve, eq, done, t, frac):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # progress bar
    d.rectangle((0, 0, W, 8), fill=(30, 38, 50))
    d.rectangle((0, 0, int(W * frac), 8), fill=ORANGE)

    # header
    d.text((60, 40), "TRENDRIDERBOT  \u00b7  EURUSD H1  \u00b7  DEMO",
           font=font(F_BOLD, 20), fill=MUTED)

    # balance / P&L, two columns
    pnl = eq - 1000.0
    d.text((56, 78), "BALANCE", font=font(F_BOLD, 16), fill=MUTED)
    d.text((52, 100), f"\u20ac{eq:,.2f}", font=font(F_BOLD, 46),
           fill=TEXT if eq >= 1000 else RED)

    d.text((580, 78), "P&L", font=font(F_BOLD, 16), fill=MUTED)
    sign = "+" if pnl >= 0 else "\u2212"
    d.text((576, 104), f"{sign}\u20ac{abs(pnl):,.2f}", font=font(F_BOLD, 40),
           fill=GREEN if pnl >= 0 else RED)

    dt = datetime.datetime.utcfromtimestamp(t / 1000)
    d.text((56, 186), f"{done} trades  \u00b7  {dt.strftime('%d %b %Y')}",
           font=font(F_REG, 19), fill=MUTED)

    # chart band (right-anchored, cropped to ~3.5 weeks)
    n = native.crop((0, 0, native.width, native.height - 32))
    x = n.width - CROP_W
    c = n.crop((x, 0, x + CROP_W, n.height))
    band = c.resize((W, BAND_H), Image.LANCZOS)
    img.paste(band, (0, BAND_Y))
    d.rectangle((0, BAND_Y - 1, W, BAND_Y), fill=LINE)
    d.rectangle((0, BAND_Y + BAND_H, W, BAND_Y + BAND_H + 1), fill=LINE)

    # equity curve
    d.text((60, 1240), "EQUITY CURVE", font=font(F_BOLD, 20), fill=MUTED)
    cx0, cx1, cy0, cy1 = 60, W - 60, 1300, 1740
    lo, hi = 750.0, 1030.0

    def yof(v):
        return cy1 - (cy1 - cy0) * (v - lo) / (hi - lo)

    base = yof(1000)
    for x in range(cx0, cx1, 18):
        d.line((x, base, x + 9, base), fill=(70, 80, 95), width=2)

    if len(curve) > 1:
        pts = [(cx0 + (cx1 - cx0) * i / (len(curve) - 1), yof(v))
               for i, v in enumerate(curve)]
        d.line(pts, fill=ORANGE, width=4, joint="curve")
        d.ellipse((pts[-1][0] - 8, pts[-1][1] - 8,
                   pts[-1][0] + 8, pts[-1][1] + 8), fill=ORANGE)

    d.text((60, 1830), "\u20ac1,000 start  \u00b7  0.3 pip spread  \u00b7  "
                       "\u20ac30/M commission", font=font(F_REG, 19), fill=MUTED)
    return img


def main():
    m = load_module("meo", os.path.join(HERE, "make_equity_overlay.py"))
    rep = m.load_report()
    paths = sorted(glob.glob(os.path.join(CLEAN, "frame_*.png")))
    rows = m.series(rep, len(paths))

    tmp = tempfile.mkdtemp()
    for i in range(COUNT):
        idx = START + i
        t, eq, done = rows[idx]
        curve = [r[1] for r in rows[:idx + 1]]
        native = Image.open(paths[idx]).convert("RGB")
        frame = compose(native, curve, eq, done, t,
                        idx / max(len(paths) - 1, 1))
        frame.save(os.path.join(tmp, f"v_{i:04d}.png"))
        if i % 60 == 0:
            print(f"  {i}/{COUNT}", flush=True)

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-framerate", str(FPS), "-i", os.path.join(tmp, "v_%04d.png"),
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT,
    ], check=True)
    print(OUT)
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
