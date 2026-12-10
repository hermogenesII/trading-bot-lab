"""Pure functions over a frozen run. No drawing, no file layout."""

import calendar
import datetime
import math
from collections import OrderedDict

import numpy as np


def dt(stamp):
    """cTrader millisecond timestamp -> naive UTC datetime."""
    return datetime.datetime.utcfromtimestamp(stamp / 1000)


def ms(when):
    """Naive UTC datetime -> cTrader millisecond timestamp."""
    return calendar.timegm(when.timetuple()) * 1000


def series_at(report, times):
    """`series`, for frames whose time is known exactly.

    A capture only knows the linear-time approximation used by `series`. A
    chart drawn from bars knows which bar each frame shows, so the balance and
    the closed-trade count are read at that bar instead of guessed between two
    endpoints.
    """
    points = report["equity"]["points"]
    ts = np.array([p["timestamp"] for p in points], dtype=float)
    bal = np.array([p["balance"] for p in points], dtype=float)
    closes = np.array(
        [h["closeTime"] for h in report["history"]["items"]], dtype=float
    )

    out = []
    for when in times:
        t = ms(when)
        idx = int(np.searchsorted(ts, t, side="right")) - 1
        eq = float(bal[max(idx, 0)])
        done = int((closes <= t).sum())
        out.append((t, eq, done))
    return out


def series(report, n):
    """Balance, P&L and closed-trade count for each captured frame.

    The mapping is linear in calendar time across the testing period, not in
    chart clock: that is the closest match between a capture frame and the
    report, and it is what the cards have always used.
    """
    points = report["equity"]["points"]
    t0 = report["main"]["testingPeriod"]["startDate"]
    t1 = max(report["main"]["testingPeriod"]["endDate"], points[-1]["timestamp"])
    ts = np.array([p["timestamp"] for p in points], dtype=float)
    bal = np.array([p["balance"] for p in points], dtype=float)
    closes = np.array(
        [h["closeTime"] for h in report["history"]["items"]], dtype=float
    )

    out = []
    for i in range(n):
        t = t0 + (t1 - t0) * i / max(n - 1, 1)
        idx = int(np.searchsorted(ts, t, side="right")) - 1
        eq = float(bal[max(idx, 0)])
        done = int((closes <= t).sum())
        out.append((t, eq, done))
    return out


def running_stats(history, t):
    """Win rate, profit factor and average net of every trade closed by `t`."""
    closed = [x for x in history if x["closeTime"] <= t]
    if not closed:
        return None
    wins = [x["net"] for x in closed if x["net"] > 0]
    losses = [x["net"] for x in closed if x["net"] <= 0]
    win_rate = len(wins) / len(closed) * 100
    gross_loss = abs(sum(losses))
    profit_factor = (sum(wins) / gross_loss) if gross_loss > 0 else 0.0
    average = sum(x["net"] for x in closed) / len(closed)
    return win_rate, profit_factor, average


PF_MIN_TRADES = 20


def pf_text(profit_factor, trades):
    """Profit factor as the cards print it, withheld until it means something.

    A ratio over a handful of trades is arithmetic, not evidence: the 2024 run
    reads PF 3.06 after three trades (two wins, one loss) and settles at 0.67 by
    trade twenty. A single frame of 3.06 in a video whose point is that the bot
    loses is quotable in a way the run is not, so under PF_MIN_TRADES the number
    is replaced by a dash — the trade count is always printed beside it, so
    nothing is being hidden.
    """
    if trades < PF_MIN_TRADES:
        return "\u2014"
    return f"{profit_factor:.2f}"


def monthly_pnl(trades):
    """Insertion-ordered {YYYY-MM: net} from closed trades."""
    out = OrderedDict()
    for trade in sorted(trades, key=lambda x: x.close):
        key = trade.close.strftime("%Y-%m")
        out[key] = out.get(key, 0.0) + trade.net
    return out


def green_months(monthly):
    return sum(1 for value in monthly.values() if value > 0)


def longest_loss_streak(trades, side):
    """Longest run of consecutive losing closes for one side, ignoring the
    other side's trades in between (a 'long' losing streak, not a losing streak
    of longs only when nothing else traded)."""
    best, current = [], []
    for trade in sorted(trades, key=lambda x: x.close):
        if trade.direction != side:
            continue
        if trade.net < 0:
            current.append(trade)
        else:
            if len(current) > len(best):
                best = current
            current = []
    if len(current) > len(best):
        best = current
    return best


def peak_path(start_time, starting_balance, trades):
    """Balance path from the period start to the first time the running
    maximum is reached, one point per closed trade.

    Used by the 'cut' hook: it needs the real path to the high-water mark and
    nothing after it.
    """
    times = [start_time]
    values = [starting_balance]
    for trade in sorted(trades, key=lambda x: x.close):
        times.append(trade.close)
        values.append(trade.balance)

    best = max(values)
    cut = values.index(best)
    return list(zip(times[: cut + 1], values[: cut + 1]))


def equity_bounds(values, pad=5.0, step=25.0):
    """Round a balance series outward to a readable axis.

    Pads by `pad` then rounds out to `step`, so the curve never touches the
    frame. For the 2024 run this gives exactly 750 .. 1075.
    """
    lo = math.floor((min(values) - pad) / step) * step
    hi = math.ceil((max(values) + pad) / step) * step
    if hi - lo < 4 * step:
        hi = lo + 4 * step
    return float(lo), float(hi)


def ticks(lo, hi, step):
    """Multiples of `step` strictly inside (lo, hi)."""
    first = math.ceil((lo + 1) / step) * step
    last = math.floor((hi - 1) / step) * step
    return list(range(int(first), int(last) + 1, int(step)))


def wide_ticks(lo, hi):
    """Sparser axis for the short 16:9 equity strip: hundreds plus a top tick."""
    values = set(ticks(lo, hi, 100))
    top = math.floor(hi / 50) * 50
    if lo < top < hi:
        values.add(int(top))
    return sorted(values)


# Bars per calendar day for the timeframes the lab uses. The chart band shows a
# fixed number of captured bars, so converting that to days needs the timeframe:
# 504 H1 bars is 21 days, the same 504 bars at H4 is 84. A hard-coded 24 put the
# date ruler three weeks out on anything that was not H1.
BARS_PER_DAY = {
    "M1": 1440.0, "M2": 720.0, "M5": 288.0, "M10": 144.0, "M15": 96.0,
    "M30": 48.0, "H1": 24.0, "H2": 12.0, "H4": 6.0, "H6": 4.0,
    "H8": 3.0, "H12": 2.0, "D1": 1.0,
}


def bars_per_day(timeframe, fallback=24.0):
    return BARS_PER_DAY.get(str(timeframe).upper(), fallback)


def month_axis(start, end):
    """Five (fraction, label) stops across the period.

    Month count is split in quarters by integer index, not by day fraction:
    a full year must read JAN / APR / JUL / OCT / DEC, not JAN / APR / JUL /
    SEP / DEC.
    """
    months = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        months.append((year, month))
        month += 1
        if month == 13:
            year, month = year + 1, 1

    if not months:
        return [(0.0, "JAN")]

    last = len(months) - 1
    if last >= 4:
        n = len(months)
        indexes = [0, n // 4, n // 2, (3 * n) // 4, last]
    else:
        indexes = list(range(len(months)))

    out = []
    for position, i in enumerate(indexes):
        year, month = months[i]
        label = datetime.date(year, month, 1).strftime("%b").upper()
        # Spread the stops evenly: the label months are quarters, but the
        # tick positions are 0 / .25 / .5 / .75 / 1, as the cards have always
        # drawn them.
        fraction = position / (len(indexes) - 1) if len(indexes) > 1 else 0.0
        out.append((fraction, label))
    return out


def nice_step(raw):
    """Smallest 'round' step at least as large as `raw`."""
    for candidate in (5, 10, 20, 25, 50, 100, 200, 250, 500):
        if candidate >= raw:
            return candidate
    return 1000
