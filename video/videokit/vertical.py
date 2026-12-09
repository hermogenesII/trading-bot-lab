"""1080x1920 (9:16) layout: chart run, cards and hooks.

Geometry only. Every value inside the copy comes from a `Run`.
"""

import datetime
from dataclasses import dataclass

from PIL import Image, ImageDraw

from . import beats, chart, equity, stats, theme, widgets

W, H = 1080, 1920
FPS = 24
HOOK_FRAMES = 36
HOOK_HOLD = 8
RESULT_FRAMES = 72
COST_FRAMES = 96
HOLD_FRAMES = 20
END_FRAMES = 84

# The plot area of a 2744x848 capture ends at the price axis border. Cropping
# there drops the axis column and its pipette subscripts; chart.band erases the
# measure bracket, the quick-trade widget and the bot's HUD that sit inside it.
CROP_X = 444
CROP_W = 2184
CROP_H = 782
BAND_Y = 380
BAND_H = round(CROP_H * W / CROP_W)

PX_PER_BAR = 4.33

EQ_CHART = (120, 880, 1010, 1520)
EQ_RESULTS = (120, 1090, 1010, 1490)
EQ_COST = (120, 1130, 1010, 1520)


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

    d.text((56, 118), run.brand.upper(), font=theme.bold(30), fill=theme.TEXT)
    d.text((286, 126), run.strategy_label, font=theme.bold(19),
           fill=theme.ORANGE)
    d.text((56, 162), run.identity_line, font=theme.regular(18),
           fill=theme.MUTED)

    pnl = eq - run.starting_capital
    d.text((56, 216), "BALANCE", font=theme.bold(14), fill=theme.MUTED)
    d.text((52, 234), theme.eur(eq), font=theme.bold(46),
           fill=theme.TEXT if eq >= run.starting_capital else theme.RED)
    d.text((620, 216), "P&L", font=theme.bold(14), fill=theme.MUTED)
    sign = "+" if pnl >= 0 else theme.MINUS
    d.text((616, 238), f"{sign}\u20ac{abs(pnl):,.2f}", font=theme.bold(40),
           fill=theme.GREEN if pnl >= 0 else theme.RED)

    if wr is None:
        line = (f"{done} trades  {theme.DOT}  {stats.dt(t):%d %b}  {theme.DOT}  "
                f"win \u2014  {theme.DOT}  PF \u2014  {theme.DOT}  avg \u2014")
    else:
        line = (f"{done} trades  {theme.DOT}  {stats.dt(t):%d %b}  {theme.DOT}  "
                f"win {wr:.1f}%  {theme.DOT}  PF {stats.pf_text(pf, done)}  {theme.DOT}  "
                f"avg {sign}\u20ac{abs(avg):,.2f}")
    d.text((56, 324), line, font=theme.regular(17), fill=theme.MUTED)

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
        d.text((x, BAND_Y + BAND_H + 18), when.strftime("%d %b"),
               font=theme.regular(15), fill=(120, 130, 145), anchor=anchor)

    img = beats.paint(img, beats.active(beat_list or [], stats.dt(t)),
                      28, BAND_Y + BAND_H - 22, scale=1.0)

    d.text((56, 840), "EQUITY CURVE", font=theme.bold(19), fill=theme.MUTED)
    d.text((1024, 842), "realized balance", font=theme.regular(16),
           fill=(120, 130, 145), anchor="ra")
    equity.draw(img, curve, total, EQ_CHART, axis.lo, axis.hi, axis.ticks,
                axis.months, equity.VERTICAL)

    d.text((56, 1580), run.cost_footer, font=theme.regular(16),
           fill=(120, 130, 145))
    return img


# ---------------------------------------------------------------- cards

def results_card(run, curve, axis):
    img = new_card()
    d = ImageDraw.Draw(img)
    d.text((56, 150),
           f"{run.year} RESULT  {theme.DOT}  {run.instrument} {run.timeframe}"
           f"  {theme.DOT}  {run.demo_label}",
           font=theme.bold(19), fill=theme.MUTED)
    d.text((50, 200), theme.signed_pct(run.roi, 1),
           font=theme.bold(150), fill=theme.RED)
    d.text((56, 390),
           f"{theme.signed_eur(run.net)} on a "
           f"\u20ac{run.starting_capital:,.0f} account",
           font=theme.bold(27), fill=theme.TEXT)
    d.line((56, 470, 1024, 470), fill=theme.LINE, width=1)

    items = [
        ("TRADES", str(run.trade_count)),
        ("WIN RATE", f"{run.win_rate:.1f}%"),
        ("PROFIT FACTOR", stats.pf_text(run.profit_factor, run.trade_count)),
        ("MAX DRAWDOWN", f"{abs(run.max_drawdown):.1f}%"),
        ("GREEN MONTHS", f"{run.green_months} / {run.month_count}"),
        ("FEES", theme.signed_eur(run.fees)),
    ]
    for i, (label, value) in enumerate(items):
        col, row = i % 2, i // 2
        x, y = 56 + col * 500, 520 + row * 132
        d.text((x, y), label, font=theme.bold(13), fill=theme.MUTED)
        color = theme.RED if value.startswith(theme.MINUS) else theme.TEXT
        d.text((x, y + 22), value, font=theme.bold(34), fill=color)

    streak = _streak_text(run)
    d.text((56, 950), "LONGS", font=theme.bold(13), fill=theme.MUTED)
    d.text((56, 970), theme.signed_eur(run.long_net), font=theme.bold(26),
           fill=theme.RED if run.long_net < 0 else theme.GREEN)
    d.text((56, 1004),
           f"{len(streak)} losses in a row" if streak
           else f"{run.long_trades} trades",
           font=theme.regular(15), fill=theme.MUTED)
    d.text((560, 950), "SHORTS", font=theme.bold(13), fill=theme.MUTED)
    d.text((560, 970), theme.signed_eur(run.short_net), font=theme.bold(26),
           fill=theme.GREEN if run.short_net >= 0 else theme.RED)

    d.text((56, 1050), f"EQUITY {run.year}", font=theme.bold(15),
           fill=theme.MUTED)
    equity.draw(img, curve, len(curve), EQ_RESULTS, axis.lo, axis.hi,
                axis.ticks, axis.months, equity.VERTICAL)

    d.text((56, 1590), run.strategy_params_full, font=theme.regular(16),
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

    d.text((56, 150), "WHERE THE LOSS CAME FROM" if losing
           else "WHERE THE GAIN WENT",
           font=theme.bold(19), fill=theme.MUTED)
    d.text((50, 200), f"\u20ac{round(fees):,.0f}", font=theme.bold(150),
           fill=theme.ORANGE)
    d.text((640, 200), f"{share_int}%", font=theme.bold(150),
           fill=theme.ORANGE)
    d.text((56, 390),
           f"of the \u20ac{round(net):,.0f} {'loss' if losing else 'gain'} "
           f"was fees" if losing else
           f"of the \u20ac{round(net):,.0f} gain went to fees",
           font=theme.bold(31), fill=theme.TEXT)
    d.text((56, 436), f"= \u20ac{per_trade:.2f} per trade",
           font=theme.regular(21), fill=theme.MUTED)

    bx0, bx1, by, bh = 56, 1024, 520, 32
    d.rounded_rectangle((bx0, by, bx1, by + bh), radius=16,
                        fill=(45, 55, 70))
    cut = bx0 + (bx1 - bx0) * bar_fraction
    d.rounded_rectangle((bx0, by, cut, by + bh), radius=16,
                        fill=theme.ORANGE)
    d.text((bx0, by + 48),
           f"Fees  {theme.signed_eur(run.fees)}  {theme.DOT}  {share_int}%",
           font=theme.bold(16), fill=theme.ORANGE)
    d.text((940, by + 48),
           f"Market  {theme.signed_eur(run.gross)}  {theme.DOT}  "
           f"{100 - share_int}%",
           font=theme.regular(16), fill=theme.MUTED, anchor="ra")

    boxes = [
        ("COMMISSION", theme.signed_eur(run.commissions)),
        ("SWAP", theme.signed_eur(run.swaps)),
        ("COST / TRADE", f"{theme.MINUS}\u20ac{per_trade:.2f}"),
    ]
    for i, (label, value) in enumerate(boxes):
        x = 56 + i * 330
        d.rounded_rectangle((x, 650, x + 300, 790), radius=14,
                            fill=theme.PANEL)
        d.text((x + 20, 672), label, font=theme.bold(12), fill=theme.MUTED)
        d.text((x + 20, 700), value, font=theme.bold(28), fill=theme.RED)

    if losing:
        d.text((56, 860),
               f"It lost \u20ac{round(gross):,.0f} before costs.",
               font=theme.bold(36), fill=theme.TEXT)
        d.text((56, 912), f"\u20ac{round(net):,.0f} after.",
               font=theme.bold(36), fill=theme.RED)
    else:
        d.text((56, 860),
               f"It made \u20ac{round(gross):,.0f} before costs.",
               font=theme.bold(36), fill=theme.TEXT)
        d.text((56, 912), f"\u20ac{round(net):,.0f} after.",
               font=theme.bold(36), fill=theme.GREEN)
    d.text((56, 980),
           run.verdict.get(
               "cost_line",
               "Fees made it worse \u2014 they didn't cause it." if losing
               else "Fees took a slice \u2014 they didn't decide it.",
           ),
           font=theme.regular(23), fill=theme.MUTED)

    d.text((56, 1090), f"EQUITY {run.year}", font=theme.bold(15),
           fill=theme.MUTED)
    equity.draw(img, curve, len(curve), EQ_COST, axis.lo, axis.hi,
                axis.ticks, axis.months, equity.VERTICAL)

    d.text((56, 1580), run.short_footer, font=theme.regular(16),
           fill=(120, 130, 145))
    return img


# ---------------------------------------------------------------- end card

def end_card(run):
    """Where to check the numbers. Sending people here is the point."""
    img = new_card()
    d = ImageDraw.Draw(img)
    widgets.eyebrow(d, "DEMO BACKTEST  \u00b7  NO REAL MONEY")

    d.text((50, 520), "CHECK", font=theme.bold(150), fill=theme.TEXT)
    d.text((50, 680), "THE RUN", font=theme.bold(150), fill=theme.ORANGE)

    d.line((56, 890, 1024, 890), fill=theme.LINE, width=1)
    d.text((56, 928), "Source, settings and every trade:",
           font=theme.regular(27), fill=theme.MUTED)
    d.text((56, 972), theme.REPO, font=theme.bold(34), fill=theme.TEXT)

    d.line((56, 1054, 1024, 1054), fill=theme.LINE, width=1)
    d.text((56, 1092),
           f"{run.strategy_label}  {theme.DOT}  {run.instrument} "
           f"{run.timeframe}  {theme.DOT}  {run.year}",
           font=theme.regular(21), fill=theme.MUTED)
    d.text((56, 1136),
           f"{theme.signed_eur(run.net)}  {theme.DOT}  {run.trade_count} trades"
           f"  {theme.DOT}  PF {stats.pf_text(run.profit_factor, run.trade_count)}",
           font=theme.bold(23),
           fill=theme.RED if run.net < 0 else theme.GREEN)

    d.text((56, 1620), "Not financial advice.", font=theme.regular(18),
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
    )
    d.text((50, 390), theme.signed_pct(run.roi, 1), font=theme.bold(180),
           fill=theme.RED if run.net < 0 else theme.GREEN)
    verb = "lost on a" if run.net < 0 else "gained on a"
    d.text((56, 650), f"{theme.eur(abs(run.net))} {verb}",
           font=theme.bold(32), fill=theme.TEXT)
    d.text((56, 700), f"\u20ac{run.starting_capital:,.0f} demo account",
           font=theme.bold(32), fill=theme.TEXT)

    streak = _streak_text(run)
    widgets.loss_grid(img, 56, 860, len(streak) if streak else 0)
    rid = ImageDraw.Draw(img)
    rid.text((56, 1180), run.lots_description, font=theme.bold(28),
             fill=theme.TEXT)
    if streak:
        rid.text((56, 1224),
                 f"every long from {theme.day_month(streak[0].close)} to "
                 f"{theme.day_month(streak[-1].close)}",
                 font=theme.regular(19), fill=theme.MUTED)
    rid.text((56, 1420),
             f"{run.trade_count} trades  {theme.DOT}  {run.win_rate:.1f}% "
             f"win rate  {theme.DOT}  PF {stats.pf_text(run.profit_factor, run.trade_count)}",
             font=theme.regular(21), fill=theme.MUTED)
    rid.text((56, 1470), run.strategy_params_line, font=theme.regular(17),
             fill=theme.DIM)
    return img


def hook_curiosity(run):
    img = new_card()
    d = ImageDraw.Draw(img)
    widgets.eyebrow(
        d,
        f"{run.strategy_label}  {theme.DOT}  {run.instrument} {run.timeframe}"
        f"  {theme.DOT}  {run.year}",
    )
    peak_time, peak_balance = run.peak_point()
    peak_roi = (peak_balance / run.starting_capital - 1) * 100
    d.text((50, 390), theme.signed_pct(peak_roi, 1), font=theme.bold(180),
           fill=theme.GREEN)
    d.text((56, 650), f"peak in {peak_time:%B}", font=theme.bold(32),
           fill=theme.TEXT)
    d.text((56, 700),
           f"\u20ac{run.starting_capital:,.0f} {theme.ARROW} "
           f"\u20ac{peak_balance:,.0f}",
           font=theme.regular(24), fill=theme.MUTED)

    streak = _streak_text(run)
    widgets.loss_grid(img, 56, 860, len(streak) if streak else 0)
    rid = ImageDraw.Draw(img)
    if streak:
        rid.text((56, 1180), f"Then {len(streak)} long trades",
                 font=theme.bold(34), fill=theme.TEXT)
        rid.text((56, 1226), "lost in a row.", font=theme.bold(34),
                 fill=theme.TEXT)
        rid.text((56, 1290),
                 f"{theme.day_month(streak[0].close)} {theme.ARROW} "
                 f"{theme.day_month(streak[-1].close)}",
                 font=theme.regular(22), fill=theme.MUTED)
    rid.text((56, 1420),
             f"{run.trade_count} trades  {theme.DOT}  {run.year}  "
             f"{theme.DOT}  demo",
             font=theme.regular(21), fill=theme.MUTED)
    rid.text((56, 1470), run.strategy_params_line, font=theme.regular(17),
             fill=theme.DIM)
    return img


def hook_streak(run):
    img = new_card()
    d = ImageDraw.Draw(img)
    widgets.eyebrow(
        d,
        f"{run.strategy_label}  {theme.DOT}  {run.instrument} {run.timeframe}"
        f"  {theme.DOT}  {run.year}",
    )
    streak = _streak_text(run)
    n = len(streak) if streak else 0
    d.text((44, 370), str(n), font=theme.bold(300), fill=theme.RED)
    d.text((56, 690), "LONG LOSSES", font=theme.bold(58), fill=theme.TEXT)
    d.text((56, 760), "IN A ROW", font=theme.bold(62), fill=theme.TEXT)
    widgets.loss_grid(img, 56, 900, n)
    rid = ImageDraw.Draw(img)
    if streak:
        rid.text((56, 1240),
                 f"{theme.day_month_upper(streak[0].close)} {theme.ARROW} "
                 f"{theme.day_month_upper(streak[-1].close)}",
                 font=theme.bold(30), fill=theme.MUTED)
    rid.text((56, 1296), f"{run.trade_count} trades  {theme.DOT}  demo",
             font=theme.regular(22), fill=theme.MUTED)
    rid.text((56, 1470),
             f"ATR stop  {theme.DOT}  {run.reward_risk}:1  {theme.DOT}  "
             f"{run.risk_percent}% risk",
             font=theme.regular(17), fill=theme.DIM)
    return img


def hook_title(run):
    img = new_card()
    d = ImageDraw.Draw(img)
    widgets.eyebrow(d, "DEMO BACKTEST  \u00b7  NO REAL MONEY")
    d.text((52, 400), run.brand, font=theme.bold(132), fill=theme.TEXT)
    d.text((56, 570), run.strategy_soft, font=theme.regular(36),
           fill=theme.MUTED)
    d.rectangle((56, 660, 1024, 662), fill=(42, 53, 67))
    d.text((46, 700), str(run.year), font=theme.bold(300), fill=theme.ORANGE)
    d.text((56, 1060),
           f"{run.instrument}  {theme.DOT}  {run.timeframe}  {theme.DOT}  "
           f"full year",
           font=theme.regular(34), fill=theme.MUTED)
    d.text((56, 1470), run.source_line, font=theme.regular(19),
           fill=theme.DIM)
    return img


def hook_poster(run):
    img = new_card()
    d = ImageDraw.Draw(img)
    widgets.eyebrow(d, "DEMO BACKTEST  \u00b7  NO REAL MONEY")
    d.text((50, 386), run.poster_title, font=theme.bold(112),
           fill=theme.TEXT)
    d.rectangle((56, 536, 210, 543), fill=theme.ORANGE)
    d.text((56, 574),
           f"{run.fast_ema}/{run.slow_ema}  {theme.DOT}  {run.instrument}"
           f"  {theme.DOT}  {run.timeframe}",
           font=theme.regular(34), fill=theme.MUTED)
    d.text((34, 690), str(run.year), font=theme.bold(420), fill=theme.ORANGE)
    d.text((56, 1120), "FULL YEAR BACKTEST", font=theme.bold(42),
           fill=theme.MUTED)
    d.text((56, 1470), run.source_line, font=theme.regular(20),
           fill=theme.DIM)
    return img


def hook_cut(run, count=20):
    """Real balance to the high-water mark, then a hard cut. No result after."""
    img = new_card().convert("RGBA")
    d = ImageDraw.Draw(img)
    path = run.peak_path
    progress = max(0, min(count, 20)) / 20

    widgets.eyebrow(d, "DEMO BACKTEST  \u00b7  NO REAL MONEY", bar=False)
    d.text((50, 366), str(run.year), font=theme.bold(240), fill=theme.ORANGE)
    d.text((56, 618),
           f"{run.poster_title}  {theme.DOT}  {run.instrument}  "
           f"{theme.DOT}  {run.timeframe}",
           font=theme.regular(34), fill=theme.MUTED)

    x0, x1 = 150, 1024
    y0, y1 = 770, 1360
    cut_x = 780
    t0 = path[0][0]
    span = (path[-1][0] - t0).total_seconds()

    values = [v for _, v in path]
    vmin, vmax = min(values) - 8, max(values) + 8

    def xx(when):
        return x0 + (cut_x - x0) * (when - t0).total_seconds() / span

    def yy(value):
        return y1 - (y1 - y0) * (value - vmin) / (vmax - vmin)

    d.text((56, 690), "BALANCE", font=theme.bold(15), fill=(92, 104, 120))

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
        tw = d.textlength(label, font=theme.regular(18))
        d.text((x0 - tw - 16, gy - 11), label, font=theme.regular(18),
               fill=(92, 104, 120))
    d.line((x0, yy(run.starting_capital), x1, yy(run.starting_capital)),
           fill=(48, 61, 78), width=2)

    tick = t0
    while tick < path[-1][0]:
        label = theme.day_month_upper(tick)
        tx = xx(tick)
        d.line((tx, y1, tx, y1 + 8), fill=(48, 61, 78), width=2)
        tw = d.textlength(label, font=theme.regular(18))
        d.text((tx - tw / 2, y1 + 16), label, font=theme.regular(18),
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
        d.line(drawn, fill=(34, 197, 94, 255), width=8, joint="curve")

    d.text((54, 708), theme.eur(tip_value), font=theme.bold(40),
           fill=theme.TEXT)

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
            img.alpha_composite(
                Image.new("RGBA", img.size, (239, 68, 68, 16))
            )
        d = ImageDraw.Draw(img)
        d.line((cut_x, y0 - 10, cut_x, y1), fill=wall,
               width=13 if impact else 7)
        ex, ey = cut_x, points[-1][1]
        ring = 26 if impact else 19
        d.ellipse((ex - ring, ey - ring, ex + ring, ey + ring),
                  outline=(239, 68, 68, 110), width=3)
        d.ellipse((ex - 12, ey - 12, ex + 12, ey + 12), fill=wall)
        d.text((cut_x - 96, y1 + 46), theme.day_month_upper(path[-1][0]),
               font=theme.bold(24), fill=theme.RED)

    peak_time = path[-1][0]
    next_month = (peak_time.replace(day=1) + datetime.timedelta(days=32))
    next_month = next_month.replace(day=1)
    after = f"{next_month:%b}".upper()
    end = f"{run.end:%b}".upper()
    d.text((cut_x + 42, (y0 + y1) // 2 - 10),
           f"{after} {theme.DASH} {end} {run.year}",
           font=theme.regular(19), fill=(44, 56, 72))

    d.text((56, 1508), run.source_line, font=theme.regular(20),
           fill=theme.DIM)
    return img.convert("RGB")


HOOKS = {
    "a": hook_result,
    "b": hook_curiosity,
    "c": hook_streak,
    "d": hook_title,
    "e": hook_poster,
    "f": hook_cut,
}

ANIMATED_HOOKS = {"f"}


def make_hook(run, key):
    return HOOKS[key](run)


def make_hook_frame(run, key, progress):
    if key in ANIMATED_HOOKS:
        return hook_cut(run, progress)
    return HOOKS[key](run)
