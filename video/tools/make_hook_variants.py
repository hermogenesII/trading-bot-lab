#!/usr/bin/env python3
"""
Render three 1.5-second hook variants for the TrendRider 2024 vertical cut.

A. Result-first      - the current hook: -22.3% + the 20-loss streak.
B. Curiosity-first   - "up 5% in January, then 20 losses in a row", no final result.
C. Streak-first      - a giant 20 + 20 red blocks, minimal language.

Outputs stills and muted 1080x1920 / 24 fps loops to preview_frames/hooks/,
plus a comparison page.

Usage
    /usr/bin/python3 tools/make_hook_variants.py
"""

import csv
import datetime
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "preview_frames", "hooks")

W, H = 1080, 1920
FPS = 24
FRAMES = 36  # 1.5 s, same as the full video hook

BG = (11, 15, 20)
TEXT = (229, 231, 235)
MUTED = (148, 158, 172)
DIM = (120, 130, 145)
ORANGE = (245, 158, 11)
RED = (239, 68, 68)
GREEN = (34, 197, 94)

FONT_DIR = "/System/Library/Fonts/Supplemental"
F_BOLD = os.path.join(FONT_DIR, "Arial Bold.ttf")
F_REG = os.path.join(FONT_DIR, "Arial.ttf")


def font(path, size):
    return ImageFont.truetype(path, size)


def new_card():
    return Image.new("RGB", (W, H), BG)


def eyebrow(d, text, bar=True):
    if bar:
        d.rectangle((56, 300, 136, 304), fill=ORANGE)
    d.text((56, 330), text, font=font(F_BOLD, 20), fill=MUTED)


def draw_loss_grid(img, x, y, count=20, cols=5, rows=4, size=66, gap=10):
    """20 red blocks = 20 consecutive losing long trades."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for i in range(min(count, cols * rows)):
        r, c = divmod(i, cols)
        bx = x + c * (size + gap)
        by = y + r * (size + gap)
        shade = 210 - (i * 3)
        od.rounded_rectangle(
            (bx, by, bx + size, by + size), radius=10,
            fill=(239, 68, 68, max(shade, 120)),
        )
        od.rounded_rectangle(
            (bx, by, bx + size, by + size), radius=10,
            outline=(255, 120, 120, 90), width=1,
        )
    base = img.convert("RGBA")
    base.alpha_composite(ov)
    img.paste(base.convert("RGB"), (0, 0))


def hook_result(count=20):
    img = new_card()
    d = ImageDraw.Draw(img)
    eyebrow(d, "20/50 EMA CROSS  \u00b7  EUR/USD H1  \u00b7  2024")
    d.text((50, 390), "\u221222.3%", font=font(F_BOLD, 180), fill=RED)
    d.text((56, 650), "\u20ac222.94 lost on a", font=font(F_BOLD, 32), fill=TEXT)
    d.text((56, 700), "\u20ac1,000 demo account", font=font(F_BOLD, 32), fill=TEXT)
    draw_loss_grid(img, 56, 860, count=count)
    d.text((56, 1180), "20 long trades lost in a row",
           font=font(F_BOLD, 28), fill=TEXT)
    d.text((56, 1224), "every long from 23 Jan to 2 May",
           font=font(F_REG, 19), fill=MUTED)
    d.text((56, 1420), "113 trades  \u00b7  30.1% win rate  \u00b7  PF 0.69",
           font=font(F_REG, 21), fill=MUTED)
    d.text((56, 1470), "20/50 EMA cross  \u00b7  ATR stop  \u00b7  2:1  \u00b7  1% risk",
           font=font(F_REG, 17), fill=DIM)
    return img


def hook_curiosity(count=20):
    img = new_card()
    d = ImageDraw.Draw(img)
    eyebrow(d, "20/50 EMA CROSS  \u00b7  EUR/USD H1  \u00b7  2024")
    d.text((50, 390), "+5.0%", font=font(F_BOLD, 180), fill=GREEN)
    d.text((56, 650), "peak in January", font=font(F_BOLD, 32), fill=TEXT)
    d.text((56, 700), "\u20ac1,000 \u2192 \u20ac1,050", font=font(F_REG, 24), fill=MUTED)
    draw_loss_grid(img, 56, 860, count=count)
    d.text((56, 1180), "Then 20 long trades", font=font(F_BOLD, 34), fill=TEXT)
    d.text((56, 1226), "lost in a row.", font=font(F_BOLD, 34), fill=TEXT)
    d.text((56, 1290), "23 Jan \u2192 2 May", font=font(F_REG, 22), fill=MUTED)
    d.text((56, 1420), "113 trades  \u00b7  2024  \u00b7  demo",
           font=font(F_REG, 21), fill=MUTED)
    d.text((56, 1470), "20/50 EMA cross  \u00b7  ATR stop  \u00b7  2:1  \u00b7  1% risk",
           font=font(F_REG, 17), fill=DIM)
    return img


def hook_streak(count=20):
    img = new_card()
    d = ImageDraw.Draw(img)
    eyebrow(d, "20/50 EMA CROSS  \u00b7  EUR/USD H1  \u00b7  2024")
    d.text((44, 370), "20", font=font(F_BOLD, 300), fill=RED)
    d.text((56, 690), "LONG LOSSES", font=font(F_BOLD, 58), fill=TEXT)
    d.text((56, 760), "IN A ROW", font=font(F_BOLD, 62), fill=TEXT)
    draw_loss_grid(img, 56, 900, count=count)
    d.text((56, 1240), "23 JAN \u2192 2 MAY", font=font(F_BOLD, 30), fill=MUTED)
    d.text((56, 1296), "113 trades  \u00b7  demo",
           font=font(F_REG, 22), fill=MUTED)
    d.text((56, 1470), "ATR stop  \u00b7  2:1  \u00b7  1% risk",
           font=font(F_REG, 17), fill=DIM)
    return img


def hook_title(count=20):
    """Name + year only. No result, no streak - all detail is held for the end."""
    img = new_card()
    d = ImageDraw.Draw(img)
    eyebrow(d, "DEMO BACKTEST  \u00b7  NO REAL MONEY")
    d.text((52, 400), "TrendRider", font=font(F_BOLD, 132), fill=TEXT)
    d.text((56, 570), "20/50 EMA cross", font=font(F_REG, 36), fill=MUTED)
    d.rectangle((56, 660, 1024, 662), fill=(42, 53, 67))
    d.text((46, 700), "2024", font=font(F_BOLD, 300), fill=ORANGE)
    d.text((56, 1060), "EUR/USD  \u00b7  H1  \u00b7  full year",
           font=font(F_REG, 34), fill=MUTED)
    d.text((56, 1470), "113 trades  \u00b7  \u20ac1,000 demo  \u00b7  Spotware",
           font=font(F_REG, 19), fill=DIM)
    return img


def hook_poster(count=20):
    """Big poster: strategy name, then the year as the hero. No result."""
    img = new_card()
    d = ImageDraw.Draw(img)
    eyebrow(d, "DEMO BACKTEST  \u00b7  NO REAL MONEY")
    d.text((50, 386), "EMA CROSS", font=font(F_BOLD, 112), fill=TEXT)
    d.rectangle((56, 536, 210, 543), fill=ORANGE)
    d.text((56, 574), "20/50  \u00b7  EUR/USD  \u00b7  H1",
           font=font(F_REG, 34), fill=MUTED)
    d.text((34, 690), "2024", font=font(F_BOLD, 420), fill=ORANGE)
    d.text((56, 1120), "FULL YEAR BACKTEST", font=font(F_BOLD, 42), fill=MUTED)
    d.text((56, 1470), "113 trades  \u00b7  \u20ac1,000 demo  \u00b7  Spotware",
           font=font(F_REG, 20), fill=DIM)
    return img


def load_jan_equity():
    """Balance path from 1 Jan to the 23 Jan peak, one point per closed trade."""
    path = os.path.join(ROOT, "repro", "2024-eurusd-h1", "trades.csv")
    with open(path) as f:
        rows = list(csv.DictReader(f))
    peak = datetime.datetime(2024, 1, 23, 15, 36)
    pts = [(datetime.datetime(2024, 1, 1), 1000.0)]
    for r in rows:
        close = datetime.datetime.fromisoformat(r["close_time"])
        if close > peak:
            break
        pts.append((close, float(r["balance"])))
    return pts


def _eur(v):
    return f"\u20ac{v:,.0f}"


def hook_cut(count=20):
    """Real balance to the 23 Jan peak, then a hard cut. No result after it.

    `count` doubles as animation progress (0-20): the line draws in as it grows.
    """
    img = new_card().convert("RGBA")
    d = ImageDraw.Draw(img)
    equity = load_jan_equity()
    progress = max(0, min(count, 20)) / 20

    eyebrow(d, "DEMO BACKTEST  \u00b7  NO REAL MONEY", bar=False)
    d.text((50, 366), "2024", font=font(F_BOLD, 240), fill=ORANGE)
    d.text((56, 618), "EMA CROSS  \u00b7  EUR/USD  \u00b7  H1",
           font=font(F_REG, 34), fill=MUTED)

    x0, x1 = 150, 1024          # plot area; x1 is the right frame edge
    y0, y1 = 770, 1360
    cut_x = 780
    t0 = equity[0][0]
    span = (equity[-1][0] - t0).total_seconds()

    vals = [v for _, v in equity]
    vmin, vmax = min(vals) - 8, max(vals) + 8

    def xx(t):
        return x0 + (cut_x - x0) * (t - t0).total_seconds() / span

    def yy(v):
        return y1 - (y1 - y0) * (v - vmin) / (vmax - vmin)

    d.text((56, 660), "BALANCE", font=font(F_BOLD, 15), fill=(92, 104, 120))

    for level in (990, 1010, 1030, 1050):
        gy = yy(level)
        d.line((x0, gy, x1, gy), fill=(23, 30, 40), width=2)
        label = _eur(level)
        tw = d.textlength(label, font=font(F_REG, 18))
        d.text((x0 - tw - 16, gy - 11), label, font=font(F_REG, 18),
               fill=(92, 104, 120))
    d.line((x0, yy(1000), x1, yy(1000)), fill=(48, 61, 78), width=2)

    for label, t in (("1 JAN", datetime.datetime(2024, 1, 1)),
                     ("8 JAN", datetime.datetime(2024, 1, 8)),
                     ("15 JAN", datetime.datetime(2024, 1, 15)),
                     ("22 JAN", datetime.datetime(2024, 1, 22))):
        tx = xx(t)
        d.line((tx, y1, tx, y1 + 8), fill=(48, 61, 78), width=2)
        tw = d.textlength(label, font=font(F_REG, 18))
        d.text((tx - tw / 2, y1 + 16), label, font=font(F_REG, 18),
               fill=(92, 104, 120))

    # stepped path in real calendar time
    pts = [(x0, yy(equity[0][1]))]
    for t, v in equity[1:]:
        pts.append((xx(t), pts[-1][1]))
        pts.append((xx(t), yy(v)))
    pts[-2] = (cut_x - 18, pts[-2][1])
    pts[-1] = (cut_x - 18, pts[-1][1])
    pts.append((cut_x, pts[-1][1]))

    n_seg = len(pts) - 1
    upto = max(0, int(round(progress * n_seg)))
    tip = pts[max(upto, 0)]
    tip_val = vmin + (y1 - tip[1]) / (y1 - y0) * (vmax - vmin)

    if upto > 0:
        seg = pts[: upto + 1]
        area = seg + [(seg[-1][0], y1), (x0, y1)]
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).polygon(area, fill=(34, 197, 94, 40))
        img.alpha_composite(ov)
        d = ImageDraw.Draw(img)
        d.line(seg, fill=(34, 197, 94, 255), width=8, joint="curve")

    d.text((54, 678), f"\u20ac{tip_val:,.2f}", font=font(F_BOLD, 40), fill=TEXT)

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
            img.alpha_composite(Image.new("RGBA", img.size, (239, 68, 68, 16)))
        d = ImageDraw.Draw(img)
        d.line((cut_x, y0 - 10, cut_x, y1), fill=wall,
               width=13 if impact else 7)
        ex, ey = cut_x, pts[-1][1]
        ring = 26 if impact else 19
        d.ellipse((ex - ring, ey - ring, ex + ring, ey + ring),
                  outline=(239, 68, 68, 110), width=3)
        d.ellipse((ex - 12, ey - 12, ex + 12, ey + 12), fill=wall)
        d.text((cut_x - 96, y1 + 46), "23 JAN", font=font(F_BOLD, 24), fill=RED)

    d.text((cut_x + 42, (y0 + y1) // 2 - 10), "FEB \u2014 DEC 2024",
           font=font(F_REG, 19), fill=(44, 56, 72))

    d.text((56, 1508), "113 trades  \u00b7  \u20ac1,000 demo  \u00b7  Spotware",
           font=font(F_REG, 20), fill=DIM)
    return img.convert("RGB")


VARIANTS = [
    ("a_result", "Result-first", hook_result),
    ("b_curiosity", "Curiosity-first", hook_curiosity),
    ("c_streak", "Streak-first", hook_streak),
    ("d_title", "Name + year only", hook_title),
    ("e_poster", "Poster", hook_poster),
    ("f_cut", "The cut", hook_cut),
]


def fade(img, n, total=6):
    if n >= total:
        return img
    return Image.blend(Image.new("RGB", img.size, BG), img, n / total)


def render_video(fn, path):
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(FRAMES):
        blocks = max(0, min(20, int(round(f * 20 / (FRAMES - 4)))))
        img = fade(fn(blocks), f)
        proc.stdin.write(img.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg failed for {path}")


def page():
    cards = []
    notes = {
        "a_result": (
            "Number first, streak second. Instant qualification: the viewer knows the "
            "result and gets an unresolved beat. Best for YouTube and a cold feed that "
            "needs the payoff immediately."
        ),
        "b_curiosity": (
            "Starts green, turns red. Hides the final result, so the only way to learn "
            "how the year ended is to keep watching. Best for TikTok/Reels where "
            "curiosity beats a spoiler."
        ),
        "c_streak": (
            "The most visual and the most language-light. A giant 20 and 20 red blocks "
            "read before any sentence. Best for international reach and muted feeds."
        ),
        "d_title": (
            "Name and year only. No result, no streak, no spoiler - the whole video is the "
            "answer, and the end card carries every number. The cleanest cold open, but it "
            "asks the viewer to trust you before you have shown them anything."
        ),
        "e_poster": (
            "A poster: the year is the hero, the strategy is the subtitle. Big, high-contrast "
            "and instantly legible at arm's length. No result, so the run is the payoff."
        ),
        "f_cut": (
            "The real balance to the 23 Jan peak, then a hard red cut. It shows a winning "
            "start and refuses to show the rest - the strongest open loop of the six, and "
            "the only one where the chart itself is the hook."
        ),
    }
    for key, label, _ in VARIANTS:
        cards.append(f"""
        <section class="card">
          <div class="phone">
            <video src="{key}.mp4" poster="{key}.png" autoplay muted loop playsinline controls></video>
          </div>
          <div class="body">
            <div class="tag">{label}{' <span class="chosen">Chosen</span>' if key == 'f_cut' else ''}</div>
            <p>{notes[key]}</p>
            <p class="fine">1.5 s \u00b7 1080 \u00d7 1920 \u00b7 24 fps \u00b7 muted loop</p>
          </div>
        </section>""")

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TrendRider 2024 \u2014 hook variants</title>
<style>
  :root {{ --bg:#0b0f14; --panel:#131922; --text:#e5e7eb; --muted:#94a3b8;
           --accent:#f59e0b; --line:#2a3543; --red:#ef4444; --green:#22c55e; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--text);
          font:16px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
  header {{ padding:38px 32px 8px; max-width:1100px; }}
  h1 {{ margin:0 0 8px; font-size:30px; letter-spacing:.2px; }}
  p.sub {{ margin:0; color:var(--muted); max-width:820px; }}
  main {{ padding:24px 32px 80px; }}
  .grid {{ display:grid; grid-template-columns:repeat(3, minmax(0, 1fr)); gap:24px; align-items:start; }}
  @media (max-width:1100px) {{ .grid {{ grid-template-columns:repeat(2, minmax(0, 1fr)); }} }}
  @media (max-width:700px) {{ .grid {{ grid-template-columns:1fr; }} }}
  .card {{ background:var(--panel); border:1px solid var(--line); border-radius:22px;
           overflow:hidden; box-shadow:0 26px 60px rgba(0,0,0,.45); }}
  .phone {{ background:#000; }}
  .phone video {{ display:block; width:100%; height:auto; }}
  .body {{ padding:18px 20px 20px; }}
  .tag {{ display:inline-block; font-size:11px; font-weight:800; letter-spacing:.12em;
          text-transform:uppercase; color:var(--accent); margin-bottom:8px; }}
  .chosen {{ background:var(--green); color:#04130a; padding:2px 7px; border-radius:999px;
             letter-spacing:.08em; }}
  .body p {{ margin:0 0 10px; color:var(--muted); font-size:14px; }}
  .fine {{ font-size:12px; color:#6b7a8d; }}
  h2 {{ font-size:13px; letter-spacing:.1em; text-transform:uppercase; color:var(--muted);
        margin:38px 0 12px; }}
  ul {{ margin:0 0 18px; padding-left:18px; color:var(--muted); font-size:14px; }}
  li {{ margin-bottom:6px; }}
  .callout {{ border-left:3px solid var(--accent); background:#141b24; padding:14px 18px;
              border-radius:0 10px 10px 0; margin:18px 0; color:var(--muted); font-size:14px; }}
  .callout b {{ color:var(--text); }}
  code {{ background:#1b2430; padding:2px 6px; border-radius:5px; font-size:13px; }}
</style>
</head>
<body>
<header>
  <h1>TrendRider 2024 \u2014 pick the hook</h1>
  <p class="sub">Same frozen run, six openings. Each is 1.5 s, 1080 \u00d7 1920,
     24 fps, muted. The full-year run, results and cost cards are unchanged behind them.</p>
</header>
<main>
  <div class="grid">{''.join(cards)}</div>

  <h2>What to judge</h2>
  <ul>
    <li><b>First second:</b> can you tell what is being tested without reading a paragraph?</li>
    <li><b>Open loop:</b> after 1.5 s, is there a reason to keep watching?</li>
    <li><b>Trust:</b> does the number feel measured, or like a thumbnail claim?</li>
    <li><b>Muted and international:</b> does it still work with no sound and no English sentence?</li>
  </ul>

  <div class="callout">
    <b>Chosen: F — The cut.</b> It is the only opening where the hook is moving data instead
    of type, it shows a real winning start, and it refuses to show the rest. A stays as the
    safe YouTube variant, C as the streak-first alternate, E as the poster. B and D are kept
    only as reference. The full 9:16 cut with F is <code>trendrider_2024_9x16_cut.mp4</code>.
  </div>

  <p class="fine">Numbers come from <code>repro/2024-eurusd-h1/</code>:
     \u2212\u20ac222.94, 113 trades, 30.1% win rate, PF 0.69, 20-long losing streak
     23 Jan \u2192 2 May. Nothing here is a live result.</p>
</main>
</body>
</html>
"""
    with open(os.path.join(OUT, "index.html"), "w") as f:
        f.write(html)


def main():
    os.makedirs(OUT, exist_ok=True)
    for key, label, fn in VARIANTS:
        still = fn(20)
        still.save(os.path.join(OUT, f"{key}.png"))
        render_video(fn, os.path.join(OUT, f"{key}.mp4"))
        print(f"{label}: {key}.png + {key}.mp4")
    page()
    print(os.path.join(OUT, "index.html"))


if __name__ == "__main__":
    main()
