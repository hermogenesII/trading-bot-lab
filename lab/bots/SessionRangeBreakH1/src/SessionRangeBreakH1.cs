// ============================================================================
//  SessionRangeBreakH1.cs — Asian range breakout, EURUSD H1
// ----------------------------------------------------------------------------
//  Hypothesis : the quiet Asian-session range breaks in the London/New York
//               direction, and the continuation pays for the 0.3-pip spread and
//               EUR30/million commission. The hold is intraday, so swap is small.
//
//  Range  : high/low of the H1 bars opening between RangeStartHour and
//           RangeEndHour (UTC), built from closed bars only.
//  Entry  : at a bar close inside the trading window, buy when the close is
//           above the range high, sell when it is below the range low.
//  Exit   : server-side ATR stop, optional TargetR take-profit, or a time exit
//           at ExitHour (or the first bar of the next UTC day).
//  Sizing : fixed-fractional, RiskPercent of equity, sized from the ATR stop.
//  Guards : one position at a time; at most one entry per day; spread cap.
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
    public class SessionRangeBreakH1 : Robot
    {
        // --------------------------------------------------------------------
        // Session parameters (UTC)
        // --------------------------------------------------------------------

        [Parameter("Range Start Hour (UTC)", Group = "Session", DefaultValue = 0, MinValue = 0, MaxValue = 22)]
        public int RangeStartHour { get; set; }

        [Parameter("Range End Hour (UTC)", Group = "Session", DefaultValue = 7, MinValue = 1, MaxValue = 23)]
        public int RangeEndHour { get; set; }

        [Parameter("Last Entry Hour (UTC)", Group = "Session", DefaultValue = 16, MinValue = 2, MaxValue = 23)]
        public int TradeEndHour { get; set; }

        [Parameter("Time Exit Hour (UTC)", Group = "Session", DefaultValue = 20, MinValue = 2, MaxValue = 23)]
        public int ExitHour { get; set; }

        // --------------------------------------------------------------------
        // Strategy parameters
        // --------------------------------------------------------------------

        [Parameter("ATR Period", Group = "Strategy", DefaultValue = 14, MinValue = 2)]
        public int AtrPeriod { get; set; }

        [Parameter("ATR Stop Multiplier", Group = "Strategy", DefaultValue = 1.5, MinValue = 0.1, Step = 0.1)]
        public double AtrStopMultiplier { get; set; }

        [Parameter("Target (R multiple, 0 = none)", Group = "Strategy", DefaultValue = 2.0, MinValue = 0.0, Step = 0.1)]
        public double TargetR { get; set; }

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

        private const string Label = "SessionRangeBreakH1";

        private AverageTrueRange _atr;
        private DateTime _lastClosedBar;
        private DateTime _rangeDate;
        private DateTime _entryDate;
        private double _rangeHigh;
        private double _rangeLow;
        private bool _rangeReady;
        private bool _tradedToday;

        protected override void OnStart()
        {
            if (RangeStartHour >= RangeEndHour ||
                RangeEndHour >= TradeEndHour ||
                ExitHour <= RangeEndHour)
            {
                Print("Invalid session window: need RangeStartHour < RangeEndHour < TradeEndHour and ExitHour > RangeEndHour");
                Stop();
                return;
            }

            _atr = Indicators.AverageTrueRange(AtrPeriod, MovingAverageType.Simple);
            _lastClosedBar = DateTime.MinValue;
            _rangeDate = DateTime.MinValue;
            _entryDate = DateTime.MinValue;
            _rangeHigh = double.MinValue;
            _rangeLow = double.MaxValue;
            _rangeReady = false;
            _tradedToday = false;

            Print("SessionRangeBreakH1 started on {0} {1} | Range {2}:00-{3}:00 UTC | entry until {4}:00 | exit {5}:00 | ATR {6}x | target {7}R | risk {8}%",
                SymbolName, TimeFrame, RangeStartHour, RangeEndHour, TradeEndHour,
                ExitHour, AtrStopMultiplier, TargetR, RiskPercent);
        }

        protected override void OnBarClosed()
        {
            // OnBarClosed fires for the bar that just closed: Bars.Last(1).
            // Guard against a duplicate callback for the same bar.
            int last = Bars.Count - 1;
            if (last < 0 || Bars.OpenTimes[last] == _lastClosedBar)
                return;

            _lastClosedBar = Bars.OpenTimes[last];

            if (Bars.Count < AtrPeriod + 2)
                return;

            DateTime barTime = Bars.OpenTimes[last];
            int hour = barTime.Hour;
            int closeHour = hour + 1; // market hour at this bar's close

            // A new UTC day resets the range and the one-trade-per-day guard.
            if (barTime.Date != _rangeDate)
            {
                _rangeDate = barTime.Date;
                _rangeHigh = double.MinValue;
                _rangeLow = double.MaxValue;
                _rangeReady = false;
                _tradedToday = false;
            }

            var position = Positions.Find(Label, SymbolName);

            if (position != null)
            {
                if (barTime.Date != _entryDate || closeHour >= ExitHour)
                {
                    position.Close();
                    Print("Time exit {0} | close {1:F5}", position.TradeType, Bars.ClosePrices[last]);
                }

                // Never open a new trade on the bar we just exited.
                return;
            }

            // Build the range from the closed bars inside the range window.
            if (hour < RangeEndHour)
            {
                if (hour >= RangeStartHour)
                {
                    _rangeHigh = Math.Max(_rangeHigh, Bars.HighPrices[last]);
                    _rangeLow = Math.Min(_rangeLow, Bars.LowPrices[last]);
                }

                return;
            }

            if (_rangeHigh > double.MinValue && _rangeLow < double.MaxValue)
                _rangeReady = true;

            if (!_rangeReady || _tradedToday)
                return;

            if (hour >= TradeEndHour)
                return;

            if (Symbol.Spread > MaxSpreadPips)
                return;

            double close = Bars.ClosePrices[last];

            if (close > _rangeHigh)
                TryEnter(TradeType.Buy, last, barTime);
            else if (close < _rangeLow)
                TryEnter(TradeType.Sell, last, barTime);
        }

        private void TryEnter(TradeType tradeType, int last, DateTime barTime)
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
                      "Increase the deposit or the risk so the H1 stop fits the lot floor.",
                    tradeType);
                return;
            }

            double? takeProfitPips = TargetR > 0 ? (double?)(stopPips * TargetR) : null;

            var result = ExecuteMarketOrder(
                tradeType,
                SymbolName,
                volume,
                Label,
                stopPips,
                takeProfitPips);

            if (result.IsSuccessful)
            {
                _tradedToday = true;
                _entryDate = barTime.Date;
                Print("{0} opened | {1} units | SL {2:F1} pips | TP {3} | range {4:F5}-{5:F5} | signal close {6:F5}",
                    tradeType, volume, stopPips,
                    takeProfitPips.HasValue ? takeProfitPips.Value.ToString("F1") : "none",
                    _rangeLow, _rangeHigh, Bars.ClosePrices[last]);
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

        protected override void OnStop()
        {
            // Positions are intentionally left open when the bot stops,
            // matching the other lab bots. Close them manually if needed.
        }
    }
}
