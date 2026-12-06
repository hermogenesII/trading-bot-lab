#!/usr/bin/env python3
"""
Builds the results card and monthly breakdown for the TrendRider 2024 video.

Numbers come straight from cTrader's exported backtest report
(Backtesting/report.html), so they always match the platform exactly.

Run:  python3 tools/make_cards.py
Out:  ~/TrendRiderCaptures/cards/*.png
"""

import datetime
import glob
import json
import os
import re

from PIL import Image, ImageDraw, ImageFont

# --------------------------------------------------------------------------
# Theme
# --------------------------------------------------------------------------
BG = (11, 15, 20)
PANEL = (17, 24, 39)
GRID = (31, 41, 55)
TEXT = (229, 231, 235)
MUTED = (156, 163, 175)
GREEN = (34, 197, 94)
RED = (239, 68, 68)
ORANGE = (245, 158, 11)
BAND = (245, 158, 11)

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")

OUT_DIR = os.path.expanduser("~/TrendRiderCaptures/cards")

W, H = 1920, 1080
PAD = 90


def font(path, size):
    return ImageFont.truetype(path, size)


def text(draw, xy, s, f, fill=TEXT, anchor="la"):
    draw.text(xy, s, font=f, fill=fill, anchor=anchor)


def money(v, dec=2):
    sign = "\u2212" if v < 0 else "+"
    return f"{sign}\u20ac{abs(v):,.{dec}f}"


def pct(v, dec=2):
    if abs(v) < 0.05:
        return f"0.{'0' * dec}%"
    sign = "\u2212" if v < 0 else "+"
    return f"{sign}{abs(v):.{dec}f}%"


# --------------------------------------------------------------------------
# Load the cTrader report
# --------------------------------------------------------------------------
def load_report():
    pattern = os.path.expanduser(
        "~/cAlgo/Data/cBots/TrendRiderBot/*/Backtesting/report.html"
    )
    # Use the most recently written report, not the lexicographically last
    # path: each cBot instance has its own folder, and the newest backtest can
    # land in any of them.
    path = max(glob.glob(pattern), key=os.path.getmtime)
    print(f"report: {path}")
    html = open(path, encoding="utf-8").read()
    blob = re.search(
        r'<script type="application/json" id="backtesting-report">(.*?)</script>',
        html, re.S,
    ).group(1)
    return json.loads(blob)


def monthly(trades):
    buckets = {}
    for t in trades:
        dt = datetime.datetime.utcfromtimestamp(t["closeTime"] / 1000)
        buckets.setdefault((dt.year, dt.month), []).append(t)

    rows, prev = [], 1000.0
    for key in sorted(buckets):
        net = sum(t["net"] for t in buckets[key])
        rows.append({
            "month": key[1],
            "pnl": net,
            "pct": net / prev * 100.0,
            "trades": len(buckets[key]),
            "balance": prev + net,
        })
        prev += net
    return rows


# --------------------------------------------------------------------------
# Card 1 — headline results
# --------------------------------------------------------------------------
def draw_results_card(rep, path):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    stats = rep["tradeStatistics"]
    main = rep["main"]
    equity = rep["equity"]

    roi = main["roi"]
    net = main["netProfit"]
    start = main["startingCapital"]
    end = main["endingBalance"]

    pf = stats["profitFactor"]["all"]
    trades = stats["totalTrades"]["all"]
    wins = stats["winningTrades"]["all"]
    avg = stats["averageTrade"]["all"]
    dd = equity["maxEquityDrawdownPercent"]

    costs = stats["commissions"]["all"] + stats["swaps"]["all"]

    # header
    text(d, (PAD, 62), "REPRODUCIBLE BACKTEST  \u00b7  01/01/2024 \u2013 31/12/2024",
         font(F_BOLD, 24), MUTED)
    text(d, (PAD, 104), "TrendRiderBot", font(F_BOLD, 72), TEXT)
    text(d, (PAD, 190), "EURUSD \u00b7 H1 \u00b7 20/50 EMA cross \u00b7 ATR stop \u00b7 1% risk",
         font(F_REG, 30), MUTED)

    # headline number
    text(d, (PAD, 240), pct(roi), font(F_BOLD, 176), RED)
    text(d, (PAD + 6, 440), f"{money(net)} on a \u20ac{start:,.0f} account",
         font(F_REG, 36), TEXT)

    # long vs short panel
    px, py, pw, ph = 1290, 246, 540, 252
    d.rounded_rectangle((px, py, px + pw, py + ph), 18, fill=PANEL)
    text(d, (px + 30, py + 22), "BY DIRECTION", font(F_BOLD, 21), MUTED)

    text(d, (px + 30, py + 66), "Long", font(F_REG, 26), MUTED)
    text(d, (px + 200, py + 58), money(stats["netProfit"]["long"]),
         font(F_BOLD, 40), RED)
    text(d, (px + 30, py + 116),
         f"PF {stats['profitFactor']['long']:.2f}   \u00b7   "
         f"{stats['totalTrades']['long']} trades",
         font(F_REG, 22), MUTED)

    text(d, (px + 30, py + 160), "Short", font(F_REG, 26), MUTED)
    text(d, (px + 200, py + 152), money(stats["netProfit"]["short"]),
         font(F_BOLD, 40), GREEN)
    text(d, (px + 30, py + 210),
         f"PF {stats['profitFactor']['short']:.2f}   \u00b7   "
         f"{stats['totalTrades']['short']} trades",
         font(F_REG, 22), MUTED)

    # equity curve
    sx0, sy0, sx1, sy1 = PAD, 590, W - PAD, 790
    text(d, (sx0, sy0 - 34), "EQUITY", font(F_BOLD, 20), MUTED)

    pts = equity["points"]
    lo = min(min(p["minEquity"], p["balance"]) for p in pts)
    hi = max(max(p["maxEquity"], p["balance"]) for p in pts)
    span = max(hi - lo, 1e-9)

    def x_of(i):
        return sx0 + (sx1 - sx0) * i / (len(pts) - 1)

    def y_of(v):
        return sy1 - (sy1 - sy0) * (v - lo) / span

    for frac in (0.0, 0.5, 1.0):
        y = sy0 + (sy1 - sy0) * frac
        d.line((sx0, y, sx1, y), fill=GRID, width=1)

    y_start = y_of(start)
    for x in range(sx0, sx1, 14):
        d.line((x, y_start, x + 7, y_start), fill=(75, 85, 99), width=2)

    # intra-trade equity band
    top_edge = [(x_of(i), y_of(p["maxEquity"])) for i, p in enumerate(pts)]
    bottom_edge = [(x_of(i), y_of(p["minEquity"])) for i, p in enumerate(pts)][::-1]
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    bd.polygon(top_edge + bottom_edge, fill=(245, 158, 11, 38))
    img.paste(Image.alpha_composite(img.convert("RGBA"), band).convert("RGB"), (0, 0))

    line = [(x_of(i), y_of(p["balance"])) for i, p in enumerate(pts)]
    d.line(line, fill=ORANGE, width=4, joint="curve")
    d.ellipse((line[-1][0] - 7, line[-1][1] - 7,
               line[-1][0] + 7, line[-1][1] + 7), fill=ORANGE)

    text(d, (sx0, sy1 + 12), f"\u20ac{start:,.0f}", font(F_REG, 22), MUTED)
    text(d, (sx1, sy1 + 12), f"\u20ac{end:,.2f}", font(F_BOLD, 22), TEXT,
         anchor="ra")

    # stat tiles
    tiles = [
        ("PROFIT FACTOR", f"{pf:.2f}", TEXT),
        ("TRADES", f"{trades}", TEXT),
        ("WIN RATE", f"{wins / trades * 100:.1f}%", TEXT),
        ("MAX DRAWDOWN", f"{dd:.1f}%", RED),
        ("COSTS", money(costs), RED),
        ("AVG TRADE", money(avg), RED),
    ]
    gap = 24
    tw = (W - 2 * PAD - gap * (len(tiles) - 1)) / len(tiles)
    ty, th = 840, 126
    for i, (label, value, color) in enumerate(tiles):
        x = PAD + i * (tw + gap)
        d.rounded_rectangle((x, ty, x + tw, ty + th), 16, fill=PANEL)
        text(d, (x + 24, ty + 20), label, font(F_BOLD, 18), MUTED)
        text(d, (x + 24, ty + 50), value, font(F_BOLD, 44), color)

    text(d, (PAD, 1000),
         "Demo account \u00b7 spread 0.3 pip \u00b7 commission \u20ac30/M \u00b7 "
         "data: Spotware m1 \u00b7 visual mode, 1 frame / 6 bars",
         font(F_REG, 21), MUTED)

    img.save(path)


# --------------------------------------------------------------------------
# Card 2 — monthly breakdown
# --------------------------------------------------------------------------
def draw_monthly_card(rows, path):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    text(d, (PAD, 62), "2024 BY MONTH", font(F_BOLD, 24), MUTED)
    text(d, (PAD, 100), "Where the money went", font(F_BOLD, 64), TEXT)

    best = max(rows, key=lambda r: r["pct"])
    worst = min(rows, key=lambda r: r["pct"])
    text(d, (PAD, 186),
         f"Best {best['month']:02d} {pct(best['pct'])}   \u00b7   "
         f"Worst {worst['month']:02d} {pct(worst['pct'])}",
         font(F_REG, 28), MUTED)

    cx0, cx1 = PAD + 10, W - PAD - 10
    top, bottom = 300, 750
    zero = top + (bottom - top) * 0.30
    vmax = max(abs(r["pct"]) for r in rows) * 1.18

    def y_of(v):
        if v >= 0:
            return zero - (bottom - top) * 0.30 * (v / vmax)
        return zero + (bottom - top) * 0.70 * (-v / vmax)

    d.line((cx0, zero, cx1, zero), fill=(75, 85, 99), width=2)

    n = len(rows)
    slot = (cx1 - cx0) / n
    bw = slot * 0.52

    for i, r in enumerate(rows):
        cx = cx0 + slot * (i + 0.5)
        y = y_of(r["pct"])
        color = GREEN if r["pnl"] > 0 else RED
        d.rounded_rectangle((cx - bw / 2, min(y, zero), cx + bw / 2, max(y, zero)),
                            6, fill=color)
        label = pct(r["pct"], 1)
        if r["pnl"] >= 0:
            text(d, (cx, y - 16), label, font(F_BOLD, 24), color, anchor="ms")
        else:
            text(d, (cx, y + 16), label, font(F_BOLD, 24), color, anchor="ma")
        text(d, (cx, bottom + 26), f"{r['month']:02d}", font(F_BOLD, 26), TEXT,
             anchor="ma")
        text(d, (cx, bottom + 62), f"{r['trades']}t", font(F_REG, 20), MUTED,
             anchor="ma")

    sy = 890
    d.rounded_rectangle((PAD, sy, W - PAD, sy + 92), 16, fill=PANEL)
    cells = [
        ("JAN\u2013DEC", money(rows[-1]["balance"] - 1000.0), RED),
        ("ENDING BALANCE", f"\u20ac{rows[-1]['balance']:,.2f}", TEXT),
        ("GREEN MONTHS", f"{sum(1 for r in rows if r['pnl'] > 0)}/12", GREEN),
        ("TRADES", f"{sum(r['trades'] for r in rows)}", TEXT),
    ]
    cw = (W - 2 * PAD) / len(cells)
    for i, (label, value, color) in enumerate(cells):
        x = PAD + i * cw + 30
        text(d, (x, sy + 18), label, font(F_BOLD, 18), MUTED)
        text(d, (x, sy + 44), value, font(F_BOLD, 38), color)

    text(d, (PAD, 1006),
         "Net of commission and swap. Months with no closed trades carry "
         "the previous balance.",
         font(F_REG, 21), MUTED)

    img.save(path)


# --------------------------------------------------------------------------
# Card 0 — hook
# --------------------------------------------------------------------------
def draw_hook_card(rep, path):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    main = rep["main"]
    stats = rep["tradeStatistics"]
    equity = rep["equity"]

    roi = main["roi"]
    costs = stats["commissions"]["all"] + stats["swaps"]["all"]
    net = main["netProfit"]

    text(d, (PAD, 150), "THE 20/50 EMA BOT  \u00b7  EURUSD H1  \u00b7  2024",
         font(F_BOLD, 28), MUTED)

    text(d, (PAD, 220), "It lost", font(F_BOLD, 104), TEXT)
    text(d, (PAD - 8, 320), pct(roi), font(F_BOLD, 250), RED)
    text(d, (PAD, 610), "in 2024.", font(F_BOLD, 104), TEXT)

    d.line((PAD, 780, W - PAD, 780), fill=GRID, width=2)

    text(d, (PAD, 820),
         f"{stats['totalTrades']['all']} trades  \u00b7  "
         f"{stats['winningTrades']['all'] / stats['totalTrades']['all'] * 100:.1f}% win rate  \u00b7  "
         f"{equity['maxEquityDrawdownPercent']:.1f}% max drawdown",
         font(F_REG, 34), MUTED)

    text(d, (PAD, 884),
         f"And \u20ac{abs(costs):.0f} of the \u20ac{abs(net):.0f} loss was fees.",
         font(F_BOLD, 40), ORANGE)

    img.save(path)


# --------------------------------------------------------------------------
# Card 1b — the rules
# --------------------------------------------------------------------------
def draw_rules_card(path):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    text(d, (PAD, 90), "THE RULES", font(F_BOLD, 26), MUTED)
    text(d, (PAD, 132), "What the bot actually does", font(F_BOLD, 68), TEXT)

    rows = [
        ("Signal", "20 EMA crosses 50 EMA on the last closed H1 bar"),
        ("Stop / target", "ATR(14) \u00d7 1.5 stop  \u00b7  2:1 reward-to-risk"),
        ("Sizing", "1% of equity risked per trade  \u00b7  3% daily loss cap"),
        ("Costs", "0.3 pip spread  \u00b7  \u20ac30/M commission  \u00b7  swap on"),
    ]

    y = 290
    for i, (label, detail) in enumerate(rows):
        d.rounded_rectangle((PAD, y, W - PAD, y + 140), 18, fill=PANEL)
        d.rounded_rectangle((PAD, y, PAD + 8, y + 140), 4, fill=ORANGE)
        text(d, (PAD + 40, y + 34), f"{i + 1:02d}", font(F_BOLD, 40), ORANGE)
        text(d, (PAD + 130, y + 30), label, font(F_BOLD, 38), TEXT)
        text(d, (PAD + 130, y + 82), detail, font(F_REG, 28), MUTED)
        y += 160

    text(d, (PAD, 990),
         "No martingale. No grid. One position at a time. Demo money only.",
         font(F_REG, 26), MUTED)

    img.save(path)


# --------------------------------------------------------------------------
# Card — the cost angle
# --------------------------------------------------------------------------
def draw_cost_card(rep, path):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    main = rep["main"]
    stats = rep["tradeStatistics"]
    net = main["netProfit"]
    commission = stats["commissions"]["all"]
    swap = stats["swaps"]["all"]
    costs = commission + swap
    trading = net - costs
    share = abs(costs) / abs(net) * 100.0
    per_trade = abs(costs) / stats["totalTrades"]["all"]

    text(d, (PAD, 78), "WHERE THE LOSS CAME FROM", font(F_BOLD, 26), MUTED)

    text(d, (PAD - 6, 112), f"\u20ac{abs(costs):.0f}", font(F_BOLD, 280), ORANGE)
    text(d, (PAD, 420), f"of the \u20ac{abs(net):.0f} loss was fees",
         font(F_BOLD, 58), TEXT)

    # share of the loss, right of the headline
    rx = 1420
    text(d, (rx, 150), f"{share:.0f}%", font(F_BOLD, 210), ORANGE)
    text(d, (rx + 6, 372), "of the loss", font(F_BOLD, 42), TEXT)
    text(d, (rx + 6, 430), f"= \u20ac{per_trade:.2f} per trade",
         font(F_REG, 34), MUTED)

    # stacked bar
    bx0, bx1, by, bh = PAD, W - PAD, 566, 46
    d.rounded_rectangle((bx0, by, bx1, by + bh), 12, fill=(55, 65, 81))
    cut = bx0 + (bx1 - bx0) * (share / 100.0)
    d.rounded_rectangle((bx0, by, cut, by + bh), 12, fill=ORANGE)

    text(d, (bx0, by + 66), f"Fees  {money(costs)}  \u00b7  {share:.0f}%",
         font(F_BOLD, 32), ORANGE)
    text(d, (bx1, by + 66),
         f"Market losses  {money(trading)}  \u00b7  {100 - share:.0f}%",
         font(F_REG, 32), MUTED, anchor="ra")

    # breakdown tiles
    tiles = [
        ("COMMISSION", money(commission)),
        ("SWAP", money(swap)),
        ("COST PER TRADE", f"\u2212\u20ac{per_trade:.2f}"),
        ("TRADES", f"{stats['totalTrades']['all']}"),
    ]
    gap = 24
    tw = (W - 2 * PAD - gap * (len(tiles) - 1)) / len(tiles)
    ty, th = 726, 150
    for i, (label, value) in enumerate(tiles):
        x = PAD + i * (tw + gap)
        d.rounded_rectangle((x, ty, x + tw, ty + th), 16, fill=PANEL)
        text(d, (x + 24, ty + 24), label, font(F_BOLD, 18), MUTED)
        text(d, (x + 24, ty + 62), value, font(F_BOLD, 50), RED if i < 3 else TEXT)

    text(d, (PAD, 940),
         "Every euro of commission and swap is charged on top of the market result.",
         font(F_REG, 26), MUTED)
    text(d, (PAD, 990),
         f"\u20ac1,000 start  \u00b7  EURUSD H1  \u00b7  "
         f"{stats['totalTrades']['all']} trades  \u00b7  "
         f"spread 0.3 pip  \u00b7  \u20ac30/M commission",
         font(F_REG, 21), MUTED)

    img.save(path)


# --------------------------------------------------------------------------
# Background plate for the chart segment
# --------------------------------------------------------------------------
def draw_chart_frame(path):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    text(d, (PAD, 54), "TRENDRIDERBOT  \u00b7  EURUSD H1  \u00b7  2024",
         font(F_BOLD, 26), MUTED)
    text(d, (PAD, 94), "The full year, one frame every 6 hours",
         font(F_BOLD, 52), TEXT)

    text(d, (PAD, 830),
         "Captured during a visual-mode backtest  \u00b7  "
         "1,040 frames  \u00b7  equity and trades update live",
         font(F_REG, 24), MUTED)
    text(d, (W - PAD, 830), "Demo account  \u00b7  \u20ac1,000",
         font(F_REG, 24), MUTED, anchor="ra")

    img.save(path)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rep = load_report()
    rows = monthly(rep["history"]["items"])
    draw_hook_card(rep, os.path.join(OUT_DIR, "hook_card.png"))
    draw_rules_card(os.path.join(OUT_DIR, "rules_card.png"))
    draw_results_card(rep, os.path.join(OUT_DIR, "results_card.png"))
    draw_monthly_card(rows, os.path.join(OUT_DIR, "monthly_card.png"))
    draw_chart_frame(os.path.join(OUT_DIR, "chart_frame.png"))
    draw_cost_card(rep, os.path.join(OUT_DIR, "cost_card.png"))
    print(f"{len(rep['history']['items'])} trades -> {OUT_DIR}")


if __name__ == "__main__":
    main()
