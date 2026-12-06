#!/usr/bin/env python3
"""
strategy_lab.py — a small, honest backtest harness.

First experiment: time-series momentum (trend following) across a diversified
universe of daily instruments, net of trading costs.

Why this first: trend following is the most replicated edge in the literature
(positive across 67 markets since 1880). It is also the least cost-sensitive
of the candidates, because it rebalances monthly.

Data: Yahoo Finance daily adjusted closes (free). These are proxies, not the
broker's CFD prices. Good enough to screen an idea; the final numbers must be
re-run in cTrader on the broker's own data.

Run:  python3 tools/strategy_lab.py
Out:  ~/TrendRiderCaptures/research/trend_summary.csv
      ~/TrendRiderCaptures/research/trend_yearly.csv
"""

import json
import os
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

OUT_DIR = os.path.expanduser("~/TrendRiderCaptures/research")

# Yahoo proxies for the instruments a retail CFD account can usually trade.
UNIVERSE = {
    # equity indices
    "SPX": "^GSPC",
    "NDX": "^NDX",
    "DAX": "^GDAXI",
    "FTSE": "^FTSE",
    "N225": "^N225",
    # fx
    "EURUSD": "EURUSD=X",
    "USDJPY": "USDJPY=X",
    "GBPUSD": "GBPUSD=X",
    "AUDUSD": "AUDUSD=X",
    "USDCHF": "USDCHF=X",
    # metals
    "GOLD": "GC=F",
    "SILVER": "SI=F",
    # crypto
    "BTC": "BTC-USD",
    "ETH": "ETH-USD",
}

YEARS = 20
LOOKBACKS = (21, 63, 252)      # 1, 3, 12 months
TARGET_VOL = 0.10              # annualised, per position before /N
COST_BPS = 5.0                 # per unit of turnover, one way (0.05%)
MAX_LEVERAGE = 3.0             # per instrument


def fetch(symbol):
    """Daily adjusted close from Yahoo's chart endpoint."""
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        + urllib.parse.quote(symbol)
        + f"?range={YEARS}y&interval=1d&events=div%2Csplits"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    res = data["chart"]["result"][0]
    ts = res["timestamp"]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose")
    if adj is None:
        adj = res["indicators"]["quote"][0]["close"]
    s = pd.Series(adj, index=pd.to_datetime(ts, unit="s", utc=True))
    s = s.dropna()
    s.index = s.index.tz_convert(None).normalize()
    s = s[~s.index.duplicated(keep="last")]
    return s


def load_universe():
    out = {}
    for name, sym in UNIVERSE.items():
        try:
            s = fetch(sym)
            out[name] = s
            print(f"  {name:7} {sym:10} {len(s):5} bars  {s.index[0].date()} -> {s.index[-1].date()}")
        except Exception as e:
            print(f"  {name:7} {sym:10} FAILED: {type(e).__name__}: {e}")
        time.sleep(0.4)
    if not out:
        raise SystemExit("no data")

    px = pd.DataFrame(out).sort_index()
    # Align to business days; carry the last print across holidays/weekends.
    px = px.resample("B").last().ffill(limit=5)
    return px


def tsmom_positions(px):
    """Average sign of 1/3/12-month returns, scaled to a vol target."""
    rets = px.pct_change()
    votes = []
    for lb in LOOKBACKS:
        votes.append(np.sign(px / px.shift(lb) - 1.0))
    signal = sum(votes) / len(votes)              # in [-1, 1]

    vol = rets.rolling(63, min_periods=40).std() * np.sqrt(252)
    vol = vol.replace(0, np.nan)

    raw = signal * (TARGET_VOL / vol)
    raw = raw.clip(-MAX_LEVERAGE, MAX_LEVERAGE)

    # Equal risk across whatever is actually trading that day.
    active = raw.notna() & (signal != 0)
    n = active.sum(axis=1).replace(0, np.nan)
    weights = raw.div(n, axis=0)

    # Rebalance monthly: sample at month end, hold through the next month.
    w = weights.resample("ME").last()
    w = w.reindex(px.index, method="ffill")
    return w.fillna(0.0)


def run_backtest(px, weights, cost_bps):
    rets = px.pct_change().fillna(0.0)
    # Trade on the weight decided at the previous close.
    pos = weights.shift(1).fillna(0.0)
    gross = (pos * rets).sum(axis=1)
    turnover = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    costs = turnover * cost_bps / 10000.0
    net = gross - costs
    equity = (1.0 + net).cumprod()
    return net, equity, turnover, costs, pos


def metrics(net, equity, label):
    n = len(net)
    years = n / 252.0
    cagr = equity.iloc[-1] ** (1 / years) - 1 if years > 0 else np.nan
    vol = net.std() * np.sqrt(252)
    sharpe = net.mean() / net.std() * np.sqrt(252) if net.std() else np.nan
    downside = net[net < 0].std() * np.sqrt(252)
    sortino = net.mean() * 252 / downside if downside else np.nan
    dd = (equity / equity.cummax() - 1).min()
    calmar = cagr / abs(dd) if dd else np.nan
    return {
        "strategy": label,
        "years": round(years, 1),
        "cagr": cagr,
        "vol": vol,
        "sharpe": sharpe,
        "sortino": sortino,
        "max_dd": dd,
        "calmar": calmar,
        "final_x": equity.iloc[-1],
    }


def yearly(net):
    eq = (1 + net).cumprod()
    y = eq.resample("YE").last().pct_change()
    y.iloc[0] = eq.resample("YE").last().iloc[0] - 1
    y.index = y.index.year
    return y


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    print("Downloading daily data...")
    px = load_universe()

    w = tsmom_positions(px)
    net, eq, turnover, costs, pos = run_backtest(px, w, COST_BPS)

    # Benchmark: buy and hold the S&P 500, same window.
    bench = px["SPX"].pct_change().reindex(net.index).fillna(0.0)
    bench_eq = (1 + bench).cumprod()

    rows = [
        metrics(net, eq, "TSMOM portfolio (net)"),
        metrics(bench, bench_eq, "S&P 500 buy & hold"),
    ]
    df = pd.DataFrame(rows)
    print("\n=== Summary (net of costs) ===")
    print(
        df.to_string(
            index=False,
            formatters={
                "cagr": "{:+.1%}".format,
                "vol": "{:.1%}".format,
                "sharpe": "{:.2f}".format,
                "sortino": "{:.2f}".format,
                "max_dd": "{:.1%}".format,
                "calmar": "{:.2f}".format,
                "final_x": "{:.2f}x".format,
            },
        )
    )

    print(f"\nAvg annual turnover: {turnover.mean():.2f}x notional")
    print(f"Avg annual cost drag: {costs.mean() * 252:.2%}")

    py = pd.DataFrame({
        "TSMOM": yearly(net),
        "SPX": yearly(bench),
    })
    print("\n=== Calendar year returns ===")
    print(py.map(lambda v: f"{v:+.1%}").to_string())

    # Per-instrument standalone trend Sharpe, for seeing what carries the result.
    print("\n=== Standalone 12m trend, Sharpe by instrument ===")
    per = []
    for c in px.columns:
        sub = px[[c]]
        wn = tsmom_positions(sub)
        n2, e2, _, _, _ = run_backtest(sub, wn, COST_BPS)
        m = metrics(n2, e2, c)
        per.append((c, m["sharpe"], m["cagr"], m["max_dd"]))
    per.sort(key=lambda x: -(x[1] if np.isfinite(x[1]) else -9))
    for c, sh, cg, dd in per:
        print(f"  {c:7} sharpe {sh:5.2f}  cagr {cg:+6.1%}  maxdd {dd:6.1%}")

    df.to_csv(os.path.join(OUT_DIR, "trend_summary.csv"), index=False)
    py.to_csv(os.path.join(OUT_DIR, "trend_yearly.csv"))
    print(f"\nSaved -> {OUT_DIR}")


if __name__ == "__main__":
    main()
