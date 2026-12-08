// NR7 close breakout with fixed ATR risk and a five-bar maximum hold.
using System;
using cAlgo.API;
using cAlgo.API.Indicators;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.None)]
    public class NR7BreakoutD1 : Robot
    {
        [Parameter("NR7 Period", Group = "Strategy", DefaultValue = 7, MinValue = 7, MaxValue = 7)]
        public int Nr7Period { get; set; }

        [Parameter("ATR Period", Group = "Strategy", DefaultValue = 20, MinValue = 20, MaxValue = 20)]
        public int AtrPeriod { get; set; }

        [Parameter("Initial Stop (ATR multiples)", Group = "Strategy", DefaultValue = 2.0, MinValue = 2.0, MaxValue = 2.0)]
        public double InitialStopAtr { get; set; }

        [Parameter("Trailing Stop (ATR multiples)", Group = "Strategy", DefaultValue = 2.0, MinValue = 2.0, MaxValue = 2.0)]
        public double TrailingStopAtr { get; set; }

        [Parameter("Maximum Bars In Trade", Group = "Strategy", DefaultValue = 5, MinValue = 5, MaxValue = 5)]
        public int MaxBarsInTrade { get; set; }

        [Parameter("Risk Per Trade (%)", Group = "Risk", DefaultValue = 0.6, MinValue = 0.6, MaxValue = 0.6)]
        public double RiskPercent { get; set; }

        [Parameter("Max Spread (pips)", Group = "Risk", DefaultValue = 2.0, MinValue = 2.0, MaxValue = 2.0)]
        public double MaxSpreadPips { get; set; }

        private const string Label = "NR7BreakoutD1";
        private AverageTrueRange _atr;
        private DateTime _lastClosedBar;
        private double _extremeSinceEntry;
        private double _stopPrice;
        private int _entryBarIndex;

        protected override void OnStart()
        {
            _atr = Indicators.AverageTrueRange(AtrPeriod, MovingAverageType.Simple);
            _lastClosedBar = DateTime.MinValue;
            ResetTradeState();

            Print("NR7BreakoutD1 started on {0} {1} | NR7 {2} | ATR {3} | stops {4}x/{5}x | max {6} bars | risk {7}%",
                SymbolName, TimeFrame, Nr7Period, AtrPeriod, InitialStopAtr,
                TrailingStopAtr, MaxBarsInTrade, RiskPercent);
        }

        protected override void OnBarClosed()
        {
            int last = Bars.Count - 1;
            if (last < 0 || Bars.OpenTimes[last] == _lastClosedBar)
                return;

            _lastClosedBar = Bars.OpenTimes[last];

            if (Bars.Count < Math.Max(AtrPeriod, Nr7Period + 1) + 2)
                return;

            var position = Positions.Find(Label, SymbolName);
            if (position != null)
            {
                if (_entryBarIndex >= 0 && last - _entryBarIndex >= MaxBarsInTrade)
                {
                    position.Close();
                    ResetTradeState();
                    return;
                }

                TrailStop(position, last);
                return;
            }

            ResetTradeState();

            if (Symbol.Spread / Symbol.PipSize > MaxSpreadPips)
                return;

            int setup = last - 1;
            if (!IsNr7(setup))
                return;

            if (Bars.ClosePrices[last] > Bars.HighPrices[setup])
                EnterTrade(TradeType.Buy, last);
            else if (Bars.ClosePrices[last] < Bars.LowPrices[setup])
                EnterTrade(TradeType.Sell, last);
        }

        private bool IsNr7(int index)
        {
            if (index - Nr7Period < 0)
                return false;

            double range = TrueRange(index);
            for (int offset = 1; offset < Nr7Period; offset++)
            {
                if (range >= TrueRange(index - offset))
                    return false;
            }

            return true;
        }

        private double TrueRange(int index)
        {
            double high = Bars.HighPrices[index];
            double low = Bars.LowPrices[index];
            double previousClose = Bars.ClosePrices[index - 1];
            return Math.Max(high - low,
                Math.Max(Math.Abs(high - previousClose), Math.Abs(low - previousClose)));
        }

        private void EnterTrade(TradeType tradeType, int last)
        {
            double atr = _atr.Result[last];
            if (atr <= 0 || double.IsNaN(atr))
                return;

            double stopPips = atr * InitialStopAtr / Symbol.PipSize;
            if (stopPips < 1)
                return;

            double volume = CalculateVolume(stopPips);
            if (volume <= 0)
            {
                Print("Skipping {0}: calculated volume is below the symbol minimum.", tradeType);
                return;
            }

            var result = ExecuteMarketOrder(
                tradeType, SymbolName, volume, Label, stopPips, null);

            if (!result.IsSuccessful)
            {
                Print("Order failed: {0}", result.Error);
                return;
            }

            _entryBarIndex = last;
            _extremeSinceEntry = result.Position.EntryPrice;
            _stopPrice = result.Position.StopLoss ?? 0;
            Print("{0} opened | {1} units | SL {2:F1} pips | entry {3:F5}",
                tradeType, volume, stopPips, result.Position.EntryPrice);
        }

        private void TrailStop(Position position, int last)
        {
            double atr = _atr.Result[last];
            if (atr <= 0 || double.IsNaN(atr))
                return;

            if (position.TradeType == TradeType.Buy)
            {
                _extremeSinceEntry = Math.Max(_extremeSinceEntry, Bars.HighPrices[last]);
                double newStop = _extremeSinceEntry - TrailingStopAtr * atr;
                if (_stopPrice <= 0 || newStop > _stopPrice + Symbol.PipSize * 0.5)
                    ModifyStop(position, newStop);
            }
            else
            {
                _extremeSinceEntry = Math.Min(_extremeSinceEntry, Bars.LowPrices[last]);
                double newStop = _extremeSinceEntry + TrailingStopAtr * atr;
                if (_stopPrice <= 0 || newStop < _stopPrice - Symbol.PipSize * 0.5)
                    ModifyStop(position, newStop);
            }
        }

        private void ModifyStop(Position position, double newStop)
        {
            var result = position.ModifyStopLossPrice(newStop);
            if (result.IsSuccessful)
                _stopPrice = newStop;
            else
                Print("Trail failed: {0}", result.Error);
        }

        private double CalculateVolume(double stopPips)
        {
            double riskAmount = Account.Equity * (RiskPercent / 100.0);
            double rawUnits = riskAmount / (stopPips * Symbol.PipValue);
            double units = Symbol.NormalizeVolumeInUnits(rawUnits, RoundingMode.Down);

            if (units < Symbol.VolumeInUnitsMin)
                return 0;
            if (units > Symbol.VolumeInUnitsMax)
                units = Symbol.VolumeInUnitsMax;

            return units;
        }

        private void ResetTradeState()
        {
            _entryBarIndex = -1;
            _extremeSinceEntry = 0;
            _stopPrice = 0;
        }
    }
}
