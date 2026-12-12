"""Colours, fonts and number formatting shared by every aspect ratio."""

import os

from PIL import ImageFont

# --- palette ---------------------------------------------------------------

BG = (11, 15, 20)
PANEL = (19, 25, 34)
TEXT = (229, 231, 235)
MUTED = (148, 158, 172)
DIM = (120, 130, 145)
ORANGE = (245, 158, 11)
RED = (239, 68, 68)
GREEN = (34, 197, 94)
LINE = (45, 55, 70)

# --- fonts -----------------------------------------------------------------

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")

_FONTS = {}


def font(path, size):
    """Cached truetype handle. Rendering thousands of frames makes the
    per-call font construction cost real time."""
    key = (path, size)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(path, size)
    return _FONTS[key]


def bold(size):
    return font(F_BOLD, size)


def regular(size):
    return font(F_REG, size)


# --- formatting ------------------------------------------------------------

MINUS = "\u2212"
DOT = "\u00b7"
DASH = "\u2014"
ARROW = "\u2192"

# Where a viewer checks the numbers. Shown on the end card of every cut.
REPO = "github.com/hermogenesII/trading-bot-lab"

# The line every card opens with. It names what kind of number is on screen —
# a historical backtest whose whole trade list is published — instead of what
# kind of account produced it. The channel's claim is the receipts, not the
# account type, so the two words that used to sit here ("demo", "no real money")
# are gone from every frame.
RUN_EYEBROW = "HISTORICAL BACKTEST  \u00b7  FULL RECEIPTS"


def eur(value, dec=2):
    return f"\u20ac{value:,.{dec}f}"


def signed_eur(value, dec=2):
    sign = "+" if value >= 0 else MINUS
    return f"{sign}\u20ac{abs(value):,.{dec}f}"


def signed_pct(value, dec=1):
    sign = "+" if value >= 0 else MINUS
    return f"{sign}{abs(value):.{dec}f}%"


def day_month(when):
    """'23 Jan' without the platform-specific %-d directive."""
    return f"{when.day} {when:%b}"


def day_month_upper(when):
    return day_month(when).upper()


def num(value):
    """Trim a float for copy: 0.3 -> '0.3', 30.0 -> '30'."""
    return f"{value:g}"
