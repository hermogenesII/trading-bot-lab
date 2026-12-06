# TrendRider — cTrader cBot starter (demo-first)

A small, risk-first cBot for **cTrader Algo** (C#), built to run on a **Fusion Markets demo account**.

It is intentionally simple and honest: **trend-following**, **ATR stops**, **fixed-% risk**, **daily loss guard**. No martingale, no grid, no "guaranteed profit".

> Educational project. Not financial advice. Use a demo account only while learning.

---

## What it does

| Piece | Rule |
|---|---|
| **Entry** | Fast EMA crosses above/below Slow EMA on the **last closed bar** |
| **Stop loss** | `ATR × ATR Stop Multiplier` |
| **Take profit** | `Stop × Reward:Risk` |
| **Position size** | Risk a fixed % of equity per trade, derived from the stop distance |
| **Filters** | Max spread; one position at a time; no trading after daily loss limit |
| **Daily guard** | If equity drops by `Max Daily Loss %`, close positions and halt for the day |

Default: EMA 20/50, ATR 14, stop 1.5×ATR, R:R 2.0, risk 1%, max daily loss 3%.

---

## 1. Get a free demo account

1. Go to **Fusion Markets** → **Create an Account**.
2. In **Client Hub**, choose **Demo → New Account**.
3. Select **cTrader**, set balance, currency and leverage.
4. Check your email for the cTrader login details.
5. Install **cTrader Desktop** (Windows/Mac) or use **cTrader Web**.

> Fusion's demo is free for **30 days** and extendable once a live account is funded.
> You can also create a demo account directly inside the cross-broker cTrader app.

---

## 2. Add the bot to cTrader

1. Open cTrader and log in on the **demo server**.
2. Go to **Algo** (left panel) → **cBots** → **New**.
3. Name it **`TrendRiderBot`**, choose **C#**, create **from scratch**.
4. The editor opens a generated `.cs` file. **Select all** and replace it with the contents of
   [`lab/bots/TrendRiderBot/src/TrendRiderBot.cs`](../lab/bots/TrendRiderBot/src/TrendRiderBot.cs).
5. Click **Build** (or `Ctrl/Cmd + B`). Fix any red errors before continuing.
6. In **Backtest**, pick a symbol + timeframe and run a test (see below).
7. To go live-on-demo: add an **instance** → choose your demo account, symbol and timeframe → **Start**.

> Cloud instances run 24/7 without your PC. On demo, cTrader allows **1 cloud instance**, and it
> **auto-stops after 7 days** — restart it if needed. Local instances run only while cTrader is open.

---

## 3. Backtest settings that are not lying to you

| Setting | Suggested start |
|---|---|
| Symbol | `EURUSD` (start), then `XAUUSD` |
| Timeframe | `H1` |
| Data | 2–3 years, tick data if available |
| Initial deposit | Close to what you'd really use (e.g. $1,000–$10,000) |
| Leverage | Realistic (1:30 or 1:100), **not** 1:500 |
| Spread | Realistic: EURUSD ~0.2–0.5 pips; XAUUSD ~20–40 cents |
| Commission | Fusion Zero: **$2.25 per side per 100k notional** (~$4.50 round turn per lot) |
| Swap | On |

**Then validate:** split the history in two. Optimise on the first half, test on the second half.
If it only works on the optimised half, it is overfitted.

See [`docs/backtest-checklist.md`](docs/backtest-checklist.md) for the full checklist.

---

## 4. Run on demo

1. Open a chart for the symbol/timeframe.
2. Add the cBot instance (or **Add cBot** from the chart toolbar).
3. Confirm parameters, then **Start**.
4. Watch the **Journal/Log** for the startup line and trade messages.
5. Let it run for weeks. Judge it on drawdown and consistency, not a single good week.

---

## 5. Parameter guide

| Parameter | What it controls | Notes |
|---|---|---|
| `Fast EMA Period` | Reaction speed | Lower = more trades, more noise |
| `Slow EMA Period` | Trend definition | Higher = fewer, slower trades |
| `ATR Period` | Volatility lookback | 14 is a common default |
| `ATR Stop Multiplier` | Stop distance | Higher = fewer stop-outs, smaller size |
| `Reward : Risk` | TP vs SL | 2.0 means TP is twice the stop |
| `Risk Per Trade (%)` | Equity risk per trade | Keep 0.5–1% while learning |
| `Max Daily Loss (%)` | Daily circuit breaker | 2–3% is sensible |
| `Max Spread (pips)` | Entry filter | Avoid news spikes / bad fills |

---

## 6. Known limitations (read this)

- **Demo fills are optimistic.** Live spreads, slippage and gaps will be worse.
- **EMA crossover is a baseline, not an edge.** It will whipsaw in ranges.
- **One symbol, one position.** No portfolio logic yet.
- **No trailing stop / break-even.** Add later once the baseline is stable.
- **Backtest ≠ forward test.** Always run on demo before risking money.
- **cTrader backtests may not model every broker cost perfectly.** Verify commission and swap.

---

## 7. Next steps

- Add a **session/time filter** (e.g. London/NY only).
- Add **break-even + trailing stop** after +1R.
- Add a **max concurrent positions / correlation** guard.
- Run **walk-forward optimisation** instead of one big optimise.
- Compare against a **buy-and-hold / random-entry** baseline.

---

## Project layout

```
video/
├── README.md
├── src/
│   └── TrendRiderBot.cs
└── docs/
    ├── strategy.md
    └── backtest-checklist.md
```
