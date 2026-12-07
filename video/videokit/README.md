# videokit

Data-driven renderer for cTrader backtest runs. One frozen run in, one 9:16,
16:9 or 4:5 video out.

```bash
python3 videokit/render.py --run repro/2024-eurusd-h1 --aspect 9:16 --hook f
python3 videokit/render.py --run repro/2024-eurusd-h1 --aspect 16:9 --hook f
python3 videokit/render.py --run repro/2024-eurusd-h1 --aspect 4:5  --hook f
```

Full contract, `video.json` fields and the pixel-parity record:
[`../docs/video-template.md`](../docs/video-template.md).

| Module | Role |
|---|---|
| `run.py` | loads a frozen run into one object; nothing hardcoded |
| `stats.py` | series, streaks, monthly P&L, axis bounds, month labels |
| `beats.py` | the three captions drawn over the chart run |
| `chart.py` | crop + chrome scrub on each capture frame |
| `capture.py` | strip the cTrader watermark; pack frames to `frames.mkv` |
| `equity.py` | the equity curve, shared by every aspect |
| `theme.py` | palette, fonts, number formatting |
| `widgets.py` | loss grid, eyebrow |
| `vertical.py` | 1080×1920 geometry, cards, hooks |
| `wide.py` | 1920×1080 geometry, cards, hooks |
| `feed.py` | 1080×1350 geometry, cards, hooks |
| `render.py` | CLI and ffmpeg pipe |
