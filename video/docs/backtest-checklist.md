# Backtest checklist — cTrader / Fusion Markets

Use this every time you change the bot. The goal is to catch overfitting and unrealistic
assumptions **before** you trust a result.

## A. Data and costs

- [ ] Symbol and timeframe match the intended live setup.
- [ ] At least 2–3 years of data (include different regimes: trend, range, crisis).
- [ ] Tick data used where possible (not just bars).
- [ ] Spread set to a realistic value (not the broker's best-case).
- [ ] Commission set to Fusion Zero: **$2.25 per side per 100k notional** (~$4.50 RT/lot).
- [ ] Swap enabled.
- [ ] Leverage realistic (1:30 / 1:100), not 1:500.
- [ ] Initial deposit close to the real intended balance.

## B. Sample split

- [ ] Optimise only on the **in-sample** period (e.g. first 60–70%).
- [ ] Freeze parameters, then test on the **out-of-sample** period.
- [ ] Optionally do **walk-forward** (rolling optimise → test windows).
- [ ] Reject if out-of-sample performance collapses.

## C. Metrics that matter

- [ ] **Max drawdown** — can you survive it emotionally and financially?
- [ ] **Profit factor** — > 1.2 is a start; be suspicious of very high values.
- [ ] **Number of trades** — too few = not statistically meaningful.
- [ ] **Average trade** — must exceed costs comfortably.
- [ ] **Equity curve shape** — steady vs one lucky spike.
- [ ] **Longest losing streak** — realistic?
- [ ] **Exposure / time in market** — is it actually trading?

## D. Robustness

- [ ] Parameters are not on a knife-edge (small changes shouldn't destroy results).
- [ ] Works on more than one symbol (e.g. EURUSD + GBPUSD, or XAUUSD).
- [ ] Works across neighbouring timeframes (H1 vs H4).
- [ ] Compare to a **random-entry** baseline with the same risk model.
- [ ] Remove the best 5 trades — does it still make sense?

## E. Forward test

- [ ] Run on a **clean demo account** for several weeks.
- [ ] Compare live-demo results to backtest expectations.
- [ ] Check journal for rejected orders, volume errors, spread skips.
- [ ] Only then consider a small live account (not required for this project).

## F. Red flags

- [ ] "1,800,000% ROI" style claims.
- [ ] Martingale/grid with no hard stop.
- [ ] No drawdown shown.
- [ ] Strategy only works on one exact parameter set.
- [ ] Results depend on perfect fills at the close price.
