"""Draw the chart band from the run's own bars, instead of a screen capture.

A capture is a screenshot of one machine: it cannot be rebuilt by anyone who
does not own that machine, and it needs a GUI backtest in visual mode. The
platform will hand the same information over as data, though — `BarExport`
writes the bars the backtest loaded and, for the two EMAs, the values
`Indicators.ExponentialMovingAverage` produced inside that run.

So the film's chart is drawn here from

    bars.csv   time,open,high,low,close,ema_fast,ema_slow

which the run folder stores next to its report. Nothing is invented: the
candles are the platform's bars, the lines are the platform's indicator
values, and the markers are `trades.csv`. The frame geometry matches a 2744x848
capture so the layout modules and `chart.band` work unchanged — the band is
just already clean, with no platform furniture to scrub.

Honesty note for the publish kit: this is a redraw of the run's chart, not a
screenshot of cTrader's window. Say so where the source is described.
"""

import csv
from datetime import datetime

import numpy as np
from PIL import Image, ImageDraw

# Capture-space geometry, identical to what the layouts expect.
NATIVE_W, NATIVE_H = 2744, 848
PLOT_X, PLOT_Y = 444, 0
PLOT_W, PLOT_H = 2184, 782

PX_PER_BAR = 4.33
VIEW_BARS = int(round(PLOT_W / PX_PER_BAR))     # 504, the capture's window

BG = (0, 0, 0)
UP = (38, 166, 154)
DOWN = (239, 83, 80)
FAST = (245, 158, 11)      # the bot draws the 50-EMA in orange
SLOW = (59, 130, 246)      # ... and the 200-EMA in blue
LONG = (163, 230, 53)
SHORT = (239, 68, 68)
EXIT = (148, 158, 172)

# Prices are quoted to 5 decimals; 0.0020 is 20 pips, a scale step no window of
# 504 H4 bars is likely to straddle twice, so the axis stops jumping.
SCALE_STEP = 0.0020


class Bars:
    """The bars and the platform's EMA values for one backtest range."""

    def __init__(self, times, opens, highs, lows, closes, fast, slow):
        self.times = times
        self.opens = opens
        self.highs = highs
        self.lows = lows
        self.closes = closes
        self.fast = fast
        self.slow = slow

    def __len__(self):
        return len(self.times)

    @classmethod
    def load(cls, path):
        stamps, o, h, l, c, f, s = [], [], [], [], [], [], []
        with open(path, newline="") as fh:
            for row in csv.DictReader(fh):
                stamps.append(datetime.fromisoformat(row["time"]))
                o.append(float(row["open"]))
                h.append(float(row["high"]))
                l.append(float(row["low"]))
                c.append(float(row["close"]))
                f.append(float(row["ema_fast"]) if row.get("ema_fast") else np.nan)
                s.append(float(row["ema_slow"]) if row.get("ema_slow") else np.nan)
        return cls(
            stamps,
            np.array(o), np.array(h), np.array(l), np.array(c),
            np.array(f), np.array(s),
        )

    def first_at_or_after(self, when):
        return int(np.searchsorted(np.array(self.times), when, side="left"))

    def last_at_or_before(self, when):
        return int(np.searchsorted(np.array(self.times), when, side="right")) - 1


def _scale(bars, lo, hi):
    """Price range for the visible window, rounded outward to a 20-pip step.

    The EMA lines are included: a 200-EMA can sit outside the window's own
    high/low, and a line that leaves the frame reads as a broken chart.
    """
    values = [np.nanmin(bars.lows[lo:hi]), np.nanmax(bars.highs[lo:hi])]
    for series in (bars.fast, bars.slow):
        window = series[lo:hi]
        if not np.all(np.isnan(window)):
            values.append(float(np.nanmin(window)))
            values.append(float(np.nanmax(window)))
    low, high = min(values), max(values)
    step = SCALE_STEP
    return (np.floor(low / step) * step, np.ceil(high / step) * step)


def _polyline(draw, xs, ys, color, width=2):
    points = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    if len(points) >= 2:
        draw.line(points, fill=color, width=width)


def render(bars, end, trades=(), view=VIEW_BARS):
    """One native-size frame showing the chart as it stood at bar `end`."""
    img = Image.new("RGB", (NATIVE_W, NATIVE_H), BG)
    d = ImageDraw.Draw(img)

    hi_idx = min(end, len(bars) - 1)
    lo_idx = max(0, hi_idx - view + 1)
    n = hi_idx - lo_idx + 1
    if n <= 0:
        return img

    lo_price, hi_price = _scale(bars, lo_idx, hi_idx + 1)
    span = max(hi_price - lo_price, 1e-9)

    # Right-align the newest bar on the plot edge so the window fills as the
    # run advances, the way a live chart scrolls.
    step = PLOT_W / view
    right = PLOT_X + PLOT_W

    def x_of(i):
        return right - (hi_idx - i) * step

    def y_of(price):
        return PLOT_Y + (hi_price - price) / span * PLOT_H

    body = max(2, int(round(step * 0.72)))

    for i in range(lo_idx, hi_idx + 1):
        x = x_of(i)
        up = bars.closes[i] >= bars.opens[i]
        color = UP if up else DOWN
        d.line((x, y_of(bars.highs[i]), x, y_of(bars.lows[i])), fill=color, width=1)
        top = y_of(max(bars.opens[i], bars.closes[i]))
        bottom = y_of(min(bars.opens[i], bars.closes[i]))
        if bottom - top < 1:
            bottom = top + 1
        d.rectangle((x - body / 2, top, x + body / 2, bottom), fill=color)

    # The EMA lines need one bar of history before the window to enter it from
    # the left edge rather than starting inside the plot.
    first = max(0, lo_idx - 1)
    for series, color in ((bars.fast, FAST), (bars.slow, SLOW)):
        xs, ys = [], []
        for i in range(first, hi_idx + 1):
            value = series[i]
            if np.isnan(value):
                continue
            xs.append(x_of(i))
            ys.append(y_of(value))
        _polyline(d, xs, ys, color)

    for trade in trades:
        if not (bars.times[lo_idx] <= trade.entry <= bars.times[hi_idx]):
            continue
        x = x_of(bars.first_at_or_after(trade.entry))
        y = y_of(trade.entry_price)
        color = LONG if trade.is_long else SHORT
        if trade.is_long:
            d.polygon([(x, y + 9), (x - 6, y + 21), (x + 6, y + 21)], fill=color)
        else:
            d.polygon([(x, y - 9), (x - 6, y - 21), (x + 6, y - 21)], fill=color)

        if trade.close <= bars.times[hi_idx]:
            xc = x_of(bars.first_at_or_after(trade.close))
            yc = y_of(trade.close_price)
            d.ellipse((xc - 3, yc - 3, xc + 3, yc + 3), outline=EXIT, width=1)

    return img


class Frames:
    """Frame source for a run whose chart is drawn from `bars.csv`.

    `image(i)` returns the native-size frame; `times[i]` is the bar time it
    shows. Nothing is cached on disk: 800 frames at 2744x848 is ~5 GB as PNGs,
    and the renderer only ever asks for them in order.
    """

    def __init__(self, bars, start, end, every=2, trades=()):
        self.bars = bars
        self.trades = list(trades)
        first = max(bars.first_at_or_after(start), 0)
        # `end` is the testing period's end, which cTrader treats as exclusive:
        # the last bar it tested opens before it. Bars loaded past it are real
        # but the run never saw them, and the platform's EMA values stop there.
        last = bars.last_at_or_before(end)
        while last >= first and np.isnan(bars.slow[last]) and np.isnan(bars.fast[last]):
            last -= 1
        if last < first:
            raise SystemExit("bars.csv does not cover the run's period")
        # Keep the last bar in the sequence so the final frame is the run's end.
        self.indexes = list(range(first, last + 1, every))
        if self.indexes[-1] != last:
            self.indexes.append(last)
        self.times = [bars.times[i] for i in self.indexes]

    def __len__(self):
        return len(self.indexes)

    def image(self, i):
        return render(self.bars, self.indexes[i], self.trades)
