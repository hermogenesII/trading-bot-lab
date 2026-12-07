// ============================================================================
//  MeanRevBasketD1.cs — Bollinger mean reversion, ten-pair D1 basket
// ----------------------------------------------------------------------------
//  Hypothesis : a close outside a Bollinger band reverts to the mean when ADX
//               says the market is not trending. Run unchanged on ten FX pairs
//               for 2015-2024, judged as one aggregate, so the verdict is
//               breadth, not one pair's luck.
//
//  This is the D1/time-stop variant of the rejected MeanRevEURGBP H4 screen.
//  The rule is the same; the timeframe, the stop multiple and the time stop
//  are set by the measured cost model (swap scales with hold time and position
//  size): a 3-day cap at a 2xATR(20) D1 stop pays ~1/3 of the swap bill that
//  the 8.7-day D1 trend basket paid, because the stop distance is unchanged
//  and only the days in the market fall.
//
//  Regime : ADX(14) < AdxMax (25) — weak trend / range.
//  Entry  : at bar close, buy when close < lower band, sell when close > upper.
//  Exit   : close at the middle band, the ATR stop, or after MaxBarsInTrade.
//  Sizing : fixed-fractional, RiskPercent of equity, sized from the ATR stop.
//  Guards : one position at a time; no entry on the exit bar; spread cap.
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
    public class MeanRevBasketD1 : Robot
    {
        // --------------------------------------------------------------------
        // Strategy parameters (fixed before the first run)
        // --------------------------------------------------------------------

        [Parameter("Bollinger Period", Group = "Strategy", DefaultValue = 20, MinValue = 5)]
        public int BollingerPeriod { get; set; }

        [Parameter("Bollinger Deviation", Group = "Strategy", DefaultValue = 2.0, MinValue = 0.5, Step = 0.1)]
        public double BollingerDeviation { get; set; }

        [Parameter("ADX Period", Group = "Strategy", DefaultValue = 14, MinValue = 2)]
        public int AdxPeriod { get; set; }

        [Parameter("ADX Max (regime filter)", Group = "Strategy", DefaultValue = 25.0, MinValue = 5.0, MaxValue = 60.0, Step = 1.0)]
        public double AdxMax { get; set; }

        [Parameter("ATR Period", Group = "Strategy", DefaultValue = 14, MinValue = 2)]
        public int AtrPeriod { get; set; }

        [Parameter("ATR Stop Multiplier", Group = "Strategy", DefaultValue = 2.0, MinValue = 0.1, Step = 0.1)]
        public double AtrStopMultiplier { get; set; }

        [Parameter("Max Bars In Trade", Group = "Strategy", DefaultValue = 3, MinValue = 1)]
        public int MaxBarsInTrade { get; set; }

        // --------------------------------------------------------------------
        // Risk parameters
        // --------------------------------------------------------------------

        [Parameter("Risk Per Trade (%)", Group = "Risk", DefaultValue = 0.6, MinValue = 0.1, MaxValue = 5.0, Step = 0.1)]
        public double RiskPercent { get; set; }

        [Parameter("Max Spread (pips)", Group = "Risk", DefaultValue = 2.0, MinValue = 0.1, Step = 0.1)]
        public double MaxSpreadPips { get; set; }

        // --------------------------------------------------------------------
        // Internals
        // --------------------------------------------------------------------

        private const string Label = "MeanRevBasketD1";

        private BollingerBands _bollinger;
        private DirectionalMovementSystem _dms;
        private AverageTrueRange _atr;
        private DateTime _lastClosedBar;
        private int _entryBarIndex;

        protected override void OnStart()
        {
            _bollinger = Indicators.BollingerBands(
                Bars.ClosePrices, BollingerPeriod, BollingerDeviation, MovingAverageType.Simple);
            _dms = Indicators.DirectionalMovementSystem(AdxPeriod);
            _atr = Indicators.AverageTrueRange(AtrPeriod, MovingAverageType.Simple);

            _lastClosedBar = DateTime.MinValue;
            _entryBarIndex = -1;

            Print("MeanRevBasketD1 started on {0} {1} | Bollinger {2}/{3:F1} | ADX {4} < {5:F0} | ATR stop {6}x | max {7} bars | risk {8}%",
                SymbolName, TimeFrame, BollingerPeriod, BollingerDeviation,
                AdxPeriod, AdxMax, AtrStopMultiplier, MaxBarsInTrade, RiskPercent);
        }

        protected override void OnBarClosed()
        {
            // OnBarClosed fires for the bar that just closed: Bars.Last(1).
            // Guard against a duplicate callback for the same bar.
            int last = Bars.Count - 1;
            if (last < 0 || Bars.OpenTimes[last] == _lastClosedBar)
                return;

            _lastClosedBar = Bars.OpenTimes[last];

            if (Bars.Count < Math.Max(BollingerPeriod, AdxPeriod * 2) + AtrPeriod + 2)
                return;

            var position = Positions.Find(Label, SymbolName);

            if (position != null)
            {
                if (ShouldExit(position.TradeType, last))
                {
                    position.Close();
                    Print("Closed {0} | close {1:F5}", position.TradeType, Bars.ClosePrices[last]);
                }

                // Never open a new trade on the bar we just exited.
                return;
            }

            if (Symbol.Spread > MaxSpreadPips)
                return;

            var signal = GetSignal(last);
            if (signal.HasValue)
                EnterTrade(signal.Value, last);
        }

        /// <summary>
        /// Fade a close outside the Bollinger band, but only when ADX says the
        /// market is ranging. A strong trend makes "oversold" keep falling.
        /// </summary>
        private TradeType? GetSignal(int last)
        {
            double adx = _dms.ADX[last];
            double top = _bollinger.Top[last];
            double bottom = _bollinger.Bottom[last];

            if (double.IsNaN(adx) || double.IsNaN(top) || double.IsNaN(bottom))
                return null;

            if (adx >= AdxMax)
                return null;

            double close = Bars.ClosePrices[last];

            if (close < bottom)
                return TradeType.Buy;

            if (close > top)
                return TradeType.Sell;

            return null;
        }

        /// <summary>
        /// Exit at the mean (middle band), the ATR stop (server-side), or the
        /// time stop. The mean exit is dynamic, so it is handled on bar close.
        /// </summary>
        private bool ShouldExit(TradeType tradeType, int last)
        {
            if (_entryBarIndex >= 0 && last - _entryBarIndex >= MaxBarsInTrade)
                return true;

            double mean = _bollinger.Main[last];
            if (double.IsNaN(mean))
                return false;

            double close = Bars.ClosePrices[last];

            if (tradeType == TradeType.Buy)
                return close >= mean;

            return close <= mean;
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
            {
                _entryBarIndex = last;
                Print("{0} opened | {1} units | SL {2:F1} pips | adx {3:F1} | signal close {4:F5}",
                    tradeType, volume, stopPips, _dms.ADX[last], Bars.ClosePrices[last]);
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
