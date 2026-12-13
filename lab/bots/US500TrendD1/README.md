# US500TrendD1 — pre-registration

**Status:** sizing revision submitted for reviewer re-check; do not write a cBot or run a strategy backtest before that re-check. No batch is declared.

## Fixed hypothesis and configuration

The US 500 daily trend may carry a directional move long enough to exceed the measured spread and financing costs. The exact cTrader symbol is **US 500**. This is one fixed configuration, not a parameter search.

- Bars: D1, UTC; server M1 bars aggregated by cTrader.
- In-sample signal window: 2015-01-01 through 2020-12-31, six complete UTC calendar-year clusters. Load earlier history only to warm up SMA(200); do not include pre-2015 trades in metrics. The 2025 holdout remains untouched.
- Regime: long signals only when the completed close is above SMA(200); short signals only when it is below SMA(200).
- Entry: on a completed bar, buy when the close breaks the prior 20-bar high, or sell when it breaks the prior 20-bar low, subject to the regime filter. Enter at the next available bar.
- Initial stop: 2 × ATR(20) from entry. Exit on the opposite 10-bar channel or the stop, whichever occurs first. No target, add-on, or second position.
- Sizing: every submitted order is exactly **1 index unit**. Do not calculate or round a target volume. At each signal, calculate the loss for 1 unit at the 2 × ATR(20) stop in the EUR account currency; submit exactly 1 unit only when that loss is at most 1% of current balance, otherwise skip the signal. No other volume is permitted. The 0.5% target is removed.

The skip rule is a volatility filter: signals with larger ATR-derived stops are systematically removed, including potentially strong high-range breakouts. This is a known bias in the registered hypothesis, not a neutral sizing detail. Report all raw signal counts, skipped counts, traded counts, and realized 1-unit stop-risk distribution for each year of 2015–2020. Do not describe the sample as an unconditional test of the breakout rule.

## Costs and instrument limits

The universe snapshot on 2026-12-10 measured a 0.3 index-point spread; the pre-registered backtest assumption is **0.5 index points**. The frozen CostProbe summary records fixed spread `0.5` and its `costprobe.json` records pip size `1`, so the recorded assumption is 0.5 index points. See the [universe survey](../../research/universe.md), [frozen summary](../CostProbe/repro/2024-cost-probe-us-500-h1/summary.json), and [captured symbol fields](../CostProbe/repro/2024-cost-probe-us-500-h1/costprobe.json).

The probe recorded `Symbol.Commission = 0.01` USD per million USD volume and `SwapLong = SwapShort = -1` pip with pip size 1. Its frozen summary records commission −€0.34 and swap −€4.71 for the two-day minimum-size position, with the run metadata showing USD 30 per million and `applyCommissionAutomatically = false`. Future strategy runs must keep the LabRunner USD 30/million setting, keep financing enabled, and use the costs recorded by the frozen report; the two-day realized amounts are not extrapolated as a per-trade quote.

The measured minimum and step are both 1 index unit. The survey estimates that a 1% price stop on one unit risks about €66 at €10,000, or 0.66% of balance; the actual stop-risk check is calculated separately at every signal. This fixed-unit rule is not fractional sizing. Any later balance comparison must be described as the same 1-unit rule under different capital and skip rates, not as a scaling ladder.

## Capital plan and gates

Use demo money only. No run is authorized until the reviewer re-checks this sizing revision. The eventual first run, if approved, is a single €10,000 reference run on 2015–2020 with the fixed 1-unit rule. Do not run or imply a capital ladder under this registration. Any later balance comparison needs a separate reviewed plan and must report the same-unit trade set and volatility-driven skips explicitly.

The in-sample gate requires at least 100 closed trades, positive total gross P&L, and a two-sided 97.5% confidence interval for total gross P&L whose lower bound is above zero. Compute the interval by resampling the six complete UTC calendar-year gross-P&L clusters (2015–2020) with replacement for 10,000 replicates. A negative or non-passing reference result closes this configuration; do not tune it.

After a passing in-sample result, stop and seek reviewer sign-off before the single 2025 holdout. The holdout is run once at the €1,000 decision tier only if the minimum-volume and trade-set-equivalence gates pass; otherwise leave 2025 untouched pending a reviewed decision-tier change. Holdout pass requires positive net after recorded costs, profit factor above 1.2, maximum drawdown below 15%, and no single trade or month carrying more than half of gross profit. If approved, the next confirmation is a 4–8 week demo forward period: no risk-cap breach, rule execution matches the frozen implementation, and realized costs remain within the pre-registered assumptions. Report its P&L without retuning.

Every run must freeze before another starts. Any failed gate rejects this configuration; no parameter grid or replacement rule is authorized by this registration.
