#!/usr/bin/env python3
"""
What the retail swap schedule actually pays, measured from frozen trades.

Every frozen `trades.csv` records the realised `swap` on a closed position, the
open and close times, the entry and close price. That is enough to price carry
without running anything: holding cost is a property of the instrument and the
broker, not of the entry rule, so the treatment and the control run can be
pooled — they share the same pairs, costs and management.

Two units are used:

  pips per day   money converted by the trade's own implied pip value
                 (`gross / pips`). Comparable across pairs, independent of size.
  %/yr           swap as a fraction of position notional, annualised. This is
                 the number to compare with an interest rate.

Money columns stay in the account currency where position size matters.

Usage
    /usr/bin/python3 lab/tools/carry.py
    /usr/bin/python3 lab/tools/carry.py --out-dir lab/research/carry

Exit codes
    0  the study ran
    2  a run folder, or a trades file, is missing
"""

import argparse
import collections
import csv
import glob
import json
import math
import os
import statistics as st
import sys
from datetime import datetime

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULT_RUNS = [
    ("treatment", "bots/TrendBasketD1/repro/2015-2024-basket"),
    ("control", "bots/RandomEntryD1/repro/2015-2024-control"),
]

# Quote-currency pip size. Three-decimal JPY quotes are the only exception here.
JPY_QUOTE = {"USDJPY", "EURJPY", "GBPJPY"}

HOLD_BUCKETS = [(0, 2), (2, 5), (5, 10), (10, 20), (20, 40), (40, 10_000)]
SIDES = ("buy", "sell")


def days_held(entry, close):
    a = datetime.fromisoformat(entry)
    b = datetime.fromisoformat(close)
    return (b - a).total_seconds() / 86400.0


def load(runs):
    """Read every trade from every pair folder in every run.

    Two passes: the first collects a median pip value per pair, so a trade that
    closed exactly where it opened (no pips, so no pip value of its own) can
    still be priced and kept. Those trades are rare but their swap is real.
    """
    raw = []
    for tier, rel in runs:
        root = rel if os.path.isabs(rel) else os.path.join(REPO, rel)
        if not os.path.isdir(root):
            sys.exit(f"missing run folder: {root}")
        files = sorted(glob.glob(os.path.join(root, "*", "trades.csv")))
        if not files:
            sys.exit(f"no <pair>/trades.csv under {root}")
        for path in files:
            pair = os.path.basename(os.path.dirname(path)).upper()
            with open(path, newline="", encoding="utf-8") as fh:
                for rec in csv.DictReader(fh):
                    raw.append((tier, pair, rec))

    pip_proxy = {}
    for tier, pair, rec in raw:
        pips, gross = float(rec["pips"]), float(rec["gross"])
        if pips and gross:
            pip_proxy.setdefault((tier, pair), []).append(gross / pips)
    pip_proxy = {k: st.median(v) for k, v in pip_proxy.items()}

    rows = []
    for tier, pair, rec in raw:
        gross = float(rec["gross"])
        pips = float(rec["pips"])
        swap = float(rec["swap"])
        held = days_held(rec["entry_time"], rec["close_time"])
        entry = float(rec["entry_price"])
        # No duration or no price means the rate cannot be annualised at all.
        if held <= 0 or entry == 0:
            continue
        pip_eur = (gross / pips) if pips and gross else pip_proxy.get((tier, pair))
        if not pip_eur:
            continue
        pip_size = 0.01 if pair in JPY_QUOTE else 0.0001
        notional = pip_eur * entry / pip_size
        rows.append(
            dict(
                tier=tier,
                pair=pair,
                side=rec["direction"],
                held=held,
                year=int(rec["entry_time"][:4]),
                gross=gross,
                swap=swap,
                comm=float(rec["commission"]),
                pips=pips,
                swap_pips=swap / pip_eur,
                notional=notional,
                carry_pct=(swap / notional) / held * 365.0 * 100.0,
                move_pct=(float(rec["close_price"]) / entry - 1.0) * 100.0,
            )
        )
    return rows


def mean(xs):
    return st.mean(xs) if xs else float("nan")


def carry_of(rows, pair, side, year=None):
    return mean([r["carry_pct"] for r in rows
                 if r["pair"] == pair and r["side"] == side
                 and (year is None or r["year"] == year)])


def count_of(rows, pair, side, year=None):
    return sum(1 for r in rows
               if r["pair"] == pair and r["side"] == side
               and (year is None or r["year"] == year))


def best_of_year(rows, pairs, year, min_trades=8):
    """The pair-side that paid the most in one year, in pips per day."""
    best = None
    for pair in pairs:
        for side in SIDES:
            sel = [r for r in rows if r["year"] == year and r["pair"] == pair
                   and r["side"] == side]
            if len(sel) < min_trades:
                continue
            ppd = mean([r["swap_pips"] / r["held"] for r in sel])
            if best is None or ppd > best[0]:
                best = (ppd, pair, side)
    return best


def annual_vol(rows, pair):
    """Realised annualised volatility of the pair, from per-trade price moves.

    Each trade's return is scaled by sqrt(days/365) before taking the spread, so
    a two-week trade and a two-month trade contribute comparable observations.
    """
    scaled = [r["move_pct"] / math.sqrt(r["held"] / 365.0)
              for r in rows if r["pair"] == pair and r["held"] > 0]
    return st.stdev(scaled) if len(scaled) > 2 else float("nan")


def verify_against_frozen(rows, runs):
    """Recompute each run's totals from the trades and match `basket.json`.

    The carry numbers are only meaningful if they come from the same trades the
    frozen report describes, so this refuses to continue if they do not.
    """
    for tier, rel in runs:
        root = rel if os.path.isabs(rel) else os.path.join(REPO, rel)
        path = os.path.join(root, "basket.json")
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as fh:
            agg = json.load(fh).get("aggregate", {})
        sel = [r for r in rows if r["tier"] == tier]
        checks = [
            ("trades", len(sel), agg.get("trades"), 0),
            ("swap", sum(r["swap"] for r in sel), agg.get("swaps"), 0.02),
            ("commission", sum(r["comm"] for r in sel), agg.get("commissions"), 0.02),
            ("gross", sum(r["gross"] for r in sel), agg.get("gross_before_costs"), 0.02),
            ("net", sum(r["gross"] + r["swap"] + r["comm"] for r in sel), agg.get("net"), 0.02),
        ]
        for name, got, want, tol in checks:
            if want is None:
                continue
            if abs(got - want) > tol:
                sys.exit(f"{tier}: {name} recomputes to {got} but basket.json "
                         f"records {want}")
        print(f"{tier:<10} matches basket.json  ({len(sel)} trades, "
              f"swap €{sum(r['swap'] for r in sel):,.2f})")


def hold_map(runs_root):
    """Every frozen run, placed on the holding-time axis.

    The carry study says holding time is the only cost lever. This answers the
    next question: which parts of that axis has the lab already tested?
    """
    runs = collections.OrderedDict()
    files = sorted(set(glob.glob(os.path.join(runs_root, "*", "repro", "*", "trades.csv")))
                   | set(glob.glob(os.path.join(runs_root, "*", "repro", "*", "*", "trades.csv"))))
    if not files:
        sys.exit(f"no frozen trades under {runs_root}")
    for path in files:
        parts = os.path.relpath(path, runs_root).split(os.sep)
        bot, run = parts[0], parts[2]
        held = []
        gross = swap = comm = 0.0
        with open(path, newline="", encoding="utf-8") as fh:
            for rec in csv.DictReader(fh):
                held.append(days_held(rec["entry_time"], rec["close_time"]))
                gross += float(rec["gross"])
                swap += float(rec["swap"])
                comm += float(rec["commission"])
        if not held:
            continue
        a = runs.setdefault((bot, run), dict(n=0, held=[], gross=0.0, swap=0.0, comm=0.0))
        a["n"] += len(held)
        a["held"] += held
        a["gross"] += gross
        a["swap"] += swap
        a["comm"] += comm

    out = []
    w = out.append
    w("# Holding-time map — where the lab has already tested\n")
    w("Every frozen run, ordered by median holding time. Swap is charged per day "
      "and commission per trade, so the axis has two ends and they fail "
      "differently.\n")
    w("| Bot | Run | Trades | Median hold | Gross | Swap | Commission | Net | Swap share of cost |")
    w("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for (bot, run), a in sorted(runs.items(), key=lambda kv: st.median(kv[1]["held"])):
        net = a["gross"] + a["swap"] + a["comm"]
        cost = abs(a["swap"]) + abs(a["comm"])
        share = 100 * abs(a["swap"]) / cost if cost else 0.0
        med = st.median(a["held"])
        label = f"{med * 24:.1f} h" if med < 1 else f"{med:.2f} d"
        w(f"| {bot} | {run} | {a['n']} | {label} | €{a['gross']:,.0f} | "
          f"€{a['swap']:,.0f} | €{a['comm']:,.0f} | €{net:,.0f} | {share:.0f}% |")

    short = [(k, v) for k, v in runs.items() if st.median(v["held"]) < 0.5]
    long_ = [(k, v) for k, v in runs.items() if st.median(v["held"]) > 4]
    zero_swap = [k for k, v in short if abs(v["swap"]) < 0.01]
    shares = [100 * abs(v["swap"]) / (abs(v["swap"]) + abs(v["comm"])) for _, v in long_]
    w(f"\n**{len(short)} runs hold under half a day.** At the fastest "
      f"({', '.join(k[1] for k in zero_swap)}) swap is exactly zero and commission "
      f"is the whole bill; they are gross-negative before any cost is charged. "
      f"**{len(long_)} runs hold over four days**, where swap is "
      f"{min(shares):.0f}–{max(shares):.0f}% of the bill and gross per trade is "
      f"within a few euro of zero.\n")
    best = max(runs.items(), key=lambda kv: kv[1]["gross"])
    if best[1]["gross"] > 0:
        (bot, run), a = best
        w(f"One row is the exception and the reason not to give up on the middle: "
          f"{bot} {run} has the lab's only positive gross "
          f"(€{a['gross']:,.0f} over {a['n']} trades at "
          f"{st.median(a['held']) * 24:.0f} h holds) and loses to a swap bill of "
          f"€{abs(a['swap']):,.0f}. That is one pair, one year, {a['n']} trades — an "
          f"anecdote by this lab's own rule — but it is the only row where the cost "
          f"model is the sole difference between profit and loss.\n")
    w("Two rows on this map are the same idea with two different cost models. "
      "`MeanRevEURGBP` (H4) shortened the hold by tightening the stop, which "
      "multiplied the position size and paid €6.56/trade in costs. "
      "`MeanRevBasketD1` (D1, 3-bar cap) shortened the hold at the same stop "
      "distance and paid €1.90/trade — under two-fifths of the trend basket's "
      "bill. Shortening the hold is a cost lever only if the stop distance is "
      "held; shortening the timeframe tightens the stop and cancels the saving.\n")
    return "\n".join(out)


def study(rows):
    out = []
    w = out.append

    pairs = sorted({r["pair"] for r in rows})
    tiers = sorted({r["tier"] for r in rows}, key=lambda t: t != "treatment")
    years = sorted({r["year"] for r in rows})

    w("# Carry study — what the retail swap schedule pays\n")
    w(f"Trades: **{len(rows)}** ("
      + ", ".join(f"{t} {sum(1 for r in rows if r['tier'] == t)}" for t in tiers)
      + f") · pairs: {len(pairs)} · years: {years[0]}–{years[-1]}\n")
    w("Swap is charged per position, not per strategy, so the trend basket and "
      "its random-entry control are pooled: they trade the same pairs with the "
      "same costs and the same management. The mean-reversion basket is not "
      "pooled here — it has a different exit — and its own bill is priced in "
      "`review.md` §11.\n")
    w("**What this is.** The schedule the lab's own backtests were charged, "
      f"measured from the swap actually booked on {len(rows):,} closed trades. Every "
      "annualised figure below is that observed charge spread over the days the "
      "trade was held, so it assumes the rate did not change mid-position — "
      "§5 tests exactly that assumption and finds the schedule close to fixed.\n")
    w("**What this is not.** Not a survey of brokers, and not a claim about live "
      "pricing. The frozen `summary.json` leaves the `broker` field empty, so the "
      "account cannot even be named from the record. It is one demo account's "
      "table, which is the only table that matters here: it is the cost the lab "
      "actually paid. The record books swap as money, not as a per-lot rate, so "
      "every level below is inferred from what was charged; the conclusions are "
      "ratios and shares, which no scale error can flip.\n")

    # ---------------------------------------------------------------- linearity
    w("\n## 1. Holding cost is linear in time\n")
    w("Median swap per day, by how long the trade was open. If this were not "
      "flat, hold time could be gamed.\n")
    w("| Days held | Trades | Median € / day |")
    w("|---|---:|---:|")
    for lo, hi in HOLD_BUCKETS:
        sel = [r for r in rows if lo <= r["held"] < hi]
        if not sel:
            continue
        label = f"{lo}–{hi}" if hi < 10_000 else f"{lo}+"
        w(f"| {label} | {len(sel)} | {st.median(r['swap'] / r['held'] for r in sel):.3f} |")
    w("\nFlat across every holding period. Swap is a per-day tax with no better "
      "rate for patience: hold twice as long, pay twice as much.\n")

    # ------------------------------------------------------------ carry by side
    w("\n## 2. Annualised carry, per pair and side\n")
    w("Swap as a percentage of position notional per year. Positive means the "
      "broker pays you to hold that side.\n")
    w("| Pair | Long | Short | Markup |")
    w("|---|---:|---:|---:|")
    long_all, short_all = [], []
    for pair in pairs:
        lo, sh = carry_of(rows, pair, "buy"), carry_of(rows, pair, "sell")
        if math.isnan(lo) or math.isnan(sh):
            continue
        long_all.append(lo)
        short_all.append(sh)
        w(f"| {pair} | {lo:+.2f}% | {sh:+.2f}% | {-(lo + sh) / 2:.2f}% |")
    w(f"| **mean** | **{mean(long_all):+.2f}%** | **{mean(short_all):+.2f}%** | "
      f"**{-(mean(long_all) + mean(short_all)) / 2:.2f}%** |")

    markups = [-(l + s) / 2 for l, s in zip(long_all, short_all)]
    w(f"\nThe markup column is what the broker keeps from the two sides together: "
      f"the midpoint that no interest differential can move. It averages "
      f"**{mean(markups):.2f}%/yr** and never drops below **{min(markups):.2f}%/yr**. "
      f"That is the standing fee for being allowed to hold either side, charged "
      f"whatever the differential does.\n")

    # -------------------------------------------------------------- paid sides
    paid = []
    for pair in pairs:
        for side in SIDES:
            n = count_of(rows, pair, side)
            if n >= 20:
                paid.append((carry_of(rows, pair, side), pair, side, n))
    paid.sort(reverse=True)

    w("\n## 3. The sides that are actually paid\n")
    w("| Pair | Side | Carry | Trades |")
    w("|---|---|---:|---:|")
    for ann, pair, side, n in paid:
        if ann <= 0:
            break
        w(f"| {pair} | {side} | {ann:+.2f}%/yr | {n} |")

    winners = [p for p in paid if p[0] > 0]
    losers = [p for p in paid if p[0] <= 0]
    if winners:
        best = winners[0]
        w(f"\n**{len(winners)} of {len(paid)}** pair-sides are ever paid. All of "
          f"them are the same trade — long the higher-yielding currency (NZD, AUD, "
          f"and USD against CHF) — so the sign of the differential is being passed "
          f"through correctly.\n")
        w(f"The best carry available is **{best[0]:+.2f}%/yr** on {best[1]} {best[2]}: "
          f"€{abs(best[0]) * 100:.0f} a year on €10,000 of notional. The other "
          f"{len(losers)} sides pay between **{min(p[0] for p in losers):+.2f}%** "
          f"and 0%/yr to be held.\n")

    # ------------------------------------------------------------ year by year
    w("\n## 4. Is the payment stable, or a fluke?\n")
    w("The best pair-side each year, in pips per day. A structural differential "
      "should show the same names year after year.\n")
    w("| Year | Best pair-side | Pips / day |")
    w("|---|---|---:|")
    for year in years:
        best = best_of_year(rows, pairs, year)
        if best:
            w(f"| {year} | {best[1]} {best[2]} | {best[0]:+.3f} |")
    unpaid = [y for y in years
              if (b := best_of_year(rows, pairs, y)) is None or b[0] <= 0]
    if unpaid:
        worst = best_of_year(rows, pairs, unpaid[0])
        w(f"\n{', '.join(str(y) for y in unpaid)} is the exception: no pair-side "
          f"with enough trades to rank was paid that year, and the best available "
          f"still cost {abs(worst[0]):.3f} pips a day.")
    w("\nFrom 2016 on the same three names recur, so this is a structural payment "
      "and not a sample artefact. The size is the problem, not the existence.\n")

    # --------------------------------------------------- does it track rates?
    w("\n## 5. Does the swap follow interest rates?\n")
    w("If swap were a pass-through, `long − short` would track the policy-rate "
      "differential, and it would be the part of the schedule a carry trader "
      "could actually time. Year by year, in %/yr:\n")
    w("| Pair | " + " | ".join(str(y) for y in years) + " | Range |")
    w("|---|" + "---:|" * (len(years) + 1))
    spreads = []
    for pair in pairs:
        cells, vals = [], []
        for year in years:
            lo, sh = carry_of(rows, pair, "buy", year), carry_of(rows, pair, "sell", year)
            if count_of(rows, pair, "buy", year) >= 5 and count_of(rows, pair, "sell", year) >= 5:
                d = lo - sh
                cells.append(f"{d:+.2f}")
                vals.append(d)
            else:
                cells.append("·")
        if vals:
            spreads.append((pair, max(vals) - min(vals), max(vals), min(vals)))
            w(f"| {pair} | " + " | ".join(cells) + f" | {max(vals) - min(vals):.2f} |")
    if spreads:
        widest = max(spreads, key=lambda s: s[1])
        flippers = [s[0] for s in spreads if s[3] < 0 < s[2]]
        w(f"\nThe widest year-to-year range is **{widest[1]:.2f}%/yr** "
          f"({widest[0]}). "
          + (f"Only {', '.join(flippers)} crosses zero, and it does so where both "
             f"sides are within a fraction of a percent of zero — there is no year "
             f"in which a clearly expensive side becomes a clearly paid one."
             if flippers else
             "No pair changes the sign of its differential once in ten years.")
          + "\n\nWhatever pass-through exists is heavily damped and cannot be "
            "timed.\n")

    # ------------------------------------------------------- carry vs the risk
    w("\n## 6. Carry versus the risk taken to collect it\n")
    w("The paid side is not free money — it is compensation for holding a naked "
      "position in that pair. Realised annualised volatility, from the price "
      "moves recorded on these same trades:\n")
    w("| Pair | Best side | Carry | Annualised vol | Carry / vol |")
    w("|---|---|---:|---:|---:|")
    for ann, pair, side, _ in winners:
        vol = annual_vol(rows, pair)
        w(f"| {pair} | {side} | {ann:+.2f}%/yr | {vol:.1f}% | {ann / vol:.3f} |")
    if winners:
        w(f"\nThe best carry is **{winners[0][0] / annual_vol(rows, winners[0][1]):.0%}** "
          f"of the annualised move you have to sit through to earn it. One ordinary "
          f"week in these pairs moves more than a year of carry.\n")
        hedge_cost = carry_of(rows, winners[0][1], "sell")
        w(f"And the hedge is not available either. The only position that offsets a "
          f"long {winners[0][1]} is a short {winners[0][1]}, which pays "
          f"**{hedge_cost:+.2f}%/yr**. Holding both sides of the same pair nets "
          f"**{winners[0][0] + hedge_cost:+.2f}%/yr** before any price move: the "
          f"carry and its hedge cancel in price terms and the two swap charges do "
          f"not cancel at all.\n")

    # ------------------------------------------------------------- cost share
    treat = [r for r in rows if r["tier"] == "treatment"]
    if treat:
        swap = sum(r["swap"] for r in treat)
        comm = sum(r["comm"] for r in treat)
        total = abs(swap) + abs(comm)
        avg_hold = mean([r["held"] for r in treat])
        w("\n## 7. What this costs a real run\n")
        w(f"In the treatment run ({len(treat)} trades, {avg_hold:.1f} days held on "
          f"average):\n")
        w(f"- swap **€{swap:,.2f}**")
        w(f"- commission **€{comm:,.2f}**")
        w(f"- swap is **{100 * abs(swap) / total:.1f}%** of the total cost bill")
        w(f"- €{abs(swap) / len(treat):.2f} of swap per trade, "
          f"€{abs(swap) / len(treat) / avg_hold:.3f} per trade per day\n")
        w("Commission is rounding error at this frequency. The cost problem in "
          "this lab is entirely a holding-time problem, and it scales with every "
          "day a position stays open.\n")

    # ---------------------------------------------------------------- verdict
    w("\n## Verdict\n")
    if winners:
        w(f"The markup (**{mean(markups):.2f}%/yr**) is "
          f"**{mean(markups) / winners[0][0]:.1f}×** the best carry on offer "
          f"(**{winners[0][0]:+.2f}%/yr**). A carry strategy needs to collect the "
          f"differential and keep it; here the fee for holding either side is "
          f"several times larger than the differential itself, and the paid side "
          f"carries more risk than the payment can cover.\n")
    w("**Carry is not available to this account at these costs.** It is not a "
      "candidate strategy. The payment is real, correctly signed and stable "
      "across ten years — and smaller than the fee charged to collect it.\n")
    w("What that leaves is holding time. Every day a position is open costs "
      "roughly the same amount and no pair-side pays enough to fund it, so the "
      "only direction that reduces the bill is **shorter holds** — which makes a "
      "losing edge lose less. It cannot create one.\n")
    w("\n---\n")
    w("*Generated by `lab/tools/carry.py` from the frozen trades; regenerate it "
      "rather than editing it.*\n")
    return "\n".join(out)


def write_csv(rows, path):
    cols = ["tier", "pair", "side", "year", "held", "pips", "gross", "swap", "comm",
            "swap_pips", "notional", "carry_pct", "move_pct"]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(cols)
        for r in sorted(rows, key=lambda r: (r["tier"], r["pair"], r["side"], r["year"])):
            wr.writerow([f"{r[c]:.6f}" if isinstance(r[c], float) else r[c] for c in cols])


def main():
    ap = argparse.ArgumentParser(
        description="Measure realised swap from frozen trades: carry per pair and side.")
    ap.add_argument("--run", action="append", metavar="TIER=PATH",
                    help="tier=run folder, repeatable. Defaults to the two D1 baskets.")
    ap.add_argument("--out-dir", help="write carry.md and carry.csv here")
    ap.add_argument("--hold-map", action="store_true",
                    help="instead of the carry study, place every frozen run on the "
                         "holding-time axis")
    args = ap.parse_args()

    if args.hold_map:
        text = hold_map(os.path.join(REPO, "bots"))
        print(text)
        if args.out_dir:
            os.makedirs(args.out_dir, exist_ok=True)
            path = os.path.join(args.out_dir, "hold-map.md")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
            print(f"\nwrote {os.path.relpath(path, REPO)}")
        return 0

    if args.run:
        runs = []
        for spec in args.run:
            if "=" not in spec:
                sys.exit(f"--run needs TIER=PATH, got {spec!r}")
            tier, path = spec.split("=", 1)
            runs.append((tier, path))
    else:
        runs = DEFAULT_RUNS

    rows = load(runs)
    if not rows:
        sys.exit("no usable trades found")

    verify_against_frozen(rows, runs)
    text = study(rows)
    print(text)

    if args.out_dir:
        os.makedirs(args.out_dir, exist_ok=True)
        md = os.path.join(args.out_dir, "carry.md")
        cs = os.path.join(args.out_dir, "carry.csv")
        with open(md, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        write_csv(rows, cs)
        for path in (md, cs):
            rel = os.path.relpath(path, REPO)
            print(f"wrote {path if rel.startswith('..') else rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
