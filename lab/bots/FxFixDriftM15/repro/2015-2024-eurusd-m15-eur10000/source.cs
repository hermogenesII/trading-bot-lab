using System;
#if !FIX_CLOCK_TEST
using cAlgo.API;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.None)]
    public class FxFixDriftM15 : Robot
    {
        private const string Label = "FxFixDriftM15";
        private const string ExpectedSymbol = "EURUSD";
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

            if (TimeFrame != cAlgo.API.TimeFrame.Minute15)
            {
                Print("This cBot requires M15 bars; received {0}.", TimeFrame);
                Stop();
                return;
            }

            try
            {
                DateTime localNow = FxFixDriftM15Clock.ToLocal(TimeInUtc);
                Print("FxFixDriftM15 ready | UTC {0:O} | London {1:O} | risk {2}% | stop {3} pips",
                    TimeInUtc, localNow, RiskPercent, StopLossPips);
            }
            catch (Exception ex)
            {
                Print("Cannot load Europe/London timezone data: {0}", ex.Message);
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

            DateTime local = FxFixDriftM15Clock.ToLocal(barUtc);
            if (!FxFixDriftM15Clock.IsWeekday(local))
                return;

            Position position = Positions.Find(Label, SymbolName);
            if (position != null)
            {
                DateTime entryLocal = FxFixDriftM15Clock.ToLocal(position.EntryTime);
                TimeSpan exitAt = position.TradeType == TradeType.Sell
                    ? new TimeSpan(16, 0, 0)
                    : new TimeSpan(17, 0, 0);

                bool exitDue = local.Date > entryLocal.Date ||
                    (local.Date == entryLocal.Date && local.TimeOfDay >= exitAt);
                if (!exitDue)
                    return;

                var close = ClosePosition(position);
                if (!close.IsSuccessful)
                {
                    Print("Time exit failed at {0:O}: {1}", local, close.Error);
                    return;
                }

                bool shortClosedAtFix = local.Date == entryLocal.Date &&
                    position.TradeType == TradeType.Sell &&
                    local.TimeOfDay == new TimeSpan(16, 0, 0);

                Print("Closed {0} at {1:O}; scheduled exit was {2:hh\\:mm} London.",
                    position.TradeType, local, exitAt);

                // The short is closed before the scheduled post-fix long opens.
                // Delayed exits never create a late replacement entry.
                if (!shortClosedAtFix)
                    return;

                if (Positions.Find(Label, SymbolName) != null)
                    return;
            }

            if (local.TimeOfDay == new TimeSpan(15, 0, 0))
                Enter(TradeType.Sell, local);
            else if (local.TimeOfDay == new TimeSpan(16, 0, 0))
                Enter(TradeType.Buy, local);
        }

        private void Enter(TradeType side, DateTime localTime)
        {
            double volume = CalculateVolume();
            if (volume < Symbol.VolumeInUnitsMin)
            {
                Print("Skipped {0} at {1:O}: risk-sized volume is below the symbol minimum.",
                    side, localTime);
                return;
            }

            var result = ExecuteMarketOrder(
                side,
                SymbolName,
                volume,
                Label,
                StopLossPips,
                null);

            if (result.IsSuccessful)
            {
                Print("Opened {0} | {1} units | entry London {2:O} | SL {3} pips.",
                    side, volume, localTime, StopLossPips);
            }
            else
            {
                Print("Order failed at London {0:O}: {1}", localTime, result.Error);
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
    public static class FxFixDriftM15Clock
    {
        private static readonly TimeZoneInfo London =
            TimeZoneInfo.FindSystemTimeZoneById("Europe/London");

        public static DateTime ToLocal(DateTime utcBarTime)
        {
            if (utcBarTime.Kind == DateTimeKind.Local)
                throw new ArgumentException("Expected a UTC bar timestamp, not local time.", nameof(utcBarTime));

            DateTime utc = utcBarTime.Kind == DateTimeKind.Utc
                ? utcBarTime
                : DateTime.SpecifyKind(utcBarTime, DateTimeKind.Utc);

            return TimeZoneInfo.ConvertTimeFromUtc(utc, London);
        }

        public static bool IsWeekday(DateTime localTime)
        {
            return localTime.DayOfWeek != DayOfWeek.Saturday &&
                   localTime.DayOfWeek != DayOfWeek.Sunday;
        }
    }
}
