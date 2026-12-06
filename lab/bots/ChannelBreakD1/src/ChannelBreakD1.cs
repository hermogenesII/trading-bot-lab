// ============================================================================
//  ChannelBreakD1.cs — Donchian channel breakout, EURUSD D1
// ----------------------------------------------------------------------------
//  Hypothesis : a 20-day breakout on EURUSD D1 keeps enough of the move to pay
//               its whipsaws after costs (0.3 pip spread, EUR30/million, swap on).
//
//  Entry  : at bar close, buy when the close is above the highest high of the
//           prior EntryPeriod bars; sell when it is below the lowest low.
//  Exit   : the close crosses back through the opposite ExitPeriod channel,
//           or the server-side 2 x ATR stop is hit.
//  Sizing : fixed-fractional, RiskPercent of equity, sized from the ATR stop.
//  Guards : one position at a time; no entry on the bar we exit; spread cap.
//
//  No martingale, no grid, no averaging down, no recovery logic.
//  Only closed bars are read (OnBarClosed), so nothing repaints.
// ============================================================================

using System;
using cAlgo.API;
using cAlgo.API.Indicators;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.None)]
    public class ChannelBreakD1 : Robot
    {
        // --------------------------------------------------------------------
        // Strategy parameters
        // --------------------------------------------------------------------

        [Parameter("Entry Channel (bars)", Group = "Strategy", DefaultValue = 20, MinValue = 5)]
        public int EntryPeriod { get; set; }

        [Parameter("Exit Channel (bars)", Group = "Strategy", DefaultValue = 10, MinValue = 2)]
        public int ExitPeriod { get; set; }

        [Parameter("ATR Period", Group = "Strategy", DefaultValue = 14, MinValue = 2)]
        public int AtrPeriod { get; set; }

        [Parameter("ATR Stop Multiplier", Group = "Strategy", DefaultValue = 2.0, MinValue = 0.1, Step = 0.1)]
        public double AtrStopMultiplier { get; set; }

        // --------------------------------------------------------------------
        // Risk parameters
        // --------------------------------------------------------------------

        [Parameter("Risk Per Trade (%)", Group = "Risk", DefaultValue = 1.0, MinValue = 0.1, MaxValue = 5.0, Step = 0.1)]
        public double RiskPercent { get; set; }

        [Parameter("Max Spread (pips)", Group = "Risk", DefaultValue = 2.0, MinValue = 0.1, Step = 0.1)]
        public double MaxSpreadPips { get; set; }

        // --------------------------------------------------------------------
        // Internals
        // --------------------------------------------------------------------

        private const string Label = "ChannelBreakD1";

        private AverageTrueRange _atr;
        private DateTime _lastClosedBar;

        protected override void OnStart()
        {
            _atr = Indicators.AverageTrueRange(AtrPeriod, MovingAverageType.Simple);
            _lastClosedBar = DateTime.MinValue;

            Print("ChannelBreakD1 started on {0} {1} | Entry {2} / Exit {3} | ATR stop {4}x | Risk {5}%",
                SymbolName, TimeFrame, EntryPeriod, ExitPeriod, AtrStopMultiplier, RiskPercent);
        }

        protected override void OnBarClosed()
        {
            // OnBarClosed fires for the bar that just closed: Bars.Last(1).
            // Guard against a duplicate callback for the same bar.
            int last = Bars.Count - 1;
            if (last < 0 || Bars.OpenTimes[last] == _lastClosedBar)
                return;

            _lastClosedBar = Bars.OpenTimes[last];

            if (Bars.Count < Math.Max(EntryPeriod, ExitPeriod) + AtrPeriod + 1)
                return;

            var position = Positions.Find(Label, SymbolName);

            if (position != null)
            {
                if (ShouldExit(position.TradeType, last))
                {
                    position.Close();
                    Print("Closed {0} | close {1:F5}", position.TradeType, Bars.ClosePrices[last]);
                }

                // Never open a new trade on the same bar we just exited.
                return;
            }

            if (Symbol.Spread > MaxSpreadPips)
                return;

            var signal = GetSignal(last);
            if (signal.HasValue)
                EnterTrade(signal.Value, last);
        }

        /// <summary>
        /// Buy when the closed bar's close clears the prior entry channel high,
        /// sell when it clears the prior entry channel low. The closed bar is
        /// excluded from the channel, so the level cannot repaint.
        /// </summary>
        private TradeType? GetSignal(int last)
        {
            double entryHigh, entryLow;
            if (!TryChannel(last, EntryPeriod, out entryHigh, out entryLow))
                return null;

            double close = Bars.ClosePrices[last];

            if (close > entryHigh)
                return TradeType.Buy;

            if (close < entryLow)
                return TradeType.Sell;

            return null;
        }

        /// <summary>
        /// Exit when the close crosses back through the opposite exit channel.
        /// </summary>
        private bool ShouldExit(TradeType tradeType, int last)
        {
            double exitHigh, exitLow;
            if (!TryChannel(last, ExitPeriod, out exitHigh, out exitLow))
                return false;

            double close = Bars.ClosePrices[last];

            if (tradeType == TradeType.Buy)
                return close < exitLow;

            return close > exitHigh;
        }

        /// <summary>
        /// Highest high / lowest low of the <paramref name="period"/> bars before
        /// the closed bar at <paramref name="last"/>.
        /// </summary>
        private bool TryChannel(int last, int period, out double high, out double low)
        {
            high = double.MinValue;
            low = double.MaxValue;

            int start = last - period;
            if (start < 0)
                return false;

            for (int i = start; i < last; i++)
            {
                if (Bars.HighPrices[i] > high)
                    high = Bars.HighPrices[i];

                if (Bars.LowPrices[i] < low)
                    low = Bars.LowPrices[i];
            }

            return true;
        }

        private void EnterTrade(TradeType tradeType, int last)
        {
            // ATR as of the closed bar, so the stop does not use future data.
            double atr = _atr.Result[last];
            if (atr <= 0)
                return;

            double stopPips = atr * AtrStopMultiplier / Symbol.PipSize;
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
                Print("{0} opened | {1} units | SL {2:F1} pips | signal close {3:F5}",
                    tradeType, volume, stopPips, Bars.ClosePrices[last]);
            else
                Print("Order failed: {0}", result.Error);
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

        protected override void OnStop()
        {
            // Positions are intentionally left open when the bot stops,
            // matching TrendRider. Close them manually if needed.
        }
    }
}
