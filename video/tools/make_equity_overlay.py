#!/usr/bin/env python3
"""
Renders a per-frame balance / P&L overlay from the cTrader report.

Why this exists: the bot draws its HUD with Chart.DrawStaticText, and
Chart.TakeChartshot() does not include static-text overlays. So the captured
frames contain no balance at all. This rebuilds the running balance from the
report's equity curve and burns it into the empty band under the chart.

Output: ~/TrendRiderCaptures/overlay/overlay_%06d.png (1920x1080 RGBA).

Usage: /usr/bin/python3 tools/make_equity_overlay.py
"""

import datetime
import glob
import json
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CLEAN = os.path.expanduser("~/TrendRiderCaptures_clean")
OUT_DIR = os.path.expanduser("~/TrendRiderCaptures/overlay")

W, H = 1920, 1080

TEXT = (229, 231, 235, 255)
MUTED = (148, 158, 172, 255)
ORANGE = (245, 158, 11, 255)
RED = (239, 68, 68, 255)
GREEN = (34, 197, 94, 255)
PANEL = (13, 18, 26, 232)
BORDER = (45, 55, 70, 255)

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")


def font(path, size):
    return ImageFont.truetype(path, size)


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


def series(rep, n):
    """Balance, P&L and closed-trade count for each captured frame."""
    pts = rep["equity"]["points"]
    t0 = rep["main"]["testingPeriod"]["startDate"]
    t1 = max(rep["main"]["testingPeriod"]["endDate"], pts[-1]["timestamp"])
    ts = np.array([p["timestamp"] for p in pts], dtype=float)
    bal = np.array([p["balance"] for p in pts], dtype=float)

    closes = np.array([h["closeTime"] for h in rep["history"]["items"]], dtype=float)

    out = []
    for i in range(n):
        t = t0 + (t1 - t0) * i / max(n - 1, 1)
        # Balance only moves when a trade closes. Step, do not interpolate:
        # linear interpolation would invent a smooth ramp between closes.
        idx = int(np.searchsorted(ts, t, side="right")) - 1
        eq = float(bal[max(idx, 0)])
        done = int((closes <= t).sum())
        out.append((t, eq, done))
    return out


def render(frac, t, eq, done):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # thin progress bar along the very top
    d.rectangle((0, 0, W, 6), fill=(30, 38, 50, 255))
    d.rectangle((0, 0, int(W * frac), 6), fill=ORANGE)

    # compact stacked readout, centred over the chart (no panel)
    cx = W // 2
    y = 272
    SHADOW = (0, 0, 0, 210)

    d.text((cx, y + 6), "BALANCE", font=font(F_BOLD, 16), fill=MUTED,
           anchor="ma", stroke_width=3, stroke_fill=SHADOW)
    bal_colour = TEXT if eq >= 1000 else RED
    d.text((cx, y + 26), f"\u20ac{eq:,.2f}", font=font(F_BOLD, 48), fill=bal_colour,
           anchor="ma", stroke_width=3, stroke_fill=SHADOW)

    pnl = eq - 1000.0
    d.text((cx, y + 92), "P&L", font=font(F_BOLD, 16), fill=MUTED,
           anchor="ma", stroke_width=3, stroke_fill=SHADOW)
    pnl_colour = GREEN if pnl >= 0 else RED
    sign = "+" if pnl >= 0 else "\u2212"
    d.text((cx, y + 112), f"{sign}\u20ac{abs(pnl):,.2f}",
           font=font(F_BOLD, 48), fill=pnl_colour,
           anchor="ma", stroke_width=3, stroke_fill=SHADOW)

    dt = datetime.datetime.utcfromtimestamp(t / 1000)
    d.text((cx, y + 172),
           f"{done} trades  \u00b7  {dt.strftime('%d %b %Y')}",
           font=font(F_REG, 18), fill=MUTED,
           anchor="ma", stroke_width=2, stroke_fill=SHADOW)

    return img


def main():
    frames = sorted(glob.glob(os.path.join(CLEAN, "frame_*.png")))
    if not frames:
        raise SystemExit(f"no clean frames in {CLEAN}")
    n = len(frames)
    rep = load_report()
    data = series(rep, n)

    os.makedirs(OUT_DIR, exist_ok=True)
    for i, (t, eq, done) in enumerate(data):
        img = render(i / max(n - 1, 1), t, eq, done)
        img.save(os.path.join(OUT_DIR, f"overlay_{i:06d}.png"))
        if i % 200 == 0:
            print(f"  {i}/{n}", flush=True)
    print(f"done -> {OUT_DIR} ({n} overlays)")


if __name__ == "__main__":
    main()
