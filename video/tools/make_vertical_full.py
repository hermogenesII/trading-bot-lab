#!/usr/bin/env python3
"""
Build the 9:16 full-year TrendRider 2024 video.

Structure
    1.5 s  hook card (result first)
   43.3 s  chart run, full year (1,040 frames at 24 fps)
    3.0 s  results card
    4.0 s  cost / verdict card

Layout is designed for Reels / Shorts / TikTok safe zones:
    top    ~150 px free
    right  ~120 px free
    bottom ~300 px free

Usage
    /usr/bin/python3 tools/make_vertical_full.py --stills
    /usr/bin/python3 tools/make_vertical_full.py
"""

import argparse
import datetime
import glob
import json
import math
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_hook_variants import (  # noqa: E402
    hook_curiosity, hook_cut, hook_poster, hook_result, hook_streak, hook_title,
)

ROOT = os.path.dirname(HERE)
REPORT = os.path.join(ROOT, "repro", "2024-eurusd-h1", "report.html")
CLEAN = os.path.expanduser("~/TrendRiderCaptures_clean")
OUT = os.path.join(ROOT, "trendrider_2024_9x16.mp4")
STILLS = os.path.join(ROOT, "preview_frames", "vertical_full")

W, H = 1080, 1920
FPS = 24
HOOK_FRAMES = 36
RESULT_FRAMES = 72
COST_FRAMES = 96

# chart crop: right-anchored, excludes the bot HUD on the left,
# excludes the bottom 50 px (native x-axis + gear)
CROP_W = 1450
CROP_H = 798
BAND_Y = 380
BAND_H = round(CROP_H * W / CROP_W)
DATE_H = 36

BG = (11, 15, 20)
PANEL = (19, 25, 34)
TEXT = (229, 231, 235)
MUTED = (148, 158, 172)
ORANGE = (245, 158, 11)
RED = (239, 68, 68)
GREEN = (34, 197, 94)
LINE = (45, 55, 70)

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")


def font(path, size):
    return ImageFont.truetype(path, size)


def load_report(path=REPORT):
    if not os.path.exists(path):
        path = max(
            glob.glob(os.path.expanduser(
                "~/cAlgo/Data/cBots/TrendRiderBot/*/Backtesting/report.html"
            )),
            key=os.path.getmtime,
        )
    import re

    html = open(path, encoding="utf-8").read()
    blob = re.search(
        r'<script type="application/json" id="backtesting-report">(.*?)</script>',
        html,
        re.S,
    ).group(1)
    return json.loads(blob), path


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
        idx = int(np.searchsorted(ts, t, side="right")) - 1
        eq = float(bal[max(idx, 0)])
        done = int((closes <= t).sum())
        out.append((t, eq, done))
    return out


def running_stats(hist, t):
    closed = [x for x in hist if x["closeTime"] <= t]
    if not closed:
        return None
    wins = [x["net"] for x in closed if x["net"] > 0]
    losses = [x["net"] for x in closed if x["net"] <= 0]
    wr = len(wins) / len(closed) * 100
    gl = abs(sum(losses))
    pf = (sum(wins) / gl) if gl > 0 else 0.0
    avg = sum(x["net"] for x in closed) / len(closed)
    return wr, pf, avg


def dt(ms):
    return datetime.datetime.utcfromtimestamp(ms / 1000)


def text(d, xy, s, f, fill, anchor=None):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


# ---------------------------------------------------------------- chart frame

EQ_LO, EQ_HI = 750.0, 1075.0
EQ_X0, EQ_X1 = 120, 1010
EQ_Y0, EQ_Y1 = 1090, 1520


def yof(v):
    return EQ_Y1 - (EQ_Y1 - EQ_Y0) * (v - EQ_LO) / (EQ_HI - EQ_LO)


_GRAD_CACHE = {}


def gradient_for(area):
    key = area
    if key in _GRAD_CACHE:
        return _GRAD_CACHE[key]
    x0, y0, x1, y1 = area
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    for y in range(y0, y1):
        a = int(58 * (1 - (y - y0) / max(y1 - y0, 1)))
        gd.line((x0, y, x1, y), fill=(245, 158, 11, a))
    _GRAD_CACHE[key] = g
    return g


def draw_equity(img, values, total, area=(EQ_X0, EQ_Y0, EQ_X1, EQ_Y1),
                months=True, labels=True):
    x0, y0, x1, y1 = area
    base = img.convert("RGBA")

    def yy(v):
        return y1 - (y1 - y0) * (v - EQ_LO) / (EQ_HI - EQ_LO)

    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    # grid + labels
    for val in range(800, 1051, 50):
        y = yy(val)
        od.line((x0, y, x1, y), fill=(30, 38, 50, 190), width=1)
        if labels:
            od.text((x0 - 12, y - 9), str(val), font=font(F_REG, 14),
                    fill=(120, 130, 145, 225), anchor="rm")

    # baseline
    yb = yy(1000)
    for x in range(x0, x1, 26):
        od.line((x, yb, min(x + 13, x1), yb), fill=(120, 130, 145, 150), width=2)

    if len(values) > 1:
        pts = [
            (x0 + (x1 - x0) * i / max(total - 1, 1), yy(v))
            for i, v in enumerate(values)
        ]

        # soft gradient under the curve
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).polygon(
            pts + [(pts[-1][0], y1), (x0, y1)], fill=255)
        base.alpha_composite(Image.composite(
            gradient_for((x0, y0, x1, y1)),
            Image.new("RGBA", img.size, (0, 0, 0, 0)),
            mask,
        ))

        # glow + line
        od.line(pts, fill=(245, 158, 11, 55), width=10, joint="curve")
        od.line(pts, fill=(245, 158, 11, 255), width=3, joint="curve")

        cx, cy = pts[-1]
        od.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=(245, 158, 11, 55))
        od.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=(255, 255, 255, 255))

    base.alpha_composite(ov)
    img.paste(base, (0, 0))

    if months:
        d = ImageDraw.Draw(img)
        for frac, label in ((0, "JAN"), (0.25, "APR"), (0.5, "JUL"),
                            (0.75, "OCT"), (1, "DEC")):
            x = x0 + (x1 - x0) * frac
            d.line((x, y1 + 4, x, y1 + 10), fill=LINE, width=1)
            anchor = "lm" if frac == 0 else ("rm" if frac == 1 else "mm")
            d.text((x, y1 + 12), label, font=font(F_BOLD, 13),
                   fill=(120, 130, 145), anchor=anchor)


def compose_chart(native, eq, done, t, frac, wr, pf, avg, curve, idx, total):
    img = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(img)

    # progress bar
    d.rectangle((0, 0, W, 8), fill=(30, 38, 50, 255))
    d.rectangle((0, 0, max(0, int(W * frac)), 8), fill=ORANGE + (255,))

    # name / strategy
    d.text((56, 118), "TRENDRIDER", font=font(F_BOLD, 30), fill=TEXT)
    d.text((286, 126), "20/50 EMA CROSS", font=font(F_BOLD, 19), fill=ORANGE)
    d.text((56, 162), "EUR/USD  \u00b7  H1  \u00b7  2024  \u00b7  DEMO",
           font=font(F_REG, 18), fill=MUTED)

    # balance / P&L
    pnl = eq - 1000.0
    d.text((56, 216), "BALANCE", font=font(F_BOLD, 14), fill=MUTED)
    d.text((52, 234), f"\u20ac{eq:,.2f}", font=font(F_BOLD, 46),
           fill=TEXT if eq >= 1000 else RED)
    d.text((620, 216), "P&L", font=font(F_BOLD, 14), fill=MUTED)
    sign = "+" if pnl >= 0 else "\u2212"
    d.text((616, 238), f"{sign}\u20ac{abs(pnl):,.2f}", font=font(F_BOLD, 40),
           fill=GREEN if pnl >= 0 else RED)

    # one small stats line
    if wr is None:
        stats = f"{done} trades  \u00b7  {dt(t):%d %b}  \u00b7  win \u2014  \u00b7  PF \u2014  \u00b7  avg \u2014"
    else:
        stats = (f"{done} trades  \u00b7  {dt(t):%d %b}  \u00b7  "
                 f"win {wr:.1f}%  \u00b7  PF {pf:.2f}  \u00b7  "
                 f"avg {sign}\u20ac{abs(avg):,.2f}")
    d.text((56, 324), stats, font=font(F_REG, 17), fill=MUTED)

    # chart band
    c = native.crop((native.width - CROP_W, 0, native.width, CROP_H))
    band = c.resize((W, BAND_H), Image.LANCZOS)
    img.paste(band, (0, BAND_Y))
    d.line((0, BAND_Y - 1, W, BAND_Y - 1), fill=LINE, width=1)
    d.line((0, BAND_Y + BAND_H, W, BAND_Y + BAND_H), fill=LINE, width=1)

    # own date strip (native one is cropped away)
    window_days = CROP_W / 4.33 / 24.0
    for f in (0.0, 0.34, 0.67, 1.0):
        x = 8 + f * (W - 16)
        when = dt(t - (1 - f) * window_days * 86400000)
        anchor = "lm" if f == 0 else ("rm" if f == 1 else "mm")
        d.text((x, BAND_Y + BAND_H + 18), when.strftime("%d %b"),
               font=font(F_REG, 15), fill=(120, 130, 145), anchor=anchor)

    # equity
    d.text((56, 1032), "EQUITY CURVE", font=font(F_BOLD, 17), fill=MUTED)
    d.text((1024, 1034), "realized balance", font=font(F_REG, 14),
           fill=(120, 130, 145), anchor="ra")
    draw_equity(img, curve, total)

    d.text((56, 1580),
           "\u20ac1,000 start  \u00b7  EUR/USD H1  \u00b7  0.3 pip spread  \u00b7  \u20ac30/M commission",
           font=font(F_REG, 16), fill=(120, 130, 145))
    return img


def draw_equity_full(img, values, total):
    draw_equity(img, values, total)


# ---------------------------------------------------------------- cards

def new_card():
    return Image.new("RGB", (W, H), BG)


def draw_ghost_curve(img, values, area):
    """Faint full-year curve used as texture on the hook card."""
    x0, y0, x1, y1 = area
    lo = min(values) - 12
    hi = max(values) + 12

    def yy(v):
        return y1 - (y1 - y0) * (v - lo) / (hi - lo)

    pts = [
        (x0 + (x1 - x0) * i / max(len(values) - 1, 1), yy(v))
        for i, v in enumerate(values)
    ]
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.line(pts, fill=(239, 68, 68, 40), width=5, joint="curve")
    od.line(pts, fill=(239, 68, 68, 90), width=2, joint="curve")
    base = img.convert("RGBA")
    base.alpha_composite(ov)
    img.paste(base.convert("RGB"), (0, 0))


def draw_loss_grid(img, x, y, cols=5, rows=4, size=66, gap=10):
    """20 red blocks = 20 consecutive losing long trades."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for i in range(cols * rows):
        r, c = divmod(i, cols)
        bx = x + c * (size + gap)
        by = y + r * (size + gap)
        shade = 210 - (i * 3)
        od.rounded_rectangle(
            (bx, by, bx + size, by + size), radius=10,
            fill=(239, 68, 68, max(shade, 120)),
        )
        od.rounded_rectangle(
            (bx, by, bx + size, by + size), radius=10,
            outline=(255, 120, 120, 90), width=1,
        )
    base = img.convert("RGBA")
    base.alpha_composite(ov)
    img.paste(base.convert("RGB"), (0, 0))


def hook_card(full_curve):
    img = new_card()
    d = ImageDraw.Draw(img)
    d.rectangle((56, 300, 136, 304), fill=ORANGE)
    d.text((56, 330), "20/50 EMA CROSS  \u00b7  EUR/USD H1  \u00b7  2024",
           font=font(F_BOLD, 20), fill=MUTED)
    d.text((50, 390), "\u221222.3%", font=font(F_BOLD, 180), fill=RED)
    d.text((56, 650), "\u20ac222.94 lost on a", font=font(F_BOLD, 32), fill=TEXT)
    d.text((56, 700), "\u20ac1,000 demo account", font=font(F_BOLD, 32), fill=TEXT)
    draw_loss_grid(img, 56, 860)
    d.text((56, 1180), "20 long trades lost in a row",
           font=font(F_BOLD, 28), fill=TEXT)
    d.text((56, 1224), "every long from 23 Jan to 2 May",
           font=font(F_REG, 19), fill=MUTED)
    d.text((56, 1420), "113 trades  \u00b7  30.1% win rate  \u00b7  PF 0.69",
           font=font(F_REG, 21), fill=MUTED)
    d.text((56, 1470), "20/50 EMA cross  \u00b7  ATR stop  \u00b7  2:1  \u00b7  1% risk",
           font=font(F_REG, 17), fill=(120, 130, 145))
    return img


def results_card(full_curve):
    img = new_card()
    d = ImageDraw.Draw(img)
    d.text((56, 150), "2024 RESULT  \u00b7  EUR/USD H1  \u00b7  DEMO",
           font=font(F_BOLD, 19), fill=MUTED)
    d.text((50, 200), "\u221222.3%", font=font(F_BOLD, 150), fill=RED)
    d.text((56, 390), "\u2212\u20ac222.94 on a \u20ac1,000 account",
           font=font(F_BOLD, 27), fill=TEXT)
    d.line((56, 470, 1024, 470), fill=LINE, width=1)

    items = [
        ("TRADES", "113"),
        ("WIN RATE", "30.1%"),
        ("PROFIT FACTOR", "0.69"),
        ("MAX DRAWDOWN", "27.0%"),
        ("GREEN MONTHS", "3 / 12"),
        ("FEES", "\u2212\u20ac74.68"),
    ]
    for i, (label, value) in enumerate(items):
        col = i % 2
        row = i // 2
        x = 56 + col * 500
        y = 520 + row * 132
        d.text((x, y), label, font=font(F_BOLD, 13), fill=MUTED)
        color = RED if value.startswith("\u2212") else TEXT
        d.text((x, y + 22), value, font=font(F_BOLD, 34), fill=color)

    d.text((56, 950), "LONGS", font=font(F_BOLD, 13), fill=MUTED)
    d.text((56, 970), "\u2212\u20ac278.07", font=font(F_BOLD, 26), fill=RED)
    d.text((56, 1004), "20 losses in a row", font=font(F_REG, 15), fill=MUTED)
    d.text((560, 950), "SHORTS", font=font(F_BOLD, 13), fill=MUTED)
    d.text((560, 970), "+\u20ac55.13", font=font(F_BOLD, 26), fill=GREEN)

    d.text((56, 1050), "EQUITY 2024", font=font(F_BOLD, 15), fill=MUTED)
    draw_equity(img, full_curve, len(full_curve),
                area=(120, 1090, 1010, 1490))

    d.text((56, 1590),
           "20/50 EMA cross  \u00b7  ATR(14)\u00d71.5 stop  \u00b7  2:1 target  \u00b7  1% risk  \u00b7  demo",
           font=font(F_REG, 16), fill=(120, 130, 145))
    return img


def cost_card(full_curve):
    img = new_card()
    d = ImageDraw.Draw(img)
    d.text((56, 150), "WHERE THE LOSS CAME FROM", font=font(F_BOLD, 19),
           fill=MUTED)
    d.text((50, 200), "\u20ac75", font=font(F_BOLD, 150), fill=ORANGE)
    d.text((640, 200), "33%", font=font(F_BOLD, 150), fill=ORANGE)
    d.text((56, 390), "of the \u20ac223 loss was fees", font=font(F_BOLD, 31),
           fill=TEXT)
    d.text((56, 436), "= \u20ac0.66 per trade", font=font(F_REG, 21), fill=MUTED)

    # bar
    bx0, bx1, by, bh = 56, 1024, 520, 32
    d.rounded_rectangle((bx0, by, bx1, by + bh), radius=16, fill=(45, 55, 70))
    cut = bx0 + (bx1 - bx0) * 0.335
    d.rounded_rectangle((bx0, by, cut, by + bh), radius=16, fill=ORANGE)
    d.text((bx0, by + 48), "Fees  \u2212\u20ac74.68  \u00b7  33%",
           font=font(F_BOLD, 16), fill=ORANGE)
    d.text((940, by + 48), "Market  \u2212\u20ac148.26  \u00b7  67%",
           font=font(F_REG, 16), fill=MUTED, anchor="ra")

    boxes = [
        ("COMMISSION", "\u2212\u20ac34.92"),
        ("SWAP", "\u2212\u20ac39.76"),
        ("COST / TRADE", "\u2212\u20ac0.66"),
    ]
    for i, (label, value) in enumerate(boxes):
        x = 56 + i * 330
        d.rounded_rectangle((x, 650, x + 300, 790), radius=14, fill=PANEL)
        d.text((x + 20, 672), label, font=font(F_BOLD, 12), fill=MUTED)
        d.text((x + 20, 700), value, font=font(F_BOLD, 28), fill=RED)

    d.text((56, 860), "It lost \u20ac148 before costs.",
           font=font(F_BOLD, 36), fill=TEXT)
    d.text((56, 912), "\u20ac223 after.", font=font(F_BOLD, 36), fill=RED)
    d.text((56, 980), "Fees made it worse \u2014 they didn't cause it.",
           font=font(F_REG, 23), fill=MUTED)

    d.text((56, 1090), "EQUITY 2024", font=font(F_BOLD, 15), fill=MUTED)
    draw_equity(img, full_curve, len(full_curve),
                area=(120, 1130, 1010, 1520))

    d.text((56, 1580),
           "\u20ac1,000 start  \u00b7  0.3 pip spread  \u00b7  \u20ac30/M  \u00b7  113 trades",
           font=font(F_REG, 16), fill=(120, 130, 145))
    return img


# ---------------------------------------------------------------- render

def fade(img, n, total=8):
    if n >= total:
        return img
    return Image.blend(Image.new("RGB", img.size, BG), img, n / total)


def save_stills(frames):
    os.makedirs(STILLS, exist_ok=True)
    picks = {
        "hook": (0, 10),
        "chart_25": (1, 260),
        "chart_50": (1, 520),
        "chart_75": (1, 780),
        "chart_100": (1, 1039),
        "results": (2, 0),
        "cost": (3, 0),
    }
    for name, (kind, idx) in picks.items():
        img = frames[kind][idx]
        path = os.path.join(STILLS, f"{name}.png")
        img.convert("RGB").save(path)
        print("still", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--hook", choices=("a", "b", "c", "d", "e", "f"), default="a",
                    help="a=result-first b=curiosity c=streak d=name+year e=poster f=cut")
    ap.add_argument("--out", default=OUT, help="output mp4")
    ap.add_argument("--stills-dir", default=STILLS, help="output folder for --stills")
    args = ap.parse_args()
    stills_dir = os.path.abspath(args.stills_dir)
    out = os.path.abspath(args.out)

    rep, rep_path = load_report()
    print("report:", rep_path)
    hist = rep["history"]["items"]
    paths = sorted(glob.glob(os.path.join(CLEAN, "frame_*.png")))
    n = len(paths)
    rows = series(rep, n)
    full_curve = [r[1] for r in rows]
    print(f"frames: {n}")

    hook_maker = {"a": hook_result, "b": hook_curiosity, "c": hook_streak,
                  "d": hook_title, "e": hook_poster, "f": hook_cut}[args.hook]
    hook = hook_maker()
    results = results_card(full_curve)
    cost = cost_card(full_curve)

    if args.stills:
        os.makedirs(stills_dir, exist_ok=True)
        fade(hook, 10).save(os.path.join(stills_dir, "hook.png"))
        for name, idx in (("chart_25", 260), ("chart_50", 520),
                          ("chart_75", 780), ("chart_100", 1039)):
            t, eq, done = rows[idx]
            st = running_stats(hist, t)
            wr, pf, avg = st if st else (None, None, None)
            native = Image.open(paths[idx]).convert("RGB")
            img = compose_chart(
                native, eq, done, t, idx / (n - 1), wr, pf, avg,
                full_curve[:idx + 1], idx, n,
            ).convert("RGB")
            img.save(os.path.join(stills_dir, f"{name}.png"))
            print("still", name)
        results.save(os.path.join(stills_dir, "results.png"))
        cost.save(os.path.join(stills_dir, "cost.png"))
        print("still results, cost")
        return

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "slow", "-crf", "16",
        "-maxrate", "12M", "-bufsize", "24M",
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", out,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def emit(img, i):
        proc.stdin.write(img.convert("RGB").tobytes())
        if i % 100 == 0:
            print(f"  {i}", flush=True)

    i = 0
    for k in range(HOOK_FRAMES):
        if args.hook == "f":
            prog = int(round(20 * min(1.0, k / (HOOK_FRAMES - 4))))
            frame = hook_maker(prog)
        else:
            frame = hook
        emit(fade(frame, k), i)
        i += 1
    for idx in range(n):
        t, eq, done = rows[idx]
        st = running_stats(hist, t)
        wr, pf, avg = st if st else (None, None, None)
        native = Image.open(paths[idx]).convert("RGB")
        img = compose_chart(
            native, eq, done, t, idx / (n - 1), wr, pf, avg,
            full_curve[:idx + 1], idx, n,
        ).convert("RGB")
        emit(img, i)
        i += 1
    for k in range(RESULT_FRAMES):
        emit(fade(results, k), i)
        i += 1
    for k in range(COST_FRAMES):
        emit(fade(cost, k), i)
        i += 1

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg failed: {proc.returncode}")

    print(out)
    print(f"{i} frames  ·  {i / FPS:.2f}s")


if __name__ == "__main__":
    main()
