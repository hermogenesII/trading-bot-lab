#!/usr/bin/env python3
"""
Run a pre-registered basket of single-symbol backtests and aggregate them.

The lab's runner is single-symbol. A basket is therefore ten independent
`<Bot>` runs, one per pair, frozen in their own folders, plus one aggregate
report. The bot itself is never edited; its declared defaults are the
pre-registered configuration.

Usage
    /usr/bin/python3 tools/basket.py \
        --bot TrendBasketD1 \
        --out TrendBasketD1/repro/2015-2024-basket

    # resume an interrupted run; complete pair folders are skipped
    /usr/bin/python3 tools/basket.py --bot TrendBasketD1 \
        --out TrendBasketD1/repro/2015-2024-basket --resume

    # show the plan without running anything
    /usr/bin/python3 tools/basket.py --bot TrendBasketD1 \
        --out /tmp/basket-plan --dry-run

Exit codes
    0  every pair finished, checks passed, basket report written
    2  a run or frozen check failed; the basket is incomplete
    3  the LabRunner plugin could not be started
"""

import argparse
import bisect
import csv
import datetime
import hashlib
import json
import math
import os
import re
import statistics
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
HOME = os.path.expanduser("~")
LABRUN = os.path.join(HERE, "labrun.py")
ENSURE = os.path.join(HERE, "labrunner", "ensure_runner.py")
DOTNET = "/usr/local/share/dotnet/dotnet"
ROBOTS = os.path.join(HOME, "cAlgo", "Sources", "Robots")

DEFAULT_PAIRS = [
    "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD",
    "AUDUSD", "NZDUSD", "EURGBP", "EURJPY", "GBPJPY",
]

# Pre-registered configurations, one per basket bot. The bot's declared defaults
# are the source of truth; this table is the check that cTrader actually ran them.
TREND_BASKET_PARAMS = {
    "EntryPeriod": 55,
    "ExitPeriod": 20,
    "AtrPeriod": 20,
    "InitialStopAtr": 2.0,
    "TrailingStopAtr": 2.0,
    "RiskPercent": 0.6,
    "MaxSpreadPips": 2.0,
}

RANDOM_ENTRY_PARAMS = {
    "ExitPeriod": 20,
    "AtrPeriod": 20,
    "InitialStopAtr": 2.0,
    "TrailingStopAtr": 2.0,
    "EntryProbability": 0.05,
    "Seed": 20261207,
    "RiskPercent": 0.6,
    "MaxSpreadPips": 2.0,
}

MEAN_REV_BASKET_PARAMS = {
    "BollingerPeriod": 20,
    "BollingerDeviation": 2.0,
    "AdxPeriod": 14,
    "AdxMax": 25.0,
    "AtrPeriod": 14,
    "AtrStopMultiplier": 2.0,
    "MaxBarsInTrade": 3,
    "RiskPercent": 0.6,
    "MaxSpreadPips": 2.0,
}

NR7_BREAKOUT_PARAMS = {
    "Nr7Period": 7,
    "AtrPeriod": 20,
    "InitialStopAtr": 2.0,
    "TrailingStopAtr": 2.0,
    "MaxBarsInTrade": 5,
    "RiskPercent": 0.6,
    "MaxSpreadPips": 2.0,
}

EXPECTED_PARAMS_BY_BOT = {
    "TrendBasketD1": TREND_BASKET_PARAMS,
    "RandomEntryD1": RANDOM_ENTRY_PARAMS,
    "MeanRevBasketD1": MEAN_REV_BASKET_PARAMS,
    "NR7BreakoutD1": NR7_BREAKOUT_PARAMS,
}

DEFAULT_START = "2015-01-01"
DEFAULT_END = "2024-12-31"

# Pre-registered gates (see TrendBasketD1/README.md).
GATES = {
    "min_pf": 1.2,
    "max_dd_pct": 15.0,
    "min_trades": 100,
    "min_positive_years": 6,
    "max_single_pair_share": 0.30,
    "max_top3_share": 0.50,
    "min_pairs_with_trades": 8,
    "min_gross_per_trade": None,
}

# A faster basket needs a bigger sample and a declared minimum effect size.
# See MeanRevBasketD1/README.md for the pre-registration these come from.
GATES_BY_BOT = {
    "MeanRevBasketD1": {
        "min_trades": 500,
        "min_gross_per_trade": 1.50,
    },
    "NR7BreakoutD1": {
        "min_trades": 500,
        "min_gross_per_trade": 2.50,
        "require_year_clustered_ci": True,
    },
}


# ----------------------------------------------------------------- helpers

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def load_report(path):
    html = open(path, encoding="utf-8").read()
    blob = re.search(
        r'<script type="application/json" id="backtesting-report">(.*?)</script>',
        html,
        re.S,
    )
    if not blob:
        raise SystemExit(f"no backtesting-report JSON in {path}")
    return json.loads(blob.group(1))


def dt(ms):
    return datetime.datetime.utcfromtimestamp(ms / 1000)


def money(value, cur="\u20ac"):
    if value is None:
        return "\u2014"
    sign = "\u2212" if value < 0 else ""
    return f"{sign}{cur}{abs(value):,.2f}"


def pct(value, digits=2):
    if value is None:
        return "\u2014"
    sign = "\u2212" if value < 0 else "+"
    return f"{sign}{abs(value):.{digits}f}%"


def load_pair(out_dir, pair):
    summary_path = os.path.join(out_dir, "summary.json")
    trades_path = os.path.join(out_dir, "trades.csv")
    report_path = os.path.join(out_dir, "report.html")
    for path in (summary_path, trades_path, report_path):
        if not os.path.exists(path):
            raise SystemExit(f"{pair}: missing {path}")

    with open(summary_path, encoding="utf-8") as f:
        summary = json.load(f)
    with open(trades_path, newline="") as f:
        trades = list(csv.DictReader(f))
    report = load_report(report_path)

    points = []
    for p in report["equity"]["points"]:
        points.append({
            "t": int(p["timestamp"]),
            "balance": float(p["balance"]),
            "min_equity": float(p["minEquity"]),
            "max_equity": float(p["maxEquity"]),
        })

    for t in trades:
        t["pair"] = pair
        t["net"] = float(t["net"])
        t["gross"] = float(t["gross"])
        t["commission"] = float(t["commission"])
        t["swap"] = float(t["swap"])
        t["close_dt"] = datetime.datetime.fromisoformat(t["close_time"])

    return {
        "pair": pair,
        "summary": summary,
        "trades": trades,
        "points": points,
        "path": out_dir,
    }


# ------------------------------------------------------------- aggregation

def aggregate(pairs, spec):
    all_trades = []
    for p in pairs:
        all_trades.extend(p["trades"])
    all_trades.sort(key=lambda t: t["close_dt"])

    net = sum(t["net"] for t in all_trades)
    commissions = sum(t["commission"] for t in all_trades)
    swaps = sum(t["swap"] for t in all_trades)
    gross_before_costs = net - commissions - swaps

    # Gross per trade and its spread. The trade-level CI is optimistic: ten
    # pairs trade the same days, so the year-clustered CI is reported too.
    grosses = [t["gross"] for t in all_trades]
    n_gross = len(grosses)
    gross_per_trade = gross_before_costs / n_gross if n_gross else None
    gross_ci95 = None
    gross_year_ci95 = None
    if n_gross >= 2:
        gross_ci95 = 1.96 * statistics.stdev(grosses) / math.sqrt(n_gross)
    year_gross = {}
    for t in all_trades:
        year_gross.setdefault(t["close_dt"].year, []).append(t["gross"])
    year_means = [sum(v) / len(v) for v in year_gross.values() if v]
    if len(year_means) >= 2:
        # t(0.975, k-1) for the handful of years a basket has.
        t_crit = {2: 12.71, 3: 4.30, 4: 3.18, 5: 2.78, 6: 2.57,
                  7: 2.45, 8: 2.36, 9: 2.31, 10: 2.26}.get(
                      len(year_means), 1.96)
        gross_year_ci95 = t_crit * statistics.stdev(year_means) / math.sqrt(len(year_means))

    wins = [t for t in all_trades if t["net"] > 0]
    losses = [t for t in all_trades if t["net"] <= 0]
    gross_profit = sum(t["net"] for t in wins)
    gross_loss = abs(sum(t["net"] for t in losses))
    pf = (gross_profit / gross_loss) if gross_loss else None

    avg_win = gross_profit / len(wins) if wins else None
    avg_loss = -gross_loss / len(losses) if losses else None
    payoff = (avg_win / abs(avg_loss)) if avg_win and avg_loss else None

    def side(rows):
        w = [t["net"] for t in rows if t["net"] > 0]
        l = [t["net"] for t in rows if t["net"] <= 0]
        return {
            "trades": len(rows),
            "wins": len(w),
            "losses": len(l),
            "net": round(sum(t["net"] for t in rows), 2),
            "profit_factor": round(sum(w) / abs(sum(l)), 3) if l and sum(l) else None,
            "average_trade": round(sum(t["net"] for t in rows) / len(rows), 2)
            if rows else None,
        }

    yearly = {}
    monthly = {}
    for t in all_trades:
        y = t["close_dt"].strftime("%Y")
        m = t["close_dt"].strftime("%Y-%m")
        for bucket, key in ((yearly, y), (monthly, m)):
            row = bucket.setdefault(key, {"trades": 0, "net": 0.0, "wins": 0})
            row["trades"] += 1
            row["net"] += t["net"]
            row["wins"] += 1 if t["net"] > 0 else 0

    start_year = int(spec["start"][:4])
    end_year = int(spec["end"][:4])
    for year in range(start_year, end_year + 1):
        yearly.setdefault(str(year), {"trades": 0, "net": 0.0, "wins": 0})

    for row in yearly.values():
        row["net"] = round(row["net"], 2)
        row["win_rate_pct"] = round(row["wins"] / row["trades"] * 100, 1) if row["trades"] else None
    for row in monthly.values():
        row["net"] = round(row["net"], 2)
        row["win_rate_pct"] = round(row["wins"] / row["trades"] * 100, 1) if row["trades"] else None

    positive_years = sum(1 for y in range(start_year, end_year + 1)
                         if yearly[str(y)]["net"] > 0)
    green_months = sum(1 for row in monthly.values() if row["net"] > 0)
    best_month = max(monthly.items(), key=lambda kv: kv[1]["net"], default=(None, None))
    worst_month = min(monthly.items(), key=lambda kv: kv[1]["net"], default=(None, None))

    top3 = sum(sorted([t["net"] for t in wins], reverse=True)[:3])
    top3_share = (top3 / gross_profit * 100) if gross_profit else None

    pair_rows = []
    for p in pairs:
        p_trades = p["trades"]
        p_net = sum(t["net"] for t in p_trades)
        p_wins = [t["net"] for t in p_trades if t["net"] > 0]
        p_losses = [t["net"] for t in p_trades if t["net"] <= 0]
        p_gp = sum(p_wins)
        p_gl = abs(sum(p_losses))
        s = p["summary"]
        pair_rows.append({
            "pair": p["pair"],
            "trades": len(p_trades),
            "net": round(p_net, 2),
            "gross_before_costs": round(s["gross_before_costs"], 2),
            "profit_factor": round(p_gp / p_gl, 3) if p_gl else None,
            "wins": len(p_wins),
            "losses": len(p_losses),
            "win_rate_pct": round(len(p_wins) / len(p_trades) * 100, 1) if p_trades else None,
            "commissions": round(s["commissions"], 2),
            "swaps": round(s["swaps"], 2),
            "max_drawdown_pct": abs(s["max_drawdown_pct"]),
            "positive_years": sum(1 for row in s.get("yearly", {}).values()
                                  if row["net"] > 0),
            "share_of_net_pct": round(p_net / net * 100, 1) if net > 0 else None,
            "path": p["path"],
        })
    pair_rows.sort(key=lambda r: r["net"], reverse=True)

    max_single_pair_share = None
    if net > 0:
        max_single_pair_share = max(r["net"] for r in pair_rows) / net

    portfolio = build_portfolio(pairs)

    # Each pair is an independent silo at the requested starting balance.
    # The equal-weight portfolio averages those silos, so its P&L is the
    # aggregate net divided by the number of pairs.
    balance = float(spec["balance"])
    total_capital = balance * len(pairs)
    equal_weight_net = net / len(pairs)
    equal_weight_return_pct = equal_weight_net / balance * 100

    return {
        "spec": spec,
        "aggregate": {
            "pairs": len(pairs),
            "trades": len(all_trades),
            "wins": len(wins),
            "losses": len(losses),
            "win_rate_pct": round(len(wins) / len(all_trades) * 100, 2) if all_trades else None,
            "net": round(net, 2),
            "gross_before_costs": round(gross_before_costs, 2),
            "gross_per_trade": round(gross_per_trade, 2) if gross_per_trade is not None else None,
            "gross_per_trade_ci95_low": round(gross_per_trade - gross_ci95, 2)
            if gross_ci95 is not None else None,
            "gross_per_trade_ci95_high": round(gross_per_trade + gross_ci95, 2)
            if gross_ci95 is not None else None,
            "gross_per_trade_year_ci95_low": round(gross_per_trade - gross_year_ci95, 2)
            if gross_year_ci95 is not None else None,
            "gross_per_trade_year_ci95_high": round(gross_per_trade + gross_year_ci95, 2)
            if gross_year_ci95 is not None else None,
            "cost_per_trade": round(-(commissions + swaps) / n_gross, 2) if n_gross else None,
            "commissions": round(commissions, 2),
            "swaps": round(swaps, 2),
            "fees": round(commissions + swaps, 2),
            "profit_factor": round(pf, 3) if pf is not None else None,
            "expectancy": round(net / len(all_trades), 2) if all_trades else None,
            "average_win": round(avg_win, 2) if avg_win is not None else None,
            "average_loss": round(avg_loss, 2) if avg_loss is not None else None,
            "payoff_ratio": round(payoff, 3) if payoff is not None else None,
            "top3_wins": round(top3, 2),
            "top3_wins_pct_of_gross_profit": round(top3_share, 1) if top3_share is not None else None,
            "positive_years": positive_years,
            "total_years": end_year - start_year + 1,
            "green_months": green_months,
            "total_months": len(monthly),
            "best_month": {"month": best_month[0], "net": round(best_month[1]["net"], 2)}
            if best_month[0] else None,
            "worst_month": {"month": worst_month[0], "net": round(worst_month[1]["net"], 2)}
            if worst_month[0] else None,
            "longs": side([t for t in all_trades if t["direction"] == "buy"]),
            "shorts": side([t for t in all_trades if t["direction"] == "sell"]),
            "silo_starting_balance": round(balance, 2),
            "total_starting_capital_all_silos": round(total_capital, 2),
            "equal_weight_portfolio_net": round(equal_weight_net, 2),
            "equal_weight_portfolio_return_pct": round(equal_weight_return_pct, 2),
            "max_single_pair_share_pct": round(max_single_pair_share * 100, 1)
            if max_single_pair_share is not None else None,
            "pairs_with_trades": sum(1 for r in pair_rows if r["trades"] > 0),
        },
        "yearly": {k: yearly[k] for k in sorted(yearly)},
        "monthly": {k: monthly[k] for k in sorted(monthly)},
        "pairs": pair_rows,
        "portfolio": portfolio,
    }


def build_portfolio(pairs):
    """Equal-weight realized equity curve plus an intratrade worst-case bound.

    Each pair's report has one equity point per trade close. Between points,
    minEquity/maxEquity bracket the floating excursion. The realized curve uses
    the last closed balance; the bound applies each pair's interval minimum at
    every event, which assumes all ten pairs hit their worst point together.
    """
    series = []
    for p in pairs:
        points = p["points"]
        if not points:
            continue
        series.append({
            "pair": p["pair"],
            "ts": [pt["t"] for pt in points],
            "balance": [pt["balance"] for pt in points],
            "min_equity": [pt["min_equity"] for pt in points],
        })

    if not series:
        return {"points": [], "max_drawdown_pct": None, "max_drawdown_bound_pct": None}

    events = sorted({t for s in series for t in s["ts"]})
    n = len(series)
    curve = []
    peak = 0.0
    max_dd = 0.0
    max_dd_bound = 0.0

    for t in events:
        realized = 0.0
        worst = 0.0
        for s in series:
            idx = bisect.bisect_right(s["ts"], t) - 1
            if idx < 0:
                bal = s["balance"][0]
                w = bal
            else:
                bal = s["balance"][idx]
                if t == s["ts"][idx] or idx + 1 >= len(s["ts"]):
                    w = bal
                else:
                    w = s["min_equity"][idx + 1]
            realized += bal
            worst += w

        realized /= n
        worst /= n
        peak = max(peak, realized)
        if peak:
            max_dd = min(max_dd, (realized - peak) / peak * 100)
            max_dd_bound = min(max_dd_bound, (worst - peak) / peak * 100)
        curve.append({
            "time": dt(t).isoformat(),
            "portfolio_balance": round(realized, 2),
            "worst_case_balance": round(worst, 2),
        })

    return {
        "points": curve,
        "max_drawdown_pct": round(max_dd, 2),
        "max_drawdown_bound_pct": round(max_dd_bound, 2),
    }


def gate_checks(agg, basket, pair_errors, forward=False, control=False):
    checks = {}
    g = agg["spec"].get("gates", GATES)

    checks["runs_complete"] = (
        not pair_errors
        and len(basket) == agg["aggregate"]["pairs"]
        and all(all(s["summary"]["checks"].values()) for s in basket)
    )
    checks["gross_positive"] = agg["aggregate"]["gross_before_costs"] > 0
    checks["net_positive"] = agg["aggregate"]["net"] > 0
    checks["pf_ge_1_2"] = (agg["aggregate"]["profit_factor"] or 0) >= g["min_pf"]
    checks["drawdown_le_15"] = (
        agg["portfolio"]["max_drawdown_pct"] is not None
        and abs(agg["portfolio"]["max_drawdown_pct"]) <= g["max_dd_pct"]
    )
    checks["trades_ge_min"] = agg["aggregate"]["trades"] >= g["min_trades"]
    checks["positive_years_ge_6"] = (
        agg["aggregate"]["positive_years"] >= g["min_positive_years"]
    )
    checks["single_pair_le_30"] = (
        agg["aggregate"]["max_single_pair_share_pct"] is not None
        and agg["aggregate"]["max_single_pair_share_pct"] <= g["max_single_pair_share"] * 100
    )
    checks["top3_lt_50"] = (
        agg["aggregate"]["top3_wins_pct_of_gross_profit"] is not None
        and agg["aggregate"]["top3_wins_pct_of_gross_profit"] < g["max_top3_share"] * 100
    )
    checks["breadth_ge_8"] = (
        agg["aggregate"]["pairs_with_trades"] >= g["min_pairs_with_trades"]
    )

    a = agg["aggregate"]
    gpt = a["gross_per_trade"]
    floor = agg["spec"].get("gates", {}).get("min_gross_per_trade")
    checks["gross_per_trade_ge_min"] = (
        gpt is not None and floor is not None and gpt >= floor
        and a["cost_per_trade"] is not None and gpt >= a["cost_per_trade"]
    )
    checks["gross_ci_excludes_zero"] = (
        a["gross_per_trade_ci95_low"] is not None and a["gross_per_trade_ci95_low"] > 0
    )
    checks["gross_year_ci_excludes_zero"] = (
        a["gross_per_trade_year_ci95_low"] is not None
        and a["gross_per_trade_year_ci95_low"] > 0
    )

    hard = [
        "runs_complete", "gross_positive", "net_positive", "pf_ge_1_2",
        "drawdown_le_15", "single_pair_le_30", "top3_lt_50",
    ]
    if not forward:
        # A one-year forward check cannot carry a meaningful confidence
        # interval; the edge gates apply to the verdict period only.
        hard += ["gross_per_trade_ge_min", "gross_ci_excludes_zero"]
        if g.get("require_year_clustered_ci", False):
            hard.append("gross_year_ci_excludes_zero")
    if control:
        # A control has no hypothesis to confirm. It is a baseline, so it is
        # never a candidate and never promoted; the gates stay as diagnostics.
        return checks, ("error" if not checks["runs_complete"] else "control")
    if any(not checks[k] for k in hard):
        tier = "error" if not checks["runs_complete"] else (
            "forward-fail" if forward else "rejected"
        )
    elif forward:
        # One year cannot pass the six-positive-years gate. The edge and
        # concentration gates above are the forward check.
        tier = "forward-pass"
    elif not checks["trades_ge_min"] or not checks["breadth_ge_8"]:
        tier = "needs-more-data"
    else:
        tier = "candidate"

    return checks, tier


# ------------------------------------------------------------------ running

def expected_params_ok(summary, pair, expected):
    actual = summary.get("parameters") or {}
    bad = []
    for name, expected_value in expected.items():
        got = actual.get(name)
        same = (
            float(expected_value) == float(got)
            if isinstance(expected_value, (int, float)) and isinstance(got, (int, float))
            else expected_value == got
        )
        if not same:
            bad.append(f"{name}: expected {expected}, got {got}")
    return bad


def run_pair(pair, args, out_dir, first):
    cmd = [
        sys.executable, LABRUN,
        "--robot", args.bot,
        "--symbol", pair,
        "--timeframe", args.timeframe,
        "--start", args.start,
        "--end", args.end,
        "--balance", str(args.balance),
        "--spread", str(args.spread),
        "--commission", str(args.commission),
        "--timeout", str(args.timeout),
        "--no-start",
        "--freeze",
        "--out", out_dir,
    ]
    if args.force:
        cmd.append("--force")
    if args.build and first:
        cmd.append("--build")

    print(f"  {pair}: running ...", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    output = (result.stdout or "") + (result.stderr or "")
    return result.returncode, output


def restart_ctrader():
    """Quit and reopen cTrader so a rebuilt .algo is re-indexed.

    Also clears any orphaned backtest child: a killed child can leave the
    engine wedged, and the next run then spins at 100% CPU with no log.
    """
    import time

    pids = subprocess.run(
        ["pgrep", "-f", "Applications/cTrader.app/Contents/MacOS/cTrader.Mac"],
        capture_output=True, text=True,
    ).stdout.split()
    if pids:
        print("  stopping cTrader ...", flush=True)
        subprocess.run(["kill", "-TERM", pids[0]], check=False)
        time.sleep(6)
    subprocess.run(["pkill", "-f", "cTrader.Mac backtest"], check=False)
    time.sleep(1)
    subprocess.run(["open", "-a", "cTrader"], check=False)
    time.sleep(20)


def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--bot", default="TrendBasketD1")
    ap.add_argument("--pairs", default=",".join(DEFAULT_PAIRS),
                    help="comma-separated, default: the ten pre-registered pairs")
    ap.add_argument("--timeframe", default="D1")
    ap.add_argument("--start", default=DEFAULT_START)
    ap.add_argument("--end", default=DEFAULT_END)
    ap.add_argument("--balance", type=float, default=10000)
    ap.add_argument("--spread", type=float, default=0.3)
    ap.add_argument("--commission", type=float, default=30)
    ap.add_argument("--out", required=True)
    ap.add_argument("--build", action="store_true", help="dotnet build once before the basket")
    ap.add_argument("--restart-first", action="store_true",
                    help="restart cTrader before the first pair (brand-new bot)")
    ap.add_argument("--resume", action="store_true",
                    help="skip pair folders that already have a valid summary.json")
    ap.add_argument("--force", action="store_true",
                    help="overwrite existing frozen pair folders")
    ap.add_argument("--timeout", type=int, default=3600, help="seconds per pair")
    ap.add_argument("--no-ensure", action="store_true",
                    help="do not start the plugin (aggregation-only / tests)")
    ap.add_argument("--forward-check", action="store_true",
                    help="held-out period: edge and concentration gates only; "
                         "trade-count and positive-year gates are informational")
    ap.add_argument("--control", action="store_true",
                    help="negative control: the tier is 'control' and the numbers "
                         "are a no-edge baseline, not a candidate verdict")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    expected = EXPECTED_PARAMS_BY_BOT.get(args.bot)
    if expected is None:
        raise SystemExit(
            f"no pre-registered parameters for {args.bot}; "
            f"known bots: {', '.join(sorted(EXPECTED_PARAMS_BY_BOT))}"
        )

    pairs = [p.strip().upper() for p in args.pairs.split(",") if p.strip()]
    if len(set(pairs)) != len(pairs):
        raise SystemExit("duplicate pair in --pairs")
    out_root = os.path.abspath(os.path.expanduser(args.out))

    spec = {
        "bot": args.bot,
        "pairs": pairs,
        "timeframe": args.timeframe,
        "start": args.start,
        "end": args.end,
        "balance": args.balance,
        "spread": args.spread,
        "commission": args.commission,
        "parameters": dict(expected),
        "gates": {**GATES, **GATES_BY_BOT.get(args.bot, {})},
        "forward_check": args.forward_check,
        "control": args.control,
    }

    print(f"basket: {args.bot} {args.timeframe} {args.start} -> {args.end}")
    print(f"pairs: {', '.join(pairs)}")
    print(f"costs: balance {args.balance}, spread {args.spread}, commission {args.commission}")

    if args.dry_run:
        print(f"out: {out_root}")
        print("dry run; no backtests started")
        return 0

    if args.build:
        project = os.path.join(ROBOTS, args.bot, args.bot, f"{args.bot}.csproj")
        if not os.path.exists(project):
            raise SystemExit(f"no project at {project}")
        print(f"building {args.bot} ...", flush=True)
        result = subprocess.run([DOTNET, "build", "-c", "Release", "-v", "q", project],
                                capture_output=True, text=True)
        if result.returncode != 0:
            print((result.stdout or "") + (result.stderr or ""))
            raise SystemExit("build failed")
        # A rebuilt .algo is not resolvable until cTrader re-indexes it; without
        # this restart the first run fails with robot_not_found.
        print("rebuilt .algo: restarting cTrader so it re-indexes", flush=True)
        restart_ctrader()

    os.makedirs(out_root, exist_ok=True)

    if args.restart_first:
        restart_ctrader()

    # Start the plugin once; every run reuses it (labrun --no-start).
    if not args.no_ensure:
        result = subprocess.run([sys.executable, ENSURE])
        if result.returncode != 0:
            print("could not start the LabRunner plugin")
            return 3

    pair_errors = []
    loaded = []
    for index, pair in enumerate(pairs):
        pair_dir = os.path.join(out_root, pair.lower())
        summary_path = os.path.join(pair_dir, "summary.json")

        if args.resume and os.path.exists(summary_path):
            try:
                with open(summary_path, encoding="utf-8") as f:
                    summary = json.load(f)
                bad = expected_params_ok(summary, pair, expected)
                if not bad and all(summary["checks"].values()):
                    print(f"  {pair}: frozen run exists, skipping")
                    loaded.append(load_pair(pair_dir, pair))
                    continue
                print(f"  {pair}: existing run is stale ({'; '.join(bad) or 'checks failed'}), rerunning")
            except Exception as exc:
                print(f"  {pair}: existing run unreadable ({exc}), rerunning")

        code, output = run_pair(pair, args, pair_dir, first=(index == 0))
        if code != 0:
            # The plugin may have died between runs. Restart it once and retry.
            print(f"  {pair}: run failed (exit {code}); restarting the plugin and retrying once")
            print(output[-2000:])
            if subprocess.run([sys.executable, ENSURE]).returncode == 0:
                code, output = run_pair(pair, args, pair_dir, first=False)

        if code != 0:
            print(output[-4000:])
            pair_errors.append(f"{pair}: run failed (exit {code})")
            break

        try:
            data = load_pair(pair_dir, pair)
        except SystemExit as exc:
            pair_errors.append(str(exc))
            break

        summary = data["summary"]
        bad = expected_params_ok(summary, pair, expected)
        if bad:
            pair_errors.append(f"{pair}: stale parameters: " + "; ".join(bad))
            break
        if abs(summary["net"] - (summary["ending_balance"] - summary["starting_capital"])) > 0.02:
            pair_errors.append(f"{pair}: summary balance mismatch")
            break
        if not all(summary["checks"].values()):
            pair_errors.append(f"{pair}: frozen checks failed: {summary['checks']}")
            break

        print(f"  {pair}: net {summary['net']:.2f}, pf {summary['profit_factor']}, "
              f"{summary['trades']} trades, swap {summary['swaps']:.2f}")
        loaded.append(data)

    if pair_errors:
        partial = {
            "spec": spec,
            "tier": "error",
            "errors": pair_errors,
            "pairs_loaded": [p["pair"] for p in loaded],
            "completed_at_utc": datetime.datetime.utcnow().isoformat() + "Z",
        }
        atomic_write(os.path.join(out_root, "basket.json"),
                     json.dumps(partial, indent=2))
        print("basket incomplete:")
        for error in pair_errors:
            print("  " + error)
        return 2

    agg = aggregate(loaded, spec)
    checks, tier = gate_checks(agg, loaded, pair_errors,
                               forward=args.forward_check, control=args.control)

    # Attach provenance.
    manifest = {}
    for p in loaded:
        manifest[p["pair"]] = {
            "path": p["path"],
            "summary_sha256": sha256(os.path.join(p["path"], "summary.json")),
            "report_sha256": sha256(os.path.join(p["path"], "report.html")),
            "trades_sha256": sha256(os.path.join(p["path"], "trades.csv")),
        }

    result = {
        "spec": spec,
        "tier": tier,
        "checks": checks,
        "aggregate": agg["aggregate"],
        "yearly": agg["yearly"],
        "monthly": agg["monthly"],
        "pairs": agg["pairs"],
        "portfolio": {
            "max_drawdown_pct": agg["portfolio"]["max_drawdown_pct"],
            "max_drawdown_bound_pct": agg["portfolio"]["max_drawdown_bound_pct"],
        },
        "manifest": manifest,
        "completed_at_utc": datetime.datetime.utcnow().isoformat() + "Z",
    }

    atomic_write(os.path.join(out_root, "basket.json"), json.dumps(result, indent=2))

    # Portfolio equity CSV.
    pe_path = os.path.join(out_root, "portfolio_equity.csv")
    with open(pe_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "portfolio_balance", "worst_case_balance"])
        for row in agg["portfolio"]["points"]:
            w.writerow([row["time"], row["portfolio_balance"], row["worst_case_balance"]])

    # Yearly CSV.
    y_path = os.path.join(out_root, "yearly.csv")
    with open(y_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["year", "trades", "wins", "win_rate_pct", "net_all_silos",
                    "return_pct_equal_weight_portfolio"])
        for key, row in agg["yearly"].items():
            w.writerow([key, row["trades"], row["wins"], row["win_rate_pct"],
                        row["net"],
                        round(row["net"] / (agg["aggregate"]["pairs"] * spec["balance"]) * 100, 2)])

    # Pair CSV.
    p_path = os.path.join(out_root, "pairs.csv")
    with open(p_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pair", "trades", "net", "gross_before_costs", "profit_factor",
                    "wins", "losses", "win_rate_pct", "commissions", "swaps",
                    "max_drawdown_pct", "positive_years", "share_of_net_pct", "repro"])
        for row in agg["pairs"]:
            w.writerow([row["pair"], row["trades"], row["net"], row["gross_before_costs"],
                        row["profit_factor"], row["wins"], row["losses"],
                        row["win_rate_pct"], row["commissions"], row["swaps"],
                        row["max_drawdown_pct"], row["positive_years"],
                        row["share_of_net_pct"],
                        os.path.relpath(row["path"], out_root)])

    write_basket_md(out_root, result)

    names = ["basket.json", "basket.md", "pairs.csv", "yearly.csv", "portfolio_equity.csv"]
    with open(os.path.join(out_root, "SHA256SUMS"), "w") as f:
        for name in names:
            p = os.path.join(out_root, name)
            if os.path.exists(p):
                f.write(f"{sha256(p)}  {name}\n")

    a = result["aggregate"]
    print()
    print(f"{'control baseline' if args.control else 'basket tier'}: {tier}")
    print(f"  trades {a['trades']} | net {a['net']:.2f} | gross {a['gross_before_costs']:.2f} "
          f"| pf {a['profit_factor']} | dd {result['portfolio']['max_drawdown_pct']}% "
          f"(bound {result['portfolio']['max_drawdown_bound_pct']}%)")
    top3 = a["top3_wins_pct_of_gross_profit"]
    share = a["max_single_pair_share_pct"]
    print(f"  positive years {a['positive_years']}/{a['total_years']} | "
          f"top3 {f'{top3}%' if top3 is not None else '—'} | "
          f"max pair share {f'{share}%' if share is not None else '—'}")
    print(f"report: {os.path.join(out_root, 'basket.md')}")
    return 0 if tier != "error" else 2


def write_basket_md(out_root, result):
    spec = result["spec"]
    a = result["aggregate"]
    checks = result["checks"]
    lines = []
    p = lines.append

    kind = ("Negative control" if spec.get("control")
            else "Forward check" if spec.get("forward_check") else "Basket")
    p(f"# {kind} — {spec['bot']} {spec['timeframe']} {spec['start']} → {spec['end']}")
    p("")
    p(f"**Tier: `{result['tier']}`**")
    p("")
    p(f"- Pairs: {', '.join(spec['pairs'])}")
    p(f"- Configuration: " + ", ".join(f"{k}={v}" for k, v in spec["parameters"].items()))
    p(f"- Costs: €{spec['balance']:,.0f} per pair, {spec['spread']} pip spread, "
      f"€{spec['commission']}/M commission, swap on")
    p(f"- Completed: {result['completed_at_utc']}")
    p("")

    p("## Gates")
    p("")
    p("| Gate | Result | Pass |")
    p("|---|---|---|")
    for key, ok in checks.items():
        p(f"| `{key}` | {'yes' if ok else 'NO'} | {'✅' if ok else '❌'} |")
    p("")
    if spec.get("forward_check"):
        p("In a forward check, `trades_ge_100` and `positive_years_ge_6` are "
          "informational; the edge and concentration gates decide the tier.")
        p("")
    if spec.get("control"):
        p("This is a **negative control**: entries are a seeded coin flip and every "
          "other mechanic is identical to the treatment. It is expected to lose "
          "roughly its cost bill. The gates are printed as diagnostics; the tier is "
          "`control` by construction and cannot be promoted.")
        p("")

    p("## Aggregate")
    p("")
    n = a["pairs"]
    balance = spec["balance"]
    p(f"| Metric | {n} × {money(balance)} silos | Equal-weight {money(balance)} portfolio |")
    p("|---|---:|---:|")
    p(f"| Net | **{money(a['net'])}** | {money(a['equal_weight_portfolio_net'])} "
      f"({pct(a['equal_weight_portfolio_return_pct'])}) |")
    p(f"| Gross before costs | {money(a['gross_before_costs'])} | {money(a['gross_before_costs'] / n)} |")
    if a.get("gross_per_trade") is not None:
        lo, hi = a["gross_per_trade_ci95_low"], a["gross_per_trade_ci95_high"]
        p(f"| Gross per trade (95% CI) | **{money(a['gross_per_trade'])}** "
          f"[{money(lo)}, {money(hi)}] | — |")
        ylo, yhi = (a["gross_per_trade_year_ci95_low"],
                    a["gross_per_trade_year_ci95_high"])
        p(f"| Gross per trade, year-clustered 95% CI | — | "
          f"[{money(ylo)}, {money(yhi)}] |")
        p(f"| Cost per trade (commission + swap) | {money(a['cost_per_trade'])} | — |")
    p(f"| Commission / swap | {money(a['commissions'])} / {money(a['swaps'])} | "
      f"{money(a['commissions'] / n)} / {money(a['swaps'] / n)} |")
    win_rate = (f"{a['win_rate_pct']:.2f}%"
                if a["win_rate_pct"] is not None else "\u2014")
    p(f"| Trades | {a['trades']} ({a['wins']} W / {a['losses']} L) | — |")
    p(f"| Win rate | {win_rate} | — |")
    p(f"| Profit factor | {a['profit_factor'] if a['profit_factor'] is not None else '—'} | — |")
    p(f"| Expectancy | {money(a['expectancy'])} per trade | — |")
    p(f"| Average win / loss | {money(a['average_win'])} / {money(a['average_loss'])} | — |")
    p(f"| Payoff ratio | {a['payoff_ratio'] if a['payoff_ratio'] is not None else '—'} | — |")
    p(f"| Max drawdown (realized) | — | **{pct(result['portfolio']['max_drawdown_pct'])}** |")
    p(f"| Max drawdown (intratrade bound) | — | {pct(result['portfolio']['max_drawdown_bound_pct'])} |")
    p(f"| Positive years | {a['positive_years']} / {a['total_years']} | — |")
    p(f"| Green months | {a['green_months']} / {a['total_months']} | — |")
    top3_share = (f"{a['top3_wins_pct_of_gross_profit']}%"
                  if a["top3_wins_pct_of_gross_profit"] is not None else "\u2014")
    pair_share = (f"{a['max_single_pair_share_pct']}%"
                  if a["max_single_pair_share_pct"] is not None else "\u2014")
    p(f"| Top-3 wins, share of gross profit | {top3_share} | — |")
    p(f"| Largest single-pair share of net | {pair_share} | — |")
    p(f"| Pairs with trades | {a['pairs_with_trades']} / {a['pairs']} | — |")
    if a["best_month"] and a["worst_month"]:
        p(f"| Best / worst month | {a['best_month']['month']} {money(a['best_month']['net'])} / "
          f"{a['worst_month']['month']} {money(a['worst_month']['net'])} | — |")
    else:
        p("| Best / worst month | — | — |")
    p("")

    p("## Long vs short")
    p("")
    p("| | Long | Short |")
    p("|---|---:|---:|")
    for key, label in (("trades", "Trades"), ("wins", "Wins"), ("losses", "Losses"),
                       ("net", "Net"), ("profit_factor", "Profit factor"),
                       ("average_trade", "Average trade")):
        lv = a["longs"][key]
        sv = a["shorts"][key]
        if key in ("net", "average_trade"):
            lv, sv = money(lv), money(sv)
        p(f"| {label} | {lv} | {sv} |")
    p("")

    p("## Per pair")
    p("")
    p("| Pair | Trades | Net | Gross | PF | Swap | Max DD | Positive years | Share of net | Repro |")
    p("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for row in result["pairs"]:
        repro = os.path.relpath(row["path"], out_root)
        share = (f"{row['share_of_net_pct']}%"
                 if row["share_of_net_pct"] is not None else "\u2014")
        p(f"| {row['pair']} | {row['trades']} | {money(row['net'])} | "
          f"{money(row['gross_before_costs'])} | {row['profit_factor']} | "
          f"{money(row['swaps'])} | {row['max_drawdown_pct']:.2f}% | "
          f"{row['positive_years']} | {share} | "
          f"[`{repro}`]({repro}/RUN.md) |")
    p("")

    p("## Yearly")
    p("")
    p(f"| Year | Trades | Wins | Win rate | Net ({n} silos) | Return ({money(balance)} equal weight) |")
    p("|---|---:|---:|---:|---:|---:|")
    for key, row in result["yearly"].items():
        p(f"| {key} | {row['trades']} | {row['wins']} | "
          f"{row['win_rate_pct'] if row['win_rate_pct'] is not None else '—'}% | "
          f"{money(row['net'])} | {pct(row['net'] / (n * balance) * 100)} |")
    p("")

    p("## Method and limits")
    p("")
    p(f"Each pair is an independent {money(balance)} cTrader run at its preregistered risk settings. Aggregate trade")
    p("metrics are computed from the union of all trades. Portfolio return and drawdown")
    p(f"are an equal-weight {money(balance)} portfolio: the mean of the {n} silo balances at each")
    p(f"trade-close mark, starting at {money(balance)}. This is a breadth test, not a margined")
    p("multi-symbol simulation. The intratrade bound applies every pair's interval")
    p("minimum equity at the same moment; it is a conservative upper bound, not the gate.")
    p("")
    if spec.get("control"):
        p("A control is not a candidate. Its job is to bound what no-entry-edge looks "
          "like at this cost, so a future basket can be compared against it.")
    else:
        p("A rejected basket is a result. Do not drop losing pairs or tune on 2025.")
    p("")

    atomic_write(os.path.join(out_root, "basket.md"), "\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
