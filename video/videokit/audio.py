"""A synthesized score for each film. No samples, no licensed audio.

    # write the bed on its own
    python3 videokit/audio.py --film 02 --wav ../out/score_02.wav

    # or mux it onto a rendered cut (video is copied, not re-encoded)
    python3 videokit/audio.py --film 02 \
        --video ../out/summary_all_runs_9x16.mp4 \
        --out ../out/summary_all_runs_9x16_sound.mp4

Two films, two scores. The cue points are the card boundaries and the caption
beats, which are the same numbers the renderers use, so a re-timed film needs a
re-timed score. Everything is sine-based: a drone, a slow pad that changes chord
with the section, a pulse under the chart, ticks as the ladder builds, and a
handful of accents. It is a bed, not a song — mixed to leave room for a voice.

Nothing here is random except the noise seed, so the WAV is reproducible.
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

SR = 48000
TARGET_LUFS = -16.0
PEAK_CEILING = 0.89          # about -1 dBFS

# A minor, the key both films sit in. The pad lives in the 170-440 Hz octave on
# purpose: a phone speaker rolls off below ~300 Hz, so a pad voiced at A2 would
# be felt rather than heard. The drone supplies the sub.
A2, A3, C4 = 110.00, 220.00, 261.63
E4, F3, D4, F4 = 329.63, 174.61, 293.66, 349.23
E3, G3, B3, A4 = 164.81, 196.00, 246.94, 440.00

CHORDS = {
    "Am": (A3, C4, E4),
    "F":  (F3, A3, C4),
    "Dm": (D4, F4, A4),
    "Em": (E3, G3, B3),
}


# ---------------------------------------------------------------- primitives

def _t(n):
    return np.arange(n, dtype=np.float64) / SR


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _env(n, attack, release):
    e = np.ones(n)
    a = min(n, int(attack * SR))
    r = min(n, int(release * SR))
    if a:
        e[:a] = _smooth(np.linspace(0.0, 1.0, a))
    if r:
        e[-r:] *= _smooth(np.linspace(1.0, 0.0, r))
    return e


def _add(buf, at, sig, amp=1.0):
    i = int(round(at * SR))
    if i < 0:
        sig = sig[-i:]
        i = 0
    n = min(len(sig), len(buf) - i)
    if n > 0:
        buf[i:i + n] += amp * sig[:n]


# ---------------------------------------------------------------- voices

def pad(buf, t0, t1, chord, amp=0.10, attack=1.1, release=1.5, detune=0.0):
    """A slow sine stack. Detune separates the two stereo sides without
    phase tricks that collapse in mono."""
    n = int(round((t1 - t0) * SR))
    if n <= 0:
        return
    tt = _t(n)
    e = _env(n, attack, release)
    vib = 1.0 + 0.0012 * np.sin(2 * np.pi * 0.17 * tt)
    sig = np.zeros(n)
    for f in CHORDS[chord]:
        f = f + detune
        for h, ha in ((1, 1.0), (2, 0.45), (3, 0.22), (4, 0.10),
                       (5, 0.055), (6, 0.028)):
            sig += ha * np.sin(2 * np.pi * f * h * tt * vib + h)
    _add(buf, t0, sig * e, amp / 4.0)


def drone(buf, t0, t1, f=55.0, amp=0.07):
    n = int(round((t1 - t0) * SR))
    if n <= 0:
        return
    tt = _t(n)
    trem = 0.82 + 0.18 * np.sin(2 * np.pi * 0.09 * tt)
    sig = np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt + 0.7)
    _add(buf, t0, sig * trem * _env(n, 1.5, 1.5), amp)


def kick(buf, at, amp=0.42, f0=105.0, f1=42.0, dur=0.38):
    n = int(dur * SR)
    tt = _t(n)
    f = f1 + (f0 - f1) * np.exp(-tt / 0.028)
    phase = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(phase) * np.exp(-tt / 0.10)
    click = 0.22 * np.sin(2 * np.pi * 1700 * tt) * np.exp(-tt / 0.004)
    _add(buf, at, body + click, amp)


def tick(buf, at, amp=0.10, f=2350.0, dur=0.07):
    n = int(dur * SR)
    tt = _t(n)
    sig = np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.012)
    _add(buf, at, sig, amp)


def boom(buf, at, amp=0.34, f=46.0, dur=1.4):
    n = int(dur * SR)
    tt = _t(n)
    glide = f * (1.0 + 0.5 * np.exp(-tt / 0.05))
    phase = 2 * np.pi * np.cumsum(glide) / SR
    sub = np.sin(phase) * np.exp(-tt / 0.45)
    # The sub alone vanishes on a phone; a 150 Hz body keeps the hit readable.
    body = 0.45 * np.sin(2 * np.pi * 150 * tt) * np.exp(-tt / 0.22)
    _add(buf, at, sub + body, amp)


def riser(buf, t0, t1, amp=0.13, f0=120.0, f1=760.0):
    n = int(round((t1 - t0) * SR))
    if n <= 0:
        return
    tt = _t(n)
    f = f0 * (f1 / f0) ** (tt / max(t1 - t0, 1e-6))
    phase = 2 * np.pi * np.cumsum(f) / SR
    e = (tt / max(t1 - t0, 1e-6)) ** 2
    sig = 0.6 * np.sin(phase) + 0.4 * np.sin(phase * 2.01 + 0.4)
    _add(buf, t0, sig * e, amp)


def shimmer(buf, t0, t1, amp=0.035, f=880.0):
    n = int(round((t1 - t0) * SR))
    if n <= 0:
        return
    tt = _t(n)
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * tt)
    sig = np.sin(2 * np.pi * f * tt) * lfo * _env(n, 2.0, 2.0)
    _add(buf, t0, sig, amp)


def pulse(buf, t0, t1, bpm, amp=0.30):
    beat = 60.0 / bpm
    at = t0
    while at < t1 - 1e-6:
        kick(buf, at, amp)
        at += beat


# ---------------------------------------------------------------- scores

def score_01(dur):
    """TrendRider 2024, 1,356 frames.

    hook 0.00-1.83 · chart 1.83-45.17 · hold 45.17-46.00
    result 46.00-49.00 · cost 49.00-53.00 · end 53.00-56.50
    caption beats at 16.4 (streak) and 37.8 (drawdown).
    """
    mono = np.zeros(int(round(dur * SR)))
    left = np.zeros_like(mono)
    right = np.zeros_like(mono)

    drone(mono, 0.0, 45.17, amp=0.026)
    drone(mono, 46.0, dur, amp=0.022)

    # The chart is one long minor bed; the chord turns with the story.
    pad(left, 0.0, 1.83, "Am", 0.09, 0.4, 0.3, detune=+0.12)
    pad(right, 0.0, 1.83, "Am", 0.09, 0.4, 0.3, detune=-0.12)
    pad(left, 1.83, 16.4, "Am", 0.10, 1.2, 0.9, detune=+0.12)
    pad(right, 1.83, 16.4, "Am", 0.10, 1.2, 0.9, detune=-0.12)
    pad(left, 16.4, 37.8, "F", 0.10, 1.4, 1.0, detune=+0.12)
    pad(right, 16.4, 37.8, "F", 0.10, 1.4, 1.0, detune=-0.12)
    pad(left, 37.8, 45.17, "Dm", 0.11, 1.0, 1.2, detune=+0.12)
    pad(right, 37.8, 45.17, "Dm", 0.11, 1.0, 1.2, detune=-0.12)
    pad(left, 46.0, 49.0, "Am", 0.13, 0.35, 0.6, detune=+0.12)
    pad(right, 46.0, 49.0, "Am", 0.13, 0.35, 0.6, detune=-0.12)
    pad(left, 49.0, 53.0, "F", 0.11, 0.8, 0.8, detune=+0.12)
    pad(right, 49.0, 53.0, "F", 0.11, 0.8, 0.8, detune=-0.12)
    pad(left, 53.0, dur, "Am", 0.11, 0.8, 2.2, detune=+0.12)
    pad(right, 53.0, dur, "Am", 0.11, 0.8, 2.2, detune=-0.12)

    riser(mono, 0.0, 1.75, amp=0.10)
    riser(mono, 43.4, 45.10, amp=0.09, f0=180, f1=900)
    shimmer(mono, 37.8, 45.17, amp=0.03)

    pulse(mono, 1.83, 45.17, bpm=72, amp=0.24)
    pulse(mono, 49.0, 53.0, bpm=72, amp=0.16)

    boom(mono, 16.4, amp=0.26)
    boom(mono, 37.8, amp=0.32)
    boom(mono, 46.0, amp=0.30)
    kick(mono, 53.0, amp=0.30)
    return left, right, mono


def score_02(dur):
    """7 strategies, 1 coin flip, 1,266 frames.

    title 0.00-2.46 · hook 2.46-8.75 · ladder 8.75-22.75
    bill 22.75-30.75 · exception 30.75-39.75 · verdict 39.75-47.25
    end 47.25-52.75. Ladder rows land every 28 frames from 8.75.
    """
    mono = np.zeros(int(round(dur * SR)))
    left = np.zeros_like(mono)
    right = np.zeros_like(mono)

    drone(mono, 0.0, dur, amp=0.024)

    for t0, t1, chord, amp in (
        (0.00, 2.46, "Am", 0.09),
        (2.46, 8.75, "F", 0.10),
        (8.75, 22.75, "Dm", 0.10),
        (22.75, 30.75, "Am", 0.10),
        (30.75, 39.75, "F", 0.11),
        (39.75, 47.25, "Dm", 0.10),
        (47.25, dur, "Am", 0.10),
    ):
        pad(left, t0, t1, chord, amp, 1.0, 1.2, detune=+0.12)
        pad(right, t0, t1, chord, amp, 1.0, 1.2, detune=-0.12)

    riser(mono, 0.0, 2.35, amp=0.09)
    riser(mono, 6.7, 8.65, amp=0.10, f0=160, f1=820)
    shimmer(mono, 8.75, 22.75, amp=0.028, f=740)

    # One tick per ladder row, then a low hit as the last row lands.
    for k in range(9):
        at = 8.75 + k * (28 / 24)
        tick(mono, at, amp=0.09 if k < 8 else 0.14)
    kick(mono, 8.75 + 8 * (28 / 24), amp=0.26)

    kick(mono, 2.46, amp=0.24)
    kick(mono, 8.75, amp=0.28)
    boom(mono, 22.75, amp=0.28)
    boom(mono, 30.75, amp=0.26)
    boom(mono, 39.75, amp=0.24)
    kick(mono, 47.25, amp=0.22)
    return left, right, mono


SCORES = {"01": score_01, "02": score_02}


# ---------------------------------------------------------------- master

def build(film, dur):
    left, right, mono = SCORES[film](dur)
    l = left + mono
    r = right + mono
    # Remove DC and keep the tail inside the frame.
    for ch in (l, r):
        ch -= ch.mean()
    peak = max(np.abs(l).max(), np.abs(r).max(), 1e-9)
    l, r = l / peak * 0.7, r / peak * 0.7
    return l, r


def write_wav(path, l, r):
    import wave
    data = np.stack([l, r], axis=1)
    pcm = np.clip(data, -1.0, 1.0)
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
    """Static gain to the target, then a second pass so the measured value is
    the one on disk. Loudnorm would pump a bed like this; a constant gain does
    not."""
    import wave
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        raw = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float64) / 32768.0
    data = raw.reshape(-1, 2)
    for _ in range(2):
        measured = measure_lufs(path)
        if measured is None:
            break
        gain = 10 ** ((target - measured) / 20.0)
        data = data * gain
        peak = np.abs(data).max()
        if peak > PEAK_CEILING:
            data = data * (PEAK_CEILING / peak)
        pcm = (np.clip(data, -1.0, 1.0) * 32767.0).astype("<i2")
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
    return measure_lufs(path)


def mux(video, audio, out):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", video, "-i", audio,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest", out,
    ]
    subprocess.run(cmd, check=True)
    return out


def duration_of(video):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", video],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--film", required=True, choices=sorted(SCORES))
    ap.add_argument("--dur", type=float, default=None,
                    help="seconds; read from --video when omitted")
    ap.add_argument("--video", default=None)
    ap.add_argument("--wav", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    dur = args.dur or (duration_of(args.video) if args.video else None)
    if dur is None:
        raise SystemExit("give --dur or --video")

    l, r = build(args.film, dur)
    wav = args.wav or os.path.join(tempfile.gettempdir(), f"score_{args.film}.wav")
    write_wav(wav, l, r)
    lufs = normalise(wav)
    print(f"score {args.film}: {dur:.2f}s  {lufs:.1f} LUFS  -> {wav}")

    if args.video and args.out:
        mux(args.video, wav, args.out)
        print(args.out)


if __name__ == "__main__":
    main()
