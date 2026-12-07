#!/usr/bin/env python3
"""Render one frozen run into one video.

    python3 videokit/render.py --run repro/2024-eurusd-h1 --aspect 9:16 --hook f
    python3 videokit/render.py --run repro/2024-eurusd-h1 --aspect 16:9 --hook f
    python3 videokit/render.py --run repro/2024-eurusd-h1 --aspect 4:5 --hook f
    python3 videokit/render.py --run repro/2024-eurusd-h1 --aspect 9:16 --stills

Outputs default to `<video stem>_<aspect>[_cut].mp4` beside the repro folder.
Every number, date and cost line is read from the run; none is typed here.
"""

import argparse
import glob
import os
import subprocess
import sys

from PIL import Image

_HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.dirname(_HERE) not in sys.path:
    sys.path.insert(0, os.path.dirname(_HERE))

from videokit import beats, stats  # noqa: E402
from videokit.run import Run  # noqa: E402
from videokit import feed, vertical, wide  # noqa: E402

ASPECTS = {"9:16": vertical, "16:9": wide, "4:5": feed}
TAGS = {"9:16": "9x16", "16:9": "16x9", "4:5": "4x5"}

# video/videokit/render.py -> repo root -> out/
OUT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "out",
)


# Hook A is the default cut, so it keeps the bare name; the rest are suffixed
# the way the publish kit and preview page refer to them.
HOOK_SUFFIX = {"a": "", "b": "_peak", "c": "_streak",
               "d": "_title", "e": "_poster", "f": "_cut"}


def default_output(run, aspect, hook):
    tag = TAGS[aspect]
    stem = f"{run.brand.lower()}_{run.year}_{tag}"
    stem += HOOK_SUFFIX.get(hook, f"_{hook}")
    return os.path.join(OUT, stem + ".mp4")


def still_indexes(n):
    return [
        ("chart_25", min(int(0.25 * n), n - 1)),
        ("chart_50", min(int(0.50 * n), n - 1)),
        ("chart_75", min(int(0.75 * n), n - 1)),
        ("chart_100", n - 1),
    ]


def beat_indexes(rows, beat_list):
    """One frame per caption, at the middle of its window, for review."""
    out = []
    for n, beat in enumerate(beat_list, start=1):
        inside = [i for i, (t, _, _) in enumerate(rows)
                  if beat.at <= stats.dt(t) <= beat.end]
        if inside:
            out.append((f"beat_{n}", inside[len(inside) // 2]))
    return out


def main():
    ap = argparse.ArgumentParser(
        description="Render a frozen cTrader run to 9:16, 16:9 or 4:5."
    )
    ap.add_argument("--run", default="../lab/bots/TrendRiderBot/repro/2024-eurusd-h1",
                    help="frozen run folder")
    ap.add_argument("--aspect", choices=sorted(ASPECTS), default="9:16")
    ap.add_argument("--hook", default=None,
                    help="a..f (9:16), a/f (16:9), a/c/f (4:5); "
                         "defaults to video.json")
    ap.add_argument("--out", default=None)
    ap.add_argument("--stills", action="store_true",
                    help="write stills and exit")
    ap.add_argument("--stills-dir", default=None)
    ap.add_argument("--frames", default=None,
                    help="override the capture folder (frame_*.png)")
    ap.add_argument("--fps", type=int, default=24)
    args = ap.parse_args()

    module = ASPECTS[args.aspect]
    run = Run.load(args.run)

    if args.frames:
        import glob
        folder = os.path.expanduser(args.frames)
        run.frames = sorted(glob.glob(os.path.join(folder, "frame_*.png")))
        if not run.frames:
            raise SystemExit(f"no frame_*.png in {folder}")

    hook = args.hook or run.meta.get("hook") or ("f" if args.aspect == "16:9" else "a")
    if hook not in module.HOOKS:
        raise SystemExit(
            f"hook {hook!r} is not available for {args.aspect}; "
            f"choose from {', '.join(sorted(module.HOOKS))}"
        )

    rows = stats.series(run.report, len(run.frames))
    curve = [row[1] for row in rows]
    axis = module.axis_for(run, curve)
    beat_list = beats.for_run(run)

    print(f"run:    {run.root}")
    print(f"frames: {len(run.frames)}  ·  {args.aspect}  ·  hook {hook}")
    print(f"result: {run.net:+.2f}  ·  {run.trade_count} trades")

    if hook == "f":
        peak_time, _ = run.peak_point()
        span = (run.end - run.start).total_seconds()
        fraction = (peak_time - run.start).total_seconds() / span
        if fraction > 0.6:
            print(f"warning: high-water mark is at {fraction:.0%} of the period;"
                  " the cut hook expects an early peak")

    if args.stills:
        folder = os.path.abspath(
            args.stills_dir
            or os.path.join(OUT, "stills", f"{TAGS[args.aspect]}_still")
        )
        os.makedirs(folder, exist_ok=True)
        hook_img = module.make_hook(run, hook)
        module.fade(hook_img, 10).save(os.path.join(folder, "hook.png"))
        for name, idx in still_indexes(len(rows)) + beat_indexes(rows, beat_list):
            t, eq, done = rows[idx]
            w, pf, avg = (
                stats.running_stats(run.report["history"]["items"], t)
                or (None, None, None)
            )
            native = Image.open(run.frames[idx]).convert("RGB")
            frame = module.compose_chart(
                run, native, eq, done, t, idx / (len(rows) - 1),
                w, pf, avg, curve[: idx + 1], len(rows), axis, beat_list,
            ).convert("RGB")
            frame.save(os.path.join(folder, name + ".png"))
            print("still", name)
        module.results_card(run, curve, axis).save(
            os.path.join(folder, "results.png"))
        module.cost_card(run, curve, axis).save(
            os.path.join(folder, "cost.png"))
        module.end_card(run).save(os.path.join(folder, "end.png"))
        print("still results, cost, end")
        print(folder)
        return

    out = os.path.abspath(args.out or default_output(run, args.aspect, hook))
    os.makedirs(os.path.dirname(out), exist_ok=True)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{module.W}x{module.H}", "-r", str(args.fps), "-i", "-",
        "-c:v", "libx264", "-preset", "slow", "-crf", "16",
        "-maxrate", "12M", "-bufsize", "24M",
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", out,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def emit(img, index):
        proc.stdin.write(img.convert("RGB").tobytes())
        if index % 100 == 0:
            print(f"  {index}", flush=True)

    index = 0
    hook_last = None
    for k in range(module.HOOK_FRAMES):
        if hook in module.ANIMATED_HOOKS:
            progress = int(round(20 * min(1.0, k / (module.HOOK_FRAMES - 4))))
            frame = module.make_hook_frame(run, hook, progress)
        else:
            frame = module.make_hook(run, hook)
        hook_last = module.fade(frame, k)
        emit(hook_last, index)
        index += 1

    # The animated hooks land on their payoff on the last frame; hold it long
    # enough to read before the hard cut into the chart.
    for _ in range(getattr(module, "HOOK_HOLD", 0)):
        emit(hook_last, index)
        index += 1

    last = None
    for i in range(len(rows)):
        t, eq, done = rows[i]
        w, pf, avg = (
            stats.running_stats(run.report["history"]["items"], t)
            or (None, None, None)
        )
        native = Image.open(run.frames[i]).convert("RGB")
        last = module.compose_chart(
            run, native, eq, done, t, i / (len(rows) - 1),
            w, pf, avg, curve[: i + 1], len(rows), axis, beat_list,
        ).convert("RGB")
        emit(last, index)
        index += 1

    # Hold the closing frame: the last trade lands one frame before the card,
    # so without this the HUD never visibly reaches the final numbers.
    for _ in range(module.HOLD_FRAMES):
        emit(last, index)
        index += 1

    results = module.results_card(run, curve, axis)
    for k in range(module.RESULT_FRAMES):
        emit(module.fade(results, k), index)
        index += 1

    cost = module.cost_card(run, curve, axis)
    for k in range(module.COST_FRAMES):
        emit(module.fade(cost, k), index)
        index += 1

    end = module.end_card(run)
    for k in range(module.END_FRAMES):
        emit(module.fade(end, k), index)
        index += 1

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg failed: {proc.returncode}")

    print(out)
    print(f"{index} frames  ·  {index / args.fps:.2f}s")


if __name__ == "__main__":
    main()
