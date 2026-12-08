"""A synthesized score for each film. No samples, no licensed audio.

    # write the bed on its own
    python3 videokit/audio.py --film 02 --wav ../out/score_02.wav

    # or mux it onto a rendered cut (video is copied, not re-encoded)
    python3 videokit/audio.py --film 02 \
        --video ../out/summary_all_runs_9x16.mp4 \
        --out ../out/summary_all_runs_9x16_sound.mp4

The first version of this used sustained detuned pads. Detuned sines beat against
each other and the long releases overlapped at every section boundary, which read
as an echo. This version is dry on purpose: short plucks that decay to silence
before the next note, one bass note per bar, a soft kick, and nothing sustaining.
If it rings, it is the room you are playing it in, not the file.

Cues are the card boundaries and the caption beats, so a re-timed film needs a
re-timed score. Everything is deterministic apart from the hat noise, which is
seeded per hit.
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

# A minor. The arp sits in the 165-590 Hz range: a phone speaker rolls off below
# ~300 Hz, so the melody has to live above the bass, not in it.
ARP = {
    "Am": (220.00, 261.63, 329.63, 440.00),
    "F":  (174.61, 220.00, 261.63, 349.23),
    "Dm": (293.66, 349.23, 440.00, 587.33),
    "Em": (164.81, 196.00, 246.94, 329.63),
    "C":  (261.63, 329.63, 392.00, 523.25),
    "G":  (196.00, 246.94, 293.66, 392.00),
}
BASS = {
    "Am": 110.00, "F": 87.31, "Dm": 146.83,
    "Em": 82.41, "C": 130.81, "G": 98.00,
}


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


def _attack(n, seconds=0.005):
    a = min(n, max(1, int(seconds * SR)))
    ramp = np.linspace(0.0, 1.0, a)
    return ramp


# ---------------------------------------------------------------- voices

def pluck(buf, at, f, amp=0.10, dur=0.55, decay=0.17, bright=0.30):
    """Short, dry, decays to near silence before the next note."""
    n = int(dur * SR)
    tt = _t(n)
    env = np.exp(-tt / decay)
    ramp = _attack(n)
    env[:len(ramp)] *= ramp
    sig = (np.sin(2 * np.pi * f * tt)
           + bright * np.sin(2 * np.pi * 2 * f * tt)
           + 0.10 * np.sin(2 * np.pi * 3 * f * tt)
           + 0.05 * np.sin(2 * np.pi * 4 * f * tt))
    _add(buf, at, sig * env, amp)


def bass_note(buf, at, f, amp=0.16, dur=0.85):
    n = int(dur * SR)
    tt = _t(n)
    env = np.exp(-tt / 0.30)
    ramp = _attack(n, 0.008)
    env[:len(ramp)] *= ramp
    sig = np.sin(2 * np.pi * f * tt) + 0.22 * np.sin(2 * np.pi * 2 * f * tt)
    _add(buf, at, sig * env, amp)


def kick(buf, at, amp=0.20, f0=105.0, f1=44.0, dur=0.32):
    n = int(dur * SR)
    tt = _t(n)
    f = f1 + (f0 - f1) * np.exp(-tt / 0.028)
    phase = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(phase) * np.exp(-tt / 0.09)
    click = 0.18 * np.sin(2 * np.pi * 1600 * tt) * np.exp(-tt / 0.004)
    _add(buf, at, body + click, amp)


def hat(buf, at, amp=0.030, dur=0.06):
    n = int(dur * SR)
    tt = _t(n)
    rng = np.random.default_rng(int(at * 1000) % (2 ** 31))
    noise = np.diff(rng.standard_normal(n), prepend=0.0) * 0.25
    _add(buf, at, noise * np.exp(-tt / 0.010), amp)


def tick(buf, at, amp=0.06, f=2100.0, dur=0.05):
    n = int(dur * SR)
    tt = _t(n)
    _add(buf, at, np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.009), amp)


def boom(buf, at, amp=0.26, f=46.0, dur=1.2):
    n = int(dur * SR)
    tt = _t(n)
    glide = f * (1.0 + 0.5 * np.exp(-tt / 0.05))
    phase = 2 * np.pi * np.cumsum(glide) / SR
    sub = np.sin(phase) * np.exp(-tt / 0.38)
    body = 0.45 * np.sin(2 * np.pi * 150 * tt) * np.exp(-tt / 0.20)
    _add(buf, at, sub + body, amp)


def riser(buf, t0, t1, amp=0.10, f0=140.0, f1=720.0):
    n = int(round((t1 - t0) * SR))
    if n <= 0:
        return
    tt = _t(n)
    f = f0 * (f1 / f0) ** (tt / max(t1 - t0, 1e-6))
    phase = 2 * np.pi * np.cumsum(f) / SR
    e = (tt / max(t1 - t0, 1e-6)) ** 2
    _add(buf, t0, np.sin(phase) * e, amp)


# ---------------------------------------------------------------- groove

def _section(sections, t):
    for t0, t1, chords in sections:
        if t0 <= t < t1:
            return chords
    return sections[-1][2]


def groove(buf, t0, t1, sections, bpm=100.0,
           arp=0.10, bass=0.16, kick_amp=0.18, hat_amp=0.045, hats=True):
    """One arp note per beat, one bass note and kick per bar. Nothing sustains,
    so there is no tail to overlap the next section."""
    beat = 60.0 / bpm
    t = t0
    i = 0
    while t < t1 - 1e-6:
        chords = _section(sections, t)
        chord = chords[(i // 4) % len(chords)]
        notes = ARP[chord]
        pluck(buf, t, notes[i % len(notes)], amp=arp)
        if i % 4 == 0:
            bass_note(buf, t, BASS[chord], amp=bass)
            kick(buf, t, amp=kick_amp)
        if hats and i % 2 == 1:
            hat(buf, t, amp=hat_amp)
        t += beat
        i += 1


# ---------------------------------------------------------------- scores

def score_01(dur):
    """TrendRider 2024, 1,356 frames.

    hook 0.00-1.83 · chart 1.83-45.17 · hold 45.17-46.00
    result 46.00-49.00 · cost 49.00-53.00 · end 53.00-56.50
    caption beats at 16.4 (streak) and 37.8 (drawdown).
    """
    buf = np.zeros(int(round(dur * SR)))
    sec = [
        (0.00, 1.83, ["Am"]),
        (1.83, 16.4, ["Am"]),
        (16.4, 37.8, ["F", "Am"]),
        (37.8, 45.17, ["Dm"]),
        (46.0, 49.0, ["Am"]),
        (49.0, 53.0, ["F"]),
        (53.0, dur, ["Am"]),
    ]

    riser(buf, 0.0, 1.75, amp=0.09)

    groove(buf, 1.83, 16.4, sec, arp=0.10, bass=0.16, kick_amp=0.17)
    groove(buf, 16.4, 37.8, sec, arp=0.10, bass=0.16, kick_amp=0.17)
    # The drawdown drops the hats and the kick: the chart is falling, the bed
    # should not be driving.
    groove(buf, 37.8, 45.17, sec, arp=0.08, bass=0.18, kick_amp=0.0, hats=False)
    groove(buf, 46.0, 49.0, sec, arp=0.11, bass=0.17, kick_amp=0.19, hats=False)
    groove(buf, 49.0, 53.0, sec, arp=0.10, bass=0.15, kick_amp=0.15)
    groove(buf, 53.0, dur, sec, arp=0.09, bass=0.14, kick_amp=0.0, hats=False)

    riser(buf, 43.4, 45.10, amp=0.08, f0=180, f1=860)
    boom(buf, 16.4, amp=0.22)
    boom(buf, 37.8, amp=0.26)
    boom(buf, 46.0, amp=0.24)
    return buf


def score_02(dur):
    """7 strategies, 1 coin flip, 1,266 frames.

    title 0.00-2.46 · hook 2.46-8.75 · ladder 8.75-22.75
    bill 22.75-30.75 · exception 30.75-39.75 · verdict 39.75-47.25
    end 47.25-52.75. Ladder rows land every 28 frames from 8.75.
    """
    buf = np.zeros(int(round(dur * SR)))
    sec = [
        (0.00, 2.46, ["Am"]),
        (2.46, 8.75, ["F"]),
        (8.75, 22.75, ["Dm", "Am"]),
        (22.75, 30.75, ["Am"]),
        (30.75, 39.75, ["F"]),
        (39.75, 47.25, ["Dm"]),
        (47.25, dur, ["Am"]),
    ]

    riser(buf, 0.0, 2.35, amp=0.08)
    riser(buf, 6.7, 8.65, amp=0.08, f0=160, f1=800)

    groove(buf, 2.46, 8.75, sec, arp=0.09, bass=0.15, kick_amp=0.15)
    groove(buf, 8.75, 22.75, sec, arp=0.10, bass=0.16, kick_amp=0.17)
    groove(buf, 22.75, 30.75, sec, arp=0.09, bass=0.17, kick_amp=0.14)
    groove(buf, 30.75, 39.75, sec, arp=0.11, bass=0.17, kick_amp=0.18)
    groove(buf, 39.75, 47.25, sec, arp=0.09, bass=0.16, kick_amp=0.15)
    groove(buf, 47.25, dur, sec, arp=0.08, bass=0.13, kick_amp=0.0, hats=False)

    # One tick per ladder row, then a low hit as the last row lands.
    for k in range(9):
        at = 8.75 + k * (28 / 24)
        tick(buf, at, amp=0.05 if k < 8 else 0.07)
    kick(buf, 8.75 + 8 * (28 / 24), amp=0.20)

    boom(buf, 8.75, amp=0.22)
    boom(buf, 30.75, amp=0.22)
    boom(buf, 39.75, amp=0.20)
    return buf


SCORES = {"01": score_01, "02": score_02}


# ---------------------------------------------------------------- master

def build(film, dur):
    mono = SCORES[film](dur)
    mono -= mono.mean()
    peak = max(np.abs(mono).max(), 1e-9)
    # Slight stereo: the pluck bus delayed by a few samples on one side would
    # be a comb filter, so the sides are identical here on purpose.
    return mono / peak * 0.7


def write_wav(path, mono):
    import wave
    pcm = (np.clip(mono, -1.0, 1.0) * 32767.0).astype("<i2")
    stereo = np.stack([pcm, pcm], axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(stereo.tobytes())


def measure_lufs(path):
    out = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path,
         "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    ).stderr
    hits = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", out)
    return float(hits[-1]) if hits else None


def _limit(data, thr=0.72):
    """Only the peaks move: below the threshold the plucks stay linear, above it
    they are curved into the ceiling instead of clipped."""
    mag = np.abs(data)
    out = data.copy()
    over = mag > thr
    if over.any():
        out[over] = np.sign(data[over]) * (
            thr + (1.0 - thr) * np.tanh((mag[over] - thr) / (1.0 - thr))
        )
    return out


def normalise(path, target=TARGET_LUFS):
    """Gain toward the target, then a soft knee so the plucks do not set the
    ceiling on their own. Loudnorm would pump a bed like this; a fixed gain plus
    a tanh knee does not. Each pass starts from the untouched file, so the knee
    is not applied twice."""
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

    data = base.copy()
    for _ in range(3):
        measured = measure_lufs(path)
        if measured is None or abs(measured - target) < 0.4:
            break
        gain = 10 ** ((target - measured) / 20.0)
        data = _limit(base * gain)
        peak = np.abs(data).max()
        if peak > PEAK_CEILING:
            data = data * (PEAK_CEILING / peak)
        write(data)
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

    mono = build(args.film, dur)
    wav = args.wav or os.path.join(tempfile.gettempdir(), f"score_{args.film}.wav")
    write_wav(wav, mono)
    lufs = normalise(wav)
    print(f"score {args.film}: {dur:.2f}s  {lufs:.1f} LUFS  -> {wav}")

    if args.video and args.out:
        mux(args.video, wav, args.out)
        print(args.out)


if __name__ == "__main__":
    main()
