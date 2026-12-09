"""Alternative scores, for the audition page only.

    python3 videokit/auditions.py --variant terminal \
        --video ../out/trendrider_2024_9x16_cut.mp4 \
        --out ../out/auditions/01_terminal.mp4

`audio.py` holds the score the films actually ship with: a signature, one cling
per order, and a surf bed. This file holds everything that was tried and did not
win - including `layers_full`, the arrangement with the 52 BPM clock, so a cut
layer can always be re-heard instead of argued about from memory.

| variant | what it is |
|---|---|
| `layers` | the shipping score: sting and one cling per order, over silence |
| `layers_air` | the same, with a near-silent noise floor (-44 dB) so the gaps are not dead |
| `layers_surf` | the same, with the surf bed - the version that got rejected |
| `layers_full` | the previous arrangement: same, plus the 52 BPM clock, months and card hits |
| `layers_closes` | the same, plus a C5/C3 note on every closed trade |
| `layers_single` | the same, but G6 for every order — direction only in the pan |
| `layers_drum` | the same, but a mechanical shut on the close (rejected: it read as a drum) |
| `sparse` | losses only — no win notes at all — plus months and card hits |
| `terminal` | a 55 BPM sub pulse under the chart, notes pulled back |
| `piano` | 60 BPM broken chord, no drums; struck string, stereo by pitch |
| `lofi` | 72 BPM boom-bap, FM electric piano, seeded vinyl crackle |
| `techno` | 110 BPM four-on-the-floor, no melody |
| `cinematic` | staccato low strings, timpani on the cards, key drop per section |
| `arpeggio` | a dry plucked 100 BPM bed (the second attempt) |
| `pads` | sustained detuned pads (the first attempt, the one that echoed) |

Nothing here is used by `render.py` or `summary.py`. If one of these wins, its
body moves into `audio.py` and the rest is deleted.
"""

import argparse
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.dirname(_HERE) not in sys.path:
    sys.path.insert(0, os.path.dirname(_HERE))

from videokit import audio  # noqa: E402
from videokit import stats  # noqa: E402
from videokit.run import Run  # noqa: E402

SR = audio.SR


# ---------------------------------------------------------------- shared

def _canvas(dur):
    n = int(round(dur * SR))
    return np.zeros(n), np.zeros(n), np.zeros(n)


def _trades(c, left, right, amp_scale=1.0, wins=True, losses=True):
    for at, trade in c["events"]:
        if trade.net > 0 and not wins:
            continue
        if trade.net <= 0 and not losses:
            continue
        size = min(1.0, abs(trade.net) / 8.0)
        amp = (0.11 + 0.06 * size) * amp_scale
        note = audio.WIN_NOTE if trade.net > 0 else audio.LOSS_NOTE
        sig = audio.marimba(amp, note, dur=0.50 if trade.net > 0 else 0.62)
        pan = 0.30 if trade.direction == "buy" else -0.30
        audio._add(left, at, sig, 1.0 - pan)
        audio._add(right, at, sig, 1.0 + pan)


def _months(c, mono, amp=0.030):
    for at in c["months"]:
        audio._add(mono, at, audio.wood(amp), 1.0)


def _cards(c, mono, dur):
    for at in c["beats"]:
        audio.hit(mono, at, 0.18)
    audio.riser(mono, c["chart_end"] - 1.8, c["chart_end"] - 0.04,
                amp=0.05, f0=90, f1=210)
    audio.hit(mono, c["result"], 0.20)
    audio.bed(mono, c["result"], c["result"] + 3.0, amp=0.05, f=98.00,
              attack=0.04, release=1.5)
    for k in range(3):
        audio.tick(mono, c["cost"] + 0.35 + k * 0.42, 0.05, f=1900.0)
    audio.hit(mono, c["end"], 0.17)


# ---------------------------------------------------------------- variants

def sparse(run, dur):
    """Losses only. The chart becomes the sound of things going wrong, and the
    wins are simply absent, which reads as relief without a note."""
    c = audio.film01_cues(run, dur)
    left, right, mono = _canvas(dur)
    audio.riser(mono, 0.0, c["chart_start"] - 0.06, amp=0.06)
    audio.air(mono, 0.0, dur, amp=0.010)
    _trades(c, left, right, amp_scale=1.15, wins=False)
    _months(c, mono, amp=0.034)
    _cards(c, mono, dur)
    left += mono
    right += mono
    return left, right


def terminal(run, dur):
    """A market clock: a 55 BPM sub pulse under the whole chart, notes pulled
    back so the pulse is the thing you feel."""
    c = audio.film01_cues(run, dur)
    left, right, mono = _canvas(dur)
    audio.riser(mono, 0.0, c["chart_start"] - 0.06, amp=0.05)
    audio.air(mono, 0.0, dur, amp=0.012)

    beat = 60.0 / 55.0
    at = c["chart_start"]
    while at < c["chart_end"]:
        audio.hit(mono, at, 0.055, f=55.0, dur=0.55)
        at += beat

    _trades(c, left, right, amp_scale=0.55)
    _months(c, mono, amp=0.024)
    _cards(c, mono, dur)
    left += mono
    right += mono
    return left, right


def arpeggio(run, dur):
    """The second attempt: dry plucked 100 BPM bed with a bass note and kick."""
    c = audio.film01_cues(run, dur)
    left, right, mono = _canvas(dur)

    ARP = {
        "Am": (220.00, 261.63, 329.63, 440.00),
        "F": (174.61, 220.00, 261.63, 349.23),
        "Dm": (293.66, 349.23, 440.00, 587.33),
    }
    BASS = {"Am": 110.00, "F": 87.31, "Dm": 146.83}

    def pluck(at, f, amp=0.10, dur=0.55, decay=0.17):
        n = int(dur * SR)
        tt = audio._t(n)
        env = np.exp(-tt / decay)
        ramp = audio._attack(n, 0.005)
        env[:len(ramp)] *= ramp
        sig = (np.sin(2 * np.pi * f * tt)
               + 0.30 * np.sin(2 * np.pi * 2 * f * tt)
               + 0.10 * np.sin(2 * np.pi * 3 * f * tt))
        audio._add(mono, at, sig * env, amp)

    def bass(at, f, amp=0.16):
        n = int(0.85 * SR)
        tt = audio._t(n)
        env = np.exp(-tt / 0.30)
        ramp = audio._attack(n, 0.008)
        env[:len(ramp)] *= ramp
        sig = np.sin(2 * np.pi * f * tt) + 0.22 * np.sin(2 * np.pi * 2 * f * tt)
        audio._add(mono, at, sig * env, amp)

    def kick(at, amp=0.18):
        n = int(0.32 * SR)
        tt = audio._t(n)
        f = 44.0 + (105.0 - 44.0) * np.exp(-tt / 0.028)
        phase = 2 * np.pi * np.cumsum(f) / SR
        body = np.sin(phase) * np.exp(-tt / 0.09)
        click = 0.18 * np.sin(2 * np.pi * 1600 * tt) * np.exp(-tt / 0.004)
        audio._add(mono, at, body + click, amp)

    sections = [
        (0.00, 1.83, "Am"),
        (1.83, 16.4, "Am"),
        (16.4, 37.8, "F"),
        (37.8, 45.17, "Dm"),
        (46.0, 49.0, "Am"),
        (49.0, 53.0, "F"),
        (53.0, dur, "Am"),
    ]

    def chord_at(t):
        for t0, t1, name in sections:
            if t0 <= t < t1:
                return name
        return sections[-1][2]

    audio.riser(mono, 0.0, c["chart_start"] - 0.06, amp=0.07)
    beat = 60.0 / 100.0
    at, i = c["chart_start"], 0
    while at < c["chart_end"]:
        name = chord_at(at)
        notes = ARP[name]
        pluck(at, notes[i % len(notes)])
        if i % 4 == 0:
            bass(at, BASS[name])
            kick(at, 0.17 if at < 37.8 else 0.0)
        at += beat
        i += 1

    _cards(c, mono, dur)
    left += mono
    right += mono
    return left, right


def pads(run, dur):
    """The first attempt: detuned sustained pads. Kept because it is the one
    that was called echoey, and the comparison is worth being able to hear."""
    c = audio.film01_cues(run, dur)
    left, right, mono = _canvas(dur)

    CH = {
        "Am": (110.00, 130.81, 164.81),
        "F": (87.31, 110.00, 130.81),
        "Dm": (146.83, 174.61, 220.00),
    }

    def pad(buf, t0, t1, chord, amp=0.10, attack=1.1, release=1.5, detune=0.0):
        n = int(round((t1 - t0) * SR))
        if n <= 0:
            return
        tt = audio._t(n)
        e = np.ones(n)
        a = min(n, max(1, int(attack * SR)))
        r = min(n, max(1, int(release * SR)))
        e[:a] = np.linspace(0.0, 1.0, a) ** 2
        e[-r:] *= np.linspace(1.0, 0.0, r) ** 2
        vib = 1.0 + 0.0012 * np.sin(2 * np.pi * 0.17 * tt)
        sig = np.zeros(n)
        for f in CH[chord]:
            f = f + detune
            for h, ha in ((1, 1.0), (2, 0.26), (3, 0.10), (4, 0.05)):
                sig += ha * np.sin(2 * np.pi * f * h * tt * vib + h)
        audio._add(buf, t0, sig * e, amp / 4.0)

    def drone(t0, t1, f=55.0, amp=0.06):
        n = int(round((t1 - t0) * SR))
        if n <= 0:
            return
        tt = audio._t(n)
        trem = 0.82 + 0.18 * np.sin(2 * np.pi * 0.09 * tt)
        sig = (np.sin(2 * np.pi * f * tt)
               + 0.35 * np.sin(2 * np.pi * 2 * f * tt + 0.7))
        audio._add(mono, t0, sig * trem, amp)

    for t0, t1, chord in ((0.0, 1.83, "Am"), (1.83, 16.4, "Am"),
                          (16.4, 37.8, "F"), (37.8, 45.17, "Dm"),
                          (46.0, 49.0, "Am"), (49.0, 53.0, "F"),
                          (53.0, dur, "Am")):
        pad(left, t0, t1, chord, 0.10, detune=+0.12)
        pad(right, t0, t1, chord, 0.10, detune=-0.12)

    drone(0.0, c["chart_end"], amp=0.026)
    drone(46.0, dur, amp=0.022)
    audio.riser(mono, 0.0, 1.75, amp=0.10)
    audio.riser(mono, c["chart_end"] - 1.8, c["chart_end"] - 0.04, amp=0.08)
    _cards(c, mono, dur)
    left += mono
    right += mono
    return left, right


# ---------------------------------------------------------------- music

def _chord_at(sections, t):
    for t0, t1, name in sections:
        if t0 <= t < t1:
            return name
    return sections[-1][2]


def _piano(amp, f, dur=1.9):
    """Struck string: inharmonic partials, per-partial decay, and a hammer tick.
    Decays on its own, so overlapping notes bloom instead of smearing."""
    n = int(dur * SR)
    tt = audio._t(n)
    sig = np.zeros(n)
    for k in range(1, 11):
        fk = f * k * np.sqrt(1.0 + 0.0004 * k * k)
        if fk > 11000:
            break
        sig += (1.0 / k ** 1.7) * np.sin(2 * np.pi * fk * tt) * np.exp(
            -tt / (0.85 / k ** 0.65))
    ramp = audio._attack(n, 0.004)
    sig[:len(ramp)] *= ramp
    return amp * sig


def _ep(amp, f, dur=1.4):
    """Electric piano: two-operator FM with a decaying index."""
    n = int(dur * SR)
    tt = audio._t(n)
    index = 2.6 * np.exp(-tt / 0.22)
    mod = np.sin(2 * np.pi * 2 * f * tt) * index
    sig = np.sin(2 * np.pi * f * tt + mod) * np.exp(-tt / 0.55)
    ramp = audio._attack(n, 0.006)
    sig[:len(ramp)] *= ramp
    return amp * sig


def _strings(amp, f, dur=0.55):
    """Staccato low string section: sawtooth-ish harmonics with a short bow.
    Short on purpose — a long bowed note is the thing that smears."""
    n = int(dur * SR)
    tt = audio._t(n)
    sig = np.zeros(n)
    for k in range(1, 9):
        sig += (1.0 / k) * np.sin(2 * np.pi * f * k * tt + k * 0.4)
    env = np.exp(-tt / 0.13)
    ramp = audio._attack(n, 0.012)
    env[:len(ramp)] *= ramp
    return amp * sig * env


def _snare(amp, at, seed=1):
    n = int(0.20 * SR)
    tt = audio._t(n)
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(n) * np.exp(-tt / 0.055)
    body = 0.35 * np.sin(2 * np.pi * 190 * tt) * np.exp(-tt / 0.045)
    return amp * (noise * 0.6 + body)


def _hat(amp, seed=1):
    n = int(0.045 * SR)
    tt = audio._t(n)
    rng = np.random.default_rng(seed)
    return amp * np.diff(rng.standard_normal(n), prepend=0.0) * np.exp(-tt / 0.008)


def _vinyl(mono, t0, t1, amp=0.004):
    """Crackle and hiss. Seeded, and far below the music."""
    n = int(round((t1 - t0) * SR))
    if n <= 0:
        return
    rng = np.random.default_rng(7)
    hiss = rng.standard_normal(n) * 0.25
    pops = np.zeros(n)
    for _ in range(int((t1 - t0) * 6)):
        i = int(rng.uniform(0, n - 1))
        pops[i] = rng.uniform(-1.0, 1.0)
    audio._add(mono, t0, hiss + pops, amp)


def piano(run, dur):
    """60 BPM, one broken chord, no drums. The quietest of the music options."""
    c = audio.film01_cues(run, dur)
    left, right, mono = _canvas(dur)

    VOICE = {
        "Am": (220.00, 261.63, 329.63, 440.00),
        "F": (174.61, 220.00, 261.63, 349.23),
        "Dm": (293.66, 349.23, 440.00, 523.25),
    }
    ROOT = {"Am": 110.00, "F": 87.31, "Dm": 146.83}
    sections = [(0.00, c["chart_start"], "Am"),
                (c["chart_start"], 16.4, "Am"),
                (16.4, 37.8, "F"),
                (37.8, c["chart_end"], "Dm"),
                (c["result"], c["cost"], "Am"),
                (c["cost"], c["end"], "F"),
                (c["end"], dur, "Am")]

    audio.air(mono, 0.0, dur, amp=0.006)

    bar, eighth = 4.0, 0.5
    pattern = (0, 2, 1, 3, 2, 1, 3, 2)
    at = c["chart_start"]
    i = 0
    while at < c["chart_end"]:
        name = _chord_at(sections, at)
        notes = VOICE[name]
        f = notes[pattern[i % len(pattern)]]
        # Low notes lean left, high notes right: a piano's own geometry.
        pan = (f - 300.0) / 900.0
        sig = _piano(1.0, f)
        audio._add(left, at, sig, 0.085 * (1.0 - pan))
        audio._add(right, at, sig, 0.085 * (1.0 + pan))
        if i % 8 == 0:
            audio._add(left, at, _piano(1.0, ROOT[name], 2.4), 0.10)
            audio._add(right, at, _piano(1.0, ROOT[name], 2.4), 0.10)
        at += eighth
        i += 1

    for t0, t1 in ((c["result"], c["cost"]), (c["cost"], c["end"]),
                   (c["end"], dur)):
        audio._add(mono, t0, _piano(1.0, 110.00, 3.0), 0.11)
        audio._add(mono, t0, _piano(1.0, 164.81, 3.0), 0.07)

    _cards(c, mono, dur)
    left += mono
    right += mono
    return left, right


def techno(run, dur):
    """110 BPM, four on the floor, no melody. The energy option."""
    c = audio.film01_cues(run, dur)
    left, right, mono = _canvas(dur)

    bpm = 110.0
    beat = 60.0 / bpm
    at = c["chart_start"]
    i = 0
    while at < c["chart_end"]:
        n = int(0.34 * SR)
        tt = audio._t(n)
        f = 46.0 + (120.0 - 46.0) * np.exp(-tt / 0.030)
        phase = 2 * np.pi * np.cumsum(f) / SR
        body = np.sin(phase) * np.exp(-tt / 0.085)
        click = 0.25 * np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt / 0.003)
        audio._add(mono, at, body + click, 0.34)

        audio._add(mono, at + beat / 2, _hat(1.0, seed=i + 11), 0.05)
        if i % 4 in (1, 3):
            audio._add(mono, at, _snare(1.0, at, seed=i + 101), 0.11)
        if i % 4 == 0:
            n2 = int(1.5 * SR)
            t2 = audio._t(n2)
            sub = np.sin(2 * np.pi * 55.0 * t2) * np.exp(-t2 / 0.45)
            audio._add(mono, at, sub, 0.20)
        at += beat
        i += 1

    _cards(c, mono, dur)
    left += mono
    right += mono
    return left, right


def lofi(run, dur):
    """72 BPM boom-bap with an electric piano and vinyl crackle. Warm, familiar,
    and the only one that sounds like something a trader already listens to."""
    c = audio.film01_cues(run, dur)
    left, right, mono = _canvas(dur)

    CH = {"Am": (220.00, 261.63, 329.63),
          "F": (174.61, 220.00, 261.63),
          "Dm": (293.66, 349.23, 440.00)}
    ROOT = {"Am": 110.00, "F": 87.31, "Dm": 146.83}
    sections = [(0.00, 16.4, "Am"), (16.4, 37.8, "F"),
                (37.8, c["chart_end"], "Dm"),
                (c["result"], c["cost"], "Am"),
                (c["cost"], c["end"], "F"),
                (c["end"], dur, "Am")]

    _vinyl(mono, 0.0, dur, amp=0.006)
    audio.air(mono, 0.0, dur, amp=0.004)

    bpm = 72.0
    beat = 60.0 / bpm
    at = c["chart_start"]
    i = 0
    while at < c["chart_end"]:
        name = _chord_at(sections, at)
        step = i % 4
        if step in (0, 2):
            n = int(0.30 * SR)
            tt = audio._t(n)
            f = 44.0 + (100.0 - 44.0) * np.exp(-tt / 0.030)
            phase = 2 * np.pi * np.cumsum(f) / SR
            audio._add(mono, at,
                       np.sin(phase) * np.exp(-tt / 0.10), 0.26)
        if step in (1, 3):
            audio._add(mono, at, _snare(1.0, at, seed=i + 7), 0.10)
            for f in CH[name]:
                audio._add(mono, at, _ep(1.0, f, 1.0), 0.055)
        audio._add(mono, at, _hat(1.0, seed=i + 3), 0.030)
        audio._add(mono, at + beat * 0.5, _hat(1.0, seed=i + 19), 0.045)
        if step == 0:
            audio._add(mono, at, _ep(1.0, ROOT[name], 1.6), 0.10)
        at += beat
        i += 1

    _cards(c, mono, dur)
    left += mono
    right += mono
    return left, right


def cinematic(run, dur):
    """Staccato low strings, timpani on the turns, no pad. Drama without the
    sustained string wash that smears."""
    c = audio.film01_cues(run, dur)
    left, right, mono = _canvas(dur)

    audio.riser(mono, 0.0, c["chart_start"] - 0.06, amp=0.09)
    audio.air(mono, 0.0, dur, amp=0.006)

    bpm = 100.0
    eighth = 60.0 / bpm / 2
    at = c["chart_start"]
    i = 0
    # One low bar per section, so the harmony moves with the story.
    sections = [(c["chart_start"], 16.4, 55.00),
                (16.4, 37.8, 43.65),
                (37.8, c["chart_end"], 73.42)]
    while at < c["chart_end"]:
        f = _chord_at(sections, at)
        amp = 0.115 if i % 4 == 0 else 0.075
        if i % 2 == 0:
            audio._add(left, at, _strings(amp, f), 1.0)
            audio._add(right, at, _strings(amp, f), 1.0)
            audio._add(left, at, _strings(amp * 0.5, f * 1.5), 1.0)
            audio._add(right, at, _strings(amp * 0.5, f * 1.5), 1.0)
        else:
            audio._add(left, at, _strings(amp * 0.6, f * 1.5), 1.0)
            audio._add(right, at, _strings(amp * 0.6, f * 1.5), 1.0)
        at += eighth
        i += 1

    def timpani(t, amp=0.28, f=62.0):
        n = int(1.3 * SR)
        tt = audio._t(n)
        glide = f * (1.0 + 0.25 * np.exp(-tt / 0.06))
        phase = 2 * np.pi * np.cumsum(glide) / SR
        sig = np.sin(phase) * np.exp(-tt / 0.42)
        rng = np.random.default_rng(int(t * 100))
        sig += 0.10 * rng.standard_normal(n) * np.exp(-tt / 0.02)
        audio._add(mono, t, sig, amp)

    for at in c["beats"]:
        timpani(at, 0.22, 78.0)
    timpani(c["chart_end"] - 0.02, 0.26, 62.0)
    timpani(c["result"], 0.30, 55.0)
    timpani(c["cost"], 0.18, 62.0)
    timpani(c["end"], 0.24, 49.0)
    audio.riser(mono, c["chart_end"] - 1.9, c["chart_end"] - 0.04,
                amp=0.09, f0=70, f1=260)

    left += mono
    right += mono
    return left, right


AIR = ("sting", "orders", "air")
SURF = ("sting", "orders", "waves")

VARIANTS = {
    "layers": lambda run, dur: audio.score_01(run, dur),
    "layers_air": lambda run, dur: audio.score_01(run, dur, layers=AIR),
    "layers_surf": lambda run, dur: audio.score_01(run, dur, layers=SURF),
    "layers_full": lambda run, dur: audio.score_01(run, dur, layers=audio.LAYERS_FULL),
    "layers_closes": lambda run, dur: audio.score_01(run, dur, outcomes=True),
    "layers_single": lambda run, dur: audio.score_01(run, dur, orders="single"),
    "layers_drum": lambda run, dur: audio.score_01(run, dur, orders="drum"),
    "sparse": sparse,
    "terminal": terminal,
    "arpeggio": arpeggio,
    "pads": pads,
    "piano": piano,
    "techno": techno,
    "lofi": lofi,
    "cinematic": cinematic,
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", required=True, choices=sorted(VARIANTS))
    ap.add_argument("--run", default=str(audio.DEFAULT_RUN))
    ap.add_argument("--dur", type=float, default=None)
    ap.add_argument("--video", default=None)
    ap.add_argument("--wav", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    dur = args.dur or (audio.duration_of(args.video) if args.video else None)
    if dur is None:
        raise SystemExit("give --dur or --video")

    run = Run.load(args.run)
    left, right = VARIANTS[args.variant](run, dur)

    wav = args.wav or os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        os.pardir, os.pardir, "out", f"auditions/01_{args.variant}.wav",
    )
    wav = os.path.abspath(wav)
    os.makedirs(os.path.dirname(wav), exist_ok=True)
    audio.write_wav(wav, left, right)
    lufs = audio.normalise(wav)
    print(f"{args.variant}: {dur:.2f}s  {lufs:.1f} LUFS  -> {wav}")

    if args.video and args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        audio.mux(args.video, wav, args.out)
        print(args.out)


if __name__ == "__main__":
    main()
