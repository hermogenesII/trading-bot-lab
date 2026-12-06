#!/usr/bin/env python3
"""
Builds a vertical (1080x1920) sample cut.

The 16:9 master cannot be read on a phone - the chart shrinks to a 194px
strip. So this crops the chart to a much narrower window (about five weeks
instead of five months), which makes it roughly 2.4x larger on screen, and
uses the space above and below for type that is readable at arm's length.

Layout:
    progress bar
    TRENDRIDERBOT . EURUSD H1
    12 APR 2024                 <- big
    [ chart band 1080 x 840 ]
    €1,234.56                   <- big, running equity
    trades closed so far

Usage: python3 tools/make_vertical_sample.py [start_frame] [n_frames]
"""

import datetime
import glob
import json
import os
import re
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CLEAN = os.path.expanduser("~/TrendRiderCaptures_clean")
OUT = os.path.expanduser("~/TrendRiderCaptures/sample_vertical_layout.mp4")

W, H = 1080, 1920
BAND_H = 840
BAND_Y = 300

BG = (11, 15, 20)
TEXT = (229, 231, 235)
MUTED = (148, 158, 172)
ORANGE = (245, 158, 11)
RED = (239, 68, 68)

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")


def font(p, s):
    return ImageFont.truetype(p, s)


def load_report():
    pattern = os.path.expanduser(
        "~/cAlgo/Data/cBots/TrendRiderBot/*/Backtesting/report.html"
    )
    path = max(glob.glob(pattern), key=os.path.getmtime)
    print(f"report: {path}")
    html = open(path, encoding="utf-8").read()
    blob = re.search(
        r'<script type="application/json" id="backtesting-report">(.*?)</script>',
        html, re.S,
    ).group(1)
    return json.loads(blob)


def series(rep, frames):
    """Equity and closed-trade count for each captured frame."""
    pts = rep["equity"]["points"]
    t0 = rep["main"]["testingPeriod"]["startDate"]
    t1 = rep["main"]["testingPeriod"]["endDate"]
    ts = np.array([p["timestamp"] for p in pts], dtype=float)
    bal = np.array([p["balance"] for p in pts], dtype=float)

    hist = rep["history"]["items"]
    closes = np.array([h["closeTime"] for h in hist], dtype=float)

    n = len(frames)
    out = []
    for i in range(n):
        t = t0 + (t1 - t0) * i / max(n - 1, 1)
        # Balance steps only at trade closes; do not interpolate.
        idx = int(np.searchsorted(ts, t, side="right")) - 1
        eq = float(bal[max(idx, 0)])
        done = int((closes <= t).sum())
        dt = datetime.datetime.utcfromtimestamp(t / 1000)
        out.append((dt, eq, done))
    return out


def compose(native, curve, eq, done, frac):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # progress through the year
    d.rectangle((0, 0, W, 8), fill=(30, 38, 50))
    d.rectangle((0, 0, int(W * frac), 8), fill=ORANGE)

    d.text((60, 58), "TRENDRIDERBOT  \u00b7  DEMO ACCOUNT",
           font=font(F_BOLD, 28), fill=MUTED)
    d.text((56, 96), "2024", font=font(F_BOLD, 132), fill=TEXT)
    d.text((60, 250), "EURUSD \u00b7 H1 \u00b7 20/50 EMA cross",
           font=font(F_REG, 32), fill=MUTED)

    # chart band (crop off the platform scrollbar at the bottom)
    cw = round(816 * (W / BAND_H))
    chart = native.crop((native.width - cw, 0, native.width, 816))
    img.paste(chart.resize((W, BAND_H), Image.LANCZOS), (0, BAND_Y))
    d.rectangle((0, BAND_Y - 1, W, BAND_Y), fill=(45, 55, 70))
    d.rectangle((0, BAND_Y + BAND_H, W, BAND_Y + BAND_H + 1), fill=(45, 55, 70))

    # running equity
    y = BAND_Y + BAND_H + 58
    d.text((60, y), "EQUITY", font=font(F_BOLD, 26), fill=MUTED)
    colour = TEXT if eq >= 1000 else RED
    d.text((56, y + 36), f"\u20ac{eq:,.2f}", font=font(F_BOLD, 126), fill=colour)
    d.text((60, y + 200), f"{done} trades closed",
           font=font(F_REG, 36), fill=MUTED)

    # equity curve so far
    cx0, cx1, cy0, cy1 = 60, W - 60, 1520, 1770
    lo, hi = 750.0, 1030.0

    def yof(v):
        return cy1 - (cy1 - cy0) * (v - lo) / (hi - lo)

    base = yof(1000)
    for x in range(cx0, cx1, 16):
        d.line((x, base, x + 8, base), fill=(70, 80, 95), width=2)

    if len(curve) > 1:
        pts = [
            (cx0 + (cx1 - cx0) * i / (len(curve) - 1), yof(v))
            for i, v in enumerate(curve)
        ]
        if len(pts) > 1:
            d.line(pts, fill=ORANGE, width=4, joint="curve")
        d.ellipse((pts[-1][0] - 8, pts[-1][1] - 8,
                   pts[-1][0] + 8, pts[-1][1] + 8), fill=ORANGE)

    d.text((60, 1478), "EQUITY CURVE", font=font(F_BOLD, 24), fill=MUTED)
    d.text((60, H - 74), "\u20ac1,000 start  \u00b7  0.3 pip spread  \u00b7  "
                         "\u20ac30/M commission",
           font=font(F_REG, 24), fill=MUTED)

    return img


def main():
    import sys
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 360
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 240

    paths = sorted(glob.glob(os.path.join(CLEAN, "frame_*.png")))
    sel = paths[start:start + count]

    rep = load_report()
    rows = series(rep, paths)

    balances = [r[1] for r in rows]

    tmp = tempfile.mkdtemp()
    for i, p in enumerate(sel):
        native = Image.open(p).convert("RGB")
        dt, eq, done = rows[start + i]
        frame = compose(native, balances[:start + i + 1], eq, done,
                        (start + i) / max(len(paths) - 1, 1))
        frame.save(os.path.join(tmp, f"v_{i:04d}.png"))
        if i % 40 == 0:
            print(f"  {i}/{len(sel)}", flush=True)

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-framerate", "24", "-i", os.path.join(tmp, "v_%04d.png"),
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT,
    ], check=True)
    print(OUT)


if __name__ == "__main__":
    main()
