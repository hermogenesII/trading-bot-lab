#!/usr/bin/env python3
"""
experiments.py — second pass: compare several simple, pre-specified strategies
on the same daily data, all net of costs, all risk-scaled to ~10% volatility so
the comparison is fair.

Strategies:
  A  TSMOM          trend following, long/short, 1/3/12m
  B  TSMOM long     trend following, long only
  C  XSMOM          cross-sectional momentum, long top / short bottom
  D  MA200          long-only indices while above the 200-day average
  E  TOM            S&P 500 only in the turn-of-month window
  F  60/40 blend    60% S&P + 40% TSMOM

Data: Yahoo daily proxies, cached after first download.

Run: python3 tools/experiments.py
"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strategy_lab import UNIVERSE, fetch, OUT_DIR  # noqa: E402

CACHE = os.path.join(OUT_DIR, "prices.csv")
COST_BPS = 5.0
TARGET = 0.10
CAP = 3.0
LOOKBACKS = (21, 63, 252)


def load_prices():
    os.makedirs(OUT_DIR, exist_ok=True)
    if os.path.exists(CACHE):
        px = pd.read_csv(CACHE, index_col=0, parse_dates=True)
        print(f"loaded cache {px.shape}")
        return px
    import time
    out = {}
    for name, sym in UNIVERSE.items():
        try:
            out[name] = fetch(sym)
            print(f"  {name} ok")
        except Exception as e:
            print(f"  {name} failed {e}")
        time.sleep(0.4)
    px = pd.DataFrame(out).sort_index().resample("B").last().ffill(limit=5)
    px.to_csv(CACHE)
    return px


def monthly(w):
    return w.resample("ME").last().reindex(w.index, method="ffill").fillna(0.0)


def vol_scale(net, target=TARGET, window=63):
    rv = net.rolling(window, min_periods=40).std() * np.sqrt(252)
    lev = (target / rv).clip(upper=CAP).shift(1)
    return net * lev.fillna(0.0)


def backtest(px, weights, cost_bps=COST_BPS, scale=True):
    rets = px.pct_change(fill_method=None).fillna(0.0)
    pos = weights.shift(1).fillna(0.0)
    gross = (pos * rets).sum(axis=1)
    turn = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    cost = turn * cost_bps / 10000.0
    net = gross - cost
    if scale:
        lev = (TARGET / (net.rolling(63, min_periods=40).std() * np.sqrt(252))).clip(upper=CAP).shift(1).fillna(0.0)
        net = net * lev
    return net


def m(net, label):
    eq = (1 + net).cumprod()
    yrs = len(net) / 252
    vol = net.std() * np.sqrt(252)
    sh = net.mean() / net.std() * np.sqrt(252) if net.std() else np.nan
    dn = net[net < 0].std() * np.sqrt(252)
    so = net.mean() * 252 / dn if dn else np.nan
    dd = (eq / eq.cummax() - 1).min()
    cagr = eq.iloc[-1] ** (1 / yrs) - 1
    return dict(strategy=label, cagr=cagr, vol=vol, sharpe=sh, sortino=so,
                max_dd=dd, calmar=cagr / abs(dd) if dd else np.nan,
                final_x=eq.iloc[-1])


def yearly(net):
    eq = (1 + net).cumprod()
    y = eq.resample("YE").last().pct_change()
    y.iloc[0] = eq.resample("YE").last().iloc[0] - 1
    y.index = y.index.year
    return y


def tsmom(px, long_only=False):
    rets = px.pct_change(fill_method=None)
    sig = sum(np.sign(px / px.shift(lb) - 1.0) for lb in LOOKBACKS) / len(LOOKBACKS)
    if long_only:
        sig = sig.clip(lower=0)
    vol = rets.rolling(63, min_periods=40).std() * np.sqrt(252)
    raw = (sig * (TARGET / vol)).clip(-CAP, CAP)
    n = (raw.notna() & (sig != 0)).sum(axis=1).replace(0, np.nan)
    return monthly(raw.div(n, axis=0))


def xsmom(px, k=3):
    ret = px.shift(21) / px.shift(252) - 1
    w = pd.DataFrame(0.0, index=px.index, columns=px.columns)
    me = ret.resample("ME").last()
    for dt, row in me.iterrows():
        row = row.dropna()
        if len(row) < 2 * k:
            continue
        longs = row.nlargest(k).index
        shorts = row.nsmallest(k).index
        w.loc[dt, longs] = 1.0 / (2 * k)
        w.loc[dt, shorts] = -1.0 / (2 * k)
    return monthly(w)


def ma200(px):
    idx = [c for c in ("SPX", "NDX", "DAX", "FTSE", "N225") if c in px]
    sub = px[idx]
    sig = (sub > sub.rolling(200, min_periods=150).mean()).astype(float)
    vol = sub.pct_change(fill_method=None).rolling(63, min_periods=40).std() * np.sqrt(252)
    raw = (sig * (TARGET / vol)).clip(-CAP, CAP)
    n = (sig > 0).sum(axis=1).replace(0, np.nan)
    return monthly(raw.div(n, axis=0))


def tom(px):
    """Long SPX only around the turn of the month (last 3 + first 3 days)."""
    r = px["SPX"].pct_change(fill_method=None).fillna(0.0)
    df = pd.DataFrame({"r": r})
    df["ym"] = df.index.to_period("M")
    df["rank_from_end"] = df.groupby("ym").cumcount(ascending=False)
    df["rank_from_start"] = df.groupby("ym").cumcount()
    on = (df["rank_from_end"] < 3) | (df["rank_from_start"] < 3)
    net = df["r"].where(on, 0.0)
    return vol_scale(net)


def main():
    px = load_prices()
    rets = px.pct_change(fill_method=None).fillna(0.0)

    raw = {
        "A TSMOM": backtest(px, tsmom(px), scale=False),
        "B TSMOM long": backtest(px, tsmom(px, True), scale=False),
        "C XSMOM": backtest(px, xsmom(px), scale=False),
        "D MA200": backtest(px, ma200(px), scale=False),
        "E TOM": tom(px),
    }

    # Put every strategy on the same ex-ante risk footing (~10% vol).
    nets = {k: vol_scale(v) for k, v in raw.items()}
    nets["F 60/40"] = 0.6 * rets["SPX"] + 0.4 * nets["A TSMOM"]
    nets["SPX buy&hold"] = rets["SPX"]

    base = nets["SPX buy&hold"].index
    nets = {k: v.reindex(base).fillna(0.0) for k, v in nets.items()}

    rows = [m(v, k) for k, v in nets.items()]
    df = pd.DataFrame(rows).sort_values("sharpe", ascending=False)
    print("\n=== Same risk scale (~10% vol) ===")
    print(df.to_string(index=False, formatters={
        "cagr": "{:+.1%}".format, "vol": "{:.1%}".format,
        "sharpe": "{:.2f}".format, "sortino": "{:.2f}".format,
        "max_dd": "{:.1%}".format, "calmar": "{:.2f}".format,
        "final_x": "{:.2f}x".format}))

    py = pd.DataFrame({k: yearly(v) for k, v in nets.items()})
    print("\n=== Calendar years ===")
    print(py.map(lambda v: f"{v:+.0%}").to_string())

    print("\n=== 2015-2026 only (recent regime) ===")
    rows2 = [m(v.loc["2015-01-01":], k) for k, v in nets.items()]
    df2 = pd.DataFrame(rows2).sort_values("sharpe", ascending=False)
    print(df2.to_string(index=False, formatters={
        "cagr": "{:+.1%}".format, "vol": "{:.1%}".format,
        "sharpe": "{:.2f}".format, "sortino": "{:.2f}".format,
        "max_dd": "{:.1%}".format, "calmar": "{:.2f}".format,
        "final_x": "{:.2f}x".format}))


if __name__ == "__main__":
    main()
