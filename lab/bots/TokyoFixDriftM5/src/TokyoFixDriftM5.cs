using System;
#if !FIX_CLOCK_TEST
using cAlgo.API;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.None)]
    public class TokyoFixDriftM5 : Robot
    {
        private const string Label = "TokyoFixDriftM5";
        private const string ExpectedSymbol = "USDJPY";
        private const double RiskPercent = 0.5;
        private const double StopLossPips = 12.0;

        private DateTime _lastProcessedBarUtc = DateTime.MinValue;

        protected override void OnStart()
        {
            if (!string.Equals(SymbolName, ExpectedSymbol, StringComparison.OrdinalIgnoreCase))
            {
                Print("This cBot is registered for {0} only; received {1}.",
                    ExpectedSymbol, SymbolName);
                Stop();
                return;
            }

            if (TimeFrame != cAlgo.API.TimeFrame.Minute5)
            {
                Print("This cBot requires M5 bars; received {0}.", TimeFrame);
                Stop();
                return;
            }

            try
            {
                DateTime localNow = TokyoFixDriftM5Clock.ToLocal(TimeInUtc);
                Print("TokyoFixDriftM5 ready | UTC {0:O} | Tokyo {1:O} | risk {2}% | stop {3} pips",
                    TimeInUtc, localNow, RiskPercent, StopLossPips);
            }
            catch (Exception ex)
            {
                Print("Cannot load Asia/Tokyo timezone data: {0}", ex.Message);
                Stop();
            }
        }

        protected override void OnBar()
        {
            int last = Bars.Count - 1;
            if (last < 0)
                return;

            DateTime barUtc = Bars.OpenTimes[last];
            if (barUtc == _lastProcessedBarUtc)
                return;
            _lastProcessedBarUtc = barUtc;

            DateTime local = TokyoFixDriftM5Clock.ToLocal(barUtc);
            if (!TokyoFixDriftM5Clock.IsWeekday(local))
                return;

            Position position = Positions.Find(Label, SymbolName);
            if (position != null)
            {
                DateTime entryLocal = TokyoFixDriftM5Clock.ToLocal(position.EntryTime);
                bool exitDue = local.Date > entryLocal.Date ||
                    (local.Date == entryLocal.Date &&
                     local.TimeOfDay >= new TimeSpan(9, 55, 0));
                if (!exitDue)
                    return;

                var close = ClosePosition(position);
                if (!close.IsSuccessful)
                {
                    Print("Time exit failed at {0:O}: {1}", local, close.Error);
                    return;
                }

                Print("Closed {0} at {1:O}; scheduled exit was 09:55 Tokyo.",
                    position.TradeType, local);
                return;
            }

            if (local.TimeOfDay == new TimeSpan(8, 55, 0))
                EnterLong(local);
        }

        private void EnterLong(DateTime localTime)
        {
            double volume = CalculateVolume();
            if (volume < Symbol.VolumeInUnitsMin)
            {
                Print("Skipped long at {0:O}: risk-sized volume is below the symbol minimum.",
                    localTime);
                return;
            }

            var result = ExecuteMarketOrder(
                TradeType.Buy,
                SymbolName,
                volume,
                Label,
                StopLossPips,
                null);

            if (result.IsSuccessful)
            {
                Print("Opened Buy | {0} units | entry Tokyo {1:O} | SL {2} pips.",
                    volume, localTime, StopLossPips);
            }
            else
            {
                Print("Order failed at Tokyo {0:O}: {1}", localTime, result.Error);
            }
        }

        private double CalculateVolume()
        {
            if (Account.Equity <= 0 || Symbol.PipValue <= 0)
                return 0;

            double riskAmount = Account.Equity * (RiskPercent / 100.0);
            double rawUnits = riskAmount / (StopLossPips * Symbol.PipValue);
            double units = Symbol.NormalizeVolumeInUnits(rawUnits, RoundingMode.Down);

            if (units < Symbol.VolumeInUnitsMin)
                return 0;
            if (units > Symbol.VolumeInUnitsMax)
                units = Symbol.VolumeInUnitsMax;

            return units;
        }
    }
}
#endif

namespace cAlgo.Robots
{
    public static class TokyoFixDriftM5Clock
    {
        private static readonly TimeZoneInfo Tokyo =
            TimeZoneInfo.FindSystemTimeZoneById("Asia/Tokyo");

        public static DateTime ToLocal(DateTime utcBarTime)
        {
            if (utcBarTime.Kind == DateTimeKind.Local)
                throw new ArgumentException("Expected a UTC bar timestamp, not local time.", nameof(utcBarTime));

            DateTime utc = utcBarTime.Kind == DateTimeKind.Utc
                ? utcBarTime
                : DateTime.SpecifyKind(utcBarTime, DateTimeKind.Utc);

            return TimeZoneInfo.ConvertTimeFromUtc(utc, Tokyo);
        }

        public static bool IsWeekday(DateTime localTime)
        {
            return localTime.DayOfWeek != DayOfWeek.Saturday &&
                   localTime.DayOfWeek != DayOfWeek.Sunday;
        }
    }
}
