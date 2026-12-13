#!/usr/bin/env python3
"""
Freeze one cTrader backtest run into a self-contained, reproducible folder.

The frozen folder is the only source of truth for a result. If a number is not
in a frozen folder, it does not go in a video, a table, or a verdict.

Usage
    # newest run for a bot
    /usr/bin/python3 tools/freeze_run.py --bot TrendRiderBot

    # pin an exact report
    /usr/bin/python3 tools/freeze_run.py \
        --bot TrendRiderBot \
        --report ~/cAlgo/Data/cBots/TrendRiderBot/<guid>/Backtesting/report.html

    # explicit output folder
    /usr/bin/python3 tools/freeze_run.py --bot MyBot --out MyBot/repro/2024-eurusd-h1

Writes
    <out>/
        report.html
        parameters.cbotset
        log.txt
        events.json
        run.txt                # exact LabRunner request consumed for this run
        params.json          # effective parameter values, when the plugin wrote them
        source.cs            # the exact .cs that produced the run, if found
        trades.csv
        monthly.csv
        summary.json
        RUN.md
        SHA256SUMS
"""

import argparse
import csv
import datetime
import glob
import hashlib
import json
import math
import os
import random
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
HOME = os.path.expanduser("~")
DATA_ROOT = os.path.join(HOME, "cAlgo", "Data", "cBots")
SOURCE_ROOT = os.path.join(HOME, "cAlgo", "Sources", "Robots")

CURRENCY = {"EUR": "\u20ac", "USD": "$", "GBP": "\u00a3", "JPY": "\u00a5"}
DASH = "\u2014"


# ----------------------------------------------------------------- helpers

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


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dt(ms):
    return datetime.datetime.utcfromtimestamp(ms / 1000)


def yearly_pnl(hist, first_year, last_year):
    yearly = {
        str(year): {
            "trades": 0,
            "net": 0.0,
            "wins": 0,
            "commissions": 0.0,
            "swaps": 0.0,
            "gross_before_costs": 0.0,
        }
        for year in range(first_year, last_year + 1)
    }
    for trade in hist:
        year = dt(trade["closeTime"]).strftime("%Y")
        result = yearly.setdefault(year, {
            "trades": 0,
            "net": 0.0,
            "wins": 0,
            "commissions": 0.0,
            "swaps": 0.0,
            "gross_before_costs": 0.0,
        })
        net = float(trade["net"])
        commission = float(trade.get("commissions") or 0)
        swap = float(trade.get("swaps") or 0)
        result["trades"] += 1
        result["net"] += net
        result["wins"] += int(net > 0)
        result["commissions"] += commission
        result["swaps"] += swap
        result["gross_before_costs"] += net - commission - swap

    for result in yearly.values():
        result["net"] = round(result["net"], 2)
        result["commissions"] = round(result["commissions"], 2)
        result["swaps"] = round(result["swaps"], 2)
        result["gross_before_costs"] = round(result["gross_before_costs"], 2)
        result["win_rate_pct"] = round(
            result["wins"] / result["trades"] * 100, 1
        ) if result["trades"] else None
    return yearly


def year_cluster_bootstrap_lower(gross_by_year, replicates=10000, seed=20261212):
    if len(gross_by_year) != 3:
        return None
    rng = random.Random(seed)
    samples = sorted(
        sum(rng.choice(gross_by_year) for _ in gross_by_year)
        for _ in range(replicates)
    )
    percentile = 0.0125  # lower end of a two-sided 97.5% interval
    position = percentile * (len(samples) - 1)
    lower = math.floor(position)
    upper = math.ceil(position)
    value = samples[lower] + (position - lower) * (samples[upper] - samples[lower])
    return round(value, 2)


def execution_summary(metadata):
    if not isinstance(metadata, dict):
        return None
    positions = metadata.get("positions")
    if not isinstance(positions, list):
        return None
    first = positions[0] if positions else None
    first_trade = None
    if first is not None:
        first_trade = {
            key: first.get(key)
            for key in (
                "side", "volume_units", "volume_lots",
                "margin_used_account_currency",
            )
        }
    return {
        "symbol_leverage": metadata.get("symbol_leverage"),
        "position_count": metadata.get("position_count", len(positions)),
        "first_trade": first_trade,
        "max_single_position_margin_used": metadata.get(
            "max_single_position_margin_used"
        ),
        "skipped_below_minimum_count": metadata.get(
            "skipped_below_minimum_count", 0
        ),
    }


SKIPPED_SIGNAL_RE = re.compile(
    r"Skipped\s+(Buy|Sell)\s+signal\s+at\s+(.+?):\s*"
    r"risk-sized volume\s+([0-9]+(?:\.[0-9]+)?)\s+is below 0\.02 ETH"
)


def find_cbot_backtesting_log(bot):
    pattern = os.path.join(DATA_ROOT, bot, "**", "Backtesting", "log.txt")
    candidates = glob.glob(pattern, recursive=True)
    candidates = [path for path in candidates if os.path.isfile(path)]
    return max(candidates, key=os.path.getmtime) if candidates else None


def censored_signals_from_log(path):
    signals = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            match = SKIPPED_SIGNAL_RE.search(line)
            if not match:
                continue
            side, timestamp, volume = match.groups()
            signals.append({
                "side": side.lower(),
                "signal_time_utc": timestamp.strip(),
                "target_volume_eth": float(volume),
            })
    return signals


def money(value, cur="\u20ac"):
    if value is None:
        return "\u2014"
    sign = "\u2212" if value < 0 else ""
    return f"{sign}{cur}{abs(value):,.2f}"


def pct(value, digits=2):
    if value is None:
        return DASH
    sign = "\u2212" if value < 0 else "+"
    return f"{sign}{abs(value):.{digits}f}%"


def longest_run(flags):
    best = cur = 0
    for flag in flags:
        cur = cur + 1 if flag else 0
        best = max(best, cur)
    return best


def find_latest_report(bot):
    """Return the only report for a bot.

    A bot/account folder is not per-run, but a bot can have several accounts
    (and therefore several `Backtesting/` folders). When there is more than
    one report, refuse to guess: the caller must pin the run with --report.
    Picking by mtime is exactly the failure mode the lab protocol warns about.
    """
    pattern = os.path.join(DATA_ROOT, bot, "*", "Backtesting", "report.html")
    matches = sorted(glob.glob(pattern))
    if not matches:
        raise SystemExit(f"no report.html for {bot!r} under {pattern}")
    if len(matches) > 1:
        listing = "\n".join(f"  {path}" for path in matches)
        raise SystemExit(
            f"{len(matches)} reports found for {bot!r}; pass --report to pin one:\n"
            f"{listing}"
        )
    return matches[0]


def find_source(bot):
    candidates = [
        os.path.join(SOURCE_ROOT, bot, bot, f"{bot}.cs"),
        os.path.join(SOURCE_ROOT, bot, f"{bot}.cs"),
        os.path.join(SOURCE_ROOT, bot, "src", f"{bot}.cs"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def label_for(d, symbol, period):
    start = dt(d["main"]["testingPeriod"]["startDate"])
    end = dt(d["main"]["testingPeriod"]["endDate"])
    years = f"{start.year}" if start.year == end.year else f"{start.year}-{end.year}"
    return f"{years}-{symbol.lower()}-{period.lower()}"


# ----------------------------------------------------------------- analysis

def analyse(d, starting_capital=None):
    main = d["main"]
    stats = d.get("tradeStatistics", {})
    hist = sorted(d["history"]["items"], key=lambda t: t["closeTime"])
    points = d["equity"]["points"]

    start_bal = float(
        starting_capital
        if starting_capital is not None
        else main.get("startingCapital") or points[0]["balance"]
    )
    end_bal = float(points[-1]["balance"])
    end_equity = float(main.get("endingEquity") or end_bal)
    net = end_bal - start_bal

    wins = [t for t in hist if t["net"] > 0]
    losses = [t for t in hist if t["net"] <= 0]
    gross_win = sum(t["net"] for t in wins)
    gross_loss = abs(sum(t["net"] for t in losses))
    pf = gross_win / gross_loss if gross_loss else None

    commissions = sum(float(t.get("commissions") or 0) for t in hist)
    swaps = sum(float(t.get("swaps") or 0) for t in hist)
    fees = commissions + swaps
    gross_before_costs = net - commissions - swaps

    peak = 0.0
    max_dd = 0.0
    for p in points:
        peak = max(peak, p["balance"])
        if peak:
            max_dd = min(max_dd, (p["balance"] - peak) / peak * 100)

    longs = [t for t in hist if t["direction"] == "buy"]
    shorts = [t for t in hist if t["direction"] == "sell"]

    def side(rows):
        w = [t["net"] for t in rows if t["net"] > 0]
        l = [t["net"] for t in rows if t["net"] <= 0]
        return {
            "trades": len(rows),
            "wins": len(w),
            "losses": len(l),
            "net": round(sum(t["net"] for t in rows), 2),
            "gross_win": round(sum(w), 2),
            "gross_loss": round(abs(sum(l)), 2),
            "profit_factor": round(sum(w) / abs(sum(l)), 3) if l and sum(l) else None,
            "max_losing_streak": longest_run([t["net"] <= 0 for t in rows]),
            "max_winning_streak": longest_run([t["net"] > 0 for t in rows]),
            "max_losing_streak_dates": _streak_dates(rows, losing=True),
            "max_winning_streak_dates": _streak_dates(rows, losing=False),
            "largest_win": round(max(w), 2) if w else None,
            "largest_loss": round(min(l), 2) if l else None,
            "average_trade": round(sum(t["net"] for t in rows) / len(rows), 2)
            if rows else None,
        }

    monthly = {}
    for t in hist:
        key = dt(t["closeTime"]).strftime("%Y-%m")
        m = monthly.setdefault(key, {"trades": 0, "net": 0.0, "wins": 0})
        m["trades"] += 1
        m["net"] += t["net"]
        m["wins"] += 1 if t["net"] > 0 else 0
    for m in monthly.values():
        m["net"] = round(m["net"], 2)
        m["win_rate_pct"] = round(m["wins"] / m["trades"] * 100, 1) if m["trades"] else None

    first_year = dt(main["testingPeriod"]["startDate"]).year
    last_year = dt(main["testingPeriod"]["endDate"]).year
    yearly = yearly_pnl(hist, first_year, last_year)
    gross_by_year = [yearly[key]["gross_before_costs"] for key in sorted(yearly)]

    green_months = [k for k, m in monthly.items() if m["net"] > 0]
    best_month = max(monthly.items(), key=lambda kv: kv[1]["net"], default=(None, None))
    worst_month = min(monthly.items(), key=lambda kv: kv[1]["net"], default=(None, None))

    top3 = sum(sorted([t["net"] for t in wins], reverse=True)[:3])
    top3_share = (top3 / gross_win * 100) if gross_win else None

    avg_win = gross_win / len(wins) if wins else None
    avg_loss = -gross_loss / len(losses) if losses else None
    payoff = (avg_win / abs(avg_loss)) if avg_win and avg_loss else None

    report_trades = stats.get("totalTrades", {}).get("all")
    report_net = stats.get("netProfit", {}).get("all")
    report_pf = stats.get("profitFactor", {}).get("all")
    report_streak = stats.get("maxConsecutiveLosingTrades", {}).get("all")

    return {
        "period": {
            "start": dt(main["testingPeriod"]["startDate"]).isoformat(),
            "end": dt(main["testingPeriod"]["endDate"]).isoformat(),
        },
        "symbol": main["symbol"],
        "timeframe": main["period"],
        "broker": main.get("brokerTitle"),
        "cbot_name": main.get("cBotName"),
        "currency": main.get("depositAsset", "EUR"),
        "starting_capital": round(start_bal, 2),
        "ending_balance": round(end_bal, 2),
        "ending_equity": round(end_equity, 2),
        "net": round(net, 2),
        "roi_pct": round(net / start_bal * 100, 2) if start_bal else None,
        "trades": len(hist),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate_pct": round(len(wins) / len(hist) * 100, 2) if hist else None,
        "profit_factor": round(pf, 3) if pf is not None else None,
        "expectancy": round(net / len(hist), 2) if hist else None,
        "average_win": round(avg_win, 2) if avg_win is not None else None,
        "average_loss": round(avg_loss, 2) if avg_loss is not None else None,
        "payoff_ratio": round(payoff, 3) if payoff is not None else None,
        "commissions": round(commissions, 2),
        "swaps": round(swaps, 2),
        "fees": round(fees, 2),
        "fees_pct_of_abs_net": round(abs(fees) / abs(net) * 100, 1) if net else None,
        "gross_before_costs": round(gross_before_costs, 2),
        "max_drawdown_pct": round(max_dd, 2),
        "report_max_equity_drawdown_pct": round(
            d["equity"].get("maxEquityDrawdownPercent") or 0, 2
        ),
        "max_losing_streak": longest_run([t["net"] <= 0 for t in hist]),
        "max_winning_streak": longest_run([t["net"] > 0 for t in hist]),
        "longest_losing_streak_dates": _streak_dates(hist, losing=True),
        "longest_winning_streak_dates": _streak_dates(hist, losing=False),
        "longs": side(longs),
        "shorts": side(shorts),
        "monthly": monthly,
        "yearly": yearly,
        "gross_year_cluster_bootstrap_97_5": {
            "cluster_years": sorted(yearly),
            "replicates": 10000,
            "seed": 20261212,
            "confidence_level_pct": 97.5,
            "lower_percentile": 1.25,
            "lower_bound_total_gross": year_cluster_bootstrap_lower(gross_by_year),
        },
        "green_months": len(green_months),
        "total_months": len(monthly),
        "best_month": {"month": best_month[0], "net": best_month[1]["net"]}
        if best_month[0] else None,
        "worst_month": {"month": worst_month[0], "net": worst_month[1]["net"]}
        if worst_month[0] else None,
        "top3_wins_pct_of_gross_profit": round(top3_share, 1)
        if top3_share is not None else None,
        "largest_win": round(max([t["net"] for t in hist], default=0), 2),
        "largest_loss": round(min([t["net"] for t in hist], default=0), 2),
        "data_source": main.get("data"),
        "spread": main.get("spread"),
        "commission_model": main.get("commissions"),
        "account_type": main.get("accountType"),
        "leverage": main.get("accountLeverage"),
        "utc_offset": main.get("utcOffset"),
        "checks": {
            "trades_match_report": report_trades in (None, len(hist)),
            "net_match_report": report_net is None or abs(report_net - net) < 0.02,
            "profit_factor_match_report": report_pf is None or (
                pf is not None and abs(report_pf - pf) < 0.02
            ),
            "losing_streak_match_report": report_streak is None or (
                report_streak == longest_run([t["net"] <= 0 for t in hist])
            ),
        },
    }


def _streak_dates(hist, losing=True):
    best = []
    cur = []
    for t in hist:
        is_match = (t["net"] <= 0) if losing else (t["net"] > 0)
        if is_match:
            cur.append(t)
            if len(cur) > len(best):
                best = list(cur)
        else:
            cur = []
    if not best:
        return None
    return {
        "trades": len(best),
        "start": dt(best[0]["closeTime"]).isoformat(),
        "end": dt(best[-1]["closeTime"]).isoformat(),
        "net": round(sum(t["net"] for t in best), 2),
    }


# ----------------------------------------------------------------- output

def write_trades(out, hist):
    with open(os.path.join(out, "trades.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "id", "direction", "entry_time", "close_time", "entry_price",
            "close_price", "volume", "pips", "gross", "commission", "swap",
            "net", "balance",
        ])
        for t in hist:
            w.writerow([
                t["id"], t["direction"],
                dt(t["entryTime"]).isoformat(),
                dt(t["closeTime"]).isoformat(),
                t["entryPrice"], t["closePrice"], t["volume"], t["pips"],
                t["gross"], t["commissions"], t["swaps"], t["net"], t["balance"],
            ])


def write_monthly(out, monthly):
    with open(os.path.join(out, "monthly.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["month", "trades", "wins", "win_rate_pct", "net"])
        for key in sorted(monthly):
            m = monthly[key]
            w.writerow([key, m["trades"], m["wins"], m["win_rate_pct"], m["net"]])


def write_cbotset(out, parameters, summary):
    """The settings as cTrader would save them.

    A run started through the LabRunner plugin records its parameters as
    `params.json`, not as the `.cbotset` the Backtesting tab writes, so the
    video's parameter line had nothing to read. Same values, same shape: this
    only re-serialises what the plugin recorded, it does not invent settings.
    """
    path = os.path.join(out, "parameters.cbotset")
    if os.path.exists(path):
        return
    document = {
        "Chart": {
            "Symbol": summary.get("symbol"),
            "Period": str(summary.get("timeframe", "")).lower(),
        },
        "Parameters": {k: str(v) for k, v in (parameters or {}).items()},
    }
    with open(path, "w") as f:
        json.dump(document, f, indent=2)
        f.write("\n")


def write_run_md(out, summary, report_path, source_path, run_folder, metadata_name=None):
    cur = CURRENCY.get(summary["currency"], summary["currency"] + " ")
    s = summary
    lines = []
    a = lines.append

    a(f"# Frozen run \u2014 {s['symbol']} {s['timeframe'].upper()} {s['period']['start'][:10]} \u2192 {s['period']['end'][:10]}")
    a("")
    a(f"Frozen from `{report_path}`.")
    a(f"Run folder: `{run_folder}`.")
    a("")
    a("## Result")
    a("")
    a("| Metric | Value |")
    a("|---|---:|")
    a(f"| Start \u2192 end balance | {money(s['starting_capital'], cur)} \u2192 {money(s['ending_balance'], cur)} |")
    a(f"| Net | **{money(s['net'], cur)} ({pct(s['roi_pct'])})** |")
    a(f"| Gross before costs | {money(s['gross_before_costs'], cur)} |")
    a(f"| Commission / swap | {money(s['commissions'], cur)} / {money(s['swaps'], cur)} |")
    a(f"| Fees | {money(s['fees'], cur)} ({s['fees_pct_of_abs_net'] or 0:.1f}% of abs net) |")
    a(f"| Trades | {s['trades']} ({s['wins']} W / {s['losses']} L) |")
    a(f"| Win rate | {s['win_rate_pct'] or 0:.2f}% |")
    a(f"| Profit factor | {s['profit_factor'] if s['profit_factor'] is not None else DASH} |")
    a(f"| Expectancy | {money(s['expectancy'], cur)} per trade |")
    a(f"| Average win / loss | {money(s['average_win'], cur)} / {money(s['average_loss'], cur)} |")
    a(f"| Payoff ratio | {s['payoff_ratio'] if s['payoff_ratio'] is not None else DASH} |")
    a(f"| Max balance drawdown | {pct(s['max_drawdown_pct'])} |")
    a(f"| Max equity drawdown (report) | {pct(s['report_max_equity_drawdown_pct'])} |")
    a(f"| Green months | {s['green_months']} / {s['total_months']} |")
    a(f"| Best / worst month | {s['best_month']['month']} {money(s['best_month']['net'], cur)} / {s['worst_month']['month']} {money(s['worst_month']['net'], cur)} |")
    a(f"| Top 3 wins, share of gross profit | {s['top3_wins_pct_of_gross_profit'] or 0:.1f}% |")
    a("")

    a("## Long vs short")
    a("")
    a("| | Long | Short |")
    a("|---|---:|---:|")
    for key, label in (
        ("trades", "Trades"),
        ("wins", "Wins"),
        ("losses", "Losses"),
        ("net", "Net"),
        ("profit_factor", "Profit factor"),
        ("max_losing_streak", "Max losing streak"),
        ("largest_win", "Largest win"),
        ("largest_loss", "Largest loss"),
        ("average_trade", "Average trade"),
    ):
        lv = s["longs"][key]
        sv = s["shorts"][key]
        if key in ("net", "largest_win", "largest_loss", "average_trade"):
            lv = money(lv, cur)
            sv = money(sv, cur)
        a(f"| {label} | {lv} | {sv} |")
    a("")

    a("## Streaks")
    a("")
    a("| | Trades | Start | End | Net |")
    a("|---|---:|---|---|---:|")
    for key, label in (
        ("longest_losing_streak_dates", "Longest losing"),
        ("longest_winning_streak_dates", "Longest winning"),
    ):
        v = s[key]
        if v:
            a(f"| {label} | {v['trades']} | {v['start'][:10]} | {v['end'][:10]} | {money(v['net'], cur)} |")
        else:
            a(f"| {label} | \u2014 | \u2014 | \u2014 | \u2014 |")
    a("")

    a("## Monthly")
    a("")
    a("| Month | Trades | Wins | Win rate | Net |")
    a("|---|---:|---:|---:|---:|")
    for key in sorted(s["monthly"]):
        m = s["monthly"][key]
        a(f"| {key} | {m['trades']} | {m['wins']} | {m['win_rate_pct'] or 0:.1f}% | {money(m['net'], cur)} |")
    a("")

    if s.get("yearly"):
        a("## Yearly")
        a("")
        a("| Year | Trades | Wins | Win rate | Gross | Net |")
        a("|---|---:|---:|---:|---:|---:|")
        for key in sorted(s["yearly"]):
            y = s["yearly"][key]
            a(f"| {key} | {y['trades']} | {y['wins']} | {y['win_rate_pct'] or 0:.1f}% | {money(y['gross_before_costs'], cur)} | {money(y['net'], cur)} |")
        a("")

    a("## Parameters")
    a("")
    if s.get("parameters"):
        a("| Parameter | Value |")
        a("|---|---:|")
        for key, value in s["parameters"].items():
            a(f"| {key} | {value} |")
    else:
        a("Defaults from the source (no `params.json` in the run folder).")
    a("")

    a("## Configuration")
    a("")
    a("| Item | Value |")
    a("|---|---|")
    a(f"| Broker | {s['broker']} |")
    a(f"| cBot | {s['cbot_name']} |")
    a(f"| Symbol / timeframe | {s['symbol']} / {s['timeframe']} |")
    a(f"| Account | {s['account_type']}, 1:{s['leverage']}, {s['currency']} |")
    a(f"| Data | {s['data_source']['type']} (custom={s['data_source']['isCustom']}) |")
    a(f"| Spread | {s['spread']['type']} {s['spread']['value']} pip |")
    a(f"| Commission | {s['commission_model']['type']} {s['commission_model']['value']} |")
    a(f"| Source file | `{source_path}` |" if source_path else "| Source file | not found |")
    a("")

    a("## Internal checks")
    a("")
    a("| Check | Pass |")
    a("|---|---|")
    for key, ok in s["checks"].items():
        a(f"| {key} | {'yes' if ok else 'NO'} |")
    a("")

    a("## Reproducibility note")
    a("")
    a("Spotware's server-side M1 history is revised over time. Re-running the same")
    a("code and `.cbotset` later can produce a slightly different trade path and a")
    a("result a few euros away. This folder is the canonical run: quote its numbers,")
    a("and say that another broker's data and costs will differ.")
    a("")
    a("## Files")
    a("")
    file_names = (
        "report.html", "parameters.cbotset", "log.txt", "cbot-log.txt",
        "events.json", "run.txt",
        "params.json", "source.cs", "trades.csv", "monthly.csv", "summary.json",
        "costprobe.json",
    )
    if metadata_name and metadata_name not in file_names:
        file_names += (metadata_name,)
    for name in file_names:
        if os.path.exists(os.path.join(out, name)):
            a(f"- `{name}`")
    a("- `RUN.md` \u2014 this file")
    a("- `SHA256SUMS` \u2014 file hashes")
    a("")

    open(os.path.join(out, "RUN.md"), "w").write("\n".join(lines))


# ----------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bot", required=True, help="cBot name, e.g. TrendRiderBot")
    ap.add_argument("--report", help="exact report.html; default: newest for the bot")
    ap.add_argument("--out", help="output folder; default: <bot>/repro/<label>")
    ap.add_argument("--balance", type=float, help="override starting capital")
    ap.add_argument("--metadata-file", help="JSON artifact to include in the frozen run")
    ap.add_argument("--metadata-name", default="costprobe.json",
                    help="frozen artifact filename (default: costprobe.json)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing folder")
    args = ap.parse_args()

    report = args.report or find_latest_report(args.bot)
    report = os.path.abspath(os.path.expanduser(report))
    if not os.path.exists(report):
        raise SystemExit(f"report not found: {report}")

    d = load_report(report)
    summary = analyse(d, args.balance)
    label = label_for(d, summary["symbol"], summary["timeframe"])
    out = args.out or os.path.join(LAB, args.bot, "repro", label)
    out = os.path.abspath(os.path.expanduser(out))

    if os.path.exists(os.path.join(out, "summary.json")) and not args.force:
        raise SystemExit(
            f"{out} already has a frozen run; pass --force to overwrite"
        )
    os.makedirs(out, exist_ok=True)

    metadata_file = None
    metadata = None
    cbot_log = None
    censored_signals = []
    if args.metadata_file:
        metadata_file = os.path.abspath(os.path.expanduser(args.metadata_file))
        if not os.path.exists(metadata_file):
            raise SystemExit(f"metadata JSON not found: {metadata_file}")
        metadata_name = os.path.basename(args.metadata_name)
        if metadata_name != args.metadata_name or metadata_name in ("", ".", ".."):
            raise SystemExit("--metadata-name must be a plain filename")
        with open(metadata_file, encoding="utf-8") as f:
            metadata = json.load(f)
        if metadata.get("symbol") != summary["symbol"]:
            raise SystemExit(
                f"metadata symbol {metadata.get('symbol')!r} does not match "
                f"report symbol {summary['symbol']!r}"
            )
        if metadata_name == "costprobe.json" and metadata.get("trade", {}).get("success") is not True:
            raise SystemExit("cost-probe JSON does not confirm a successful position")
        if metadata_name != "costprobe.json" and metadata.get("run_complete") is not True:
            raise SystemExit("run metadata does not confirm successful cBot completion")
        summary_execution = execution_summary(metadata)
        if metadata_name == "ethvoltrend.json" and summary["trades"] and (
            not summary_execution or not summary_execution["first_trade"]
        ):
            raise SystemExit("ETH trade history has no first-position margin/volume metadata")
        if metadata_name == "ethvoltrend.json":
            cbot_log = find_cbot_backtesting_log(args.bot)
            if not cbot_log:
                raise SystemExit("ETH execution metadata requires the cBot Backtesting/log.txt")
            censored_signals = censored_signals_from_log(cbot_log)
            recorded_skips = int(metadata.get("skipped_below_minimum_count", 0))
            if recorded_skips != len(censored_signals):
                raise SystemExit(
                    "ETH skipped-signal count in metadata does not match cBot log: "
                    f"{recorded_skips} vs {len(censored_signals)}"
                )
            summary_execution["censored_signals"] = censored_signals
        shutil.copy2(metadata_file, os.path.join(out, metadata_name))
    else:
        metadata_name = None

    src_dir = os.path.dirname(report)
    for name in ("report.html", "parameters.cbotset", "log.txt", "events.json", "run.txt"):
        p = os.path.join(src_dir, name)
        if os.path.exists(p):
            shutil.copy2(p, os.path.join(out, name))
    if cbot_log:
        shutil.copy2(cbot_log, os.path.join(out, "cbot-log.txt"))

    parameters = None
    params_path = os.path.join(src_dir, "params.json")
    if os.path.exists(params_path):
        shutil.copy2(params_path, os.path.join(out, "params.json"))
        parameters = json.load(open(params_path, encoding="utf-8"))

    source_path = find_source(args.bot)
    if source_path:
        shutil.copy2(source_path, os.path.join(out, "source.cs"))

    write_trades(out, sorted(d["history"]["items"], key=lambda t: t["closeTime"]))
    write_monthly(out, summary["monthly"])
    write_cbotset(out, parameters, summary)

    summary["report_path"] = report
    summary["run_folder"] = os.path.basename(src_dir.rstrip("/"))
    summary["source_path"] = source_path
    summary["source_sha256"] = sha256(source_path) if source_path else None
    summary["parameters"] = parameters
    summary["frozen_at_utc"] = datetime.datetime.utcnow().isoformat() + "Z"
    if metadata_name:
        summary["run_metadata_file"] = metadata_name
    if metadata_name == "ethvoltrend.json":
        summary["execution_metadata"] = summary_execution
    with open(os.path.join(out, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    write_run_md(out, summary, report, source_path, summary["run_folder"], metadata_name)

    names = [
        "report.html", "parameters.cbotset", "log.txt", "cbot-log.txt",
        "events.json", "run.txt",
        "params.json", "source.cs", "trades.csv", "monthly.csv", "summary.json",
        "costprobe.json", "RUN.md", "video.json", "bars.csv",
    ]
    if metadata_name and metadata_name not in names:
        names.append(metadata_name)
    with open(os.path.join(out, "SHA256SUMS"), "w") as f:
        for name in names:
            p = os.path.join(out, name)
            if os.path.exists(p):
                f.write(f"{sha256(p)}  {name}\n")

    print(f"frozen -> {out}")
    print(json.dumps({
        "symbol": summary["symbol"],
        "timeframe": summary["timeframe"],
        "period": summary["period"],
        "net": summary["net"],
        "roi_pct": summary["roi_pct"],
        "trades": summary["trades"],
        "profit_factor": summary["profit_factor"],
        "max_drawdown_pct": summary["max_drawdown_pct"],
        "checks": summary["checks"],
    }, indent=2))


if __name__ == "__main__":
    main()
