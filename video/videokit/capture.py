#!/usr/bin/env python3
"""Strip the cTrader backtest watermark from captured frames.

The logo is rendered *behind* the chart, so candles, EMAs, labels and grid
lines are never tinted by it. It only ever shows through empty background,
and the plot background is pure black. Every watermark pixel therefore lands
in a narrow band:

    R ~= 47,  G <= 10,  B <= 10

Nothing else on the chart is both that dim and that red: grid lines are grey
(R == G == B), candles and EMAs are bright, text is white. So the logo is
removed by zeroing exactly those pixels — no blurring, no reconstruction,
and no change to any real chart pixel.

This is the only pre-render step. Everything after it is `videokit.render`.

Usage:
  python3 -m videokit.capture --src CAPTURE --dst <run>/frames
  python3 -m videokit.capture --src CAPTURE --dst /tmp/clean --test
  python3 -m videokit.capture --pack <run>/frames        # frames -> frames.mkv
"""

import argparse
import glob
import os

import numpy as np
from PIL import Image

R_MIN, R_MAX = 18, 62
GB_MAX = 14


def clean(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mask = (r >= R_MIN) & (r <= R_MAX) & (g <= GB_MAX) & (b <= GB_MAX)
    a[mask] = 0
    return a


def apply(path, dest):
    a = np.asarray(Image.open(path).convert("RGB")).copy()
    Image.fromarray(clean(a)).save(dest)


def frames(src):
    return sorted(glob.glob(os.path.join(src, "frame_*.png")))


def scrub(src, dst, only_test=False):
    paths = frames(src)
    if not paths:
        raise SystemExit(f"no frame_*.png in {src}")

    if only_test:
        os.makedirs(dst, exist_ok=True)
        out = os.path.join(dst, "watermark_test.png")
        apply(paths[len(paths) // 2], out)
        print(f"wrote {out}")
        return

    os.makedirs(dst, exist_ok=True)
    for i, p in enumerate(paths):
        apply(p, os.path.join(dst, os.path.basename(p)))
        if i % 200 == 0:
            print(f"  {i}/{len(paths)}", flush=True)
    print(f"done -> {dst}")


def pack(folder, out=None):
    """Pack a frame folder into a pixel-exact, RGB (not YUV) video."""
    import subprocess

    paths = frames(folder)
    if not paths:
        raise SystemExit(f"no frame_*.png in {folder}")
    out = out or os.path.join(os.path.dirname(folder.rstrip("/")), "frames.mkv")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-framerate", "24",
         "-i", os.path.join(folder, "frame_%06d.png"),
         "-c:v", "libx264rgb", "-qp", "0", "-preset", "veryslow",
         "-g", "1000", out, "-y"],
        check=True,
    )
    size = os.path.getsize(out) / 1e6
    print(f"packed {len(paths)} frames -> {out}  ({size:.0f} MB)")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", help="capture folder from the bot (frame_*.png)")
    ap.add_argument("--dst", help="output folder; normally the run's frames/")
    ap.add_argument("--test", action="store_true",
                    help="clean one frame to <dst>/watermark_test.png")
    ap.add_argument("--pack", metavar="FOLDER",
                    help="pack a frame folder into frames.mkv, pixel-exact")
    ap.add_argument("--out", help="where --pack writes (default: ../frames.mkv)")
    args = ap.parse_args()

    if args.pack:
        pack(args.pack, args.out)
    elif args.src and args.dst:
        scrub(args.src, args.dst, args.test)
    else:
        ap.error("give --pack FOLDER, or --src and --dst")


if __name__ == "__main__":
    main()
