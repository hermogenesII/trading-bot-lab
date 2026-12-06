#!/usr/bin/env python3
"""
Build the 16:9 full-year TrendRider 2024 companion video.

Structure
    1.5 s  hook card (result + open loop)
   43.3 s  chart run, full year (1,040 frames at 24 fps)
    3.0 s  results card
    4.0 s  cost / verdict card

The chart crop is right-anchored and starts at x=500 of the native 2744x848
capture, which removes the bot's own left-side DrawStaticText HUD.

Usage
    /usr/bin/python3 tools/make_wide_full.py --stills
    /usr/bin/python3 tools/make_wide_full.py
"""

import argparse
import csv
import datetime
import glob
import json
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPORT = os.path.join(ROOT, "repro", "2024-eurusd-h1", "report.html")
CLEAN = os.path.expanduser("~/TrendRiderCaptures_clean")
OUT = os.path.join(ROOT, "trendrider_2024_16x9.mp4")
STILLS = os.path.join(ROOT, "preview_frames", "wide_full")

W, H = 1920, 1080
FPS = 24
HOOK_FRAMES = 36
RESULT_FRAMES = 72
COST_FRAMES = 96

CROP_X, CROP_Y = 560, 0
CROP_W, CROP_H = 2184, 740
BAND_Y = 150
BAND_H = round(CROP_H * W / CROP_W)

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


# ---------------------------------------------------------------- equity

EQ_LO, EQ_HI = 750.0, 1075.0
EQ_AREA = (120, 872, 1840, 1032)

_GRAD_CACHE = {}


def gradient_for(area):
    if area in _GRAD_CACHE:
        return _GRAD_CACHE[area]
    x0, y0, x1, y1 = area
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    for y in range(y0, y1):
        a = int(58 * (1 - (y - y0) / max(y1 - y0, 1)))
        gd.line((x0, y, x1, y), fill=(245, 158, 11, a))
    _GRAD_CACHE[area] = g
    return g


def draw_equity(img, values, total, area=EQ_AREA, months=True, labels=True):
    x0, y0, x1, y1 = area
    base = img.convert("RGBA")

    def yy(v):
        return y1 - (y1 - y0) * (v - EQ_LO) / (EQ_HI - EQ_LO)

    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    for val in (800, 900, 1000, 1050):
        y = yy(val)
        od.line((x0, y, x1, y), fill=(30, 38, 50, 190), width=1)
        if labels:
            od.text((x0 - 12, y - 7), str(val), font=font(F_REG, 11),
                    fill=(120, 130, 145, 225), anchor="rm")

    yb = yy(1000)
    for x in range(x0, x1, 26):
        od.line((x, yb, min(x + 13, x1), yb), fill=(120, 130, 145, 150), width=2)

    if len(values) > 2:
        pts = [
            (x0 + (x1 - x0) * i / max(total - 1, 1), yy(v))
            for i, v in enumerate(values)
        ]
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).polygon(
            pts + [(pts[-1][0], y1), (x0, y1)], fill=255)
        base.alpha_composite(Image.composite(
            gradient_for((x0, y0, x1, y1)),
            Image.new("RGBA", img.size, (0, 0, 0, 0)),
            mask,
        ))
        od.line(pts, fill=(245, 158, 11, 55), width=8, joint="curve")
        od.line(pts, fill=(245, 158, 11, 255), width=2, joint="curve")
        cx, cy = pts[-1]
        od.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=(245, 158, 11, 55))
        od.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(255, 255, 255, 255))

    base.alpha_composite(ov)
    img.paste(base, (0, 0))

    if months:
        d = ImageDraw.Draw(img)
        for frac, label in ((0, "JAN"), (0.25, "APR"), (0.5, "JUL"),
                            (0.75, "OCT"), (1, "DEC")):
            x = x0 + (x1 - x0) * frac
            anchor = "lm" if frac == 0 else ("rm" if frac == 1 else "mm")
            d.text((x, y1 + 8), label, font=font(F_BOLD, 10),
                   fill=(120, 130, 145), anchor=anchor)


# ---------------------------------------------------------------- chart frame

def compose_chart(native, eq, done, t, frac, wr, pf, avg, curve, total):
    img = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(img)

    d.rectangle((0, 0, W, 8), fill=(30, 38, 50, 255))
    d.rectangle((0, 0, max(0, int(W * frac)), 8), fill=ORANGE + (255,))

    d.text((64, 28), "TRENDRIDER", font=font(F_BOLD, 34), fill=TEXT)
    d.text((342, 38), "20/50 EMA CROSS", font=font(F_BOLD, 20), fill=ORANGE)
    d.text((64, 82), "EUR/USD  \u00b7  H1  \u00b7  2024  \u00b7  DEMO",
           font=font(F_REG, 18), fill=MUTED)

    pnl = eq - 1000.0
    sign = "+" if pnl >= 0 else "\u2212"
    d.text((1230, 24), "BALANCE", font=font(F_BOLD, 12), fill=MUTED)
    d.text((1226, 40), f"\u20ac{eq:,.2f}", font=font(F_BOLD, 44),
           fill=TEXT if eq >= 1000 else RED)
    d.text((1620, 24), "P&L", font=font(F_BOLD, 12), fill=MUTED)
    d.text((1616, 42), f"{sign}\u20ac{abs(pnl):,.2f}", font=font(F_BOLD, 40),
           fill=GREEN if pnl >= 0 else RED)

    if wr is None:
        stats = f"{done} trades  \u00b7  {dt(t):%d %b}  \u00b7  win \u2014  \u00b7  PF \u2014  \u00b7  avg \u2014"
    else:
        stats = (f"{done} trades  \u00b7  {dt(t):%d %b}  \u00b7  "
                 f"win {wr:.1f}%  \u00b7  PF {pf:.2f}  \u00b7  "
                 f"avg {sign}\u20ac{abs(avg):,.2f}")
    d.text((64, 118), stats, font=font(F_REG, 17), fill=MUTED)

    c = native.crop((CROP_X, CROP_Y, CROP_X + CROP_W, CROP_Y + CROP_H))
    band = c.resize((W, BAND_H), Image.LANCZOS)
    img.paste(band, (0, BAND_Y))
    d.line((0, BAND_Y - 1, W, BAND_Y - 1), fill=LINE, width=1)
    d.line((0, BAND_Y + BAND_H, W, BAND_Y + BAND_H), fill=LINE, width=1)

    window_days = CROP_W / 4.33 / 24.0
    for f in (0.0, 0.34, 0.67, 1.0):
        x = 8 + f * (W - 16)
        when = dt(t - (1 - f) * window_days * 86400000)
        anchor = "lm" if f == 0 else ("rm" if f == 1 else "mm")
        d.text((x, BAND_Y + BAND_H + 10), when.strftime("%d %b"),
               font=font(F_REG, 14), fill=(120, 130, 145), anchor=anchor)

    d.text((64, 842), "EQUITY CURVE", font=font(F_BOLD, 15), fill=MUTED)
    d.text((1856, 844), "realized balance", font=font(F_REG, 13),
           fill=(120, 130, 145), anchor="ra")
    draw_equity(img, curve, total)

    d.text((64, 1054),
           "\u20ac1,000 start  \u00b7  EUR/USD H1  \u00b7  0.3 pip spread  \u00b7  \u20ac30/M commission",
           font=font(F_REG, 13), fill=(120, 130, 145))
    return img


# ---------------------------------------------------------------- cards

def new_card():
    return Image.new("RGB", (W, H), BG)


def draw_open_loop(img, x, y, cols=10, rows=2, size=52, gap=10):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for i in range(cols * rows):
        r, c = divmod(i, cols)
        bx = x + c * (size + gap)
        by = y + r * (size + gap)
        shade = 210 - (i * 3)
        od.rounded_rectangle(
            (bx, by, bx + size, by + size), radius=9,
            fill=(239, 68, 68, max(shade, 120)),
        )
        od.rounded_rectangle(
            (bx, by, bx + size, by + size), radius=9,
            outline=(255, 120, 120, 90), width=1,
        )
    base = img.convert("RGBA")
    base.alpha_composite(ov)
    img.paste(base.convert("RGB"), (0, 0))


def hook_card():
    img = new_card()
    d = ImageDraw.Draw(img)
    d.rectangle((80, 160, 170, 164), fill=ORANGE)
    d.text((80, 196), "20/50 EMA CROSS  \u00b7  EUR/USD H1  \u00b7  2024",
           font=font(F_BOLD, 22), fill=MUTED)
    d.text((72, 250), "\u221222.3%", font=font(F_BOLD, 200), fill=RED)
    d.text((80, 500), "\u20ac222.94 lost on a \u20ac1,000", font=font(F_BOLD, 40),
           fill=TEXT)
    d.text((80, 552), "demo account", font=font(F_BOLD, 40), fill=TEXT)

    d.text((1010, 210), "EVERY LONG FROM 23 JAN", font=font(F_BOLD, 22), fill=MUTED)
    d.text((1010, 240), "TO 2 MAY LOST", font=font(F_BOLD, 22), fill=MUTED)
    draw_open_loop(img, 1010, 300)
    d.text((1010, 450), "20 in a row", font=font(F_BOLD, 74), fill=RED)
    d.text((1010, 548), "long trades, all losers", font=font(F_REG, 24),
           fill=MUTED)

    d.text((80, 700), "113 trades  \u00b7  30.1% win rate  \u00b7  PF 0.69",
           font=font(F_REG, 22), fill=MUTED)
    d.text((80, 748), "20/50 EMA cross  \u00b7  ATR stop  \u00b7  2:1  \u00b7  1% risk",
           font=font(F_REG, 17), fill=(120, 130, 145))
    return img


def results_card(full_curve):
    img = new_card()
    d = ImageDraw.Draw(img)
    d.text((80, 64), "2024 RESULT  \u00b7  EUR/USD H1  \u00b7  DEMO",
           font=font(F_BOLD, 19), fill=MUTED)
    d.text((72, 100), "\u221222.3%", font=font(F_BOLD, 160), fill=RED)
    d.text((80, 292), "\u2212\u20ac222.94 on a \u20ac1,000 account",
           font=font(F_BOLD, 28), fill=TEXT)
    d.line((80, 352, 1840, 352), fill=LINE, width=1)

    items = [
        ("TRADES", "113"),
        ("WIN RATE", "30.1%"),
        ("PROFIT FACTOR", "0.69"),
        ("MAX DRAWDOWN", "27.0%"),
        ("GREEN MONTHS", "3 / 12"),
        ("FEES", "\u2212\u20ac74.68"),
    ]
    for i, (label, value) in enumerate(items):
        col = i % 3
        row = i // 3
        x = 80 + col * 600
        y = 392 + row * 122
        d.text((x, y), label, font=font(F_BOLD, 12), fill=MUTED)
        color = RED if value.startswith("\u2212") else TEXT
        d.text((x, y + 20), value, font=font(F_BOLD, 34), fill=color)

    d.text((80, 664), "LONGS", font=font(F_BOLD, 12), fill=MUTED)
    d.text((80, 682), "\u2212\u20ac278.07", font=font(F_BOLD, 26), fill=RED)
    d.text((80, 716), "20 losses in a row", font=font(F_REG, 15), fill=MUTED)
    d.text((420, 664), "SHORTS", font=font(F_BOLD, 12), fill=MUTED)
    d.text((420, 682), "+\u20ac55.13", font=font(F_BOLD, 26), fill=GREEN)

    d.text((80, 766), "EQUITY 2024", font=font(F_BOLD, 14), fill=MUTED)
    draw_equity(img, full_curve, len(full_curve))

    d.text((80, 1046),
           "20/50 EMA cross  \u00b7  ATR(14)\u00d71.5 stop  \u00b7  2:1 target  \u00b7  1% risk  \u00b7  demo",
           font=font(F_REG, 13), fill=(120, 130, 145))
    return img


def cost_card(full_curve):
    img = new_card()
    d = ImageDraw.Draw(img)
    d.text((80, 64), "WHERE THE LOSS CAME FROM", font=font(F_BOLD, 19),
           fill=MUTED)
    d.text((72, 100), "\u20ac75", font=font(F_BOLD, 160), fill=ORANGE)
    d.text((760, 100), "33%", font=font(F_BOLD, 160), fill=ORANGE)
    d.text((80, 292), "of the \u20ac223 loss was fees", font=font(F_BOLD, 30),
           fill=TEXT)
    d.text((80, 332), "= \u20ac0.66 per trade", font=font(F_REG, 20), fill=MUTED)

    bx0, bx1, by, bh = 80, 1840, 392, 30
    d.rounded_rectangle((bx0, by, bx1, by + bh), radius=15, fill=(45, 55, 70))
    cut = bx0 + (bx1 - bx0) * 0.335
    d.rounded_rectangle((bx0, by, cut, by + bh), radius=15, fill=ORANGE)
    d.text((bx0, by + 44), "Fees  \u2212\u20ac74.68  \u00b7  33%",
           font=font(F_BOLD, 15), fill=ORANGE)
    d.text((bx1, by + 44), "Market  \u2212\u20ac148.26  \u00b7  67%",
           font=font(F_REG, 15), fill=MUTED, anchor="ra")

    boxes = [
        ("COMMISSION", "\u2212\u20ac34.92"),
        ("SWAP", "\u2212\u20ac39.76"),
        ("COST / TRADE", "\u2212\u20ac0.66"),
    ]
    for i, (label, value) in enumerate(boxes):
        x = 80 + i * 600
        d.rounded_rectangle((x, 500, x + 560, 620), radius=12, fill=PANEL)
        d.text((x + 20, 520), label, font=font(F_BOLD, 12), fill=MUTED)
        d.text((x + 20, 546), value, font=font(F_BOLD, 28), fill=RED)

    d.text((80, 662), "It lost \u20ac148 before costs.",
           font=font(F_BOLD, 34), fill=TEXT)
    d.text((80, 706), "\u20ac223 after.", font=font(F_BOLD, 34), fill=RED)
    d.text((80, 758), "Fees made it worse \u2014 they didn't cause it.",
           font=font(F_REG, 21), fill=MUTED)

    d.text((80, 806), "EQUITY 2024", font=font(F_BOLD, 14), fill=MUTED)
    draw_equity(img, full_curve, len(full_curve))

    d.text((80, 1046),
           "\u20ac1,000 start  \u00b7  0.3 pip spread  \u00b7  \u20ac30/M  \u00b7  113 trades",
           font=font(F_REG, 13), fill=(120, 130, 145))
    return img


# ---------------------------------------------------------------- render

def load_jan_equity():
    """Balance path from 1 Jan to the 23 Jan peak, one point per closed trade."""
    path = os.path.join(ROOT, "repro", "2024-eurusd-h1", "trades.csv")
    with open(path) as f:
        rows = list(csv.DictReader(f))
    peak = datetime.datetime(2024, 1, 23, 15, 36)
    pts = [(datetime.datetime(2024, 1, 1), 1000.0)]
    for r in rows:
        close = datetime.datetime.fromisoformat(r["close_time"])
        if close > peak:
            break
        pts.append((close, float(r["balance"])))
    return pts


def hook_cut_wide(count=20):
    """16:9 version of the cut hook: year + live balance on the left, truncated
    equity on the right. `count` is animation progress 0-20."""
    img = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(img)
    equity = load_jan_equity()
    progress = max(0, min(count, 20)) / 20

    # ---- left block ----
    d.text((90, 178), "DEMO BACKTEST  \u00b7  NO REAL MONEY",
           font=font(F_BOLD, 20), fill=MUTED)
    d.text((80, 232), "2024", font=font(F_BOLD, 260), fill=ORANGE)
    d.text((90, 512), "EMA CROSS  \u00b7  EUR/USD  \u00b7  H1",
           font=font(F_REG, 36), fill=MUTED)
    d.text((90, 604), "BALANCE", font=font(F_BOLD, 16), fill=(92, 104, 120))
    d.text((90, 884), "113 trades  \u00b7  \u20ac1,000 demo  \u00b7  Spotware",
           font=font(F_REG, 20), fill=(120, 130, 145))

    # ---- chart panel ----
    x0, x1 = 900, 1830
    y0, y1 = 300, 800
    cut_x = 1600
    t0 = equity[0][0]
    span = (equity[-1][0] - t0).total_seconds()
    vals = [v for _, v in equity]
    vmin, vmax = min(vals) - 8, max(vals) + 8

    def xx(t):
        return x0 + (cut_x - x0) * (t - t0).total_seconds() / span

    def yy(v):
        return y1 - (y1 - y0) * (v - vmin) / (vmax - vmin)

    for level in (990, 1010, 1030, 1050):
        gy = yy(level)
        d.line((x0, gy, x1, gy), fill=(23, 30, 40), width=2)
        label = f"\u20ac{level:,.0f}"
        tw = d.textlength(label, font=font(F_REG, 18))
        d.text((x0 - tw - 16, gy - 11), label, font=font(F_REG, 18),
               fill=(92, 104, 120))
    d.line((x0, yy(1000), x1, yy(1000)), fill=(48, 61, 78), width=2)

    for label, t in (("1 JAN", datetime.datetime(2024, 1, 1)),
                     ("8 JAN", datetime.datetime(2024, 1, 8)),
                     ("15 JAN", datetime.datetime(2024, 1, 15)),
                     ("22 JAN", datetime.datetime(2024, 1, 22))):
        tx = xx(t)
        d.line((tx, y1, tx, y1 + 8), fill=(48, 61, 78), width=2)
        tw = d.textlength(label, font=font(F_REG, 18))
        d.text((tx - tw / 2, y1 + 16), label, font=font(F_REG, 18),
               fill=(92, 104, 120))

    pts = [(x0, yy(equity[0][1]))]
    for t, v in equity[1:]:
        pts.append((xx(t), pts[-1][1]))
        pts.append((xx(t), yy(v)))
    pts[-2] = (cut_x - 18, pts[-2][1])
    pts[-1] = (cut_x - 18, pts[-1][1])
    pts.append((cut_x, pts[-1][1]))

    n_seg = len(pts) - 1
    upto = max(0, int(round(progress * n_seg)))
    tip = pts[max(upto, 0)]
    tip_val = vmin + (y1 - tip[1]) / (y1 - y0) * (vmax - vmin)

    if upto > 0:
        seg = pts[: upto + 1]
        area = seg + [(seg[-1][0], y1), (x0, y1)]
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).polygon(area, fill=(34, 197, 94, 40))
        img.alpha_composite(ov)
        d = ImageDraw.Draw(img)
        d.line(seg, fill=(34, 197, 94, 255), width=9, joint="curve")

    d.text((90, 626), f"\u20ac{tip_val:,.2f}", font=font(F_BOLD, 64), fill=TEXT)

    if progress >= 0.95:
        impact = count >= 19
        wall = (239, 68, 68, 255)
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).line(
            (cut_x, y0 - 10, cut_x, y1),
            fill=(239, 68, 68, 120 if impact else 70),
            width=34 if impact else 20,
        )
        img.alpha_composite(glow)
        if impact:
            img.alpha_composite(Image.new("RGBA", img.size, (239, 68, 68, 16)))
        d = ImageDraw.Draw(img)
        d.line((cut_x, y0 - 10, cut_x, y1), fill=wall,
               width=13 if impact else 7)
        ex, ey = cut_x, pts[-1][1]
        ring = 26 if impact else 19
        d.ellipse((ex - ring, ey - ring, ex + ring, ey + ring),
                  outline=(239, 68, 68, 110), width=3)
        d.ellipse((ex - 12, ey - 12, ex + 12, ey + 12), fill=wall)
        d.text((cut_x - 96, y1 + 46), "23 JAN", font=font(F_BOLD, 24), fill=RED)

    d.text((cut_x + 44, (y0 + y1) // 2 - 10), "FEB \u2014 DEC 2024",
           font=font(F_REG, 19), fill=(44, 56, 72))
    return img.convert("RGB")


def fade(img, n, total=8):
    if n >= total:
        return img
    return Image.blend(Image.new("RGB", img.size, BG), img, n / total)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--hook", choices=("a", "f"), default="a",
                    help="a=result-first (default), f=the cut")
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()
    out = os.path.abspath(args.out)

    rep, rep_path = load_report()
    print("report:", rep_path)
    hist = rep["history"]["items"]
    paths = sorted(glob.glob(os.path.join(CLEAN, "frame_*.png")))
    n = len(paths)
    rows = series(rep, n)
    full_curve = [r[1] for r in rows]
    print(f"frames: {n}")

    hook_maker = hook_card if args.hook == "a" else hook_cut_wide
    hook = hook_maker()
    results = results_card(full_curve)
    cost = cost_card(full_curve)

    if args.stills:
        os.makedirs(STILLS, exist_ok=True)
        fade(hook, 10).save(os.path.join(STILLS, "hook.png"))
        for name, idx in (("chart_25", 260), ("chart_50", 520),
                          ("chart_75", 780), ("chart_100", 1039)):
            t, eq, done = rows[idx]
            st = running_stats(hist, t)
            wr, pf, avg = st if st else (None, None, None)
            native = Image.open(paths[idx]).convert("RGB")
            img = compose_chart(
                native, eq, done, t, idx / (n - 1), wr, pf, avg,
                full_curve[:idx + 1], n,
            ).convert("RGB")
            img.save(os.path.join(STILLS, f"{name}.png"))
            print("still", name)
        results.save(os.path.join(STILLS, "results.png"))
        cost.save(os.path.join(STILLS, "cost.png"))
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
            full_curve[:idx + 1], n,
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
    print(f"{i} frames  \u00b7  {i / FPS:.2f}s")


if __name__ == "__main__":
    main()
