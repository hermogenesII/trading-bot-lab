"""Reusable video renderer for cTrader backtest runs.

One frozen run folder in, one 9:16, 16:9 or 4:5 video out. Every number
and date comes from the run; nothing is typed into the renderer.

    python3 videokit/render.py --run repro/2024-eurusd-h1 --aspect 9:16 --hook f
"""

__version__ = "2.0.0"
