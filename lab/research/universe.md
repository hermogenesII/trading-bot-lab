# Spotware demo instrument universe and cost survey

> **Status: sizing measured; five of six symbols now have frozen two-day cost probes.**
> The symbol-universe rows below preserve the values read from account 5983868 through
> the cTrader desktop **Local MCP Server** (v2.0.0, `http://127.0.0.1:9876/mcp/`) on
> 2026-12-10 between 07:04Z and 07:23Z. The two cost columns link to frozen
> `CostProbe` `summary.json` files; XAUUSD was not in the requested probe list. The
> cBot's direct commission and swap settings are preserved in each linked run's
> `costprobe.json`.

## Account and method

- cTrader 5.9.162 · **Spotware · Demo · 5983868 · EUR · hedging · account leverage 1:100**.
- Source: Local MCP Server, tools `get_symbols`, `get_symbol_details`,
  `get_spot_prices`, `calculate_margin`, `get_trendbars`, `get_symbol_sessions`.
- `get_symbols` returned **443 instruments**. Index CFDs use human names, so the six
  requested keys resolve exactly as listed below; none of the six is missing.
- Symbol leverage below is **derived**, not read: `notional ÷ margin` at 1 lot, with
  USD quoted symbols converted at EURUSD 1.0893 (last D1 close). It is rounded and
  should be treated as implied leverage, not a broker-declared number.
- Current spread is a **single closed-hours snapshot**, not a typical spread. Indices
  were outside the cash session; BTCUSD had no quote at all. Cost-probe spread inputs
  are documented in `lab/bots/CostProbe/README.md`; future preregistrations must state
  spreads in price units and use assumptions wider than any measurable snapshot.

## The six requested symbols — measured

| Requested key | Exact cTrader name | Asset class | History start (earliest D1 bar) | Digits / pip size | Contract size (lot) | Min / max / step | Implied symbol leverage | Bid / ask at capture | Spread at capture (price units, % of price) | Probe commissions (EUR) | Probe swaps (EUR) |
|---|---|---|---|---|---|---|---:|---|---|---:|---:|
| US500 | **US 500** | Indices | 2000-12-27 | 2 / 1 | 1 index unit | 1 / 175 / 1 | ≈1:20 | 7221.2 / 7221.5 | 0.3 pts = 0.0042% | [−€0.34](../bots/CostProbe/repro/2024-cost-probe-us-500-h1/summary.json) | [−€4.71](../bots/CostProbe/repro/2024-cost-probe-us-500-h1/summary.json) |
| NAS100 | **US TECH 100** | Indices | 1999-12-28 | 2 / 1 | 1 index unit | 1 / 75 / 1 | ≈1:20 | 26612.6 / 26613.3 | 0.7 pts = 0.0026% | [−€1.22](../bots/CostProbe/repro/2024-cost-probe-us-tech-100-h1/summary.json) | [−€7.09](../bots/CostProbe/repro/2024-cost-probe-us-tech-100-h1/summary.json) |
| GER40 | **GERMANY 40** | Indices | 2000-12-27 | 2 / 1 | 1 index unit | 1 / 25 / 1 | ≈1:20 | 25929.7 / 25930.1 | 0.4 pts = 0.0015% | [−€1.22](../bots/CostProbe/repro/2024-cost-probe-germany-40-h1/summary.json) | [−€7.50](../bots/CostProbe/repro/2024-cost-probe-germany-40-h1/summary.json) |
| BTCUSD | **BTCUSD** | Cryptocurrency | 2017-12-26 | 3 / 0.1 | 1 BTC | 0.01 / 50 / 0.01 | ≈1:25 | no quote (feed off) | not measurable at capture | [−€0.06](../bots/CostProbe/repro/2024-cost-probe-btcusd-h1/summary.json) | [€0.00](../bots/CostProbe/repro/2024-cost-probe-btcusd-h1/summary.json) |
| ETHUSD | **ETHUSD** | Cryptocurrency | 2021-12-28 | 3 / 0.1 | 1 ETH | 0.01 / 50 / 0.01 | ≈1:3 *(anomalous)* | 1483.195 / 1483.805 | 0.61 = 0.041% | [€0.00](../bots/CostProbe/repro/2024-cost-probe-ethusd-h1/summary.json) | [€0.00](../bots/CostProbe/repro/2024-cost-probe-ethusd-h1/summary.json) |
| XAUUSD | **XAUUSD** | Metals | 1999-12-28 | 2 / 0.01 | **100 oz** | 1 / 10000 / 1 | ≈1:100 | 3775.66 / 3775.72 | 0.06 = 0.0016% | not probed | not probed |

Margin actually charged per **minimum volume**, from `calculate_margin`:

| Symbol | Margin at min volume | % of €10,000 equity | Notional at min volume (EUR) |
|---|---:|---:|---:|
| US 500 | €331.26 | 3.31% | €6,629 |
| US TECH 100 | €1,219.26 | 12.19% | €24,431 |
| GERMANY 40 | €1,295.12 | 12.95% | €25,930 |
| BTCUSD | €17.94 | 0.18% | €459 |
| ETHUSD | €4.56 | 0.05% | €14 |
| XAUUSD | €3,470.82 | 34.71% | €346,613 |

## Minimum-volume risk on €10,000

The €10,000 target is €50–€100 risk per position (0.5–1%). "Stop for €75" is the
widest stop, as a % of price, that a **minimum-size** position can carry inside that
band. If that number is below the noise of the family's timeframe, the symbol cannot
be traded at €10,000 at all.

| Symbol | Risk at 0.5% stop | Risk at 1% stop | Widest stop for €75 | Verdict |
|---|---:|---:|---:|---|
| US 500 | €33 | €66 | **1.13%** | **Fits.** 1 lot is the natural size; a normal index stop sits inside 0.5–1%. |
| US TECH 100 | €122 | €244 | 0.31% (≈82 pts) | **Does not fit** at min volume unless the stop is under 0.31%. Intraday only. |
| GERMANY 40 | €130 | €259 | 0.29% (≈75 pts) | **Does not fit** at min volume unless the stop is under 0.29%. Intraday only. |
| BTCUSD | €2.29 | €4.59 | 16.3% | **Fits, but too small.** Min size is 0.01 BTC; 0.02–0.03 BTC reaches the 0.5–1% band. Sizing is reachable; financing is not measured. |
| ETHUSD | €0.07 | €0.14 | 551% | **Fits, but far too small.** Min size is 0.01 ETH; 0.05–0.07 ETH reaches the band. |
| XAUUSD | €1,733 | €3,466 | **0.022% (≈$0.83)** | **Cannot be traded.** 1 lot is 100 oz; minimum notional is 34.7× the account. Skip gold at €10,000. |

Consequences for the first tranche:

- `XAUUSD` is **dropped** for the €10,000 reference rung. It is not a signal question;
  the minimum position is €346k notional and needs a sub-$1 stop to stay in the band.
- `US TECH 100` and `GERMANY 40` only fit with stops under ~0.3% of price, i.e.
  intraday mechanisms (M5–H1), not daily trend. A daily-bar family on either name is
  unwritable at min volume.
- `US 500` is the only instrument that sizes normally on a daily timeframe.
- `BTCUSD` / `ETHUSD` may only be registered above minimum volume. Their two-day
  `CostProbe` summaries record zero swaps; the symbol-level settings are in each
  frozen `costprobe.json` and should be rechecked if broker settings change.

## Cost-probe measurements and remaining gaps

The Local MCP Server's `get_symbol_details` still does not expose commission or
financing (`name`, `description`, `category`, `assetClass`, `digits`, `pipSize`,
`lotSize`, `minVolume`, `maxVolume`, `volumeStep`, `bid`, `ask` only). The cBot captured
the cTrader API settings in `costprobe.json`; the table above links each two-day
realized cost from its `summary.json`.

| Field | Status | Evidence available |
|---|---|---|
| Symbol commission field | **Captured for five symbols; XAUUSD unmeasured** | Frozen `costprobe.json` records `Symbol.Commission` and its type. |
| Commission charged in the probe | **Measured under a fixed LabRunner override** | Each probe `summary.json` records `usdPerMillionUsdVolume = 30`. The `commissions` table column is the realized amount under that shared runner assumption, not a broker-commission quote. |
| Swap / financing long and short | **Captured for five symbols; XAUUSD unmeasured** | Frozen `costprobe.json` records `SwapLong`, `SwapShort`, and calculation type. The `swaps` table column is the realized long-position amount over the two-day probe. |
| Typical spread | **Not measured** | One closed-market snapshot per row above. Typical spread must be declared as an assumption, never quoted from this table. |
| History start beyond first D1 bar | Approximate | Earliest D1 bar returned by the quote feed. M1 depth is not verified. |

For BTCUSD and ETHUSD, the cBot captured `SwapLong = 0` and `SwapShort = 0` with
`SwapCalculationType = Pips`; both two-day frozen summaries recorded `swaps = €0.00`.
These are the settings and realized charges for the sampled demo-feed run. XAUUSD was
not included in the requested five-symbol probe, so it has no measured commission or
financing value here.

## Frozen-run audit for the requested symbols

The initial survey checked 49 existing frozen `summary.json` files on 2026-12-10; none
recorded the six requested symbols. This task added frozen two-day cost probes for
`US 500`, `US TECH 100`, `GERMANY 40`, `BTCUSD` and `ETHUSD`. XAUUSD remains unprobed.
The probe spreads are price-unit assumptions recorded in `lab/bots/CostProbe/README.md`;
they do not establish typical spreads.

## Session windows (from `get_symbol_sessions`)

`US 500` reports timezone **Eastern Standard Time**, `marketIsAlwaysOpen: false`, with a
daily break; the same shape applies to the other index CFDs. Sessions are per-symbol and
must be respected by any intraday mechanism — an M15 family that trades through the CFD
maintenance break will silently skip bars.

## Research preparation state

The five requested probes are frozen. Three standalone preregistration READMEs are
written for reviewer sign-off; no batch or strategy cBot source exists. No strategy
backtest has run, and the 2025 holdout remains untouched. XAUUSD is excluded from the
€10,000 rung and its commission/financing remains an explicit pre-backtest gate.
