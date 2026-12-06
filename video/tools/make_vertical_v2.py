#!/usr/bin/env python3
"""
Vertical cut v2 — no chart distortion, richer header, modern equity curve.

Layout (1080x1920):
    0-8      progress bar
    40-190   balance / P&L + running win rate & profit factor + trades/date
    210-840  chart (uniform scale, ~2.7 weeks, right-anchored)
    880-1740 modern equity curve (gradient area, grid, baseline, live dot)
    1820     footer

Output: sample_vertical_v2.mp4 (project root)
"""

import datetime
import glob
import importlib.util
import os
import shutil
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.expanduser("~/TrendRiderCaptures_clean")
OUT = "~/Documents/Default Project/video/sample_vertical_v2.mp4"

W, H = 1080, 1920
START, COUNT, FPS = 360, 240, 24
CROP_W = 1400
BAND_Y = 220
BAND_H = round(816 * W / CROP_W)   # uniform: no vertical stretch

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


def running_stats(hist, t):
    closed = [x for x in hist if x["closeTime"] <= t]
    if not closed:
        return 0.0, 0.0, 0.0
    wins = [x["net"] for x in closed if x["net"] > 0]
    losses = [x["net"] for x in closed if x["net"] <= 0]
    wr = len(wins) / len(closed) * 100
    gl = abs(sum(losses))
    pf = (sum(wins) / gl) if gl > 0 else 0.0
    avg = sum(x["net"] for x in closed) / len(closed)
    return wr, pf, avg


def draw_equity(img, values, area):
    x0, y0, x1, y1 = area
    lo, hi = 750.0, 1060.0

    def yof(v):
        return y1 - (y1 - y0) * (v - lo) / (hi - lo)

    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    # grid + labels
    for val in range(800, 1031, 50):
        y = yof(val)
        if val == 1000:
            for x in range(x0, x1, 28):
                od.line((x, y, min(x + 14, x1), y), fill=(120, 130, 145, 150), width=2)
        else:
            od.line((x0, y, x1, y), fill=(30, 38, 50, 170), width=1)
        od.text((x1 - 62, y - 15), str(val), font=font(F_REG, 14),
                fill=(120, 130, 145, 220))

    if len(values) > 1:
        pts = [(x0 + (x1 - x0) * i / (len(values) - 1), yof(v))
               for i, v in enumerate(values)]

        # gradient area fill under the curve
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).polygon(pts + [(x1, y1), (x0, y1)], fill=255)
        grad = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        for y in range(y0, y1):
            a = int(50 * (1 - (y - y0) / (y1 - y0)))
            gd.line((x0, y, x1, y), fill=(245, 158, 11, a))
        ov.alpha_composite(Image.composite(
            grad, Image.new("RGBA", img.size, (0, 0, 0, 0)), mask))

        # glow + line
        od.line(pts, fill=(245, 158, 11, 60), width=11, joint="curve")
        od.line(pts, fill=(245, 158, 11, 255), width=4, joint="curve")

        cx, cy = pts[-1]
        od.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), fill=(245, 158, 11, 55))
        od.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=(255, 255, 255, 255))

    img.alpha_composite(ov)


def compose(native, eq, done, t, frac, wr, pf, avg):
    img = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(img)

    # progress
    d.rectangle((0, 0, W, 8), fill=(30, 38, 50, 255))
    d.rectangle((0, 0, int(W * frac), 8), fill=ORANGE + (255,))

    pnl = eq - 1000.0

    # name + what is being tested
    d.text((56, 30), "TRENDRIDER", font=font(F_BOLD, 22), fill=TEXT)
    d.text((214, 34), "20/50 EMA CROSS", font=font(F_BOLD, 17), fill=ORANGE)
    d.text((56, 62), "EUR/USD  \u00b7  H1  \u00b7  2024  \u00b7  demo",
           font=font(F_REG, 16), fill=MUTED)

    # balance / P&L
    d.text((56, 96), "BALANCE", font=font(F_BOLD, 15), fill=MUTED)
    d.text((52, 114), f"\u20ac{eq:,.2f}", font=font(F_BOLD, 46),
           fill=(TEXT if eq >= 1000 else RED))

    d.text((600, 96), "P&L", font=font(F_BOLD, 15), fill=MUTED)
    sign = "+" if pnl >= 0 else "\u2212"
    d.text((596, 118), f"{sign}\u20ac{abs(pnl):,.2f}", font=font(F_BOLD, 40),
           fill=(GREEN if pnl >= 0 else RED))

    # one small line: trades, date, win rate, profit factor, avg
    dt = datetime.datetime.utcfromtimestamp(t / 1000)
    d.text((56, 178),
           f"{done} trades  \u00b7  {dt.strftime('%d %b %Y')}  \u00b7  "
           f"win {wr:.0f}%  \u00b7  PF {pf:.2f}  \u00b7  avg {sign}\u20ac{abs(avg):,.2f}",
           font=font(F_REG, 17), fill=MUTED)

    # chart (uniform scale)
    n = native.crop((0, 0, native.width, native.height - 32))
    x = n.width - CROP_W
    c = n.crop((x, 0, x + CROP_W, n.height)).resize((W, BAND_H), Image.LANCZOS)
    img.paste(c, (0, BAND_Y))
    d.rectangle((0, BAND_Y - 1, W, BAND_Y), fill=LINE + (255,))
    d.rectangle((0, BAND_Y + BAND_H, W, BAND_Y + BAND_H + 1), fill=LINE + (255,))

    # equity
    d.text((56, 900), "EQUITY CURVE", font=font(F_BOLD, 18), fill=MUTED)
    return img


def main():
    m = load_module("meo", os.path.join(HERE, "make_equity_overlay.py"))
    rep = m.load_report()
    hist = rep["history"]["items"]
    paths = sorted(glob.glob(os.path.join(CLEAN, "frame_*.png")))
    rows = m.series(rep, len(paths))

    tmp = tempfile.mkdtemp()
    for i in range(COUNT):
        idx = START + i
        t, eq, done = rows[idx]
        wr, pf, avg = running_stats(hist, t)
        native = Image.open(paths[idx]).convert("RGB")
        frame = compose(native, eq, done, t,
                        idx / max(len(paths) - 1, 1), wr, pf, avg)
        d = ImageDraw.Draw(frame)
        draw_equity(frame, [r[1] for r in rows[:idx + 1]], (56, 960, 1024, 1740))
        d.text((56, 1820), "\u20ac1,000 start  \u00b7  EURUSD H1  \u00b7  "
                           "0.3 pip spread  \u00b7  \u20ac30/M commission",
               font=font(F_REG, 18), fill=MUTED)
        frame.convert("RGB").save(os.path.join(tmp, f"v_{i:04d}.png"))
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
