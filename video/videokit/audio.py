"""A score derived from the run, not written over it.

    # write the bed on its own
    python3 videokit/audio.py --film 01 --wav ../out/score_01.wav

    # or mux it onto a rendered cut (video is copied, not re-encoded)
    python3 videokit/audio.py --film 01 \
        --video ../out/trendrider_2024_9x16_cut.mp4 \
        --out ../out/trendrider_2024_9x16_cut_sound.mp4

Two films, two scores, and neither is a song. The score is two sounds, and an
optional bed read from video/audio/film-<n>.json:

1. **The signature.** C3-G3-C5 on struck bars over a 55 Hz hit, at the top of the
   hook. Identical in every film - that repetition is the whole point.
2. **The order clings.** One per order, at the frame the order appears: G6 when a
   position is added, C6 when one is closed, a fifth apart. 114 orders on film
   01: 56 adds, 58 closes.

3. **The bed.** Decided per film by `video/audio/film-01.json` - "none", "air",
   "waves", or "track" (any file, credited). Film 01 is "none": 114 clings in 43
   seconds are already the whole texture, and anything continuous on top of them
   is an element the picture does not contain. The surf in `waves()` - an
   irregular swell every 7.5 s, foam on the crest, a low rumble, independent
   noise left and right - is still there for film 02, which is sparse enough to
   need a floor. Both `air` and `waves` are also reachable as a layer,
   `layers=("sting","orders","waves")`, which is how the auditions render them.

That is the shipped arrangement (`LAYERS_SIMPLE`). The 52 BPM chart clock, the
month woodblocks, the caption and card hits and the riser are still in the file
behind `layers=LAYERS_FULL`, because it is easier to switch a layer off than to
argue about it - but they are off. The clock especially: at 114 orders in 43
seconds the trades are already a fast rhythm, and a pulse under them is a second
one that carries no information. It is what a listener calls "a drum".

`--outcomes` adds a note on each close as well (C5 win, C3 loss, level by size).
Off by default: one sound per decision is clearer than two.

Film 02 uses the same sting and the same surf, then one note per ladder row as
the row lands. That film has nine rows, not 114, so a marker costs nothing there.

The mapping is not arbitrary: the notes sit in C3-C6 because a phone speaker
cannot reproduce much below C3, the ticks are struck bars rather than sines
because sines test as unpleasant, and the bed is surf rather than a hiss because
a swell gives the ear a floor without suggesting a beat. The sources are in
`docs/audio-notes.md`.

Timelines are read from the renderer modules and checked against the film's
duration. If a card length changes, the score fails loudly instead of drifting.
"""

import argparse
import bisect
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.dirname(_HERE) not in sys.path:
    sys.path.insert(0, os.path.dirname(_HERE))

from videokit import beats, feed, stats, summary, vertical, wide  # noqa: E402
from videokit.run import Run  # noqa: E402

SR = 48000
TARGET_LUFS = -18.0
PEAK_CEILING = 0.89          # about -1 dBFS

# Two notes, one mapping: a loss is C3, a win is C5. Pitch rises with the
# outcome, which is the polarity listeners expect for a money axis.
LOSS_NOTE = 130.81           # C3, the low end of the recommended chart range
WIN_NOTE = 523.25            # C5, the high end

REPO = Path(_HERE).parents[1]
DEFAULT_RUN = REPO / "lab/bots/TrendRiderBot/repro/2024-eurusd-h1"
DEFAULT_MANIFEST = REPO / "video/summaries/all-runs.json"
# Where a bed goes, as data: one JSON per film, so a track can be swapped in
# without touching this file.
SPEC_DIR = REPO / "video/audio"


# ---------------------------------------------------------------- primitives

def _t(n):
    return np.arange(n, dtype=np.float64) / SR


def _add(buf, at, sig, amp=1.0):
    i = int(round(at * SR))
    if i < 0:
        sig = sig[-i:]
        i = 0
    n = min(len(sig), len(buf) - i)
    if n > 0:
        buf[i:i + n] += amp * sig[:n]


def _attack(n, seconds=0.004):
    a = min(n, max(1, int(seconds * SR)))
    return np.linspace(0.0, 1.0, a)


# ---------------------------------------------------------------- voices

def marimba(amp, f, dur=0.50):
    """A struck bar. Pure sines test as unpleasant in the sonification
    literature, and a sine is also the thing that hums; a struck bar has a fast
    attack and inharmonic partials (1, 3.93, 9.24 are the bar modes), so it
    reads as an instrument and decays to nothing."""
    n = int(dur * SR)
    tt = _t(n)
    sig = (np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.16)
           + 0.38 * np.sin(2 * np.pi * f * 3.93 * tt) * np.exp(-tt / 0.045)
           + 0.11 * np.sin(2 * np.pi * f * 9.24 * tt) * np.exp(-tt / 0.018))
    ramp = _attack(n, 0.002)
    sig[:len(ramp)] *= ramp
    return amp * sig


def wood(amp, dur=0.09):
    """A woodblock, for month boundaries. Dry, short, and far quieter than a
    trade: it is axis context, not an event."""
    n = int(dur * SR)
    tt = _t(n)
    sig = (np.sin(2 * np.pi * 784.0 * tt) * np.exp(-tt / 0.011)
           + 0.45 * np.sin(2 * np.pi * 1176.0 * tt) * np.exp(-tt / 0.006))
    ramp = _attack(n, 0.001)
    sig[:len(ramp)] *= ramp
    return amp * sig


def bed(buf, t0, t1, f=82.41, amp=0.035, attack=1.2, release=1.6):
    """One low note for a landing. Not a pad and not a bed under the whole film:
    no detune, so it cannot beat against itself, and short enough that it is a
    gesture rather than a drone."""
    n = int(round((t1 - t0) * SR))
    if n <= 0:
        return
    tt = _t(n)
    sig = np.sin(2 * np.pi * f * tt) + 0.22 * np.sin(2 * np.pi * 2 * f * tt)
    env = np.ones(n)
    a = min(n, max(1, int(attack * SR)))
    r = min(n, max(1, int(release * SR)))
    env[:a] = np.linspace(0.0, 1.0, a) ** 2
    env[-r:] *= np.linspace(1.0, 0.0, r) ** 2
    _add(buf, t0, sig * env, amp)


def hit(buf, at, amp, f=52.0, dur=1.1, body=0.5):
    """A section landing: sub plus a 150 Hz body so a phone speaker can hear it.
    `body` raises the mid companion when the hit has to read on a phone rather
    than be felt in the chest."""
    n = int(dur * SR)
    tt = _t(n)
    glide = f * (1.0 + 0.45 * np.exp(-tt / 0.05))
    phase = 2 * np.pi * np.cumsum(glide) / SR
    sub = np.sin(phase) * np.exp(-tt / 0.34)
    mid = body * np.sin(2 * np.pi * 150 * tt) * np.exp(-tt / 0.17)
    _add(buf, at, sub + mid, amp)


def _sshape(n, lo, hi, seed, order=2.0):
    """Seeded noise shaped into a band, with soft skirts. Normalised to 1."""
    rng = np.random.default_rng(seed)
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    low = 1.0 / (1.0 + (lo / np.maximum(f, 1e-9)) ** order) if lo > 0 else 1.0
    high = 1.0 / (1.0 + (f / hi) ** order) if hi < SR / 2 else 1.0
    y = np.fft.irfft(spec * low * high, n)
    return y / max(np.abs(y).max(), 1e-9)


def waves(left, right, t0, t1, amp=0.044, period=7.5, seed=77031):
    """Surf in place of a hiss: the room tone the film sits in.

    Three layers, which is what makes it read as water rather than as noise:

    - body, 45-1500 Hz, amplitude-modulated by an irregular swell;
    - foam, 2.2-9 kHz, gated hard by the crest of the swell, so it only appears
      as a wave breaks;
    - rumble, 30-180 Hz, under the crest only.

    The swell is a slow sine mixed with a seeded random walk, so the waves are
    irregular instead of metronomic — a periodic swell would be a rhythm, and a
    rhythm is the thing being removed. Each channel gets its own noise and its
    own slightly different swell, which is width from decorrelation, not delay:
    there is nothing to comb-filter.

    Seeded, so the film's surf is byte-reproducible.
    """
    n = int(round((t1 - t0) * SR))
    if n <= 0:
        return
    m = max(8, int(n / (SR / 40.0)) + 4)  # 40 Hz control rate

    def swell(sd):
        rng = np.random.default_rng(sd)
        slow = np.sin(2 * np.pi * np.arange(m) / (period * 40.0)
                      + rng.uniform(0.0, 2 * np.pi))
        walk = np.cumsum(rng.standard_normal(m))
        walk -= walk.mean()
        walk /= max(walk.std(), 1e-9)
        walk = np.tanh(0.9 * walk)
        e = 0.74 * (0.5 + 0.5 * slow) + 0.26 * (0.5 + 0.5 * walk)
        e = 0.10 + 0.90 * np.clip(e, 0.0, 1.0) ** 1.25
        return np.interp(np.linspace(0.0, m - 1, n), np.arange(m), e)

    gate = np.ones(n)
    fade = min(n // 2, int(2.0 * SR))
    gate[:fade] = np.linspace(0.0, 1.0, fade)
    gate[-fade:] *= np.linspace(1.0, 0.0, fade)

    for buf, sd in ((left, seed), (right, seed + 17)):
        env = swell(sd)
        body = _sshape(n, 45.0, 1500.0, sd + 1)
        foam = _sshape(n, 2200.0, 9000.0, sd + 2)
        rumble = _sshape(n, 30.0, 180.0, sd + 3)
        sig = (body * env ** 1.5
               + 0.24 * foam * env ** 5
               + 0.35 * rumble * env ** 2)
        _add(buf, t0, sig * gate, amp)


def air(buf, t0, t1, amp=0.006, cutoff=600.0, seed=20240101):
    """Low-passed noise at about -44 dB. Not a tone and not a drone: it is the
    room the ticks happen in, and it stops the gaps between trades reading as a
    dropout. Seeded, so the file is reproducible."""
    n = int(round((t1 - t0) * SR))
    if n <= 0:
        return
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(n)
    # Fourth-order low-pass in the frequency domain: gentle enough to stay a
    # hiss rather than a hum, and fast enough to be a one-liner.
    spec = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    spec *= 1.0 / (1.0 + (freqs / cutoff) ** 4)
    noise = np.fft.irfft(spec, n)
    noise /= max(np.abs(noise).max(), 1e-9)
    fade = min(n // 2, int(1.5 * SR))
    env = np.ones(n)
    env[:fade] = np.linspace(0.0, 1.0, fade)
    env[-fade:] *= np.linspace(1.0, 0.0, fade)
    _add(buf, t0, noise * env, amp)


def _bandnoise(n, lo, hi, seed=1):
    """Seeded noise inside a band. Sixth-order skirts, so the result is a click
    with a character rather than a hiss."""
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    low = 1.0 / (1.0 + (lo / np.maximum(f, 1e-9)) ** 6)
    high = 1.0 / (1.0 + (f / hi) ** 6)
    y = np.fft.irfft(spec * low * high, n)
    return y / max(np.abs(y).max(), 1e-9)


def order_add(amp, f=1567.98, dur=0.16):
    """A position is added: the cling of a coin landing in a till.

    A six-millisecond metal click, then a bell with inharmonic partials (1, 2.52,
    4.18 — a struck disc, not a string). Fast decay, so 114 of them still leave
    gaps. This is the sound every shop, app and trading terminal already uses for
    "that went through".

    `f` is the only variable: G6 for an add, C6 for a close. Both stay in the
    same family, so the film has one order sound with two pitches rather than a
    bell in one direction and a drum in the other.
    """
    n = int(dur * SR)
    tt = _t(n)

    click_n = int(0.006 * SR)
    click = _bandnoise(click_n, 2200.0, 7000.0, seed=41) * np.exp(-_t(click_n) / 0.0025)

    bell = (1.00 * np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.075)
            + 0.52 * np.sin(2 * np.pi * f * 2.52 * tt) * np.exp(-tt / 0.038)
            + 0.14 * np.sin(2 * np.pi * f * 4.18 * tt) * np.exp(-tt / 0.020))
    ramp = _attack(n, 0.0012)
    bell[:len(ramp)] *= ramp

    out = 0.62 * bell
    out[:click_n] += 0.55 * click
    return amp * out


def order_exit(amp, f=1046.50, dur=0.15):
    """The same cling one fifth lower. This is what a close sounds like.

    Kept as a function of its own so the two directions read at a glance in the
    score, and so the rejected drum version stays out of the shipped path.
    """
    return order_add(amp, f=f, dur=dur)


def order_drum(amp, dur=0.13):
    """The rejected version, kept only so the audition can re-hear it.

    A dull mechanical shut: broadband 300 Hz to 2 kHz, a 25 ms decay, a 165 Hz
    body and a short downward sweep. Called a drum, and it did read as one — the
    shipped score uses two clings instead.
    """
    n = int(dur * SR)
    tt = _t(n)

    shut_n = int(0.028 * SR)
    shut = _bandnoise(shut_n, 300.0, 2100.0, seed=53) * np.exp(-_t(shut_n) / 0.011)

    body = np.sin(2 * np.pi * 165.0 * tt) * np.exp(-tt / 0.055)
    glide = 420.0 * (200.0 / 420.0) ** np.minimum(tt / 0.045, 1.0)
    sweep = np.sin(2 * np.pi * np.cumsum(glide) / SR) * np.exp(-tt / 0.035)

    out = 0.55 * body + 0.22 * sweep
    out[:shut_n] += 1.00 * shut
    return amp * out


def sting(mono, at, amp=0.15):
    """The show's signature, identical at the top of every film.

    Root, fifth, octave on the same struck bars the trades use, so the logo is
    made of the same material as the score. It outlines a tonic triad, which is
    why it resolves rather than asking a question: this is the sound of the
    film starting, not of something being wrong.
    """
    for k, (f, level) in enumerate(((LOSS_NOTE, 1.00),
                                    (LOSS_NOTE * 1.5, 0.70),
                                    (WIN_NOTE, 0.92))):
        _add(mono, at + k * 0.135, marimba(amp * level, f, dur=0.90), 1.0)
    hit(mono, at, amp * 1.47, f=55.0, dur=1.5)


def pulse(mono, t0, t1, bpm=52.0, amp=0.027):
    """The chart's clock: a low hit on the beat, running only under the chart.

    Tempo is the one thing trading-focus playlists agree on, 50-65 BPM. The hit
    carries a 150 Hz body as well as the sub, so a phone speaker gets something
    even though the 55 Hz fundamental is gone. This is a clock, not a bed: it
    stops when the chart stops.
    """
    beat = 60.0 / bpm
    at = t0
    while at < t1 - 1e-6:
        hit(mono, at, amp, f=55.0, dur=0.62, body=0.75)
        at += beat


def tick(buf, at, amp, f=2400.0, dur=0.05):
    n = int(dur * SR)
    tt = _t(n)
    _add(buf, at, np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.009), amp)


def riser(buf, t0, t1, amp=0.07, f0=150.0, f1=760.0):
    n = int(round((t1 - t0) * SR))
    if n <= 0:
        return
    tt = _t(n)
    f = f0 * (f1 / f0) ** (tt / max(t1 - t0, 1e-6))
    phase = 2 * np.pi * np.cumsum(f) / SR
    env = (tt / max(t1 - t0, 1e-6)) ** 2
    _add(buf, t0, np.sin(phase) * env, amp)


# ---------------------------------------------------------------- timeline

def check_timeline(dur, chart_frames, modules=(vertical, wide, feed)):
    """All three cuts of film 01 must share one timeline, or one score cannot
    serve all three. Also confirms the total the renderer emits is the length of
    the file we are about to score. The chart run is as many frames as the run
    captured, so it is passed in rather than read from a constant."""
    lengths = []
    for m in modules:
        total = (m.HOOK_FRAMES + getattr(m, "HOOK_HOLD", 0) + chart_frames
                 + m.HOLD_FRAMES + m.RESULT_FRAMES + m.COST_FRAMES + m.END_FRAMES)
        lengths.append(total / m.FPS)
    if max(lengths) - min(lengths) > 1e-9:
        raise SystemExit(f"film 01 cuts disagree on length: {sorted(set(lengths))}")
    if abs(lengths[0] - dur) > 0.5 / modules[0].FPS:
        raise SystemExit(
            f"film 01 is {lengths[0]:.3f}s by the renderer but {dur:.3f}s on disk"
        )


def film01_cues(run, dur):
    """Where each trade lands, in seconds of the finished film."""
    m = vertical
    n = len(run.frames)
    check_timeline(dur, n)
    chart_start = (m.HOOK_FRAMES + getattr(m, "HOOK_HOLD", 0)) / m.FPS
    chart_dur = n / m.FPS
    hold = m.HOLD_FRAMES / m.FPS
    result_at = chart_start + chart_dur + hold
    cost_at = result_at + m.RESULT_FRAMES / m.FPS
    end_at = cost_at + m.COST_FRAMES / m.FPS

    # The chart knows the exact bar each frame shows, so an order lands on the
    # frame that draws it. A capture only has the linear-time approximation.
    rows = run.frame_rows()
    trades = run.trades
    events = []
    prev = 0
    for i, (_, _, done) in enumerate(rows):
        if done > prev:
            t = chart_start + chart_dur * i / max(n - 1, 1)
            for k in range(prev, min(done, len(trades))):
                events.append((t, trades[k]))
            prev = done

    # Entries: the frame where the order becomes visible, found by bisecting the
    # frame clock rather than by guessing a holding time. A trade that is already
    # open when the chart starts lands on frame 0.
    clock = [t for t, _, _ in rows]
    entries = []
    for trade in trades:
        ms = stats.ms(trade.entry)
        i = bisect.bisect_left(clock, ms)
        i = min(max(i, 0), n - 1)
        entries.append((chart_start + chart_dur * i / max(n - 1, 1), trade))

    # Captions are dated in chart time; map them the same way the chart does, so
    # the hit lands under the caption rather than at a number typed here.
    beat_times = []
    for beat in beats.for_run(run):
        inside = [i for i, (t, _, _) in enumerate(rows)
                  if beat.at <= stats.dt(t) <= beat.end]
        if inside:
            i = inside[len(inside) // 2]
            beat_times.append(chart_start + chart_dur * i / max(n - 1, 1))

    # Axis context: one woodblock where the calendar month turns. Smith and
    # Walker (2005) tested exactly this on stock-price sonification and found a
    # click track on the x axis improved point estimation.
    months = []
    prev = None
    for i, (t, _, _) in enumerate(rows):
        d = stats.dt(t)
        key = (d.year, d.month)
        if prev is not None and key != prev:
            months.append(chart_start + chart_dur * i / max(n - 1, 1))
        prev = key

    return {
        "chart_start": chart_start,
        "chart_end": chart_start + chart_dur,
        "result": result_at,
        "cost": cost_at,
        "end": end_at,
        "events": events,
        "entries": entries,
        "beats": beat_times,
        "months": months,
    }


def film02_cues(facts, dur):
    m = summary
    total = (m.TITLE + m.HOOK + m.LADDER + m.COST
             + m.EXCEPTION + m.VERDICT + m.END) / m.FPS
    if abs(total - dur) > 0.5 / m.FPS:
        raise SystemExit(f"film 02 is {total:.3f}s by the renderer but {dur:.3f}s on disk")
    t = lambda frames: frames / m.FPS
    ladder_at = t(m.TITLE + m.HOOK)
    rows = []
    for k, entry in enumerate(facts.entries):
        rows.append((ladder_at + k * m.ROW_STEP / m.FPS, entry))
    return {
        "hook": t(m.TITLE),
        "ladder": ladder_at,
        "cost": t(m.TITLE + m.HOOK + m.LADDER),
        "exception": t(m.TITLE + m.HOOK + m.LADDER + m.COST),
        "verdict": t(m.TITLE + m.HOOK + m.LADDER + m.COST + m.EXCEPTION),
        "end": t(m.TITLE + m.HOOK + m.LADDER + m.COST + m.EXCEPTION + m.VERDICT),
        "rows": rows,
    }


# ---------------------------------------------------------------- scores

# What film 01 ships: the mark and the orders, over silence. No bed.
LAYERS_SIMPLE = ("sting", "orders")
# Everything the score can do, including the clock and the card hits.
LAYERS_FULL = ("sting", "waves", "clock", "orders", "closes", "months",
               "beats", "cards")

def score_01(run, dur, outcomes=False, orders="pair", only=None, layers=None):
    """Three layers, in the order they matter.

    1. the sting, identical in every film, at the top
    2. the order clings: G6 when a position is added, C6 when one is closed
    3. the surf, a bed with no pulse, under both

    That is the shipped arrangement (`LAYERS_SIMPLE`). Everything else the score
    can make - the 52 BPM clock, the month woodblocks, the caption and card hits,
    the riser - is still here, behind `layers=LAYERS_FULL`, because it is easier
    to switch a layer off than to argue about it. It is off: at 114 events in 43
    seconds the film is already fast, and a pulse on top of that is a second
    rhythm competing with the one the trades make.

    `orders` picks the voice pair: "pair" (the default, two pitches of the same
    cling), "single" (G6 both ways), or "drum" (the rejected shut, kept so the
    difference can be re-heard).

    `outcomes` adds a note per closed trade, C5 if it made money and C3 if it
    lost. Off by default: one sound per decision is clearer than two.

    `only` renders a single layer, by name, for the stems in `stems.py`.
    """
    chosen = set(only) if only is not None else set(
        LAYERS_SIMPLE if layers is None else layers)
    if outcomes:
        chosen.add("closes")

    def want(name):
        return name in chosen

    c = film01_cues(run, dur)
    left = np.zeros(int(round(dur * SR)))
    right = np.zeros_like(left)
    mono = np.zeros_like(left)

    if want("sting"):
        sting(mono, 0.0, amp=0.070)
    if want("waves"):
        waves(left, right, 0.0, dur)
    if want("air"):
        air(mono, 0.0, dur, amp=0.010)
    if want("clock"):
        pulse(mono, c["chart_start"], c["chart_end"], bpm=52.0, amp=0.027)

    # One cling per order, at both ends of the film's language: G6 when a
    # position is added, C6 when one is closed. Buys lean left and sells right
    # (amplitude, not delay, so the channels cannot comb-filter).
    if want("orders"):
        for at, trade in c["entries"]:
            up = trade.direction == "buy"
            if orders == "drum":
                sig = order_add(0.060) if up else order_drum(0.062)
            elif orders == "single":
                sig = order_add(0.060)
            else:
                sig = order_add(0.060) if up else order_exit(0.058)
            pan = 0.34 if up else -0.34
            _add(left, at, sig, 1.0 - pan)
            _add(right, at, sig, 1.0 + pan)

    if want("closes"):
        for at, trade in c["events"]:
            size = min(1.0, abs(trade.net) / 8.0)
            amp = 0.095 + 0.045 * size
            note = WIN_NOTE if trade.net > 0 else LOSS_NOTE
            sig = marimba(amp, note, dur=0.50 if trade.net > 0 else 0.62)
            pan = 0.26 if trade.direction == "buy" else -0.26
            _add(left, at, sig, 1.0 - pan)
            _add(right, at, sig, 1.0 + pan)

    # Axis context: a woodblock on each month boundary, well under the trades.
    if want("months"):
        for at in c["months"]:
            _add(mono, at, wood(0.026), 1.0)

    # Editorial hits, on the caption beats and the cards.
    if want("beats"):
        for at in c["beats"]:
            hit(mono, at, 0.18)

    # Tension into the hold, then a hard stop: the chart freezes and the clock
    # stops with it for eight tenths of a second before the result lands.
    if want("cards"):
        riser(mono, c["chart_end"] - 1.8, c["chart_end"] - 0.04,
              amp=0.05, f0=90, f1=210)
        hit(mono, c["result"], 0.20)
        bed(mono, c["result"], c["result"] + 3.0, amp=0.05, f=98.00,
            attack=0.04, release=1.5)
        for k in range(3):
            tick(mono, c["cost"] + 0.35 + k * 0.42, 0.05, f=1900.0)
        hit(mono, c["end"], 0.17)

    left += mono
    right += mono
    return left, right


def score_02(facts, dur, bed="waves"):
    c = film02_cues(facts, dur)
    left = np.zeros(int(round(dur * SR)))
    right = np.zeros_like(left)
    mono = np.zeros_like(left)

    # The same sting as film 01, at the same narrative moment: the top of the
    # hook. That repetition is the point — it is the only thing the two films
    # are required to share.
    sting(mono, c["hook"], amp=0.070)
    if bed == "waves":
        waves(left, right, 0.0, dur, seed=20250101)
    elif bed == "air":
        air(mono, 0.0, dur, amp=0.010, seed=20250101)

    # One note per ladder row as it lands. The single gross-positive run is the
    # only bright note in the film, and it is the only one that gets one. These
    # are the data, and they are sparse: nine rows, not a pulse.
    for at, entry in c["rows"]:
        if entry.gross > 0:
            _add(mono, at, marimba(0.13, WIN_NOTE), 1.0)
            _add(mono, at + 0.10, marimba(0.09, WIN_NOTE * 1.25), 1.0)
        else:
            _add(mono, at, marimba(0.12, LOSS_NOTE, dur=0.62), 1.0)

    # The bill adds up in four ticks, one a second: high, dry, nothing like a
    # drum, and it is the only section that gets a marker.
    for k in range(4):
        tick(mono, c["cost"] + 0.55 + k * 1.0, 0.09, f=1400.0)

    left += mono
    right += mono
    return left, right


# ---------------------------------------------------------------- master

def _limit(data, thr=0.72):
    """Only the peaks move: below the threshold the ticks stay linear, above it
    they curve into the ceiling instead of clipping."""
    mag = np.abs(data)
    out = data.copy()
    over = mag > thr
    if over.any():
        out[over] = np.sign(data[over]) * (
            thr + (1.0 - thr) * np.tanh((mag[over] - thr) / (1.0 - thr))
        )
    return out


def write_wav(path, l, r):
    import wave
    pcm = np.stack([np.clip(l, -1.0, 1.0), np.clip(r, -1.0, 1.0)], axis=1)
    pcm = (pcm * 32767.0).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def measure_lufs(path):
    out = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path,
         "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    ).stderr
    hits = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", out)
    return float(hits[-1]) if hits else None


def normalise(path, target=TARGET_LUFS):
    """One gain from an ebur128 measurement, then a peak-only limiter. Loudnorm
    would pump a sparse bed; a constant gain does not."""
    import wave
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        raw = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float64) / 32768.0
    base = raw.reshape(-1, 2)

    def write(data):
        pcm = (np.clip(data, -1.0, 1.0) * 32767.0).astype("<i2")
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())

    for _ in range(3):
        measured = measure_lufs(path)
        if measured is None or abs(measured - target) < 0.4:
            break
        data = _limit(base * 10 ** ((target - measured) / 20.0))
        peak = np.abs(data).max()
        if peak > PEAK_CEILING:
            data = data * (PEAK_CEILING / peak)
        write(data)
    return measure_lufs(path)


def mux(video, audio, out):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", video, "-i", audio,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest", out,
    ], check=True)
    return out


def duration_of(video):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", video],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def load_spec(path):
    """The bed slot for one film.

    `bed` is one of:

    - "none"   no bed at all
    - "air"    the near-silent noise floor
    - "waves"  the surf
    - "track"  an external file, mixed under the clings

    The point of the file is that this is a decision, not a constant: changing
    the bed later is editing JSON, and the credit travels with the choice. A
    "track" spec with no credit is refused - nothing uncredited ships.
    """
    with open(path) as f:
        spec = json.load(f)
    bed = spec.get("bed", "none")
    if bed not in ("none", "air", "waves", "track"):
        raise SystemExit(f"{path}: bed must be none, air, waves or track, "
                         f"got {bed!r}")
    if bed == "track":
        if not spec.get("track"):
            raise SystemExit(f"{path}: bed is 'track' but no track path is set")
        if not spec.get("track_credit"):
            raise SystemExit(f"{path}: bed is 'track' but track_credit is empty")
    return spec


def decode_track(path, dur, gain_db=0.0):
    """Any file ffmpeg can read, as 48 kHz stereo, trimmed to the film.

    A track shorter than the film is refused rather than looped: a loop seam in
    a 56 s film is a click nobody will debug later.
    """
    try:
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
             "-acodec", "pcm_f32le", "-ac", "2", "-ar", str(SR), "-"],
            capture_output=True, check=True,
        ).stdout
    except subprocess.CalledProcessError as e:
        said = (e.stderr or b"").decode("utf-8", "replace").strip().splitlines()
        raise SystemExit(f"{path}: ffmpeg could not read it"
                         + (f" - {said[-1]}" if said else ""))
    x = np.frombuffer(raw, dtype="<f4").astype(np.float64).reshape(-1, 2)
    if len(x) == 0:
        raise SystemExit(f"{path}: decoded to nothing")
    tap = len(x) / SR
    if tap + 1e-6 < dur:
        raise SystemExit(f"{path}: {tap:.1f} s, film is {dur:.1f} s - "
                         "give a longer cut, do not loop it")
    x = x[:int(round(dur * SR))] * 10 ** (gain_db / 20.0)
    fade = min(len(x) // 2, int(0.05 * SR))
    x[:fade] *= np.linspace(0.0, 1.0, fade)[:, None]
    x[-fade:] *= np.linspace(1.0, 0.0, fade)[:, None]
    return x[:, 0].copy(), x[:, 1].copy()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--film", required=True, choices=("01", "02"))
    ap.add_argument("--run", default=str(DEFAULT_RUN),
                    help="frozen run behind film 01")
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST),
                    help="manifest behind film 02")
    ap.add_argument("--dur", type=float, default=None,
                    help="seconds; read from --video when omitted")
    ap.add_argument("--video", default=None)
    ap.add_argument("--wav", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--outcomes", dest="outcomes", action="store_true",
                    help="also place a note on every closed trade (C5 win, "
                         "C3 loss); off by default so each order has one sound")
    ap.add_argument("--orders", default="pair", choices=("pair", "single", "drum"),
                    help="order voices: pair (G6 add / C6 close, the default), "
                         "single (G6 both ways), drum (the rejected shut)")
    ap.add_argument("--spec", default=None,
                    help="bed spec; defaults to video/audio/film-<n>.json")
    args = ap.parse_args()

    dur = args.dur or (duration_of(args.video) if args.video else None)
    if dur is None:
        raise SystemExit("give --dur or --video")

    spec_path = args.spec or str(SPEC_DIR / f"film-{args.film}.json")
    spec = load_spec(spec_path) if os.path.exists(spec_path) else {}
    bed = spec.get("bed")

    if args.film == "01":
        run = Run.load(args.run)
        cues = film01_cues(run, dur)
        layers = None
        if bed and bed != "track":
            layers = tuple(LAYERS_SIMPLE) + ((bed,) if bed != "none" else ())
        left, right = score_01(run, dur, outcomes=args.outcomes,
                               orders=args.orders, layers=layers)
        print(f"film 01: {len(run.trades)} trades, {len(cues['events'])} closed, "
              f"{len(cues['entries'])} orders, {len(cues['beats'])} caption hits")
    else:
        facts = summary.load(args.manifest)
        cues = film02_cues(facts, dur)
        left, right = score_02(facts, dur, bed=bed or "waves")
        bright = sum(1 for _, e in cues["rows"] if e.gross > 0)
        print(f"film 02: {facts.runs} runs, {bright} bright, "
              f"{len(cues['rows'])} rows")

    if bed == "track":
        tl, tr = decode_track(spec["track"], dur, spec.get("track_gain_db", -6.0))
        left = left + tl
        right = right + tr
        print(f"track: {spec['track']}  ({spec['track_credit']})")

    print(f"bed: {bed or 'default'}  ({os.path.relpath(spec_path, str(REPO))})")
    wav = args.wav or os.path.join(tempfile.gettempdir(), f"score_{args.film}.wav")
    write_wav(wav, left, right)
    lufs = normalise(wav)
    print(f"score {args.film}: {dur:.2f}s  {lufs:.1f} LUFS  -> {wav}")

    if args.video and args.out:
        mux(args.video, wav, args.out)
        print(args.out)


if __name__ == "__main__":
    main()
