# What audio fits a trading film

Notes behind `videokit/audio.py`. Written because the first two scores were
chosen by taste and both were wrong in the same way: they were *music*, and the
audience for these films is traders who came for evidence.

Everything below is either a cited finding or a measurement on our own files.
Nothing here is a claim that a mix sounds good — that still needs ears.

## Three lanes of trading content, three audio conventions

| Lane | Example | Audio | Why |
|---|---|---|---|
| Focus playlists | "Focus jazz for market analysis", "Deep work music — trading sessions" | Continuous lo-fi / jazz, no vocals, 50–65 BPM | Made for someone *trading*, not watching. The music is the product. |
| Short-form hype | TikTok/Reels "made $10k today" | Phonk, drill, hard cuts on the beat | The music carries the trend signal; the content is secondary. |
| Serious analysis | The Chart Guys, Steven Hart, Adam Khoo | Voice first, little or no music | Music competes with the explanation. Backtest walkthroughs are chart-first. |

Our films sit in the third lane with no voice, which is the gap: there is nothing
to explain, so the film needs *something*, and the first two lanes are wrong for
it. A phonk bed over a −€240 autopsy reads as a guru selling a course. A lo-fi
bed reads as background for someone else's work.

## What traders actually do with sound

- Pit traders read the market by ear. In *How Noise Matters to Finance*, traders
  judge a market "heavy" or "light" from "the rhythms of the numbers as they run
  in the pits" — the rhythm carries information, not mood. An audience trained on
  that reads a data-derived rhythm as data, not as decoration.
- Trading-focus playlists cluster at **50–65 BPM**. That is a tempo convention of
  the audience: slow, even, no drops.
- General video-mixing advice is blunt: if the viewer notices the bed, the mix is
  wrong; a bed should be "a room tone replacement". That argues for the bed being
  either absent or inaudible as music.

## What the sonification research says

Nick Evershed's summary of Nees & Walker (2007), Brown et al. (2003), Flowers
(2005) and Smith & Walker (2005) gives seven guidelines. Four of them changed
this score:

1. **Add audio context to the axes.** Smith & Walker tested this on *stock price
   data*: a click track on the x axis improved listeners' ability to estimate a
   value. → we added a woodblock on every calendar-month boundary.
2. **Keep it in a comfortable range across devices.** Their default is
   130.81–523.25 Hz (C3–C5), because phone speakers cannot reproduce low pitches.
   → the loss note is C3 and the win note is C5; nothing melodic sits below C3.
3. **Use instrument-like sounds.** Pure sines test as "unpleasant"; marimba and
   glockenspiel work well. → the ticks are struck bars with inharmonic partials,
   not sine beeps.
4. **Polarity must match intuition.** For "number of dollars", pitch *increases*
   with the value. → a win is high, a loss is low.
5. **1 or 4 data points per second** is best for point estimation. Our chart runs
   at about 2.6 trades/s, between the two, and the month marks give the slower
   layer.
6. **Panning separates series.** → buys lean left, sells lean right.
7. **Offer modes for different tasks.** Not applicable to a fixed film.

## The mapping, as implemented

| Event | Sound | Source | In the film |
|---|---|---|---|
| Film opens | C3–G3–C5 sting over a 55 Hz hit, identical in every film | constant | yes |
| Whole film | surf: swell every 7.5 s, foam on the crest, 45–1500 Hz body | constant | **cut** in 01, yes in 02 |
| Position added (buy) | metallic cling at G6, 160 ms, panned left | `trade.entry` | yes |
| Position closed (sell) | the same cling a fifth lower at C6, 150 ms, panned right | `trade.entry` | yes |
| Trade closes (opt-in) | C5 win / C3 loss, amplitude by size | `run.trades` | off |
| Ladder row (film 02) | C3, or C5 + fifth for the gross-positive run | manifest `gross` | yes |
| Bill adds up (film 02) | four high dry ticks, 1.4 kHz | renderer frame counts | yes |
| Chart is on screen | 52 BPM low hit, 150 Hz body | chart clock | **cut** |
| Calendar month turns | woodblock | chart clock | **cut** |
| Caption / card landing | low hit, riser, 98 Hz bed | renderer frame counts | **cut** |

Both films share the sting and the surf, so the second film inherits the language
of the first.

### Why the pulse was cut

It was the one layer added specifically to match the lane — focus playlists sit
at 50–65 BPM — and it is the one a listener identified as a drum. The measured
reason is simple: 99.5% of the clock's energy is below 200 Hz, which is a kick.
The judgement reason is better: at 114 orders in 43 seconds the film already has
a fast, irregular rhythm, and that rhythm is the data. A 52 BPM pulse on top is a
second rhythm, and the one that carries no information. Cutting it takes the
film's low end from 6% to 0% of its energy, and the strongest envelope
periodicity in the chart window moves from a tempo to the trades' own spacing.

The surf replaced the old noise floor in film 02 because the hiss answered "don't
let the gaps feel like a dropout" and nothing else. In film 01 it went too: nine
events in 52 seconds is sparse enough to need a floor, 114 events in 43 seconds is
not, and a swell is a slow rhythm competing with a fast one.

### The bed is a slot, not a constant

`video/audio/film-01.json` and `film-02.json` decide what sits under the clings:
`none`, `air`, `waves`, or `track` (any file ffmpeg can read, which must be at
least as long as the film and must carry a `track_credit`). Film 01 is `none`
today and is the placeholder for whatever replaces it; film 02 is `waves`. The
point of the file is that the decision can be revisited — a track, a licence, a
credit — without editing `audio.py`, and that the credit travels with the choice.
`video/audio/README.md` has the fields and the rebuild steps.

## The stems

Variants answer "which score". Stems answer "which sound" — the argument that
cannot be settled in words:

```bash
python3 videokit/stems.py        # -> ../out/stems/*.wav, out/stems.html
```

Each stem is the whole film with one layer of `score_01` enabled, written with
the master's own static gain so the balance is the film's and not a normalised
preview. What the stems settled: the **chart clock** is what a listener hears as
a drum — 38 hits of 55 Hz, 99.5% of its energy below 200 Hz, one every 1.15 s —
and the order cling measures 0% below 200 Hz, so it cannot be the culprit however
loud it gets. That is why the clock is out and the clings are in. The clock and
the card landings are still rendered as stems, marked as cut, so the removal can
be heard rather than trusted.

## What was rejected

- **A melodic bed of any kind.** It cannot be data, and per the mixing advice it
  is either unnoticed or wrong.
- **Sustained pads.** Detuned sines beat against each other; that is the "echo"
  the first version was accused of, and it is a real artefact, not a taste.
- **A 100 BPM plucked arpeggio.** Dry, but generic: any run could carry it.
- **Phonk / drill / lo-fi.** Wrong lane, and it undercuts the credibility of a
  film whose whole point is that the numbers are checkable.

## The audition

Nine directions were built and compared on the same picture, because the choice
between them is a taste call that the research only narrows, not settles:

```bash
python3 videokit/auditions.py --variant terminal \
    --video ../out/trendrider_2024_9x16_cut.mp4 \
    --out ../out/auditions/01_terminal.mp4
```

| Variant | What it is |
|---|---|
| `layers` | the shipping score: sting, surf, one cling per order |
| `layers_full` | the previous arrangement: same, plus the 52 BPM clock, months and card hits |
| `layers_closes` | the same, plus a C5/C3 note on every closed trade |
| `layers_single` | the same, but G6 for every order — direction only in the pan |
| `layers_drum` | the same, but a mechanical shut on the close (rejected as a drum) |
| `sparse` | losses only — no win notes at all |
| `terminal` | a 55 BPM sub pulse under the chart, trade notes pulled back |
| `piano` | 60 BPM broken chord, no drums, stereo by pitch |
| `lofi` | 72 BPM boom-bap with an FM electric piano and vinyl crackle |
| `techno` | 110 BPM four-on-the-floor, no melody |
| `cinematic` | staccato low strings, timpani on the cards, key drop per section |
| `arpeggio` | the dry plucked 100 BPM bed |
| `pads` | the sustained detuned pads, kept as the echoey reference |

`out/auditions.html` plays all nine next to the silent master, grouped as music,
data-derived, and the two earlier attempts. Every file is muxed onto the same
video stream, so the picture is identical and any difference you hear is the
audio.

The rejected variants live in `videokit/auditions.py`, not `audio.py`: the films
ship one score, and the alternatives stay as a tool for re-listening rather than
as dead branches in the renderer.

### The four music beds

All four are synthesised from oscillators and noise, so there is still no
licensed music anywhere in the repo, and each one is tempo-locked to a film
length rather than looped.

|  | Piano | Lo-fi | Techno | Cinematic |
|---|---|---|---|---|
| Tempo | 60 BPM, eighths | 72 BPM | 110 BPM | 100 BPM, eighths |
| Drums | none | kick 1 & 3, snare 2 & 4 | kick every beat, snare backbeat | timpani on cards |
| Harmony | one broken Am chord | Am–F–Dm, FM electric piano | none | low string bar, key drops per section |
| Texture | hammer noise, no sustain | vinyl crackle, seeded | sub hit per bar | staccato bow, no pad |
| Integrated | −18.0 LUFS | −18.0 LUFS | −18.0 LUFS | −19.1 LUFS |
| Crest | 17.1 dB | 18.9 dB | 17.9 dB | 19.0 dB |

None of them uses a sustained pad: piano and electric piano decay, the low
strings are bowed short on purpose, and the vinyl crackle is seeded so it is the
same on every rebuild. That keeps the one artefact the first version was accused
of out of all four.

The trade notes are deliberately **absent** from these four. A music bed and a
data score at the same time is two competing signals; if a bed wins, the film
becomes atmosphere, and the numbers stop being the thing you hear. That is the
trade the `layers` direction refuses to make, and it is the real choice on the
page.

## Reference videos

The audition compares our own ideas with each other. That answers "which of
these", not "is any of these right". So here is what the lane actually sounds
like. `out/reference-audio.html` is the clickable version.

**Closest format (faceless, numbers-driven):**

| Video | Channel | Views |
|---|---|---:|
| [I Backtested 10 Viral YouTube Trading Strategies](https://youtu.be/pAqir3dQfQs) | BACKTEST THE HYPE | 168K |
| [I Backtested the 100 Most-Viewed Trading Strategies](https://youtu.be/BtQ_Ns_6XNk) | Algovibes | 36K |
| [I Backtested 1,000 Trading Strategies](https://youtu.be/Q_1ZIqu-cB0) | Multi Strat Mark | 68K |
| [I Backtested 10,000 Strategies](https://youtu.be/XLMG6-SATRk) | Lil Fish | 32K |
| [20 Years of Backtesting the RSI Strategy](https://youtu.be/jTbj-InTvRw) | Chantelle - Lach Quant | 972 |

**Analysis with a voice** (the lane we sit in, minus the voice):
[Quantified Strategies](https://youtu.be/rlSkRMmycWo) (115K) ·
[Humbled Trader](https://youtu.be/iCVFHaTAps8) (74K) ·
[IRONCLAD TRADING](https://youtu.be/s9HV_jyeUDk) (124K).

**Documentary benchmark:** [What do Wall Street quants actually do?](https://youtu.be/DuBrreMiZlA)
(Good Work, 2.7M).

**The lane we are not in:** [The Soup Room](https://youtu.be/Lfa2pAZ4kUE) (218K),
[TRADING RUSH](https://youtu.be/PsY0EqAq1IQ).

### What their descriptions said

- **None of the five closest faceless backtest videos credits any music.** No
  Epidemic Sound, no Uppbeat, no "Music:" line. In this lane the soundtrack is
  absent, uncredited library, or buried far under narration.
- **One has a licensed track**: YouTube attributes one song to the Quantified
  Strategies video, and that channel is narration-led, not faceless.
- **Every serious channel leads with a human voice.** Ours is the only
  silent-narrator format in the set. That is the actual gap: there is no voice
  for a bed to sit behind, and nothing for it to support.

This is why the audition has two families rather than one. If the film had a
narrator, the answer would be "a quiet bed, well under the voice" — the
convention is unambiguous. Without one, every option is a compromise, and the
only real question is whether the picture can carry itself.

## What is still unverified

Nobody has listened to the result critically. The measurements below say the
material is in the right band and the events land on the right frames; they do
not say it sounds good.

| File | Integrated | Peak | A-weighted energy 300–1000 Hz |
|---|---:|---:|---:|
| film 01 | −19.5 LUFS | −1.0 dBFS | 81% |
| film 02 | −18.2 LUFS | −1.0 dBFS | 81% |

## Sources

- Evershed, N. (2024). *Design guidelines for data sonification* — summarising
  Nees & Walker (2007), Brown et al. (2003), Flowers (2005), Smith & Walker
  (2005).
- *How Noise Matters to Finance* (Manifold) — pit traders and the rhythm of
  numbers.
- Duomo Initiative, *What is the right kind of music for trading?* — the studies
  conflict; the practical answer is low stimulation.
- Riot Anthem Studios, *Why your background music fights your dialogue* — the
  "if they notice it, it is too loud" rule.
- Trading-focus playlists (TradingView "Zero In", TradingTunez, "Deep Idle
  Room") — the 50–65 BPM convention.
