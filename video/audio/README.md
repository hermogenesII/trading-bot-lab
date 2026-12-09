# audio/

The bed slot. What sits *under* the signature and the order clings is a decision
per film, written as JSON so it can be changed without editing the renderer.

```bash
cd video
python3 videokit/audio.py --film 01 --video ../out/trendrider_2024_9x16_cut.mp4 \
    --out ../out/trendrider_2024_9x16_cut_sound.mp4
```

`videokit/audio.py` reads `film-01.json` or `film-02.json` from here by default;
`--spec PATH` points it somewhere else (used by the audition variants).

## The fields

| Field | Meaning |
|---|---|
| `bed` | `none`, `air`, `waves` or `track` |
| `track` | path to an audio file, only when `bed` is `track` |
| `track_credit` | how the track is credited. Required for `track` |
| `track_gain_db` | level of the track under the clings. Default −6 |

- `none` — the clings over silence. What film 01 ships.
- `air` — the near-silent noise floor, about −44 dB. Removes the dead air without
  adding an object.
- `waves` — the surf bed. What film 02 ships.
- `track` — any file ffmpeg can read, mixed under the clings. It must be at
  least as long as the film (a loop seam in a 56 s film is a click nobody will
  debug later), and it must have a credit, because nothing uncredited ships.

A `track` spec is refused, not silently ignored, when the file is missing, when
it is too short, or when the credit is empty.

## Changing the bed

1. Edit `bed` in the film's JSON (and `track` + `track_credit` if `track`).
2. Re-run the three commands that produce the `_sound.mp4` files for that film.
3. Bump the `?v=` on the video tags in `out/watch.html` and `out/final.html`.

The picture never changes: the mux copies the video stream, so the silent master
and the scored file have byte-identical video.
