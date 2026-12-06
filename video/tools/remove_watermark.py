#!/usr/bin/env python3
"""
Removes the cTrader backtest watermark from captured frames.

The logo is rendered *behind* the chart, so candles, EMAs, labels and grid
lines are never tinted by it. It only ever shows through empty background,
and the plot background is pure black. Every watermark pixel therefore lands
in a narrow band:

    R ~= 47,  G <= 10,  B <= 10

Nothing else on the chart is both that dim and that red: grid lines are grey
(R == G == B), candles and EMAs are bright, text is white. So the logo is
removed by zeroing exactly those pixels — no blurring, no reconstruction,
and no change to any real chart pixel.

Usage:
  python3 tools/remove_watermark.py --test          # one frame, for review
  python3 tools/remove_watermark.py                 # all frames
"""

import argparse
import glob
import os

import numpy as np
from PIL import Image

SRC_DIR = os.path.expanduser("~/TrendRiderCaptures")
OUT_DIR = os.path.expanduser("~/TrendRiderCaptures_clean")
TEST_OUT = os.path.expanduser("~/TrendRiderCaptures/watermark_test.png")

R_MIN, R_MAX = 18, 62
GB_MAX = 14


def frame_paths():
    return sorted(glob.glob(os.path.join(SRC_DIR, "frame_*.png")))


def clean(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mask = (r >= R_MIN) & (r <= R_MAX) & (g <= GB_MAX) & (b <= GB_MAX)
    a[mask] = 0
    return a


def apply(path, dest):
    a = np.asarray(Image.open(path).convert("RGB")).copy()
    Image.fromarray(clean(a)).save(dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()

    paths = frame_paths()
    if not paths:
        raise SystemExit(f"no frames in {SRC_DIR}")

    if args.test:
        apply(paths[len(paths) // 2], TEST_OUT)
        print(f"wrote {TEST_OUT}")
        return

    os.makedirs(OUT_DIR, exist_ok=True)
    for i, p in enumerate(paths):
        apply(p, os.path.join(OUT_DIR, os.path.basename(p)))
        if i % 200 == 0:
            print(f"  {i}/{len(paths)}", flush=True)
    print(f"done -> {OUT_DIR}")


if __name__ == "__main__":
    main()
