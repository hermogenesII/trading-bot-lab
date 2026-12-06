#!/usr/bin/env python3
"""
Renders three 10-second HUD placement samples from the same chart frames.

  A  floating over candles (current)
  B  floating in the top black band (no panel)
  C  opaque panel in the top black band

Outputs:
  ~/TrendRiderCaptures/sample_hud_A.mp4
  ~/TrendRiderCaptures/sample_hud_B.mp4
  ~/TrendRiderCaptures/sample_hud_C.mp4
"""

import glob
import importlib.util
import os
import shutil
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.expanduser("~/TrendRiderCaptures_clean")
OUT = os.path.expanduser("~/TrendRiderCaptures")

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")

TEXT = (229, 231, 235)
MUTED = (148, 158, 172)
RED = (239, 68, 68)
GREEN = (34, 197, 94)
ORANGE = (245, 158, 11)

W, H = 1920, 1080
START, COUNT = 240, 240  # 10s at 24fps
FPS = 24


def font(p, s):
    return ImageFont.truetype(p, s)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def base_frame(path):
    native = Image.open(path).convert("RGB")
    img = native.crop((0, 0, native.width, native.height - 32))
    img = img.resize((W, round(W * img.height / img.width)), Image.LANCZOS)
    out = Image.new("RGB", (W, H), (11, 15, 20))
    out.paste(img, (0, (H - img.height) // 2))
    return out


def draw_stats(img, y, panel, eq, pnl, done, date):
    d = ImageDraw.Draw(img, "RGBA")
    x = (W - 720) // 2
    shadow = (0, 0, 0, 210)
    if panel:
        d.rounded_rectangle((x, y, x + 720, y + 124), 18,
                            fill=(13, 18, 26, 232),
                            outline=(45, 55, 70, 255), width=2)

    def txt(xy, s, f, fill, stroke=0):
        d.text(xy, s, font=f, fill=fill,
               stroke_width=stroke, stroke_fill=shadow if stroke else None)

    txt((x + 26, y + 14), "BALANCE", font(F_BOLD, 18), MUTED, 3)
    txt((x + 22, y + 34), f"\u20ac{eq:,.2f}", font(F_BOLD, 52), RED, 4)
    txt((x + 388, y + 14), "P&L", font(F_BOLD, 18), MUTED, 3)
    sign = "\u2212" if pnl < 0 else "+"
    txt((x + 386, y + 34), f"{sign}\u20ac{abs(pnl):,.2f}",
        font(F_BOLD, 52), RED if pnl < 0 else GREEN, 4)
    txt((x + 388, y + 100), f"{done} trades  \u00b7  {date}",
        font(F_REG, 19), MUTED, 2)
    return img


VARIANTS = [
    ("A", "A  over candles", 272, False),
    ("B", "B  top band, floating", 60, False),
    ("C", "C  top band, panel", 60, True),
]


def main():
    m = load_module("meo", os.path.join(HERE, "make_equity_overlay.py"))
    rep = m.load_report()
    paths = sorted(glob.glob(os.path.join(CLEAN, "frame_*.png")))
    rows = m.series(rep, len(paths))

    tmp = tempfile.mkdtemp()
    dirs = {}
    for key, _, _, _ in VARIANTS:
        d = os.path.join(tmp, key)
        os.makedirs(d, exist_ok=True)
        dirs[key] = d

    for i in range(COUNT):
        idx = START + i
        base = base_frame(paths[idx])
        t, eq, done = rows[idx]
        import datetime
        date = datetime.datetime.utcfromtimestamp(t / 1000).strftime("%d %b %Y")
        pnl = eq - 1000.0
        for key, label, y, panel in VARIANTS:
            img = base.copy()
            draw_stats(img, y, panel, eq, pnl, done, date)
            # tiny sample label in the corner so the files are distinguishable
            ImageDraw.Draw(img).text((18, 14), label, font=font(F_BOLD, 20),
                                     fill=(90, 100, 115))
            img.save(os.path.join(dirs[key], f"f_{i:04d}.png"))
        if i % 60 == 0:
            print(f"  {i}/{COUNT}", flush=True)

    for key, _, _, _ in VARIANTS:
        out = os.path.join(OUT, f"sample_hud_{key}.mp4")
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(FPS), "-i", os.path.join(dirs[key], "f_%04d.png"),
            "-c:v", "libx264", "-preset", "slow", "-crf", "18",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", out,
        ], check=True)
        print(out)

    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
