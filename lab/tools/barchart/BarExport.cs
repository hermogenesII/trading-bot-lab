// ============================================================================
//  BarExport.cs — dump the bars the run was made with, plus the strategy's
//  own EMA values, to CSV.
// ----------------------------------------------------------------------------
//  Not a strategy. It trades nothing and exists so the video renderer can draw
//  the chart from the same bars and the same indicator series the run used,
//  instead of depending on a screen capture of cTrader.
//
//  Run it through the LabRunner plugin, with the same symbol, timeframe and
//  period as the run whose chart you need:
//
//      python3 lab/tools/labrun.py --robot BarExport --symbol EURUSD \
//          --timeframe h4 --start 2025-01-01 --end 2025-12-31 --build
//
//  Output: ~/BarExport/<SYMBOL>-<TF>-<first>-<last>.csv
//          time,open,high,low,close,ema_fast,ema_slow
//
//  The rows include the warm-up history cTrader loads before the start date;
//  the renderer filters to the run's own period.
//
//  The EMAs are computed by `Indicators.ExponentialMovingAverage`, i.e. by the
//  platform, not by the renderer: a redrawn chart that used a different EMA
//  would be a different chart.
//
//  OnStop is not guaranteed to run in a backtest, so the file is also rewritten
//  every CheckpointEvery bars. The last write wins and always holds the full
//  range loaded at that point.
// ============================================================================

using System;
using System.Globalization;
using System.IO;
using System.Text;
using cAlgo.API;
using cAlgo.API.Indicators;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC)]
    public class BarExport : Robot
    {
        [Parameter("Fast EMA Period (0 = skip)", DefaultValue = 50, MinValue = 0)]
        public int FastEmaPeriod { get; set; }

        [Parameter("Slow EMA Period (0 = skip)", DefaultValue = 200, MinValue = 0)]
        public int SlowEmaPeriod { get; set; }

        [Parameter("Checkpoint Every (bars)", DefaultValue = 250, MinValue = 50)]
        public int CheckpointEvery { get; set; }

        private ExponentialMovingAverage _fast;
        private ExponentialMovingAverage _slow;
        private string _dir;
        private int _written = -1;

        protected override void OnStart()
        {
            // cTrader 5.9.162 hands a blank string parameter to the robot as the
            // parameter's type name, so the output folder is not a parameter.
            _dir = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
                "BarExport");

            if (FastEmaPeriod > 1)
                _fast = Indicators.ExponentialMovingAverage(Bars.ClosePrices, FastEmaPeriod);
            if (SlowEmaPeriod > 1)
                _slow = Indicators.ExponentialMovingAverage(Bars.ClosePrices, SlowEmaPeriod);

            Print("BarExport ready: {0} {1}, {2} bars loaded, dir {3}",
                SymbolName, TimeFrame, Bars.Count, _dir);
        }

        protected override void OnBar()
        {
            if (Bars.Count - _written >= CheckpointEvery)
                Write("checkpoint@" + Bars.Count);
        }

        protected override void OnStop()
        {
            Write("stop@" + Bars.Count);
        }

        private string Ema(ExponentialMovingAverage ema, int i)
        {
            if (ema == null) return "";
            double value = ema.Result[i];
            return double.IsNaN(value)
                ? ""
                : value.ToString("F5", CultureInfo.InvariantCulture);
        }

        private void Write(string why)
        {
            try
            {
                if (Bars.Count == 0)
                {
                    Print("BarExport: no bars ({0})", why);
                    return;
                }

                Directory.CreateDirectory(_dir);

                DateTime first = Bars.OpenTimes[0];
                DateTime last = Bars.OpenTimes[Bars.Count - 1];
                string name = string.Format(CultureInfo.InvariantCulture,
                    "{0}-{1}-{2:yyyyMMdd}-{3:yyyyMMdd}.csv",
                    SymbolName, TimeFrame, first, last);
                string path = Path.Combine(_dir, name);

                var sb = new StringBuilder(Bars.Count * 64);
                sb.AppendLine("time,open,high,low,close,ema_fast,ema_slow");
                for (int i = 0; i < Bars.Count; i++)
                {
                    sb.Append(Bars.OpenTimes[i].ToString("yyyy-MM-dd'T'HH:mm:ss", CultureInfo.InvariantCulture));
                    sb.Append(',');
                    sb.Append(Bars.OpenPrices[i].ToString("F5", CultureInfo.InvariantCulture));
                    sb.Append(',');
                    sb.Append(Bars.HighPrices[i].ToString("F5", CultureInfo.InvariantCulture));
                    sb.Append(',');
                    sb.Append(Bars.LowPrices[i].ToString("F5", CultureInfo.InvariantCulture));
                    sb.Append(',');
                    sb.Append(Bars.ClosePrices[i].ToString("F5", CultureInfo.InvariantCulture));
                    sb.Append(',');
                    sb.Append(Ema(_fast, i));
                    sb.Append(',');
                    sb.Append(Ema(_slow, i));
                    sb.AppendLine();
                }

                File.WriteAllText(path, sb.ToString());
                _written = Bars.Count;
                Print("BarExport: {0} bars -> {1} ({2})", Bars.Count, path, why);
            }
            catch (Exception e)
            {
                Print("BarExport failed: {0}", e);
            }
        }
    }
}
