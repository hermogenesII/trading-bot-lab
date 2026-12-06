// ============================================================================
//  TrendRiderBot.cs  —  starter cBot for cTrader (C#)
// ----------------------------------------------------------------------------
//  Strategy : EMA crossover trend-following
//  Entries  : fast EMA crosses slow EMA on the last CLOSED bar
//  Stops    : ATR-based stop loss, take profit = stop * Reward:Risk
//  Sizing   : fixed-fractional risk (% of equity per trade)
//  Guards   : max spread filter + max daily loss (halts for the day)
//
//  CONTENT MODE
//   - Draws EMA lines, entry arrows and a small HUD on the chart.
//   - Optionally saves a PNG frame every N bars during VISUAL backtesting,
//     so you can stitch the frames into a video with no screen-recording lag.
//
//  AccessRights.FullAccess is required to write PNG files to disk.
//  Educational starter only — not financial advice.
// ============================================================================

using System;
using System.IO;
using System.Linq;
using cAlgo.API;
using cAlgo.API.Indicators;
using cAlgo.API.Internals;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.FullAccess)]
    public class TrendRiderBot : Robot
    {
        // --------------------------------------------------------------------
        // Strategy parameters
        // --------------------------------------------------------------------

        [Parameter("Fast EMA Period", Group = "Strategy", DefaultValue = 20, MinValue = 2)]
        public int FastEmaPeriod { get; set; }

        [Parameter("Slow EMA Period", Group = "Strategy", DefaultValue = 50, MinValue = 3)]
        public int SlowEmaPeriod { get; set; }

        [Parameter("ATR Period", Group = "Strategy", DefaultValue = 14, MinValue = 2)]
        public int AtrPeriod { get; set; }

        [Parameter("ATR Stop Multiplier", Group = "Strategy", DefaultValue = 1.5, MinValue = 0.1, Step = 0.1)]
        public double AtrStopMultiplier { get; set; }

        [Parameter("Reward : Risk", Group = "Strategy", DefaultValue = 2.0, MinValue = 0.5, Step = 0.1)]
        public double RewardRiskRatio { get; set; }

        // --------------------------------------------------------------------
        // Risk parameters
        // --------------------------------------------------------------------

        [Parameter("Risk Per Trade (%)", Group = "Risk", DefaultValue = 1.0, MinValue = 0.1, MaxValue = 5.0, Step = 0.1)]
        public double RiskPercent { get; set; }

        [Parameter("Max Daily Loss (%)", Group = "Risk", DefaultValue = 3.0, MinValue = 0.5, MaxValue = 20.0, Step = 0.5)]
        public double MaxDailyLossPercent { get; set; }

        [Parameter("Max Spread (pips)", Group = "Risk", DefaultValue = 2.0, MinValue = 0.1, Step = 0.1)]
        public double MaxSpreadPips { get; set; }

        // --------------------------------------------------------------------
        // Content parameters
        // --------------------------------------------------------------------

        [Parameter("Draw On Chart", Group = "Content", DefaultValue = true)]
        public bool DrawOnChart { get; set; }

        [Parameter("Capture Frames (visual backtest)", Group = "Content", DefaultValue = false)]
        public bool CaptureFrames { get; set; }

        [Parameter("Capture Every N Bars", Group = "Content", DefaultValue = 24, MinValue = 1)]
        public int CaptureEveryNBars { get; set; }

        [Parameter("Capture Folder (blank = ~/TrendRiderCaptures)", Group = "Content", DefaultValue = "")]
        public string CaptureFolder { get; set; }

        // --------------------------------------------------------------------
        // Internals
        // --------------------------------------------------------------------

        private const string Label = "TrendRider";

        private ExponentialMovingAverage _fastEma;
        private ExponentialMovingAverage _slowEma;
        private AverageTrueRange _atr;

        private DateTime _currentDay;
        private double _dayStartEquity;
        private bool _haltedToday;

        private string _captureDir;
        private int _frameIndex;
        private int _tradeCount;
        private int _emaFirst = -1;
        private int _emaLast = -1;

        private struct PendingMarker
        {
            public bool IsBuy;
            public int Index;
            public double Price;
        }

        // Entry markers are queued for the next capture but remember the bar the
        // trade actually opened on. Painting at the live edge at capture time
        // made entries drift right by up to CaptureEveryNBars candles and
        // reversed their order when several fired between captures.
        private readonly System.Collections.Generic.List<PendingMarker> _pendingMarkers =
            new System.Collections.Generic.List<PendingMarker>();
        private int _markerSeq;

        protected override void OnStart()
        {
            _fastEma = Indicators.ExponentialMovingAverage(Bars.ClosePrices, FastEmaPeriod);
            _slowEma = Indicators.ExponentialMovingAverage(Bars.ClosePrices, SlowEmaPeriod);
            // cTrader requires a smoothing type for ATR; Simple is the classic choice.
            _atr = Indicators.AverageTrueRange(AtrPeriod, MovingAverageType.Simple);

            ResetDailyState();

            _frameIndex = 0;
            _tradeCount = 0;
            _emaFirst = -1;
            _emaLast = -1;

            _captureDir = string.IsNullOrWhiteSpace(CaptureFolder)
                ? System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), "TrendRiderCaptures")
                : CaptureFolder;

            Print("TrendRider started on {0} {1} | Risk/trade {2}% | Max daily loss {3}%",
                SymbolName, TimeFrame, RiskPercent, MaxDailyLossPercent);

            if (CaptureFrames)
                Print("Frame capture ON -> {0} (every {1} bars)", _captureDir, CaptureEveryNBars);

            if (DrawOnChart)
                DrawHud();
        }

        protected override void OnBar()
        {
            ResetDailyIfNewDay();

            bool canTrade = !_haltedToday;

            if (canTrade && CheckDailyLossLimit())
                canTrade = false;

            if (canTrade && Bars.Count >= SlowEmaPeriod + 5)
            {
                // One position at a time for this bot/symbol.
                bool hasPosition = Positions.FindAll(Label, SymbolName).Length > 0;

                // Do not pay an unreasonable spread.
                if (!hasPosition && Symbol.Spread <= MaxSpreadPips)
                {
                    // Last CLOSED bar = index 1 (avoids look-ahead bias).
                    double fastPrev = _fastEma.Result.Last(2);
                    double slowPrev = _slowEma.Result.Last(2);
                    double fastNow = _fastEma.Result.Last(1);
                    double slowNow = _slowEma.Result.Last(1);

                    bool crossedUp = fastPrev <= slowPrev && fastNow > slowNow;
                    bool crossedDown = fastPrev >= slowPrev && fastNow < slowNow;

                    if (crossedUp)
                        EnterTrade(TradeType.Buy);
                    else if (crossedDown)
                        EnterTrade(TradeType.Sell);
                }
            }

            // Content: the HUD only needs to refresh occasionally. Redrawing it on
            // every bar forces a chart repaint each time and throttles visual
            // backtesting to a crawl, so update it every 20 bars instead.
            if (DrawOnChart && Bars.Count % 20 == 0)
                DrawHud();

            // Content: save a clean frame every N bars during visual backtesting.
            if (CaptureFrames && Bars.Count % CaptureEveryNBars == 0)
            {
                // At high playback speeds cTrader stops auto-following the newest
                // bar, so the chart would freeze while the clock keeps running.
                // Force the viewport to keep the last bar on the right edge.
                KeepChartScrolledToLatest();
                FlushPendingMarkers();
                DrawEmaWindow();
                CaptureFrame();
            }
        }

        private void EnterTrade(TradeType tradeType)
        {
            double atr = _atr.Result.Last(1);
            if (atr <= 0)
                return;

            double stopDistancePrice = atr * AtrStopMultiplier;
            double stopPips = stopDistancePrice / Symbol.PipSize;

            if (stopPips < 1)
                return;

            double takeProfitPips = stopPips * RewardRiskRatio;
            double volumeInUnits = CalculateVolume(stopPips);

            if (volumeInUnits <= 0)
            {
                Print("Skipping {0}: calculated volume is below the symbol minimum.", tradeType);
                return;
            }

            var result = ExecuteMarketOrder(
                tradeType,
                SymbolName,
                volumeInUnits,
                Label,
                stopPips,
                takeProfitPips);

            if (result.IsSuccessful)
            {
                _tradeCount++;
                Print("{0} opened | {1} units | SL {2:F1} pips | TP {3:F1} pips",
                    tradeType, volumeInUnits, stopPips, takeProfitPips);

                if (DrawOnChart && Chart.IsVisible)
                    DrawEntryMarker(tradeType);
            }
            else
            {
                Print("Order failed: {0}", result.Error);
            }
        }

        /// <summary>
        /// Draws a bright arrow + label where the trade was opened.
        /// Purely cosmetic; does not affect trading.
        /// </summary>
        private void DrawEntryMarker(TradeType tradeType)
        {
            if (!Chart.IsVisible || Bars.Count == 0)
                return;

            bool isBuy = tradeType == TradeType.Buy;

            // Anchor to the bar the trade opened on, not the live edge. The
            // marker is painted at the next capture; by then the chart may have
            // scrolled a few candles, but the stored index keeps it in place.
            int index = Bars.Count - 1;
            double y = isBuy
                ? Bars.LowPrices[index] - Symbol.PipSize * 5
                : Bars.HighPrices[index] + Symbol.PipSize * 5;

            if (CaptureFrames)
            {
                _pendingMarkers.Add(new PendingMarker
                {
                    IsBuy = isBuy,
                    Index = index,
                    Price = y,
                });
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

        /// <summary>
        /// Paints queued entry markers at the bar each trade actually opened on.
        /// </summary>
        private void FlushPendingMarkers()
        {
            if (!Chart.IsVisible || _pendingMarkers.Count == 0)
                return;

            foreach (var marker in _pendingMarkers)
                PaintEntryMarker(marker.Index, marker.IsBuy, marker.Price);

            _pendingMarkers.Clear();
        }

        /// <summary>
        /// Keeps the newest bar at the right edge of the chart. Needed because
        /// cTrader stops scrolling automatically at high visual-backtest speeds,
        /// which freezes the chart while the backtest keeps advancing.
        /// </summary>
        private void KeepChartScrolledToLatest()
        {
            if (!Chart.IsVisible)
                return;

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

        /// <summary>
        /// Draws the two EMAs across the currently visible chart window.
        /// Called only at capture time, so it stays cheap.
        /// </summary>
        private void DrawEmaWindow()
        {
            if (!Chart.IsVisible)
                return;

            int first = Chart.FirstVisibleBarIndex;
            int last = Chart.LastVisibleBarIndex;

            if (last - first < 2)
                return;

            // Remove the previous window so chart objects do not accumulate.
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

                Chart.DrawTrendLine("emaF_" + i,
                    i - 1, _fastEma.Result[i - 1],
                    i, _fastEma.Result[i],
                    Color.Orange, 2);

                Chart.DrawTrendLine("emaS_" + i,
                    i - 1, _slowEma.Result[i - 1],
                    i, _slowEma.Result[i],
                    Color.Blue, 2);
            }

            _emaFirst = first;
            _emaLast = last;
        }

        /// <summary>
        /// Small on-chart HUD: strategy name and live stats. Cosmetic only.
        /// </summary>
        private void DrawHud()
        {
            if (!Chart.IsVisible)
                return;

            Chart.DrawStaticText(
                "hud_title",
                string.Format("TrendRider  |  {0} {1}", SymbolName, TimeFrame),
                VerticalAlignment.Top,
                HorizontalAlignment.Left,
                Color.White);

            Chart.DrawStaticText(
                "hud_stats",
                string.Format("{0:yyyy-MM-dd HH:mm}   Equity {1:N2}   Trades {2}",
                    Server.Time, Account.Equity, _tradeCount),
                VerticalAlignment.Bottom,
                HorizontalAlignment.Left,
                Color.LightGray);
        }

        /// <summary>
        /// Saves the current chart as a PNG. Only works when the chart is
        /// visible (i.e. visual-mode backtesting). Silently skips otherwise.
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

        /// <summary>
        /// Fixed-fractional position sizing:
        /// riskAmount = equity * RiskPercent
        /// volume     = riskAmount / (stopPips * PipValue)
        /// Then snapped to the symbol's volume step.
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

        private void ResetDailyIfNewDay()
        {
            if (Server.Time.Date != _currentDay)
                ResetDailyState();
        }

        private void ResetDailyState()
        {
            _currentDay = Server.Time.Date;
            _dayStartEquity = Account.Equity;
            _haltedToday = false;
        }

        /// <summary>
        /// Halt trading for the rest of the day if equity drops by MaxDailyLossPercent.
        /// </summary>
        private bool CheckDailyLossLimit()
        {
            if (_dayStartEquity <= 0)
                return false;

            double drawdownPercent = (_dayStartEquity - Account.Equity) / _dayStartEquity * 100.0;
            if (drawdownPercent < MaxDailyLossPercent)
                return false;

            Print("Daily loss limit hit ({0:F2}%). Closing positions and halting for the day.", drawdownPercent);

            foreach (var position in Positions.FindAll(Label, SymbolName))
                position.Close();

            _haltedToday = true;
            return true;
        }

        protected override void OnStop()
        {
            // Positions are intentionally left open when the bot stops.
            // Close them manually, or add a close-all routine if you prefer.
        }
    }
}
