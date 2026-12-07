// ============================================================================
//  RandomEntryD1.cs — negative control for the TrendBasketD1 experiment
// ----------------------------------------------------------------------------
//  Purpose    : measure what "no entry edge" looks like at D1 under the same
//               costs, universe, sizing and trade management as TrendBasketD1.
//               This is a calibration instrument, not a candidate strategy.
//
//  Entry      : at the D1 close, when flat and the bar is not an exit bar, a
//               stateless deterministic coin flip (seed + symbol + bar time).
//               If the draw is below EntryProbability a position opens, with
//               a 50/50 direction from a second draw. No channel, no filter.
//
//  Management : identical to TrendBasketD1 — initial 2.0 x ATR(20) stop,
//               trailing stop 2.0 x ATR(20) from the extreme since entry,
//               exit on the opposite 20-day channel, 0.6% risk, spread cap.
//               Only the signal differs, so any difference in gross P&L per
//               trade is attributable to the entry rule, not to the exits.
//
//  Determinism: the draws are a pure hash of (Seed, SymbolName, bar open time).
//               Re-running the same period reproduces the same trades; there
//               is no hidden RNG state to desynchronise.
//
//  Only closed bars are read (OnBarClosed), so nothing repaints.
// ============================================================================

using System;
using cAlgo.API;
using cAlgo.API.Indicators;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.None)]
    public class RandomEntryD1 : Robot
    {
        // --------------------------------------------------------------------
        // Trade management (identical to TrendBasketD1)
        // --------------------------------------------------------------------

        [Parameter("Exit Period (opposite channel)", Group = "Management", DefaultValue = 20, MinValue = 2)]
        public int ExitPeriod { get; set; }

        [Parameter("ATR Period", Group = "Management", DefaultValue = 20, MinValue = 2)]
        public int AtrPeriod { get; set; }

        [Parameter("Initial Stop (ATR multiples)", Group = "Management", DefaultValue = 2.0, MinValue = 0.5, Step = 0.1)]
        public double InitialStopAtr { get; set; }

        [Parameter("Trailing Stop (ATR multiples)", Group = "Management", DefaultValue = 2.0, MinValue = 0.5, Step = 0.1)]
        public double TrailingStopAtr { get; set; }

        // --------------------------------------------------------------------
        // The control signal
        // --------------------------------------------------------------------

        [Parameter("Entry Probability (per flat bar)", Group = "Control", DefaultValue = 0.05, MinValue = 0.0, MaxValue = 1.0, Step = 0.01)]
        public double EntryProbability { get; set; }

        [Parameter("Random Seed", Group = "Control", DefaultValue = 20261207, MinValue = 0)]
        public int Seed { get; set; }

        // --------------------------------------------------------------------
        // Risk parameters (identical to TrendBasketD1)
        // --------------------------------------------------------------------

        [Parameter("Risk Per Trade (%)", Group = "Risk", DefaultValue = 0.6, MinValue = 0.1, MaxValue = 2.0, Step = 0.1)]
        public double RiskPercent { get; set; }

        [Parameter("Max Spread (pips)", Group = "Risk", DefaultValue = 2.0, MinValue = 0.1, Step = 0.1)]
        public double MaxSpreadPips { get; set; }

        // --------------------------------------------------------------------
        // Internals
        // --------------------------------------------------------------------

        private const string Label = "RandomEntryD1";

        private AverageTrueRange _atr;
        private DateTime _lastClosedBar;
        private double _extremeSinceEntry;
        private double _stopPrice;
        private ulong _symbolSalt;

        protected override void OnStart()
        {
            _atr = Indicators.AverageTrueRange(AtrPeriod, MovingAverageType.Simple);
            _lastClosedBar = DateTime.MinValue;
            _extremeSinceEntry = 0;
            _stopPrice = 0;
            _symbolSalt = Fnv1a(SymbolName);

            Print("RandomEntryD1 started on {0} {1} | p {2} | seed {3} | exit {4} | ATR {5} | stop {6}x | trail {7}x | risk {8}%",
                SymbolName, TimeFrame, EntryProbability, Seed, ExitPeriod, AtrPeriod,
                InitialStopAtr, TrailingStopAtr, RiskPercent);
        }

        protected override void OnBarClosed()
        {
            int last = Bars.Count - 1;
            if (last < 0 || Bars.OpenTimes[last] == _lastClosedBar)
                return;

            _lastClosedBar = Bars.OpenTimes[last];

            if (Bars.Count < ExitPeriod + AtrPeriod + 2)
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

            _extremeSinceEntry = 0;
            _stopPrice = 0;

            if (Symbol.Spread > MaxSpreadPips)
                return;

            var signal = GetSignal(last);
            if (signal.HasValue)
                EnterTrade(signal.Value, last);
        }

        /// <summary>
        /// Stateless deterministic draw. The same (seed, symbol, bar) always
        /// yields the same value, so a rerun reproduces the trade list exactly.
        /// </summary>
        private TradeType? GetSignal(int last)
        {
            if (EntryProbability <= 0)
                return null;

            ulong key = (ulong)(uint)Seed * 0x9E3779B97F4A7C15UL
                        ^ _symbolSalt
                        ^ (ulong)Bars.OpenTimes[last].Ticks;

            if (Draw(key) >= EntryProbability)
                return null;

            return Draw(key ^ 0xD1B54A32D192ED03UL) < 0.5 ? TradeType.Buy : TradeType.Sell;
        }

        private bool ShouldExit(TradeType tradeType, int last)
        {
            double close = Bars.ClosePrices[last];

            if (tradeType == TradeType.Buy)
                return close < LowestLow(last, ExitPeriod);

            return close > HighestHigh(last, ExitPeriod);
        }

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
            double atr = _atr.Result[last];
            if (atr <= 0 || double.IsNaN(atr))
                return;

            double stopPips = atr * InitialStopAtr / Symbol.PipSize;
            if (stopPips < 1)
                return;

            double volume = CalculateVolume(stopPips);
            if (volume <= 0)
            {
                Print("Skipping {0}: calculated volume is below the symbol minimum.", tradeType);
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

                Print("{0} opened | {1} units | SL {2:F1} pips | entry {3:F5} | bar {4:yyyy-MM-dd}",
                    tradeType, volume, stopPips, result.Position.EntryPrice,
                    Bars.OpenTimes[last]);
            }
            else
            {
                Print("Order failed: {0}", result.Error);
            }
        }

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

        // --------------------------------------------------------------------
        // Stateless hashing (splitmix64) — no framework RNG, no state.
        // --------------------------------------------------------------------

        private static ulong Mix(ulong z)
        {
            z += 0x9E3779B97F4A7C15UL;
            z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL;
            z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
            return z ^ (z >> 31);
        }

        /// <summary>Uniform in [0, 1) from the top 53 bits.</summary>
        private static double Draw(ulong key)
        {
            return (Mix(key) >> 11) * (1.0 / 9007199254740992.0);
        }

        private static ulong Fnv1a(string text)
        {
            ulong hash = 14695981039346656037UL;
            foreach (char c in text)
            {
                hash ^= (byte)c;
                hash *= 1099511628211UL;
            }
            return hash;
        }

        protected override void OnStop()
        {
            // Positions are intentionally left open when the bot stops,
            // matching the other lab bots.
        }
    }
}
