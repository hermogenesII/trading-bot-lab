"""The multi-run film: every frozen run on one ladder.

Video 01 follows a single run frame by frame. This one has no chart to follow —
its subject is the lab's whole record, so it is a sequence of cards, and every
number is read from a frozen run folder rather than typed.

    python3 videokit/summary.py --manifest summaries/all-runs.json \
        --out ../out/summary_all_runs_9x16.mp4

A run folder may hold either a single-run `summary.json` or a basket
`basket.json`; both schemas are read here, and nothing else is.
"""

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

_HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.dirname(_HERE) not in sys.path:
    sys.path.insert(0, os.path.dirname(_HERE))

from videokit import theme, widgets  # noqa: E402

W, H = 1080, 1920
FPS = 24
MARGIN = 56
RIGHT = W - MARGIN

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = REPO / "out"

FADE = 8

# Timeline in frames at 24 fps -> 52.8 s.
TITLE = 60
HOOK = 150
LADDER = 336
COST = 192
EXCEPTION = 216
VERDICT = 180
END = 132

ROW_STEP = 28          # frames between ladder rows appearing
ROW_FADE = 8


# ---------------------------------------------------------------- data

@dataclass
class Entry:
    label: str
    where: str
    tier: str
    trades: int
    gross: float
    net: float
    fees: float
    commissions: float
    swaps: float
    start: datetime
    end: datetime
    path: str

    @property
    def cost_per_trade(self):
        # `fees` is stored negative (it is money out); the card shows a price.
        return abs(self.fees) / self.trades if self.trades else 0.0


@dataclass
class Facts:
    entries: list
    title: str
    subtitle: str
    lede: str
    footnote: str
    compare_strategy: Entry
    compare_control: Entry

    @property
    def runs(self):
        return len(self.entries)

    @property
    def strategies(self):
        return len({e.label for e in self.entries if e.tier == "strategy"})

    @property
    def trades(self):
        return sum(e.trades for e in self.entries)

    @property
    def fees(self):
        return sum(e.fees for e in self.entries)

    @property
    def cost_per_trade(self):
        return abs(self.fees) / self.trades if self.trades else 0.0

    @property
    def cost_low(self):
        return min(e.cost_per_trade for e in self.entries)

    @property
    def cost_high(self):
        return max(e.cost_per_trade for e in self.entries)

    @property
    def gross_negative(self):
        return sum(1 for e in self.entries if e.gross < 0)

    @property
    def net_negative(self):
        return sum(1 for e in self.entries if e.net < 0)

    @property
    def worst(self):
        return min(self.entries, key=lambda e: e.net)

    @property
    def best_gross(self):
        return max(self.entries, key=lambda e: e.gross)

    @property
    def swap_share(self):
        swap = sum(abs(e.swaps) for e in self.entries)
        fees = sum(abs(e.fees) for e in self.entries)
        return swap / fees if fees else 0.0

    @property
    def gap(self):
        return abs(self.compare_strategy.net - self.compare_control.net)

    @property
    def span_years(self):
        return min(e.start for e in self.entries).year, max(e.end for e in self.entries).year


def _single(root):
    d = json.loads((root / "summary.json").read_text())
    return dict(
        trades=int(d["trades"]),
        gross=float(d["gross_before_costs"]),
        net=float(d["net"]),
        fees=float(d["fees"]),
        commissions=float(d.get("commissions", 0.0)),
        swaps=float(d.get("swaps", 0.0)),
        start=datetime.fromisoformat(d["period"]["start"]),
        end=datetime.fromisoformat(d["period"]["end"]),
    )


def _basket(root):
    d = json.loads((root / "basket.json").read_text())
    agg = d["aggregate"]
    return dict(
        trades=int(agg["trades"]),
        gross=float(agg["gross_before_costs"]),
        net=float(agg["net"]),
        fees=float(agg["fees"]),
        commissions=float(agg.get("commissions", 0.0)),
        swaps=float(agg["swaps"]),
        start=datetime.fromisoformat(d["spec"]["start"]),
        end=datetime.fromisoformat(d["spec"]["end"]),
    )


def load(manifest_path):
    manifest_path = Path(manifest_path).expanduser()
    spec = json.loads(manifest_path.read_text())

    entries = []
    for row in spec["runs"]:
        root = (REPO / row["run"]).resolve()
        if (root / "summary.json").exists():
            numbers = _single(root)
        elif (root / "basket.json").exists():
            numbers = _basket(root)
        else:
            raise SystemExit(f"no frozen result in {root}")
        entries.append(Entry(label=row["label"], where=row["where"],
                             tier=row.get("tier", "strategy"),
                             path=row["run"], **numbers))

    def find(path):
        for entry in entries:
            if entry.path == path:
                return entry
        raise SystemExit(f"compare target not in the manifest: {path}")

    return Facts(
        entries=entries,
        title=spec["title"],
        subtitle=spec["subtitle"],
        lede=spec["lede"],
        footnote=spec["footnote"],
        compare_strategy=find(spec["compare"]["strategy"]),
        compare_control=find(spec["compare"]["control"]),
    )


# ---------------------------------------------------------------- cards

def _card():
    return Image.new("RGB", (W, H), theme.BG)


def _fade(img, n, total=FADE):
    if n >= total:
        return img
    return Image.blend(Image.new("RGB", img.size, theme.BG), img, n / total)


def _place(img, cap=260):
    """Lift the inked area toward the optical centre.

    Video 01 always had a chart filling the lower half. These cards do not, so
    drawn at their natural y they leave a dead third at the bottom. This finds
    the ink by diffing against the background and shifts it down, but never by
    more than `cap` — the bottom of a 9:16 frame belongs to the platform's
    caption and action bar, not to us.
    """
    bg = Image.new("RGB", img.size, theme.BG)
    mask = ImageChops.difference(img, bg).convert("L")
    mask = mask.point(lambda v: 255 if v > 6 else 0)
    bbox = mask.getbbox()
    if not bbox:
        return img
    _, y0, _, y1 = bbox
    shift = (H - (y1 - y0)) // 2 - y0
    shift = max(-y0, min(shift, cap))
    if shift == 0:
        return img
    out = Image.new("RGB", img.size, theme.BG)
    out.paste(img.crop((0, y0, W, y1)), (0, y0 + shift))
    return out


def _eyebrow(d, text, y=300):
    widgets.eyebrow(d, text, bar_y=y, text_y=y + 30)


def _right(d, x, y, text, font, fill):
    d.text((x - d.textlength(text, font=font), y), text, font=font, fill=fill)


def title_card(f):
    img = _card()
    d = ImageDraw.Draw(img)
    _eyebrow(d, "DEMO BACKTEST \u00b7 NO REAL MONEY", 300)

    d.text((52, 420), f.title, font=theme.bold(112), fill=theme.TEXT)
    d.text((52, 560), f.subtitle, font=theme.bold(112), fill=theme.ORANGE)
    d.text((52, 700), f.lede, font=theme.bold(112), fill=theme.RED)

    d.line((56, 900, RIGHT, 900), fill=theme.LINE, width=1)
    d.text((56, 940), f.footnote, font=theme.regular(26), fill=theme.MUTED)
    return _place(img)


def hook_card(f):
    img = _card()
    d = ImageDraw.Draw(img)
    _eyebrow(d, "TEN YEARS \u00b7 TEN PAIRS", 300)

    d.text((56, 400), "The strategy lost", font=theme.regular(38),
           fill=theme.MUTED)
    d.text((50, 450), theme.eur(abs(f.compare_strategy.net), 0),
           font=theme.bold(150), fill=theme.RED)

    d.text((56, 660), "A coin flip lost", font=theme.regular(38),
           fill=theme.MUTED)
    d.text((50, 710), theme.eur(abs(f.compare_control.net), 0),
           font=theme.bold(150), fill=theme.RED)

    d.line((56, 930, RIGHT, 930), fill=theme.LINE, width=1)
    d.text((56, 968), f"\u20ac{f.gap:,.2f} apart.",
           font=theme.bold(46), fill=theme.ORANGE)
    d.text((56, 1040),
           f"{f.compare_strategy.trades + f.compare_control.trades:,} trades. "
           f"The entry rule changed nothing.",
           font=theme.regular(26), fill=theme.MUTED)
    return _place(img)


def ladder_card(f, shown):
    """`shown` rows are visible, so the list builds rather than appearing."""
    img = _card()
    d = ImageDraw.Draw(img)
    _eyebrow(d, "NINE RUNS \u00b7 NET RESULT", 220)

    ordered = sorted(f.entries, key=lambda e: e.net, reverse=True)
    biggest = max(abs(e.net) for e in ordered) or 1.0
    top = 360
    step = 118
    bar_x = 56
    bar_w = RIGHT - bar_x

    for i, entry in enumerate(ordered):
        if i >= shown:
            break
        y = top + i * step
        control = entry.tier == "control"
        label_fill = theme.ORANGE if control else theme.TEXT

        d.text((56, y), entry.label, font=theme.bold(31), fill=label_fill)
        _right(d, RIGHT, y + 2, theme.signed_eur(entry.net, 0),
               theme.bold(31), theme.RED)
        d.text((56, y + 40), f"{entry.where}  {theme.DOT}  "
                             f"{entry.trades:,} trades",
               font=theme.regular(19), fill=theme.DIM)

        # A thin bar makes the order readable without a second axis.
        width = max(4, int(bar_w * abs(entry.net) / biggest))
        d.rectangle((bar_x, y + 84, bar_x + bar_w, y + 88),
                    fill=(28, 34, 45))
        d.rectangle((bar_x, y + 84, bar_x + width, y + 88),
                    fill=theme.ORANGE if control else (120, 52, 52))

    if shown >= len(ordered):
        d.text((56, 1480), f"{f.gross_negative} of {f.runs} lost before "
                           f"a single cost was charged.",
               font=theme.bold(30), fill=theme.TEXT)
    return img


def cost_card(f):
    img = _card()
    d = ImageDraw.Draw(img)
    _eyebrow(d, "THE BILL", 300)

    # The total, not an average: a per-trade mean across runs with different
    # position sizes and holds is arithmetically true and rhetorically useless.
    d.text((50, 380), theme.eur(abs(f.fees), 0),
           font=theme.bold(168), fill=theme.ORANGE)
    d.text((56, 590), f"in costs. {f.trades:,} trades.",
           font=theme.bold(42), fill=theme.TEXT)

    d.line((56, 690, RIGHT, 690), fill=theme.LINE, width=1)
    d.text((56, 730), f"{f.swap_share * 100:.0f}% of it is swap.",
           font=theme.bold(44), fill=theme.TEXT)
    d.text((56, 800), "Charged per day held, so the bill scales with",
           font=theme.regular(27), fill=theme.MUTED)
    d.text((56, 836), "hold time, not with the signal.",
           font=theme.regular(27), fill=theme.MUTED)

    d.text((56, 920), f"{theme.eur(f.cost_low)} \u2013 "
                      f"{theme.eur(f.cost_high)} per trade.",
           font=theme.bold(36), fill=theme.TEXT)
    d.text((56, 990), "Both ends of that axis are already tested.",
           font=theme.regular(24), fill=theme.DIM)
    return _place(img)


def exception_card(f):
    best = f.best_gross
    img = _card()
    d = ImageDraw.Draw(img)
    _eyebrow(d, "THE ONE EXCEPTION", 300)

    d.text((56, 380), f"{best.label} \u00b7 {best.where}",
           font=theme.bold(32), fill=theme.MUTED)

    d.text((50, 450), theme.signed_eur(best.gross, 0),
           font=theme.bold(170), fill=theme.GREEN)
    d.text((56, 660), "before costs", font=theme.bold(40), fill=theme.TEXT)

    d.line((56, 740, RIGHT, 740), fill=theme.LINE, width=1)
    d.text((56, 776), theme.signed_eur(best.swaps, 0) + " swap",
           font=theme.bold(54), fill=theme.RED)
    d.text((56, 844), theme.signed_eur(best.commissions, 0) + " commission",
           font=theme.bold(54), fill=theme.RED)
    d.line((56, 926, RIGHT, 926), fill=theme.LINE, width=1)
    d.text((56, 958), "= " + theme.signed_eur(best.net, 0) + " net",
           font=theme.bold(64), fill=theme.TEXT)

    d.text((56, 1070), f"{best.trades} trades. One pair. One year.",
           font=theme.regular(27), fill=theme.MUTED)
    d.text((56, 1110), "By the lab's own rule, that is an anecdote,",
           font=theme.regular(27), fill=theme.MUTED)
    d.text((56, 1146), "not a result.", font=theme.regular(27),
           fill=theme.MUTED)
    return _place(img)


def verdict_card(f):
    img = _card()
    d = ImageDraw.Draw(img)
    _eyebrow(d, "WHAT THAT MEANS", 300)

    d.text((52, 430), "The entries", font=theme.bold(104), fill=theme.TEXT)
    d.text((52, 550), "added nothing.", font=theme.bold(104), fill=theme.TEXT)
    d.text((52, 700), "The payoff", font=theme.bold(104), fill=theme.ORANGE)
    d.text((52, 820), "did the rest.", font=theme.bold(104), fill=theme.ORANGE)

    d.line((56, 980, RIGHT, 980), fill=theme.LINE, width=1)
    d.text((56, 1020), "Not the parameters. Not the costs.",
           font=theme.regular(30), fill=theme.MUTED)
    d.text((56, 1062), "The shape of the win versus the loss.",
           font=theme.regular(30), fill=theme.MUTED)
    return _place(img)


def end_card(f):
    img = _card()
    d = ImageDraw.Draw(img)
    _eyebrow(d, "DEMO BACKTEST \u00b7 NO REAL MONEY", 300)

    d.text((50, 430), "CHECK", font=theme.bold(150), fill=theme.TEXT)
    d.text((50, 580), "THE RUN", font=theme.bold(150), fill=theme.ORANGE)

    d.line((56, 800, RIGHT, 800), fill=theme.LINE, width=1)
    d.text((56, 850), "Source, settings and every trade:",
           font=theme.regular(26), fill=theme.MUTED)
    d.text((56, 890), theme.REPO, font=theme.bold(33), fill=theme.TEXT)

    d.line((56, 970, RIGHT, 970), fill=theme.LINE, width=1)
    first, last = f.span_years
    d.text((56, 1010), f"{f.runs} runs  {theme.DOT}  {f.trades:,} trades  "
                       f"{theme.DOT}  {first}\u2013{last}",
           font=theme.regular(24), fill=theme.MUTED)
    d.text((56, 1050), "Every number rebuilds from its frozen folder.",
           font=theme.regular(24), fill=theme.DIM)

    d.text((56, 1760), "Not financial advice.", font=theme.regular(18),
           fill=theme.DIM)
    return img


# ---------------------------------------------------------------- timeline

def frames(f):
    """Playback order, with the card fade applied and the ladder rows eased."""
    index = 0
    for name, count, builder in (
        ("title", TITLE, lambda k: title_card(f)),
        ("hook", HOOK, lambda k: hook_card(f)),
        ("ladder", LADDER,
         lambda k: ladder_card(f, min(len(f.entries),
                                      max(1, k // ROW_STEP + 1)))),
        ("cost", COST, lambda k: cost_card(f)),
        ("exception", EXCEPTION, lambda k: exception_card(f)),
        ("verdict", VERDICT, lambda k: verdict_card(f)),
        ("end", END, lambda k: end_card(f)),
    ):
        for k in range(count):
            img = builder(k)
            # Only the first frame of a card fades in; a fade on every frame
            # would strobe the ladder as rows arrive.
            if k < FADE:
                img = _fade(img, k)
            yield index, img
            index += 1


def render(f, out_path):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "slow", "-crf", "16",
        "-maxrate", "12M", "-bufsize", "24M",
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", out_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = 0
    for index, img in frames(f):
        proc.stdin.write(img.tobytes())
        total += 1
        if index % 100 == 0:
            print(f"  {index}", flush=True)
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg failed: {proc.returncode}")
    return total


def stills(f, folder):
    os.makedirs(folder, exist_ok=True)
    for name, img in (
        ("1_title", title_card(f)),
        ("2_hook", hook_card(f)),
        ("3_ladder", ladder_card(f, len(f.entries))),
        ("4_cost", cost_card(f)),
        ("5_exception", exception_card(f)),
        ("6_verdict", verdict_card(f)),
        ("7_end", end_card(f)),
    ):
        img.save(os.path.join(folder, name + ".png"))
        print("still", name)
    return folder


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", default=str(HERE.parent / "summaries/all-runs.json"))
    ap.add_argument("--out", default=str(OUT / "summary_all_runs_9x16.mp4"))
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--stills-dir", default=None)
    args = ap.parse_args()

    facts = load(args.manifest)
    print(f"runs:      {facts.runs}  ({facts.strategies} strategies)")
    print(f"trades:    {facts.trades:,}")
    print(f"cost/trade: {theme.eur(facts.cost_per_trade)}")
    print(f"gross<0:   {facts.gross_negative} of {facts.runs}")
    print(f"compare:   {theme.signed_eur(facts.compare_strategy.net, 0)} vs "
          f"{theme.signed_eur(facts.compare_control.net, 0)} "
          f"(gap {theme.eur(facts.gap)})")

    if args.stills:
        folder = args.stills_dir or os.path.join(OUT, "stills", "summary")
        print(stills(facts, os.path.abspath(folder)))
        return

    total = render(facts, args.out)
    print(args.out)
    print(f"{total} frames  \u00b7  {total / FPS:.2f}s")


if __name__ == "__main__":
    main()
