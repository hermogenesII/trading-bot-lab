// ============================================================================
//  TrendBasketD1.cs — D1 Donchian trend following across ten FX pairs
// ----------------------------------------------------------------------------
//  Hypothesis : time-series momentum in FX. A close beyond the prior 55-day
//               range tends to continue, and a D1 move is large enough to pay
//               a low-frequency cost structure. The edge must survive across
//               ten pre-registered pairs and ten years, not one pair/year.
//
//  Entry  : at the D1 close, break of the prior 55-day high/low.
//  Stop   : initial 2.0 x ATR(20), then trailed at 2.0 x ATR(20) from the
//           highest high / lowest low since entry. Only ratchets tighter.
//  Exit   : close beyond the opposite 20-day channel, or the stop.
//  Sizing : fixed-fractional, 0.6% of equity, sized from the initial ATR stop.
//  Guards : one position per pair; no pyramiding; no entry on the exit bar;
//           spread cap. No martingale, no grid, no averaging down.
//
//  Only closed bars are read (OnBarClosed), so nothing repaints.
// ============================================================================

using System;
using cAlgo.API;
using cAlgo.API.Indicators;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.None)]
    public class TrendBasketD1 : Robot
    {
        // --------------------------------------------------------------------
        // Strategy parameters (fixed before the first run)
        // --------------------------------------------------------------------

        [Parameter("Entry Period (Donchian)", Group = "Strategy", DefaultValue = 55, MinValue = 5)]
        public int EntryPeriod { get; set; }

        [Parameter("Exit Period (opposite channel)", Group = "Strategy", DefaultValue = 20, MinValue = 2)]
        public int ExitPeriod { get; set; }

        [Parameter("ATR Period", Group = "Strategy", DefaultValue = 20, MinValue = 2)]
        public int AtrPeriod { get; set; }

        [Parameter("Initial Stop (ATR multiples)", Group = "Strategy", DefaultValue = 2.0, MinValue = 0.5, Step = 0.1)]
        public double InitialStopAtr { get; set; }

        [Parameter("Trailing Stop (ATR multiples)", Group = "Strategy", DefaultValue = 2.0, MinValue = 0.5, Step = 0.1)]
        public double TrailingStopAtr { get; set; }

        // --------------------------------------------------------------------
        // Risk parameters
        // --------------------------------------------------------------------

        [Parameter("Risk Per Trade (%)", Group = "Risk", DefaultValue = 0.6, MinValue = 0.1, MaxValue = 2.0, Step = 0.1)]
        public double RiskPercent { get; set; }

        [Parameter("Max Spread (pips)", Group = "Risk", DefaultValue = 2.0, MinValue = 0.1, Step = 0.1)]
        public double MaxSpreadPips { get; set; }

        // --------------------------------------------------------------------
        // Internals
        // --------------------------------------------------------------------

        private const string Label = "TrendBasketD1";

        private AverageTrueRange _atr;
        private DateTime _lastClosedBar;
        private double _extremeSinceEntry;
        private double _stopPrice;

        protected override void OnStart()
        {
            _atr = Indicators.AverageTrueRange(AtrPeriod, MovingAverageType.Simple);
            _lastClosedBar = DateTime.MinValue;
            _extremeSinceEntry = 0;
            _stopPrice = 0;

            Print("TrendBasketD1 started on {0} {1} | entry {2} | exit {3} | ATR {4} | stop {5}x | trail {6}x | risk {7}%",
                SymbolName, TimeFrame, EntryPeriod, ExitPeriod, AtrPeriod,
                InitialStopAtr, TrailingStopAtr, RiskPercent);
        }

        protected override void OnBarClosed()
        {
            // OnBarClosed fires for the bar that just closed: Bars.Last(1).
            // Guard against a duplicate callback for the same bar.
            int last = Bars.Count - 1;
            if (last < 0 || Bars.OpenTimes[last] == _lastClosedBar)
                return;

            _lastClosedBar = Bars.OpenTimes[last];

            if (Bars.Count < Math.Max(EntryPeriod, ExitPeriod) + AtrPeriod + 2)
                return;

            var position = Positions.Find(Label, SymbolName);

            if (position != null)
            {
                if (ShouldExit(position.TradeType, last))
                {
                    position.Close();
                    Print("Closed {0} | close {1:F5} | opposite {2}-day channel",
                        position.TradeType, Bars.ClosePrices[last], ExitPeriod);
                    _extremeSinceEntry = 0;
                    _stopPrice = 0;
                    return;
                }

                TrailStop(position, last);
                return;
            }

            // A stopped-out trade leaves no position at this bar close. Reset the
            // trail state before considering a fresh breakout.
            _extremeSinceEntry = 0;
            _stopPrice = 0;

            if (Symbol.Spread > MaxSpreadPips)
                return;

            var signal = GetSignal(last);
            if (signal.HasValue)
                EnterTrade(signal.Value, last);
        }

        /// <summary>
        /// Break of the prior EntryPeriod high/low. The signal bar itself is
        /// excluded from its own channel, so the level cannot repaint.
        /// </summary>
        private TradeType? GetSignal(int last)
        {
            double close = Bars.ClosePrices[last];
            double highest = HighestHigh(last, EntryPeriod);
            double lowest = LowestLow(last, EntryPeriod);

            if (close > highest)
                return TradeType.Buy;

            if (close < lowest)
                return TradeType.Sell;

            return null;
        }

        /// <summary>
        /// Exit when the close crosses the opposite ExitPeriod channel against
        /// the position. The server-side stop is the other exit.
        /// </summary>
        private bool ShouldExit(TradeType tradeType, int last)
        {
            double close = Bars.ClosePrices[last];

            if (tradeType == TradeType.Buy)
                return close < LowestLow(last, ExitPeriod);

            return close > HighestHigh(last, ExitPeriod);
        }

        /// <summary>
        /// Ratchet the stop toward the extreme since entry. Only a tighter stop
        /// is applied, and only at bar close, so the update cannot use future
        /// intrabar information.
        /// </summary>
        private void TrailStop(Position position, int last)
        {
            double atr = _atr.Result[last];
            if (atr <= 0 || double.IsNaN(atr))
                return;

            if (_extremeSinceEntry == 0)
                _extremeSinceEntry = position.EntryPrice;

            if (position.TradeType == TradeType.Buy)
            {
                _extremeSinceEntry = Math.Max(_extremeSinceEntry, Bars.HighPrices[last]);
                double newStop = _extremeSinceEntry - TrailingStopAtr * atr;

                // Add a small buffer so a rounding difference does not spam
                // ModifyStopLossPrice every bar.
                if (_stopPrice <= 0 || newStop > _stopPrice + Symbol.PipSize * 0.5)
                {
                    var result = position.ModifyStopLossPrice(newStop);
                    if (result.IsSuccessful)
                        _stopPrice = newStop;
                    else
                        Print("Trail failed: {0}", result.Error);
                }
            }
            else
            {
                _extremeSinceEntry = Math.Min(_extremeSinceEntry, Bars.LowPrices[last]);
                double newStop = _extremeSinceEntry + TrailingStopAtr * atr;

                if (_stopPrice <= 0 || newStop < _stopPrice - Symbol.PipSize * 0.5)
                {
                    var result = position.ModifyStopLossPrice(newStop);
                    if (result.IsSuccessful)
                        _stopPrice = newStop;
                    else
                        Print("Trail failed: {0}", result.Error);
                }
            }
        }

        private void EnterTrade(TradeType tradeType, int last)
        {
            // ATR as of the closed bar, so the stop does not use future data.
            double atr = _atr.Result[last];
            if (atr <= 0 || double.IsNaN(atr))
                return;

            double stopPips = atr * InitialStopAtr / Symbol.PipSize;
            if (stopPips < 1)
                return;

            double volume = CalculateVolume(stopPips);
            if (volume <= 0)
            {
                Print("Skipping {0}: calculated volume is below the symbol minimum. " +
                      "Increase the deposit or the risk so the D1 stop fits the lot floor.",
                    tradeType);
                return;
            }

            var result = ExecuteMarketOrder(
                tradeType,
                SymbolName,
                volume,
                Label,
                stopPips,
                (double?)null);

            if (result.IsSuccessful)
            {
                _extremeSinceEntry = result.Position.EntryPrice;
                _stopPrice = result.Position.StopLoss ?? 0;

                Print("{0} opened | {1} units | SL {2:F1} pips | entry {3:F5} | signal close {4:F5}",
                    tradeType, volume, stopPips, result.Position.EntryPrice,
                    Bars.ClosePrices[last]);
            }
            else
            {
                Print("Order failed: {0}", result.Error);
            }
        }

        /// <summary>
        /// Fixed-fractional sizing: riskAmount = equity * RiskPercent,
        /// volume = riskAmount / (stopPips * PipValue), snapped to the volume step.
        /// </summary>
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

        private double HighestHigh(int last, int period)
        {
            double highest = double.MinValue;
            for (int i = 1; i <= period; i++)
                highest = Math.Max(highest, Bars.HighPrices[last - i]);
            return highest;
        }

        private double LowestLow(int last, int period)
        {
            double lowest = double.MaxValue;
            for (int i = 1; i <= period; i++)
                lowest = Math.Min(lowest, Bars.LowPrices[last - i]);
            return lowest;
        }

        protected override void OnStop()
        {
            // Positions are intentionally left open when the bot stops,
            // matching the other lab bots. Close them manually if needed.
        }
    }
}
