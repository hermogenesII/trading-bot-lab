"""Short captions drawn over the chart band during the run.

The chart run is ~43 s of price action with no voice. Three captions carry the
story so someone who never reads the result cards still gets it: the losing
streak, the drawdown, and the loss that exists before fees.

Beat windows are fractions of the testing period, not seconds of video: the
chart clock advances about a week per frame, so a five-second caption is a
month of chart time. A run with no streak, no drawdown or a positive result
gets fewer beats rather than an invented one, and overlapping beats are dropped
in favour of the earlier one.
"""

import datetime
from dataclasses import dataclass

from PIL import Image, ImageDraw

from . import theme

PANEL = (10, 14, 20)   # backdrop behind the text
FADE = 0.12            # fraction of a beat spent fading in and out


@dataclass(frozen=True)
class Beat:
    at: datetime.datetime
    hold: datetime.timedelta
    title: str
    detail: str

    @property
    def end(self):
        return self.at + self.hold


def _drawdown_path(run):
    """Worst close-to-close drawdown: (pct, trough time, trough, peak)."""
    peak, peak_at = run.starting_capital, run.start
    worst = (0.0, None, None, None)
    for trade in sorted(run.trades, key=lambda x: x.close):
        if trade.balance > peak:
            peak, peak_at = trade.balance, trade.close
        pct = (trade.balance - peak) / peak * 100
        if pct < worst[0]:
            worst = (pct, trade.close, trade.balance, peak)
    return worst


def _streak_beat(run, span):
    streak = run.long_loss_streak
    if len(streak) < 5:
        return None
    # Placed at the *end* of the run, not the start: the caption names what the
    # chart has just shown. At the first loss it would announce a result the
    # viewer has not watched happen yet.
    return Beat(
        at=streak[-1].close,
        hold=span * 0.09,
        title=f"{len(streak)} long losses in a row",
        detail=f"{theme.day_month_upper(streak[0].close)} {theme.ARROW} "
               f"{theme.day_month_upper(streak[-1].close)}",
    )


def _drawdown_beat(run, span):
    pct, trough_at, trough, peak = _drawdown_path(run)
    if trough_at is None or pct > -5:
        return None
    return Beat(
        at=trough_at,
        hold=span * 0.06,
        title=f"{abs(pct):.1f}% drawdown",
        detail=f"{theme.eur(peak)} peak {theme.ARROW} {theme.eur(trough)}",
    )


def _cost_beat(run, span):
    if not run.gross:
        return None
    if run.gross < 0:
        detail = f"fees {theme.eur(abs(run.fees))} on top"
    else:
        detail = f"fees {theme.eur(abs(run.fees))} taken"
    return Beat(
        at=run.start + span * 0.90,
        hold=span * 0.07,
        title=f"{theme.signed_eur(run.gross)} before costs",
        detail=detail,
    )


def for_run(run):
    """Beats for this run, in time order, with overlaps dropped."""
    span = run.end - run.start
    candidates = [
        _streak_beat(run, span),
        _drawdown_beat(run, span),
        _cost_beat(run, span),
    ]
    beats = sorted((b for b in candidates if b), key=lambda b: b.at)

    kept = []
    for beat in beats:
        if kept and beat.at < kept[-1].end:
            continue
        kept.append(beat)
    return kept


def active(beats, when):
    """(beat, alpha) for this moment, or None."""
    for beat in beats:
        if beat.at <= when <= beat.end:
            edge = min(when - beat.at, beat.end - when).total_seconds()
            fade = beat.hold.total_seconds() * FADE
            return beat, min(1.0, edge / fade)
    return None


def paint(img, current, x, bottom, scale=1.0):
    """Draw the active beat into the band, bottom-left, over the candles."""
    if not current:
        return img
    beat, alpha = current

    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    title_font = theme.bold(int(30 * scale))
    detail_font = theme.regular(int(17 * scale))
    pad = 18 * scale
    bar = 4 * scale
    gap = 7 * scale

    title_w = d.textlength(beat.title, font=title_font)
    detail_w = d.textlength(beat.detail, font=detail_font)
    width = max(title_w, detail_w) + pad * 2 + bar + gap
    height = pad * 2 + 30 * scale + gap + 17 * scale
    top = bottom - height

    d.rounded_rectangle((x, top, x + width, bottom), radius=10 * scale,
                        fill=PANEL + (int(214 * alpha),))
    d.rectangle((x + pad, top + pad, x + pad + bar, bottom - pad),
                fill=theme.ORANGE + (int(255 * alpha),))

    tx = x + pad + bar + gap
    d.text((tx, top + pad), beat.title, font=title_font,
           fill=(255, 255, 255, int(255 * alpha)))
    d.text((tx, top + pad + 30 * scale + gap), beat.detail, font=detail_font,
           fill=(163, 174, 189, int(255 * alpha)))

    img.alpha_composite(layer)
    return img
