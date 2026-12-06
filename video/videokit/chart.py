"""Crop a capture frame to the plot area and remove the platform's leftovers.

The captures are 2744x848 and carry cTrader's own furniture. Four pieces
survive a crop:

  * the price axis column on the right, with its pipette subscripts (1.0860_0)
  * the "50 pips" / "100 pips" measure bracket just inside the plot edge
  * the quick-trade widget sitting on the bottom edge
  * the bot's own "2024-04-01 00:00  Equity …  Trades …" line, bottom left

The axis column is dropped by cropping to the plot border. The widget is a
solid block and goes by position. The two pieces of text are grey or white on a
near-black plot, so they are erased by colour: find the glyph cores, grow the
mask two pixels to take the antialiasing, and paint only unsaturated pixels so
candles and the EMA lines survive.
"""

import numpy as np
from PIL import Image

# Capture-space geometry (2744x848). The plot border sits at x=2628, which is
# where every crop ends (CROP_X + CROP_W = 2628 in each layout module).

RULER = (2574, 0, 2618, 212)     # "50 pips" bracket, top of the right edge
WIDGET = (2360, 760, 2468, 848)  # quick-trade widget, bottom edge
HUD = (20, 716, 545, 768)        # bot's date / equity / trade counter

PLOT_BG = (0, 0, 0)


def band(native, x0, width, height):
    """Plot area only, with the baked-in chrome erased."""
    img = native.crop((x0, 0, x0 + width, height))
    _scrub(img, x0)
    return img


def _erase_text(a, rect, x0, core_lo, max_sat):
    """Erase grey/white glyphs in `rect`, leaving candles and gridlines."""
    rx0, ry0, rx1, ry1 = rect
    rx0, rx1 = max(0, rx0 - x0), min(a.shape[1], rx1 - x0)
    if rx1 <= rx0:
        return
    patch = a[ry0:ry1, rx0:rx1]
    hi = patch.max(axis=2)
    lo = patch.min(axis=2)

    core = (lo > core_lo) & ((hi - lo) < max_sat)
    grown = np.pad(core, 2, constant_values=False)
    h, w = core.shape
    hit = np.zeros_like(core)
    for dy in range(5):
        for dx in range(5):
            hit |= grown[dy:dy + h, dx:dx + w]

    patch[hit & ((hi - lo) < max_sat)] = PLOT_BG


def _scrub(img, x0):
    a = np.asarray(img.convert("RGB"), dtype=np.uint8).copy()

    # The bracket is flat (134,134,134); gridlines sit near black.
    _erase_text(a, RULER, x0, core_lo=90, max_sat=20)

    # The bot's HUD is white; the price line and EMAs are saturated.
    _erase_text(a, HUD, x0, core_lo=60, max_sat=45)

    wx0, wy0, wx1, wy1 = WIDGET
    wx0, wx1 = max(0, wx0 - x0), min(a.shape[1], wx1 - x0)
    a[wy0:min(a.shape[0], wy1), wx0:wx1] = PLOT_BG

    img.paste(Image.fromarray(a), (0, 0))
