using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using cAlgo.API;
using cAlgo.API.Indicators;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.None)]
    public class ETHVolTrendH4 : Robot
    {
        private enum EntrySignal
        {
            None,
            Buy,
            Sell,
        }

        private const string Label = "ETHVolTrendH4";
        private const string ExpectedSymbol = "ETHUSD";
        private const double RiskFraction = 0.005;
        private const double MinimumEligibleUnits = 0.02;
        private const int AtrPeriod = 14;
        private const int VolatilityLookback = 100;
        private const int BreakoutLookback = 20;
        private const int ExitLookback = 10;

        private readonly List<Dictionary<string, object>> _positionMetadata =
            new List<Dictionary<string, object>>();
        private AverageTrueRange _atr;
        private double _startingBalance;
        private double _maxMarginUsed;
        private int _skippedBelowMinimum;

        protected override void OnStart()
        {
            if (!IsBacktesting)
            {
                Print("ETHVolTrendH4 is backtest-only; no position was opened.");
                Stop();
                return;
            }

            if (!string.Equals(SymbolName, ExpectedSymbol, StringComparison.Ordinal) ||
                TimeFrame != TimeFrame.Hour4)
            {
                Print("ETHVolTrendH4 requires ETHUSD H4; received {0} {1}.", SymbolName, TimeFrame);
                Stop();
                return;
            }

            _startingBalance = Account.Balance;
            _atr = Indicators.AverageTrueRange(AtrPeriod, MovingAverageType.Simple);

            Print("ETHVolTrendH4 started | {0} {1} | balance {2:F2} {3} | symbol leverage {4} | " +
                  "risk {5:P1} | ATR {6} | expansion median {7} | breakout {8} | exit {9}",
                SymbolName, TimeFrame, Account.Balance, Account.Asset.Name, Symbol.Leverage,
                RiskFraction, AtrPeriod, VolatilityLookback, BreakoutLookback, ExitLookback);
        }

        protected override void OnBarClosed()
        {
            int last = Bars.Count - 1;
            if (last < AtrPeriod + VolatilityLookback + BreakoutLookback + 2)
                return;

            Position position = Positions.Find(Label, SymbolName);
            if (position != null)
            {
                if (ShouldExit(position, last))
                {
                    TradeResult close = ClosePosition(position);
                    if (!close.IsSuccessful)
                        Print("Close failed for position {0}: {1}", position.Id, close.Error);
                }
                return;
            }

            double currentAtr = _atr.Result[last];
            var previousAtr = new double[VolatilityLookback];
            for (int i = 0; i < VolatilityLookback; i++)
                previousAtr[i] = _atr.Result[last - VolatilityLookback + i];

            bool expanded = IsVolatilityExpanded(currentAtr, previousAtr);
            double priorHigh = HighestHigh(last, BreakoutLookback);
            double priorLow = LowestLow(last, BreakoutLookback);
            EntrySignal signal = GetEntrySignal(
                Bars.ClosePrices[last], priorHigh, priorLow, expanded);

            if (signal == EntrySignal.None)
                return;

            TradeType tradeType = signal == EntrySignal.Buy ? TradeType.Buy : TradeType.Sell;
            double stopPips = StopLossPips(currentAtr, Symbol.PipSize);
            if (stopPips <= 0)
                return;

            double riskAmount = Account.Balance * RiskFraction;
            // cTrader converts account-currency risk and stop pips to volume units.
            // Source: https://help.ctrader.com/ctrader-algo/references/MarketData/Symbols/Symbol/VolumeForFixedRisk/
            double volume = Symbol.VolumeForFixedRisk(riskAmount, stopPips, RoundingMode.Down);
            volume = Symbol.NormalizeVolumeInUnits(volume, RoundingMode.Down);
            volume = Math.Min(volume, Symbol.VolumeInUnitsMax);

            if (volume + 1e-9 < MinimumEligibleUnits)
            {
                _skippedBelowMinimum++;
                Print("Skipped {0} signal at {1:O}: risk-sized volume {2:F4} is below 0.02 ETH.",
                    tradeType, Bars.OpenTimes[last], volume);
                return;
            }

            TradeResult result = ExecuteMarketOrder(
                tradeType, SymbolName, volume, Label, stopPips, null);

            if (!result.IsSuccessful || result.Position == null)
            {
                Print("Order failed at {0:O}: {1}", Bars.OpenTimes[last], result.Error);
                return;
            }

            Position opened = result.Position;
            // Position.Margin is cTrader's used margin for this filled position.
            // Source: https://help.ctrader.com/ctrader-algo/references/Trading/Positions/Position/Margin/
            _maxMarginUsed = Math.Max(_maxMarginUsed, opened.Margin);
            _positionMetadata.Add(new Dictionary<string, object>
            {
                ["position_id"] = opened.Id,
                ["entry_time_utc"] = opened.EntryTime.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                ["side"] = opened.TradeType.ToString(),
                ["entry_price"] = opened.EntryPrice,
                ["volume_units"] = opened.VolumeInUnits,
                ["volume_lots"] = Symbol.VolumeInUnitsToQuantity(opened.VolumeInUnits),
                ["stop_loss_price"] = opened.StopLoss,
                ["stop_loss_pips"] = stopPips,
                ["margin_used_account_currency"] = opened.Margin,
                ["symbol_leverage"] = Symbol.Leverage,
                ["account_balance_at_entry"] = Account.Balance,
            });

            Print("Opened {0} | volume {1:F4} ETH | stop {2:F1} pips | margin used {3:F2} {4} | " +
                  "symbol leverage {5}", tradeType, opened.VolumeInUnits, stopPips,
                opened.Margin, Account.Asset.Name, Symbol.Leverage);
        }

        protected override void OnStop()
        {
            if (!IsBacktesting)
                return;

            foreach (Position position in Positions.FindAll(Label, SymbolName))
            {
                TradeResult result = ClosePosition(position);
                if (!result.IsSuccessful)
                    Print("End-of-test close failed for position {0}: {1}", position.Id, result.Error);
            }

            var metadata = new
            {
                schema = "ethvoltrend-margin-v1",
                run_complete = true,
                recorded_at_utc = DateTime.UtcNow.ToString("O", CultureInfo.InvariantCulture),
                symbol = SymbolName,
                timeframe = TimeFrame.ToString(),
                account_currency = Account.Asset.Name,
                starting_balance = _startingBalance,
                symbol_leverage = Symbol.Leverage,
                account_leverage = Account.PreciseLeverage,
                position_count = _positionMetadata.Count,
                skipped_below_minimum_count = _skippedBelowMinimum,
                max_single_position_margin_used = _maxMarginUsed,
                positions = _positionMetadata,
            };

            try
            {
                string path = Path.Combine(Environment.CurrentDirectory, "ETHVolTrendH4.json");
                File.WriteAllText(path, JsonSerializer.Serialize(metadata, new JsonSerializerOptions
                {
                    WriteIndented = true,
                }));
                Print("ETHVolTrendH4 run metadata written to {0}", path);
            }
            catch (Exception exception)
            {
                Print("ETHVolTrendH4 could not write required run metadata: {0}", exception.Message);
                Stop();
            }
        }

        private bool ShouldExit(Position position, int last)
        {
            double close = Bars.ClosePrices[last];
            if (position.TradeType == TradeType.Buy)
                return close <= LowestLow(last, ExitLookback);

            return close >= HighestHigh(last, ExitLookback);
        }

        private double HighestHigh(int last, int lookback)
        {
            double value = double.MinValue;
            for (int i = last - lookback; i < last; i++)
                value = Math.Max(value, Bars.HighPrices[i]);
            return value;
        }

        private double LowestLow(int last, int lookback)
        {
            double value = double.MaxValue;
            for (int i = last - lookback; i < last; i++)
                value = Math.Min(value, Bars.LowPrices[i]);
            return value;
        }

        private static bool IsVolatilityExpanded(double currentAtr, double[] previousAtr)
        {
            if (double.IsNaN(currentAtr) || double.IsInfinity(currentAtr) || currentAtr <= 0)
                return false;
            if (previousAtr == null || previousAtr.Length != VolatilityLookback)
                return false;

            foreach (double value in previousAtr)
            {
                if (double.IsNaN(value) || double.IsInfinity(value) || value <= 0)
                    return false;
            }

            var sorted = (double[])previousAtr.Clone();
            Array.Sort(sorted);
            int middle = sorted.Length / 2;
            double median = (sorted[middle - 1] + sorted[middle]) / 2.0;
            return currentAtr > median;
        }

        private static EntrySignal GetEntrySignal(
            double close,
            double priorTwentyBarHigh,
            double priorTwentyBarLow,
            bool volatilityExpanded)
        {
            if (!volatilityExpanded)
                return EntrySignal.None;
            if (close > priorTwentyBarHigh)
                return EntrySignal.Buy;
            if (close < priorTwentyBarLow)
                return EntrySignal.Sell;
            return EntrySignal.None;
        }

        private static double StopLossPips(double atr, double pipSize)
        {
            if (double.IsNaN(atr) || double.IsInfinity(atr) || atr <= 0 ||
                double.IsNaN(pipSize) || double.IsInfinity(pipSize) || pipSize <= 0)
                return 0;

            return 2.0 * atr / pipSize;
        }
    }
}
