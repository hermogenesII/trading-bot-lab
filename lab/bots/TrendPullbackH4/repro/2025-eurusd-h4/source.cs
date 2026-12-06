// ============================================================================
//  TrendPullbackH4.cs — EMA pullback in an EMA trend, EURUSD H4
// ----------------------------------------------------------------------------
//  Hypothesis : in an established H4 trend, a pullback into the 50-EMA gives a
//               better entry than a breakout, and the resumed move pays for its
//               whipsaws after costs (0.3 pip spread, EUR30/million, swap on).
//
//  Trend  : long only above the 200-EMA, short only below it.
//  Entry  : at bar close, buy when the bar traded through the 50-EMA and closed
//           back above it; sell when it traded through and closed back below.
//  Exit   : the close crosses the 50-EMA against the position, or the
//           server-side 2 x ATR(14) stop is hit.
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
    public class TrendPullbackH4 : Robot
    {
        // --------------------------------------------------------------------
        // Strategy parameters (fixed before the first run)
        // --------------------------------------------------------------------

        [Parameter("Fast EMA (bars)", Group = "Strategy", DefaultValue = 50, MinValue = 5)]
        public int FastEmaPeriod { get; set; }

        [Parameter("Slow EMA (bars)", Group = "Strategy", DefaultValue = 200, MinValue = 20)]
        public int SlowEmaPeriod { get; set; }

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

        private const string Label = "TrendPullbackH4";

        private ExponentialMovingAverage _fastEma;
        private ExponentialMovingAverage _slowEma;
        private AverageTrueRange _atr;
        private DateTime _lastClosedBar;

        protected override void OnStart()
        {
            _fastEma = Indicators.ExponentialMovingAverage(Bars.ClosePrices, FastEmaPeriod);
            _slowEma = Indicators.ExponentialMovingAverage(Bars.ClosePrices, SlowEmaPeriod);
            _atr = Indicators.AverageTrueRange(AtrPeriod, MovingAverageType.Simple);
            _lastClosedBar = DateTime.MinValue;

            Print("TrendPullbackH4 started on {0} {1} | Fast {2} / Slow {3} | ATR stop {4}x | Risk {5}%",
                SymbolName, TimeFrame, FastEmaPeriod, SlowEmaPeriod, AtrStopMultiplier, RiskPercent);
        }

        protected override void OnBarClosed()
        {
            // OnBarClosed fires for the bar that just closed: Bars.Last(1).
            // Guard against a duplicate callback for the same bar.
            int last = Bars.Count - 1;
            if (last < 0 || Bars.OpenTimes[last] == _lastClosedBar)
                return;

            _lastClosedBar = Bars.OpenTimes[last];

            if (Bars.Count < SlowEmaPeriod + AtrPeriod + 2)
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
        /// Long when the close is above the slow EMA and the bar dipped through
        /// the fast EMA but closed back above it. Short is the mirror. Both
        /// EMAs are read at the closed bar, so the levels cannot repaint.
        /// </summary>
        private TradeType? GetSignal(int last)
        {
            double close = Bars.ClosePrices[last];
            double low = Bars.LowPrices[last];
            double high = Bars.HighPrices[last];
            double fast = _fastEma.Result[last];
            double slow = _slowEma.Result[last];

            if (double.IsNaN(fast) || double.IsNaN(slow))
                return null;

            if (close > slow && low <= fast && close > fast)
                return TradeType.Buy;

            if (close < slow && high >= fast && close < fast)
                return TradeType.Sell;

            return null;
        }

        /// <summary>
        /// Exit when the close crosses back through the fast EMA against the
        /// position (momentum lost), or when the server-side stop is hit.
        /// </summary>
        private bool ShouldExit(TradeType tradeType, int last)
        {
            double close = Bars.ClosePrices[last];
            double fast = _fastEma.Result[last];

            if (double.IsNaN(fast))
                return false;

            if (tradeType == TradeType.Buy)
                return close < fast;

            return close > fast;
        }

        private void EnterTrade(TradeType tradeType, int last)
        {
            // ATR as of the closed bar, so the stop does not use future data.
            double atr = _atr.Result[last];
            if (atr <= 0 || double.IsNaN(atr))
                return;

            double stopPips = atr * AtrStopMultiplier / Symbol.PipSize;
            if (stopPips < 1)
                return;

            double volume = CalculateVolume(stopPips);
            if (volume <= 0)
            {
                Print("Skipping {0}: calculated volume is below the symbol minimum. " +
                      "Increase the deposit or the risk so the H4 stop fits the lot floor.",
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
            // matching the other lab bots. Close them manually if needed.
        }
    }
}
