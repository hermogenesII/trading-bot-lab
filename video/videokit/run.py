"""Load one frozen run folder into a single object the renderers consume.

A run folder is the freezer's output:

    summary.json        machine-readable result
    trades.csv          every closed trade
    parameters.cbotset  exact settings used
    report.html         cTrader report (equity curve lives here)
    frames/             cleaned capture frames (optional; may live elsewhere)
    video.json          presentation metadata (optional, not part of the result)

Nothing in a renderer may hardcode a number. If a value is not in here, it is
not in the video.
"""

import csv
import glob
import json
import os
import re
import subprocess
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import barchart, stats, theme


@dataclass
class Trade:
    id: int
    direction: str
    entry: datetime
    close: datetime
    entry_price: float
    close_price: float
    volume: float
    pips: float
    gross: float
    commission: float
    swap: float
    net: float
    balance: float

    @property
    def is_long(self):
        return self.direction == "buy"


def _report(path):
    html = Path(path).read_text(encoding="utf-8")
    blob = re.search(
        r'<script type="application/json" id="backtesting-report">(.*?)</script>',
        html,
        re.S,
    ).group(1)
    return json.loads(blob)


def _trades(path):
    out = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            out.append(
                Trade(
                    id=int(row["id"]),
                    direction=row["direction"],
                    entry=datetime.fromisoformat(row["entry_time"]),
                    close=datetime.fromisoformat(row["close_time"]),
                    entry_price=float(row["entry_price"]),
                    close_price=float(row["close_price"]),
                    volume=float(row["volume"]),
                    pips=float(row["pips"]),
                    gross=float(row["gross"]),
                    commission=float(row["commission"]),
                    swap=float(row["swap"]),
                    net=float(row["net"]),
                    balance=float(row["balance"]),
                )
            )
    return sorted(out, key=lambda t: t.close)


def _monthly(root, summary, trades):
    """Monthly net, preferring the most explicit source available.

    Two summary schemas exist: the original freezer wrote no monthly block,
    the lab freezer writes `monthly: {YYYY-MM: {net: ...}}`. Both are accepted.
    """
    path = root / "monthly.csv"
    if path.exists():
        with open(path, newline="") as f:
            return OrderedDict(
                (row["month"], float(row["net"])) for row in csv.DictReader(f)
            )
    block = summary.get("monthly")
    if isinstance(block, dict) and block:
        return OrderedDict((key, float(value["net"]))
                           for key, value in block.items())
    return stats.monthly_pnl(trades)


def _params(root):
    path = root / "parameters.cbotset"
    if not path.exists():
        return {}
    return json.loads(path.read_text()).get("Parameters", {})


def _instrument(symbol):
    if len(symbol) == 6 and symbol.isalpha():
        return f"{symbol[:3]}/{symbol[3:]}"
    return symbol


def _frames(root, meta):
    """Capture frames for this run: `frames/`, or the packed `frames.mkv`.

    A run folder owns its own frames. There is no fallback to a folder outside
    the repo: a video that depends on a path on the author's disk cannot be
    rebuilt by anyone else.

    `frames/` wins when present because it is what a fresh capture produces.
    Otherwise the packed `frames.mkv` is unpacked once into `.frames/` (which a
    run folder gitignores, so it never collides with a capture).

    A run with `bars.csv` and no capture needs neither: the chart is drawn from
    the platform's own bars (see `videokit.barchart`). That is the path that
    works without a GUI backtest in visual mode.
    """
    candidates = []
    if meta.get("frames"):
        candidates.append((root / meta["frames"]).resolve())
    candidates.append(root / "frames")

    for folder in candidates:
        found = sorted(glob.glob(str(folder / "frame_*.png")))
        if found:
            return found

    packed = root / "frames.mkv"
    if packed.exists():
        out = root / ".frames"
        found = sorted(glob.glob(str(out / "frame_*.png")))
        if not found:
            print(f"unpacking {packed.name} -> {out.name}/ (one time)")
            out.mkdir(exist_ok=True)
            subprocess.run(
                ["ffmpeg", "-v", "error", "-i", str(packed),
                 "-start_number", "0", str(out / "frame_%06d.png")],
                check=True,
            )
            found = sorted(glob.glob(str(out / "frame_*.png")))
        if found:
            return found

    bars = root / "bars.csv"
    if bars.exists():
        return barchart.Frames(
            barchart.Bars.load(bars),
            meta.get("_start"),
            meta.get("_end"),
            every=int(meta.get("frame_every", 2)),
            trades=meta.get("_trades", ()),
        )

    raise SystemExit(
        "no chart data found. A run folder needs one of\n"
        f"  {root / 'frames'}/frame_*.png\n"
        f"  {root / 'frames.mkv'}  (packed lossless capture)\n"
        f"  {root / 'bars.csv'}  (bars + platform EMA values)\n"
        "See video/docs/recapture-runbook.md."
    )


@dataclass
class Run:
    root: Path
    summary: dict
    report: dict
    params: dict
    trades: list
    monthly: OrderedDict
    frames: list
    meta: dict

    # ---- construction ----------------------------------------------------

    @classmethod
    def load(cls, run_dir):
        root = Path(run_dir).expanduser().resolve()
        if not (root / "summary.json").exists():
            raise SystemExit(f"not a frozen run (no summary.json): {root}")

        summary = json.loads((root / "summary.json").read_text())
        report = _report(root / "report.html")
        params = _params(root)
        trades = _trades(root / "trades.csv")
        monthly = _monthly(root, summary, trades)

        meta_path = root / "video.json"
        meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}

        start, end = cls._period(report)
        meta["_start"], meta["_end"], meta["_trades"] = start, end, trades

        return cls(
            root=root,
            summary=summary,
            report=report,
            params=params,
            trades=trades,
            monthly=monthly,
            frames=_frames(root, meta),
            meta=meta,
        )

    @staticmethod
    def _period(report):
        block = report["main"]["testingPeriod"]
        return stats.dt(block["startDate"]), stats.dt(block["endDate"])

    # ---- chart frames ----------------------------------------------------

    def frame_image(self, i):
        """Frame `i` as an RGB image, from a capture or from the bars."""
        if isinstance(self.frames, barchart.Frames):
            return self.frames.image(i)
        from PIL import Image

        return Image.open(self.frames[i]).convert("RGB")

    def frame_rows(self):
        """(time, balance, closed trades) for every frame.

        Both sources describe the same run, but only the drawn chart knows the
        exact time of each frame, so it reads the balance at that bar instead of
        interpolating across the period.
        """
        if isinstance(self.frames, barchart.Frames):
            return stats.series_at(self.report, self.frames.times)
        return stats.series(self.report, len(self.frames))

    # ---- result ----------------------------------------------------------

    @property
    def starting_capital(self):
        return float(self.summary["starting_capital"])

    @property
    def ending_balance(self):
        return float(self.summary["ending_balance"])

    @property
    def net(self):
        return float(self.summary["net"])

    @property
    def roi(self):
        return float(self.summary["roi_pct"])

    @property
    def trade_count(self):
        return int(self.summary["trades"])

    @property
    def win_rate(self):
        return float(self.summary["win_rate_pct"])

    @property
    def profit_factor(self):
        # The report's own trade statistics are already rounded for display
        # (0.67), while summary.json keeps three decimals (0.675). Prefer the
        # report so the card and the on-chart HUD agree at 0.67.
        block = (self.report.get("tradeStatistics") or {}).get("profitFactor") or {}
        if isinstance(block, dict) and block.get("all") is not None:
            return float(block["all"])
        return float(self.summary["profit_factor"])

    @property
    def max_drawdown(self):
        return float(self.summary["max_drawdown_pct"])

    @property
    def fees(self):
        return float(self.summary["fees"])

    @property
    def commissions(self):
        return float(self.summary["commissions"])

    @property
    def swaps(self):
        return float(self.summary["swaps"])

    @property
    def gross(self):
        return float(self.summary["gross_before_costs"])

    @property
    def long_net(self):
        return float(
            self.summary.get(
                "long_net", (self.summary.get("longs") or {}).get("net", 0.0)
            )
        )

    @property
    def short_net(self):
        return float(
            self.summary.get(
                "short_net", (self.summary.get("shorts") or {}).get("net", 0.0)
            )
        )

    @property
    def long_trades(self):
        return int(
            self.summary.get(
                "long_trades", (self.summary.get("longs") or {}).get("trades", 0)
            )
        )

    @property
    def short_trades(self):
        return int(
            self.summary.get(
                "short_trades", (self.summary.get("shorts") or {}).get("trades", 0)
            )
        )

    @property
    def green_months(self):
        value = self.summary.get("green_months")
        return int(value) if value is not None else stats.green_months(self.monthly)

    @property
    def month_count(self):
        value = self.summary.get("total_months")
        return int(value) if value is not None else len(self.monthly)

    # ---- identity --------------------------------------------------------

    @property
    def start(self):
        return datetime.fromisoformat(self.summary["period"]["start"])

    @property
    def end(self):
        return datetime.fromisoformat(self.summary["period"]["end"])

    @property
    def year(self):
        return self.start.year

    @property
    def symbol(self):
        return self.summary["symbol"]

    @property
    def instrument(self):
        return self.meta.get("instrument") or _instrument(self.symbol)

    @property
    def timeframe(self):
        return self.summary["timeframe"].upper()

    @property
    def fast_ema(self):
        return str(self.params.get("FastEmaPeriod", "\u2014"))

    @property
    def slow_ema(self):
        return str(self.params.get("SlowEmaPeriod", "\u2014"))

    @property
    def atr_period(self):
        return str(self.params.get("AtrPeriod", "\u2014"))

    @property
    def atr_multiplier(self):
        return str(self.params.get("AtrStopMultiplier", "\u2014"))

    @property
    def reward_risk(self):
        raw = self.params.get("RewardRiskRatio", "\u2014")
        try:
            return f"{float(raw):g}"
        except ValueError:
            return str(raw)

    @property
    def risk_percent(self):
        raw = self.params.get("RiskPercent", "\u2014")
        try:
            return f"{float(raw):g}"
        except ValueError:
            return str(raw)

    @property
    def spread(self):
        return self.summary["spread"].get("value")

    @property
    def commission_per_million(self):
        return self.summary["commission_model"].get("value")

    # ---- presentation ----------------------------------------------------

    @property
    def brand(self):
        return self.meta.get("brand") or "STRATEGY"

    @property
    def strategy_label(self):
        return self.meta.get("strategy_label") or (
            f"{self.fast_ema}/{self.slow_ema} EMA CROSS"
        )

    @property
    def strategy_soft(self):
        """Sentence-case variant for the name card."""
        return self.strategy_label.replace("CROSS", "cross")

    @property
    def poster_title(self):
        return self.meta.get("poster_title") or self.strategy_label

    @property
    def run_label(self):
        """What the cards call this number: 'BACKTEST'.

        Run folders frozen before 2026-12 recorded the account type under
        `demo_label` and some of them carry the string "DEMO". The mapping
        happens here rather than in the folder because `video.json` is inside
        the run's SHA256SUMS manifest — editing it would break the check that
        proves which run was frozen. Nothing about the run changes; only the
        word printed on screen does.
        """
        raw = self.meta.get("run_label") or self.meta.get("demo_label") or "BACKTEST"
        return "BACKTEST" if raw.strip().lower() in {"demo", "backtest"} else raw

    @property
    def source_label(self):
        # Frozen folders name the account type ("cTrader demo"). The cards say
        # where the bars came from instead.
        label = self.meta.get("source_label") or "Spotware"
        return label.replace(" demo", "").strip() or "Spotware"

    @property
    def verdict(self):
        return self.meta.get("verdict") or {}

    # ---- derived story facts --------------------------------------------

    def _streak(self, side):
        return stats.longest_loss_streak(self.trades, side)

    @property
    def long_loss_streak(self):
        return self._streak("buy")

    @property
    def short_loss_streak(self):
        return self._streak("sell")

    @property
    def peak_path(self):
        return stats.peak_path(self.start, self.starting_capital, self.trades)

    def peak_point(self):
        path = self.peak_path
        return path[-1]

    @property
    def lots_description(self):
        """'20 long trades lost in a row' or a neutral line when there is no run."""
        streak = self.long_loss_streak
        if len(streak) >= 3:
            return f"{len(streak)} long trades lost in a row"
        return f"{self.summary['long_trades']} long trades"

    @property
    def strategy_params_line(self):
        return (
            f"{self.fast_ema}/{self.slow_ema} EMA cross  {theme.DOT}  "
            f"ATR stop  {theme.DOT}  {self.reward_risk}:1  {theme.DOT}  "
            f"{self.risk_percent}% risk"
        )

    @property
    def strategy_params_full(self):
        """The rule sentence at the foot of the results card.

        A template in `video.json` can name the rule the bot actually trades
        (`{fast_ema}/{slow_ema} pullback`, no reward target), but every number
        in it is still read from the run's own parameters — the template only
        chooses which ones to print and how to phrase them.
        """
        template = self.meta.get("params_line")
        if template:
            return template.format(
                fast_ema=self.fast_ema,
                slow_ema=self.slow_ema,
                atr_period=self.atr_period,
                atr_multiplier=self.atr_multiplier,
                reward_risk=self.reward_risk,
                risk_percent=self.risk_percent,
                spread=theme.num(self.spread) if self.spread is not None else "\u2014",
                # `{demo}` is the placeholder name baked into older run folders;
                # it now renders the run label, so the line ends in "backtest".
                demo=self.run_label.lower(),
            )
        return (
            f"{self.fast_ema}/{self.slow_ema} EMA cross  {theme.DOT}  "
            f"ATR({self.atr_period})\u00d7{self.atr_multiplier} stop  {theme.DOT}  "
            f"{self.reward_risk}:1 target  {theme.DOT}  {self.risk_percent}% risk"
        )

    @property
    def cost_footer(self):
        spread = theme.num(self.spread) if self.spread is not None else "\u2014"
        return (
            f"\u20ac{self.starting_capital:,.0f} start  {theme.DOT}  "
            f"{self.instrument} {self.timeframe}  {theme.DOT}  "
            f"{spread} pip spread  {theme.DOT}  "
            f"\u20ac{theme.num(self.commission_per_million)}/M commission"
        )

    @property
    def short_footer(self):
        spread = theme.num(self.spread) if self.spread is not None else "\u2014"
        return (
            f"\u20ac{self.starting_capital:,.0f} start  {theme.DOT}  "
            f"{spread} pip spread  {theme.DOT}  "
            f"\u20ac{theme.num(self.commission_per_million)}/M  {theme.DOT}  "
            f"{self.trade_count} trades"
        )

    @property
    def identity_line(self):
        return (
            f"{self.instrument}  {theme.DOT}  {self.timeframe}  {theme.DOT}  "
            f"{self.year}"
        )

    @property
    def source_line(self):
        return (
            f"{self.trade_count} trades  {theme.DOT}  "
            f"\u20ac{self.starting_capital:,.0f} start  {theme.DOT}  "
            f"{self.source_label}"
        )
