#!/usr/bin/env python3
"""
Renders 10-second samples of three chart framings for the 16:9 master.

  A  current: full-width strip, letterboxed
  B  2:1 crop: taller chart, small bands
  C  16:9 fill: chart fills the frame, no bands

Same frames, same compact HUD.

Outputs (project root so the browser can open them):
  sample_frame_A.mp4 / _B.mp4 / _C.mp4
"""

import glob
import importlib.util
import os
import shutil
import subprocess
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.expanduser("~/TrendRiderCaptures_clean")
OUT_DIR = "~/Documents/Default Project/video"

W, H = 1920, 1080
START, COUNT, FPS = 240, 240, 24


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def base_full(n):
    img = n.resize((W, round(W * n.height / n.width)), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), (11, 15, 20))
    canvas.paste(img, (0, (H - img.height) // 2))
    return canvas


def base_crop(n, crop_w):
    x = n.width - crop_w
    c = n.crop((x, 0, x + crop_w, n.height))
    img = c.resize((W, round(W * c.height / c.width)), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), (11, 15, 20))
    canvas.paste(img, (0, (H - img.height) // 2))
    return canvas


def main():
    m = load_module("meo", os.path.join(HERE, "make_equity_overlay.py"))
    paths = sorted(glob.glob(os.path.join(CLEAN, "frame_*.png")))
    rows = m.series(m.load_report(), len(paths))

    tmp = tempfile.mkdtemp()
    dirs = {}
    for k in "ABC":
        d = os.path.join(tmp, k)
        os.makedirs(d, exist_ok=True)
        dirs[k] = d

    for i in range(COUNT):
        idx = START + i
        native = Image.open(paths[idx]).convert("RGB")
        n = native.crop((0, 0, native.width, native.height - 32))
        t, eq, done = rows[idx]
        hud = m.render(idx / max(len(paths) - 1, 1), t, eq, done)

        h = n.height
        maps = {
            "A": base_full(n),
            "B": base_crop(n, round(h * 2)),
            "C": base_crop(n, round(h * 16 / 9)),
        }
        for k, base in maps.items():
            img = base.convert("RGBA")
            img.alpha_composite(hud)
            img.convert("RGB").save(os.path.join(dirs[k], f"f_{i:04d}.png"))
        if i % 60 == 0:
            print(f"  {i}/{COUNT}", flush=True)

    for k in "ABC":
        out = os.path.join(OUT_DIR, f"sample_frame_{k}.mp4")
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(FPS), "-i", os.path.join(dirs[k], "f_%04d.png"),
            "-c:v", "libx264", "-preset", "slow", "-crf", "18",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", out,
        ], check=True)
        print(out)

    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
