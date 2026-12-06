# Strategy notes — TrendRider

## Idea

Trend-following with volatility-scaled risk. The bot only acts when the trend structure
changes (EMA cross), and it sizes every trade from the stop distance so that a single
loss costs the same fraction of equity regardless of volatility.

## Signal

On each new bar (using the **last closed bar**, index `1`):

```
crossedUp   = fastPrev <= slowPrev && fastNow > slowNow
crossedDown = fastPrev >= slowPrev && fastNow < slowNow
```

- `fastPrev/slowPrev` = EMA values on bar `2` (the bar before last)
- `fastNow/slowNow`   = EMA values on bar `1` (last closed bar)

Using closed bars avoids intrabar repainting and look-ahead bias.

## Stops and target

```
stopDistancePrice = ATR(last closed) * AtrStopMultiplier
stopPips          = stopDistancePrice / Symbol.PipSize
takeProfitPips    = stopPips * RewardRiskRatio
```

ATR adapts the stop to current volatility: wide in fast markets, tight in quiet ones.

## Position sizing

```
riskAmount = Account.Equity * (RiskPercent / 100)
rawUnits   = riskAmount / (stopPips * Symbol.PipValue)
units      = Symbol.NormalizeVolumeInUnits(rawUnits, RoundingMode.Down)
```

`Symbol.PipValue` is the value of one pip for **one unit** of volume, so the result is in
units (cTrader's native order volume), not lots. If the result is below the symbol minimum,
the bot skips the trade instead of forcing a too-large position.

## Circuit breakers

- **Max spread:** skip entries when `Symbol.Spread > MaxSpreadPips`.
- **Daily loss:** at the start of each server day, record equity. If equity falls by
  `MaxDailyLossPercent`, close this bot's positions and stop trading until the next day.

## Why not grid / martingale

Grid and martingale produce smooth equity curves and then a single catastrophic loss.
This starter deliberately uses a bounded, per-trade risk model so that a bad streak is
survivable and measurable.

## Obvious weaknesses

- EMA crosses lag and whipsaw in ranging markets.
- Fixed R:R ignores market structure (support/resistance, sessions).
- No partial exits or trailing.
- Single symbol, single position.
- Backtest results depend heavily on spread/commission assumptions.

Treat it as a **skeleton** to extend, not a finished system.
