"""Every layer of the score, rendered on its own, at the level it sits in the mix.

    python3 videokit/stems.py
    # -> ../out/stems/01-sting.wav ... 07-air.wav

The point is to end a conversation of the form "which sound is the drum?". A
description cannot settle that; a file can. Each stem is the full 56.5 s of film
01 with one layer of `score_01` enabled and the rest silent, so the shape and the
timing are the film's, not a loop.

Levels are **not** normalised per stem. Every stem is written with the same
single gain the master uses, so what you hear is the balance you get in the film:
the clock really is that loud, and the air really is that quiet. A per-stem
normalise would make the noise floor as loud as the clings and answer nothing.

The gain is measured once, from the full mix, and applied unchanged:

    gain = 10 ** ((TARGET_LUFS - raw mix LUFS) / 20)

`stems.py` also prints what each layer contributes, so the page can state it
without anyone re-deriving it by hand.
"""

import argparse
import os
import sys
import tempfile

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.dirname(_HERE) not in sys.path:
    sys.path.insert(0, os.path.dirname(_HERE))

from videokit import audio  # noqa: E402
from videokit.run import Run  # noqa: E402

DEFAULT_OUT = os.path.join(os.path.dirname(_HERE), "..", "out", "stems")
DUR = 56.5

# Order matters: it is the film's own narrative order, top to bottom.
STEMS = [
    ("01-sting", "sting",
     "The signature. Three struck notes, C3 G3 C5, over a 55 Hz hit. 1.1 s at the "
     "top of the hook, identical in every film."),
    ("02-clock", "clock",
     "The chart clock. A low hit every 1.15 s (52 BPM), with a 150 Hz body, for "
     "as long as the chart is on screen."),
    ("03-orders", "orders",
     "One cling per order. G6 when a position is added, C6 when it is closed."),
    ("04-months", "months",
     "A woodblock wherever the calendar month turns. Axis context, well under "
     "the trades."),
    ("05-captions", "beats",
     "The three caption beats, each a low hit with a 150 Hz body."),
    ("06-cards", "cards",
     "The section landings: a riser into the hold, the result hit and its 98 Hz "
     "bed, three ticks on the cost card, and the last hit at the end."),
    ("07-air", "air",
     "The noise floor. Low-passed noise at about -44 dB that stops the gaps "
     "reading as a dropout."),
]


def raw(path, left, right):
    audio.write_wav(path, left, right)
    return path


def gain_of(path):
    """The one static gain the master uses, so stems keep their real balance."""
    lufs = audio.measure_lufs(path)
    if lufs is None:
        raise SystemExit("could not measure the full mix")
    return 10 ** ((audio.TARGET_LUFS - lufs) / 20.0), lufs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", default=str(audio.DEFAULT_RUN))
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args()

    run = Run.load(args.run)
    os.makedirs(args.out, exist_ok=True)

    tmp = os.path.join(tempfile.gettempdir(), "stem_mix.wav")
    full_l, full_r = audio.score_01(run, DUR)
    raw(tmp, full_l, full_r)
    gain, raw_lufs = gain_of(tmp)
    peak = float(np.abs(np.concatenate([full_l, full_r])).max() * gain)
    print(f"master: raw {raw_lufs:.1f} LUFS, gain {20 * np.log10(gain):+.1f} dB, "
          f"peak {peak:.2f}")

    rows = []
    for name, key, desc in STEMS:
        left, right = audio.score_01(run, DUR, only=(key,))
        left = left * gain
        right = right * gain
        # The master's peak-only limiter, applied here for the same reason: a
        # stem that peaks above the ceiling clips in a browser. Report the trim,
        # because a stem that had to be trimmed is telling you something.
        p = float(np.abs(np.concatenate([left, right])).max())
        trim = 0.0
        if p > audio.PEAK_CEILING:
            scale = audio.PEAK_CEILING / p
            left *= scale
            right *= scale
            trim = 20 * np.log10(scale)
            p = float(np.abs(np.concatenate([left, right])).max())
        path = os.path.join(args.out, f"{name}.wav")
        audio.write_wav(path, left, right)
        lufs = audio.measure_lufs(path)
        note = f"trim {trim:+.1f} dB" if trim else ""
        print(f"{name:12} peak {p:.3f}  {lufs:6.1f} LUFS  {note}  {desc.split('.')[0]}")
        rows.append((name, desc))

    print(f"\n{len(rows)} stems -> {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()
