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
        // Content parameters (cosmetic; capture only, cannot move the numbers)
        // --------------------------------------------------------------------

        [Parameter("Capture Frames (visual backtest)", Group = "Content", DefaultValue = false)]
        public bool CaptureFrames { get; set; }

        [Parameter("Capture Every N Bars", Group = "Content", DefaultValue = 2, MinValue = 1)]
        public int CaptureEveryNBars { get; set; }

        [Parameter("Capture Folder (blank = ~/TrendPullbackCaptures)", Group = "Content", DefaultValue = "")]
        public string CaptureFolder { get; set; }

        // --------------------------------------------------------------------
        // Internals
        // --------------------------------------------------------------------

        private const string Label = "TrendPullbackH4";

        private ExponentialMovingAverage _fastEma;
        private ExponentialMovingAverage _slowEma;
        private AverageTrueRange _atr;
        private DateTime _lastClosedBar;

        // --------------------------------------------------------------------
        // Content: frame capture and entry markers. Cosmetic only - nothing in
        // this block touches the order path, the sizing or the exits.
        // --------------------------------------------------------------------

        private struct PendingMarker
        {
            public bool IsBuy;
            public int Index;
            public double Price;
        }

        private string _captureDir;
        private int _frameIndex;
        private readonly System.Collections.Generic.List<PendingMarker> _pendingMarkers =
            new System.Collections.Generic.List<PendingMarker>();
        private int _markerSeq;
        private int _emaFirst = -1;
        private int _emaLast = -1;

        protected override void OnStart()
        {
            _fastEma = Indicators.ExponentialMovingAverage(Bars.ClosePrices, FastEmaPeriod);
            _slowEma = Indicators.ExponentialMovingAverage(Bars.ClosePrices, SlowEmaPeriod);
            _atr = Indicators.AverageTrueRange(AtrPeriod, MovingAverageType.Simple);
            _lastClosedBar = DateTime.MinValue;

            _captureDir = string.IsNullOrWhiteSpace(CaptureFolder)
                ? System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), "TrendPullbackCaptures")
                : CaptureFolder;

            Print("TrendPullbackH4 started on {0} {1} | Fast {2} / Slow {3} | ATR stop {4}x | Risk {5}%",
                SymbolName, TimeFrame, FastEmaPeriod, SlowEmaPeriod, AtrStopMultiplier, RiskPercent);

            if (CaptureFrames)
                Print("Frame capture ON -> {0} (every {1} bars)", _captureDir, CaptureEveryNBars);
        }

        /// <summary>
        /// Capture hook only. The strategy reads and trades in OnBarClosed; this
        /// override exists so a frame is still saved on bars where the signal
        /// handler returned early.
        /// </summary>
        protected override void OnBar()
        {
            if (!CaptureFrames || !Chart.IsVisible)
                return;

            if (Bars.Count % CaptureEveryNBars != 0)
                return;

            KeepChartScrolledToLatest();
            FlushPendingMarkers();
            DrawEmaWindow();
            CaptureFrame();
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
            {
                Print("{0} opened | {1} units | SL {2:F1} pips | signal close {3:F5}",
                    tradeType, volume, stopPips, Bars.ClosePrices[last]);
                DrawEntryMarker(tradeType);
            }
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

        // --------------------------------------------------------------------
        // Content: markers, EMA window, scroll, shot. Cosmetic only.
        // --------------------------------------------------------------------

        private void DrawEntryMarker(TradeType tradeType)
        {
            if (!Chart.IsVisible || Bars.Count == 0)
                return;

            bool isBuy = tradeType == TradeType.Buy;

            // Anchor to the bar the trade opened on, not the live edge: the
            // marker is painted at the next capture, by which time the chart
            // may have scrolled.
            int index = Bars.Count - 1;
            double y = isBuy
                ? Bars.LowPrices[index] - Symbol.PipSize * 5
                : Bars.HighPrices[index] + Symbol.PipSize * 5;

            if (CaptureFrames)
            {
                _pendingMarkers.Add(new PendingMarker { IsBuy = isBuy, Index = index, Price = y });
                return;
            }

            PaintEntryMarker(index, isBuy, y);
        }

        private void PaintEntryMarker(int index, bool isBuy, double y)
        {
            _markerSeq++;
            var icon = isBuy ? ChartIconType.UpArrow : ChartIconType.DownArrow;
            var color = isBuy ? Color.Lime : Color.Red;
            Chart.DrawIcon("entry_" + _markerSeq, icon, index, y, color);
            Chart.DrawText("entryTxt_" + _markerSeq, isBuy ? "BUY" : "SELL", index, y, Color.White);
        }

        private void FlushPendingMarkers()
        {
            if (!Chart.IsVisible || _pendingMarkers.Count == 0)
                return;

            foreach (var marker in _pendingMarkers)
                PaintEntryMarker(marker.Index, marker.IsBuy, marker.Price);

            _pendingMarkers.Clear();
        }

        /// <summary>
        /// At high visual speeds cTrader stops following the newest bar, which
        /// freezes the picture while the clock keeps running.
        /// </summary>
        private void KeepChartScrolledToLatest()
        {
            try
            {
                int visibleBars = Chart.LastVisibleBarIndex - Chart.FirstVisibleBarIndex + 1;
                if (visibleBars <= 1)
                    return;

                int firstBarIndex = Bars.Count - visibleBars;
                if (firstBarIndex < 0)
                    firstBarIndex = 0;

                if (Chart.FirstVisibleBarIndex != firstBarIndex)
                    Chart.ScrollXTo(firstBarIndex);
            }
            catch
            {
                // Chart scrolling is unavailable in some environments; ignore.
            }
        }

        private void DrawEmaWindow()
        {
            int first = Chart.FirstVisibleBarIndex;
            int last = Chart.LastVisibleBarIndex;
            if (last - first < 2)
                return;

            if (_emaFirst >= 0)
            {
                for (int i = _emaFirst; i <= _emaLast; i++)
                {
                    Chart.RemoveObject("emaF_" + i);
                    Chart.RemoveObject("emaS_" + i);
                }
            }

            for (int i = first + 1; i <= last; i++)
            {
                if (i < SlowEmaPeriod)
                    continue;

                Chart.DrawTrendLine("emaF_" + i, i - 1, _fastEma.Result[i - 1],
                    i, _fastEma.Result[i], Color.Orange, 2);
                Chart.DrawTrendLine("emaS_" + i, i - 1, _slowEma.Result[i - 1],
                    i, _slowEma.Result[i], Color.Blue, 2);
            }

            _emaFirst = first;
            _emaLast = last;
        }

        /// <summary>
        /// Saves the visible chart as a PNG. Only works in visual-mode
        /// backtesting; silently skips otherwise.
        /// </summary>
        private void CaptureFrame()
        {
            if (!Chart.IsVisible)
                return;

            byte[] png;
            try
            {
                png = Chart.TakeChartshot();
            }
            catch
            {
                return;
            }

            if (png == null)
                return;

            try
            {
                System.IO.Directory.CreateDirectory(_captureDir);
                string path = System.IO.Path.Combine(_captureDir, string.Format("frame_{0:D6}.png", _frameIndex));
                System.IO.File.WriteAllBytes(path, png);
                _frameIndex++;
            }
            catch (Exception ex)
            {
                Print("Frame capture failed: {0}", ex.Message);
            }
        }

        protected override void OnStop()
        {
            // Positions are intentionally left open when the bot stops,
            // matching the other lab bots. Close them manually if needed.
        }
    }
}
