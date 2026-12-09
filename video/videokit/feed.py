"""1080x1350 (4:5) feed layout: chart run, cards and hooks.

Instagram/Facebook feed portrait. Same story as 9:16, compressed: the chart
band is shorter and the cards use a 3-column stat grid so the whole arc fits in
1350 px. Geometry only; every value comes from a `Run`.
"""

import datetime
from dataclasses import dataclass

from PIL import Image, ImageDraw

from . import beats, chart, equity, stats, theme, widgets

W, H = 1080, 1350
FPS = 24
HOOK_FRAMES = 36
HOOK_HOLD = 8
RESULT_FRAMES = 72
COST_FRAMES = 96
HOLD_FRAMES = 20
END_FRAMES = 84

# Same plot-area crop as 9:16. A narrower crop leaves the candles in a band a
# third of the height, because the capture's price scale covers the whole
# window rather than the part the crop keeps.
CROP_X = 444
CROP_W = 2184
CROP_H = 782
BAND_Y = 316
BAND_H = round(CROP_H * W / CROP_W)

PX_PER_BAR = 4.33

EQ_CHART = (120, 806, 1010, 1150)
EQ_RESULTS = (120, 786, 1010, 1060)
EQ_COST = (120, 856, 1010, 1130)


@dataclass
class Axis:
    lo: float
    hi: float
    ticks: list
    months: list


def axis_for(run, curve):
    lo, hi = stats.equity_bounds(curve)
    return Axis(
        lo=lo,
        hi=hi,
        ticks=stats.ticks(lo, hi, 50),
        months=stats.month_axis(run.start, run.end),
    )


def new_card():
    return Image.new("RGB", (W, H), theme.BG)


def fade(img, n, total=8):
    if n >= total:
        return img
    return Image.blend(Image.new("RGB", img.size, theme.BG), img, n / total)


def _streak_text(run):
    streak = run.long_loss_streak
    if len(streak) >= 3:
        return streak
    return []


# ---------------------------------------------------------------- chart run

def compose_chart(run, native, eq, done, t, frac, wr, pf, avg,
                  curve, total, axis, beat_list=None):
    if beat_list is None:
        beat_list = beats.for_run(run)
    img = Image.new("RGBA", (W, H), theme.BG + (255,))
    d = ImageDraw.Draw(img)

    d.rectangle((0, 0, W, 8), fill=(30, 38, 50, 255))
    d.rectangle((0, 0, max(0, int(W * frac)), 8), fill=theme.ORANGE + (255,))

    d.text((56, 92), run.brand.upper(), font=theme.bold(28), fill=theme.TEXT)
    d.text((274, 100), run.strategy_label, font=theme.bold(18),
           fill=theme.ORANGE)
    d.text((56, 132), run.identity_line, font=theme.regular(17),
           fill=theme.MUTED)

    pnl = eq - run.starting_capital
    d.text((56, 176), "BALANCE", font=theme.bold(13), fill=theme.MUTED)
    d.text((52, 192), theme.eur(eq), font=theme.bold(42),
           fill=theme.TEXT if eq >= run.starting_capital else theme.RED)
    d.text((620, 176), "P&L", font=theme.bold(13), fill=theme.MUTED)
    sign = "+" if pnl >= 0 else theme.MINUS
    d.text((616, 196), f"{sign}\u20ac{abs(pnl):,.2f}", font=theme.bold(36),
           fill=theme.GREEN if pnl >= 0 else theme.RED)

    if wr is None:
        line = (f"{done} trades  {theme.DOT}  {stats.dt(t):%d %b}  {theme.DOT}  "
                f"win \u2014  {theme.DOT}  PF \u2014  {theme.DOT}  avg \u2014")
    else:
        line = (f"{done} trades  {theme.DOT}  {stats.dt(t):%d %b}  {theme.DOT}  "
                f"win {wr:.1f}%  {theme.DOT}  PF {stats.pf_text(pf, done)}  {theme.DOT}  "
                f"avg {sign}\u20ac{abs(avg):,.2f}")
    d.text((56, 262), line, font=theme.regular(16), fill=theme.MUTED)

    band = chart.band(native, CROP_X, CROP_W, CROP_H)
    band = band.resize((W, BAND_H), Image.LANCZOS)
    img.paste(band, (0, BAND_Y))
    d.line((0, BAND_Y - 1, W, BAND_Y - 1), fill=theme.LINE, width=1)
    d.line((0, BAND_Y + BAND_H, W, BAND_Y + BAND_H), fill=theme.LINE, width=1)

    window_days = CROP_W / PX_PER_BAR / stats.bars_per_day(run.timeframe)
    for fraction in (0.0, 0.34, 0.67, 1.0):
        x = 8 + fraction * (W - 16)
        when = stats.dt(t - (1 - fraction) * window_days * 86400000)
        anchor = "lm" if fraction == 0 else ("rm" if fraction == 1 else "mm")
        d.text((x, BAND_Y + BAND_H + 16), when.strftime("%d %b"),
               font=theme.regular(14), fill=(120, 130, 145), anchor=anchor)

    img = beats.paint(img, beats.active(beat_list or [], stats.dt(t)),
                      28, BAND_Y + BAND_H - 22, scale=1.0)

    d.text((56, 770), "EQUITY CURVE", font=theme.bold(18), fill=theme.MUTED)
    d.text((1024, 772), "realized balance", font=theme.regular(15),
           fill=(120, 130, 145), anchor="ra")
    equity.draw(img, curve, total, EQ_CHART, axis.lo, axis.hi, axis.ticks,
                axis.months, equity.VERTICAL)

    d.text((56, 1196), run.cost_footer, font=theme.regular(15),
           fill=(120, 130, 145))
    return img


# ---------------------------------------------------------------- cards

def results_card(run, curve, axis):
    img = new_card()
    d = ImageDraw.Draw(img)
    d.text((56, 100),
           f"{run.year} RESULT  {theme.DOT}  {run.instrument} {run.timeframe}"
           f"  {theme.DOT}  {run.demo_label}",
           font=theme.bold(17), fill=theme.MUTED)
    d.text((50, 140), theme.signed_pct(run.roi, 1),
           font=theme.bold(132), fill=theme.RED)
    d.text((56, 300),
           f"{theme.signed_eur(run.net)} on a "
           f"\u20ac{run.starting_capital:,.0f} account",
           font=theme.bold(24), fill=theme.TEXT)
    d.line((56, 360, 1024, 360), fill=theme.LINE, width=1)

    items = [
        ("TRADES", str(run.trade_count)),
        ("WIN RATE", f"{run.win_rate:.1f}%"),
        ("PROFIT FACTOR", stats.pf_text(run.profit_factor, run.trade_count)),
        ("MAX DRAWDOWN", f"{abs(run.max_drawdown):.1f}%"),
        ("GREEN MONTHS", f"{run.green_months} / {run.month_count}"),
        ("FEES", theme.signed_eur(run.fees)),
    ]
    for i, (label, value) in enumerate(items):
        col, row = i % 3, i // 3
        x, y = 56 + col * 330, 400 + row * 118
        d.text((x, y), label, font=theme.bold(12), fill=theme.MUTED)
        color = theme.RED if value.startswith(theme.MINUS) else theme.TEXT
        d.text((x, y + 20), value, font=theme.bold(30), fill=color)

    streak = _streak_text(run)
    d.text((56, 660), "LONGS", font=theme.bold(12), fill=theme.MUTED)
    d.text((56, 680), theme.signed_eur(run.long_net), font=theme.bold(24),
           fill=theme.RED if run.long_net < 0 else theme.GREEN)
    d.text((56, 712),
           f"{len(streak)} losses in a row" if streak
           else f"{run.long_trades} trades",
           font=theme.regular(14), fill=theme.MUTED)
    d.text((560, 660), "SHORTS", font=theme.bold(12), fill=theme.MUTED)
    d.text((560, 680), theme.signed_eur(run.short_net), font=theme.bold(24),
           fill=theme.GREEN if run.short_net >= 0 else theme.RED)

    d.text((56, 760), f"EQUITY {run.year}", font=theme.bold(14),
           fill=theme.MUTED)
    equity.draw(img, curve, len(curve), EQ_RESULTS, axis.lo, axis.hi,
                axis.ticks, axis.months, equity.VERTICAL)

    d.text((56, 1116), run.strategy_params_full, font=theme.regular(15),
           fill=(120, 130, 145))
    return img


def cost_card(run, curve, axis):
    img = new_card()
    d = ImageDraw.Draw(img)

    fees = abs(run.fees)
    net = abs(run.net)
    gross = abs(run.gross)
    per_trade = fees / max(run.trade_count, 1)
    share = fees / max(net, 0.01) * 100
    share_int = int(round(share))
    bar_fraction = round(share, 1) / 100
    losing = run.net < 0

    d.text((56, 100), "WHERE THE LOSS CAME FROM" if losing
           else "WHERE THE GAIN WENT",
           font=theme.bold(17), fill=theme.MUTED)
    d.text((50, 140), f"\u20ac{round(fees):,.0f}", font=theme.bold(122),
           fill=theme.ORANGE)
    d.text((620, 140), f"{share_int}%", font=theme.bold(122),
           fill=theme.ORANGE)
    d.text((56, 300),
           f"of the \u20ac{round(net):,.0f} {'loss' if losing else 'gain'} "
           f"was fees" if losing else
           f"of the \u20ac{round(net):,.0f} gain went to fees",
           font=theme.bold(27), fill=theme.TEXT)
    d.text((56, 342), f"= \u20ac{per_trade:.2f} per trade",
           font=theme.regular(19), fill=theme.MUTED)

    bx0, bx1, by, bh = 56, 1024, 400, 28
    d.rounded_rectangle((bx0, by, bx1, by + bh), radius=14,
                        fill=(45, 55, 70))
    cut = bx0 + (bx1 - bx0) * bar_fraction
    d.rounded_rectangle((bx0, by, cut, by + bh), radius=14,
                        fill=theme.ORANGE)
    d.text((bx0, by + 42),
           f"Fees  {theme.signed_eur(run.fees)}  {theme.DOT}  {share_int}%",
           font=theme.bold(14), fill=theme.ORANGE)
    d.text((940, by + 42),
           f"Market  {theme.signed_eur(run.gross)}  {theme.DOT}  "
           f"{100 - share_int}%",
           font=theme.regular(14), fill=theme.MUTED, anchor="ra")

    boxes = [
        ("COMMISSION", theme.signed_eur(run.commissions)),
        ("SWAP", theme.signed_eur(run.swaps)),
        ("COST / TRADE", f"{theme.MINUS}\u20ac{per_trade:.2f}"),
    ]
    for i, (label, value) in enumerate(boxes):
        x = 56 + i * 330
        d.rounded_rectangle((x, 500, x + 300, 620), radius=14,
                            fill=theme.PANEL)
        d.text((x + 20, 520), label, font=theme.bold(11), fill=theme.MUTED)
        d.text((x + 20, 546), value, font=theme.bold(26), fill=theme.RED)

    if losing:
        d.text((56, 660),
               f"It lost \u20ac{round(gross):,.0f} before costs.",
               font=theme.bold(30), fill=theme.TEXT)
        d.text((56, 704), f"\u20ac{round(net):,.0f} after.",
               font=theme.bold(30), fill=theme.RED)
    else:
        d.text((56, 660),
               f"It made \u20ac{round(gross):,.0f} before costs.",
               font=theme.bold(30), fill=theme.TEXT)
        d.text((56, 704), f"\u20ac{round(net):,.0f} after.",
               font=theme.bold(30), fill=theme.GREEN)
    d.text((56, 760),
           run.verdict.get(
               "cost_line",
               "Fees made it worse \u2014 they didn't cause it." if losing
               else "Fees took a slice \u2014 they didn't decide it.",
           ),
           font=theme.regular(20), fill=theme.MUTED)

    d.text((56, 830), f"EQUITY {run.year}", font=theme.bold(14),
           fill=theme.MUTED)
    equity.draw(img, curve, len(curve), EQ_COST, axis.lo, axis.hi,
                axis.ticks, axis.months, equity.VERTICAL)

    d.text((56, 1186), run.short_footer, font=theme.regular(15),
           fill=(120, 130, 145))
    return img


# ---------------------------------------------------------------- end card

def end_card(run):
    """Where to check the numbers. Sending people here is the point."""
    img = new_card()
    d = ImageDraw.Draw(img)
    widgets.eyebrow(d, "DEMO BACKTEST  \u00b7  NO REAL MONEY",
                    bar_y=250, text_y=280)

    d.text((50, 400), "CHECK", font=theme.bold(104), fill=theme.TEXT)
    d.text((50, 512), "THE RUN", font=theme.bold(104), fill=theme.ORANGE)

    d.line((56, 668, 1024, 668), fill=theme.LINE, width=1)
    d.text((56, 700), "Source, settings and every trade:",
           font=theme.regular(24), fill=theme.MUTED)
    d.text((56, 740), theme.REPO, font=theme.bold(31), fill=theme.TEXT)

    d.line((56, 810, 1024, 810), fill=theme.LINE, width=1)
    d.text((56, 844),
           f"{run.strategy_label}  {theme.DOT}  {run.instrument} "
           f"{run.timeframe}  {theme.DOT}  {run.year}",
           font=theme.regular(19), fill=theme.MUTED)
    d.text((56, 882),
           f"{theme.signed_eur(run.net)}  {theme.DOT}  {run.trade_count} trades"
           f"  {theme.DOT}  PF {stats.pf_text(run.profit_factor, run.trade_count)}",
           font=theme.bold(21),
           fill=theme.RED if run.net < 0 else theme.GREEN)

    d.text((56, 1180), "Not financial advice.", font=theme.regular(17),
           fill=theme.DIM)
    return img


# ---------------------------------------------------------------- hooks

def hook_result(run):
    img = new_card()
    d = ImageDraw.Draw(img)
    widgets.eyebrow(
        d,
        f"{run.strategy_label}  {theme.DOT}  {run.instrument} {run.timeframe}"
        f"  {theme.DOT}  {run.year}",
        bar_y=134, text_y=150,
    )
    d.text((50, 240), theme.signed_pct(run.roi, 1), font=theme.bold(160),
           fill=theme.RED if run.net < 0 else theme.GREEN)
    verb = "lost on a" if run.net < 0 else "gained on a"
    d.text((56, 460), f"{theme.eur(abs(run.net))} {verb}",
           font=theme.bold(30), fill=theme.TEXT)
    d.text((56, 502), f"\u20ac{run.starting_capital:,.0f} demo account",
           font=theme.bold(30), fill=theme.TEXT)

    streak = _streak_text(run)
    widgets.loss_grid(img, 56, 600, len(streak) if streak else 0,
                      size=56, gap=9)
    rid = ImageDraw.Draw(img)
    rid.text((56, 910), run.lots_description, font=theme.bold(26),
             fill=theme.TEXT)
    if streak:
        rid.text((56, 952),
                 f"every long from {theme.day_month(streak[0].close)} to "
                 f"{theme.day_month(streak[-1].close)}",
                 font=theme.regular(18), fill=theme.MUTED)
    rid.text((56, 1100),
             f"{run.trade_count} trades  {theme.DOT}  {run.win_rate:.1f}% "
             f"win rate  {theme.DOT}  PF {stats.pf_text(run.profit_factor, run.trade_count)}",
             font=theme.regular(21), fill=theme.MUTED)
    rid.text((56, 1144), run.strategy_params_line, font=theme.regular(17),
             fill=theme.DIM)
    return img


def hook_streak(run):
    img = new_card()
    d = ImageDraw.Draw(img)
    widgets.eyebrow(
        d,
        f"{run.strategy_label}  {theme.DOT}  {run.instrument} {run.timeframe}"
        f"  {theme.DOT}  {run.year}",
        bar_y=94, text_y=110,
    )
    streak = _streak_text(run)
    n = len(streak) if streak else 0
    d.text((44, 150), str(n), font=theme.bold(260), fill=theme.RED)
    d.text((56, 440), "LONG LOSSES", font=theme.bold(46), fill=theme.TEXT)
    d.text((56, 496), "IN A ROW", font=theme.bold(48), fill=theme.TEXT)
    widgets.loss_grid(img, 56, 590, n, size=56, gap=9)
    rid = ImageDraw.Draw(img)
    if streak:
        rid.text((56, 900),
                 f"{theme.day_month_upper(streak[0].close)} {theme.ARROW} "
                 f"{theme.day_month_upper(streak[-1].close)}",
                 font=theme.bold(28), fill=theme.MUTED)
    rid.text((56, 950), f"{run.trade_count} trades  {theme.DOT}  demo",
             font=theme.regular(22), fill=theme.MUTED)
    rid.text((56, 1140),
             f"ATR stop  {theme.DOT}  {run.reward_risk}:1  {theme.DOT}  "
             f"{run.risk_percent}% risk",
             font=theme.regular(17), fill=theme.DIM)
    return img


def hook_cut(run, count=20):
    """Real balance to the high-water mark, then a hard cut. No result after."""
    img = new_card().convert("RGBA")
    d = ImageDraw.Draw(img)
    path = run.peak_path
    progress = max(0, min(count, 20)) / 20

    widgets.eyebrow(d, "DEMO BACKTEST  \u00b7  NO REAL MONEY", bar=False,
                    text_y=100)
    d.text((50, 140), str(run.year), font=theme.bold(200), fill=theme.ORANGE)
    d.text((56, 360),
           f"{run.poster_title}  {theme.DOT}  {run.instrument}  "
           f"{theme.DOT}  {run.timeframe}",
           font=theme.regular(28), fill=theme.MUTED)

    x0, x1 = 120, 1024
    y0, y1 = 500, 980
    cut_x = 790
    t0 = path[0][0]
    span = (path[-1][0] - t0).total_seconds()

    values = [v for _, v in path]
    vmin, vmax = min(values) - 8, max(values) + 8

    def xx(when):
        return x0 + (cut_x - x0) * (when - t0).total_seconds() / span

    def yy(value):
        return y1 - (y1 - y0) * (value - vmin) / (vmax - vmin)

    d.text((56, 412), "BALANCE", font=theme.bold(14), fill=(92, 104, 120))

    step = stats.nice_step((vmax - vmin) / 4)
    level = run.starting_capital - step / 2
    levels = []
    while level < vmax:
        if level > vmin:
            levels.append(level)
        level += step

    for level in levels:
        gy = yy(level)
        d.line((x0, gy, x1, gy), fill=(23, 30, 40), width=2)
        label = f"\u20ac{level:,.0f}"
        tw = d.textlength(label, font=theme.regular(16))
        d.text((x0 - tw - 14, gy - 10), label, font=theme.regular(16),
               fill=(92, 104, 120))
    d.line((x0, yy(run.starting_capital), x1, yy(run.starting_capital)),
           fill=(48, 61, 78), width=2)

    tick = t0
    while tick < path[-1][0]:
        label = theme.day_month_upper(tick)
        tx = xx(tick)
        d.line((tx, y1, tx, y1 + 7), fill=(48, 61, 78), width=2)
        tw = d.textlength(label, font=theme.regular(16))
        d.text((tx - tw / 2, y1 + 14), label, font=theme.regular(16),
               fill=(92, 104, 120))
        tick += datetime.timedelta(days=7)

    points = [(x0, yy(path[0][1]))]
    for when, value in path[1:]:
        points.append((xx(when), points[-1][1]))
        points.append((xx(when), yy(value)))
    points[-2] = (cut_x - 18, points[-2][1])
    points[-1] = (cut_x - 18, points[-1][1])
    points.append((cut_x, points[-1][1]))

    segments = len(points) - 1
    upto = max(0, int(round(progress * segments)))
    tip = points[max(upto, 0)]
    tip_value = vmin + (y1 - tip[1]) / (y1 - y0) * (vmax - vmin)

    if upto > 0:
        drawn = points[: upto + 1]
        area = drawn + [(drawn[-1][0], y1), (x0, y1)]
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(overlay).polygon(area, fill=(34, 197, 94, 40))
        img.alpha_composite(overlay)
        d = ImageDraw.Draw(img)
        d.line(drawn, fill=(34, 197, 94, 255), width=7, joint="curve")

    d.text((54, 428), theme.eur(tip_value), font=theme.bold(36),
           fill=theme.TEXT)

    if progress >= 0.95:
        impact = count >= 19
        wall = (239, 68, 68, 255)
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).line(
            (cut_x, y0 - 10, cut_x, y1),
            fill=(239, 68, 68, 120 if impact else 70),
            width=30 if impact else 18,
        )
        img.alpha_composite(glow)
        if impact:
            img.alpha_composite(
                Image.new("RGBA", img.size, (239, 68, 68, 16))
            )
        d = ImageDraw.Draw(img)
        d.line((cut_x, y0 - 10, cut_x, y1), fill=wall,
               width=12 if impact else 6)
        ex, ey = cut_x, points[-1][1]
        ring = 23 if impact else 17
        d.ellipse((ex - ring, ey - ring, ex + ring, ey + ring),
                  outline=(239, 68, 68, 110), width=3)
        d.ellipse((ex - 11, ey - 11, ex + 11, ey + 11), fill=wall)
        d.text((cut_x - 88, y1 + 40), theme.day_month_upper(path[-1][0]),
               font=theme.bold(22), fill=theme.RED)

    peak_time = path[-1][0]
    next_month = (peak_time.replace(day=1) + datetime.timedelta(days=32))
    next_month = next_month.replace(day=1)
    after = f"{next_month:%b}".upper()
    end = f"{run.end:%b}".upper()
    d.text((cut_x + 36, (y0 + y1) // 2 - 10),
           f"{after} {theme.DASH} {end} {run.year}",
           font=theme.regular(17), fill=(44, 56, 72))

    d.text((56, 1200), run.source_line, font=theme.regular(18),
           fill=theme.DIM)
    return img.convert("RGB")


HOOKS = {
    "a": hook_result,
    "c": hook_streak,
    "f": hook_cut,
}

ANIMATED_HOOKS = {"f"}


def make_hook(run, key):
    return HOOKS[key](run)


def make_hook_frame(run, key, progress):
    if key in ANIMATED_HOOKS:
        return hook_cut(run, progress)
    return HOOKS[key](run)
