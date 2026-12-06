#!/usr/bin/env python3
"""
Independently recompute a basket report from the frozen per-pair folders.

`tools/basket.py` writes the aggregate. This script does not trust it: it reads
each pair's `summary.json` and `trades.csv`, recomputes the core metrics, and
compares them with `basket.json`. It also verifies every frozen `SHA256SUMS`.

Usage
    /usr/bin/python3 tools/verify_basket.py --basket TrendBasketD1/repro/2015-2024-basket

Exit codes
    0  all checks pass
    2  a number disagrees, a file is missing, or a hash fails
"""

import argparse
import csv
import hashlib
import json
import os
import sys

TOL_MONEY = 0.02
TOL_RATIO = 0.02
TOL_PCT = 0.11  # recorded percentages are rounded to one decimal


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_sums(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            digest, name = line.split("  ", 1)
            rows.append((digest, name))
    return rows


def verify_sums(folder):
    path = os.path.join(folder, "SHA256SUMS")
    if not os.path.exists(path):
        return [f"missing {path}"]
    bad = []
    for digest, name in parse_sums(path):
        target = os.path.join(folder, name)
        if not os.path.exists(target):
            bad.append(f"missing {target}")
        elif sha256(target) != digest:
            bad.append(f"hash mismatch {target}")
    return bad


def load_trades(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["net"] = float(row["net"])
        row["commission"] = float(row["commission"])
        row["swap"] = float(row["swap"])
        row["close_dt"] = row["close_time"][:10]
    return rows


def close(a, b, tol):
    if a is None or b is None:
        return a is b
    return abs(float(a) - float(b)) <= tol


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--basket", required=True)
    args = ap.parse_args()

    root = os.path.abspath(os.path.expanduser(args.basket))
    basket_path = os.path.join(root, "basket.json")
    if not os.path.exists(basket_path):
        raise SystemExit(f"no basket.json in {root}")
    with open(basket_path, encoding="utf-8") as f:
        basket = json.load(f)

    spec = basket["spec"]
    spec_pairs = spec["pairs"]
    errors = []

    all_trades = []
    pair_nets = {}
    per_pair = {}

    for pair in spec_pairs:
        pair_dir = os.path.join(root, pair.lower())
        for name in ("summary.json", "trades.csv", "report.html", "SHA256SUMS"):
            if not os.path.exists(os.path.join(pair_dir, name)):
                errors.append(f"{pair}: missing {name}")
        if errors:
            continue

        with open(os.path.join(pair_dir, "summary.json"), encoding="utf-8") as f:
            summary = json.load(f)
        trades = load_trades(os.path.join(pair_dir, "trades.csv"))
        all_trades.extend(trades)
        pair_nets[pair] = sum(t["net"] for t in trades)
        per_pair[pair] = {"summary": summary, "trades": trades}
        errors.extend(verify_sums(pair_dir))

    if errors:
        for error in errors:
            print("FAIL:", error)
        return 2

    agg = basket["aggregate"]
    net = sum(t["net"] for t in all_trades)
    commissions = sum(t["commission"] for t in all_trades)
    swaps = sum(t["swap"] for t in all_trades)
    gross = net - commissions - swaps
    wins = [t for t in all_trades if t["net"] > 0]
    losses = [t for t in all_trades if t["net"] <= 0]
    gross_profit = sum(t["net"] for t in wins)
    gross_loss = abs(sum(t["net"] for t in losses))
    pf = gross_profit / gross_loss if gross_loss else None
    top3 = sum(sorted([t["net"] for t in wins], reverse=True)[:3])
    top3_share = top3 / gross_profit * 100 if gross_profit else None

    yearly = {}
    for t in all_trades:
        year = t["close_dt"][:4]
        yearly[year] = yearly.get(year, 0.0) + t["net"]
    start_year = int(spec["start"][:4])
    end_year = int(spec["end"][:4])
    for year in range(start_year, end_year + 1):
        yearly.setdefault(str(year), 0.0)
    positive_years = sum(1 for year in yearly if yearly[year] > 0)

    max_pair_share = None
    if net > 0:
        max_pair_share = max(pair_nets.values()) / net * 100

    checks = [
        ("trades", len(all_trades), agg["trades"], 0),
        ("net", net, agg["net"], TOL_MONEY),
        ("gross_before_costs", gross, agg["gross_before_costs"], TOL_MONEY),
        ("commissions", commissions, agg["commissions"], TOL_MONEY),
        ("swaps", swaps, agg["swaps"], TOL_MONEY),
        ("profit_factor", pf, agg["profit_factor"], TOL_RATIO),
        ("top3_share_pct", top3_share, agg["top3_wins_pct_of_gross_profit"], TOL_PCT),
        ("positive_years", positive_years, agg["positive_years"], 0),
        ("max_pair_share_pct", max_pair_share, agg["max_single_pair_share_pct"], TOL_PCT),
    ]

    failed = False
    print(f"basket: {root}")
    print(f"tier:   {basket['tier']}")
    for label, computed, recorded, tol in checks:
        ok = close(computed, recorded, tol)
        failed = failed or not ok
        fmt = f"{computed}" if not isinstance(computed, float) else f"{computed:.4f}"
        rec = f"{recorded}" if not isinstance(recorded, float) else f"{recorded:.4f}"
        print(f"  {'OK ' if ok else 'FAIL'} {label:22} computed {fmt:>14}  recorded {rec:>14}")

    # Per-pair rows.
    recorded_pairs = {row["pair"]: row for row in basket.get("pairs", [])}
    for pair in spec_pairs:
        row = recorded_pairs.get(pair)
        if row is None:
            errors.append(f"{pair}: missing from basket.json pairs")
            continue
        computed_net = pair_nets[pair]
        if not close(computed_net, row["net"], TOL_MONEY):
            errors.append(f"{pair}: net {computed_net} != {row['net']}")
        computed_trades = len(per_pair[pair]["trades"])
        if computed_trades != row["trades"]:
            errors.append(f"{pair}: trades {computed_trades} != {row['trades']}")

    # Basket-level hashes.
    errors.extend(verify_sums(root))

    if errors:
        failed = True
        for error in errors:
            print("FAIL:", error)
    elif failed:
        print("FAIL: aggregate numbers disagree with basket.json")
    else:
        print("PASS: basket aggregate and per-pair files verify")

    return 0 if not failed else 2


if __name__ == "__main__":
    sys.exit(main())
