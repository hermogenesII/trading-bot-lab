using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using cAlgo.API;
using cAlgo.API.Indicators;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.None)]
    public class ETHVolTrendH4 : Robot
    {
        private enum EntrySignal
        {
            None,
            Buy,
            Sell,
        }

        private const string Label = "ETHVolTrendH4";
        private const string ExpectedSymbol = "ETHUSD";
        private const double RiskFraction = 0.005;
        private const double MinimumEligibleUnits = 0.02;
        private const int AtrPeriod = 14;
        private const int VolatilityLookback = 100;
        private const int BreakoutLookback = 20;
        private const int ExitLookback = 10;
        private const int ApprovedDemoAccountNumber = 5983868;
        private const double RegisteredSpreadAssumptionPips = 8.0;
        private const double ExpectedSymbolLeverage = 3.0;

        private readonly List<Dictionary<string, object>> _positionMetadata =
            new List<Dictionary<string, object>>();
        private AverageTrueRange _atr;
        private double _startingBalance;
        private double _maxMarginUsed;
        private int _skippedBelowMinimum;
        private bool _isForwardAudit;
        private readonly Dictionary<int, double> _lastLoggedSwapByPosition =
            new Dictionary<int, double>();

        protected override void OnStart()
        {
            _isForwardAudit = !IsBacktesting;
            if (_isForwardAudit && !IsApprovedDemoAccount())
            {
                Print("ETHVolTrendH4 refused to start: forward audit requires demo account {0} " +
                      "with EUR currency; current account {1}, live={2}, currency={3}.",
                    ApprovedDemoAccountNumber, Account.Number, Account.IsLive, Account.Asset.Name);
                Stop();
                return;
            }

            if (!string.Equals(SymbolName, ExpectedSymbol, StringComparison.Ordinal) ||
                TimeFrame != TimeFrame.Hour4)
            {
                Print("ETHVolTrendH4 requires ETHUSD H4; received {0} {1}.", SymbolName, TimeFrame);
                Stop();
                return;
            }

            _startingBalance = Account.Balance;
            _atr = Indicators.AverageTrueRange(AtrPeriod, MovingAverageType.Simple);

            if (_isForwardAudit)
            {
                Positions.Closed += OnPositionClosed;
                foreach (Position position in Positions.FindAll(Label, SymbolName))
                {
                    _lastLoggedSwapByPosition[position.Id] = position.Swap;
                    RecordForwardAudit(new
                    {
                        schema = "ethvoltrend-execution-audit-v1",
                        event_type = "resumed_open_position",
                        recorded_at_utc = Server.Time.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                        position_id = position.Id,
                        symbol = SymbolName,
                        side = position.TradeType.ToString(),
                        entry_time_utc = position.EntryTime.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                        entry_price = position.EntryPrice,
                        volume_eth = Symbol.VolumeInUnitsToQuantity(position.VolumeInUnits),
                        margin_used_eur = position.Margin,
                        cumulative_swap_eur = position.Swap,
                        signal_bar_context_in_prior_log = true,
                    });
                }

                RecordForwardAudit(new
                {
                    schema = "ethvoltrend-execution-audit-v1",
                    event_type = "started",
                    recorded_at_utc = Server.Time.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                    account_number = Account.Number,
                    account_is_live = Account.IsLive,
                    account_currency = Account.Asset.Name,
                    balance_eur = Account.Balance,
                    equity_eur = Account.Equity,
                    symbol = SymbolName,
                    timeframe = TimeFrame.ToString(),
                    registered_spread_assumption_pips = RegisteredSpreadAssumptionPips,
                    expected_symbol_leverage = ExpectedSymbolLeverage,
                    symbol_leverage = Symbol.Leverage,
                    minimum_eligible_volume_eth = MinimumEligibleUnits,
                });
            }

            Print("ETHVolTrendH4 started | {0} {1} | balance {2:F2} {3} | symbol leverage {4} | " +
                  "risk {5:P1} | ATR {6} | expansion median {7} | breakout {8} | exit {9}",
                SymbolName, TimeFrame, Account.Balance, Account.Asset.Name, Symbol.Leverage,
                RiskFraction, AtrPeriod, VolatilityLookback, BreakoutLookback, ExitLookback);
        }

        protected override void OnBarClosed()
        {
            if (_isForwardAudit && !IsApprovedDemoAccount())
            {
                Print("ETHVolTrendH4 stopped because the account is no longer the approved EUR demo account {0}.",
                    ApprovedDemoAccountNumber);
                Stop();
                return;
            }

            int last = Bars.Count - 1;
            if (last < AtrPeriod + VolatilityLookback + BreakoutLookback + 2)
                return;

            Position position = Positions.Find(Label, SymbolName);
            if (position != null)
            {
                if (ShouldExit(position, last))
                {
                    TradeResult close = ClosePosition(position);
                    if (!close.IsSuccessful)
                        Print("Close failed for position {0}: {1}", position.Id, close.Error);
                }
                return;
            }

            double currentAtr = _atr.Result[last];
            var previousAtr = new double[VolatilityLookback];
            for (int i = 0; i < VolatilityLookback; i++)
                previousAtr[i] = _atr.Result[last - VolatilityLookback + i];

            bool expanded = IsVolatilityExpanded(currentAtr, previousAtr);
            double priorHigh = HighestHigh(last, BreakoutLookback);
            double priorLow = LowestLow(last, BreakoutLookback);
            EntrySignal signal = GetEntrySignal(
                Bars.ClosePrices[last], priorHigh, priorLow, expanded);

            if (signal == EntrySignal.None)
                return;

            TradeType tradeType = signal == EntrySignal.Buy ? TradeType.Buy : TradeType.Sell;
            double stopPips = StopLossPips(currentAtr, Symbol.PipSize);
            if (stopPips <= 0)
                return;

            double riskAmount = Account.Balance * RiskFraction;
            // cTrader converts account-currency risk and stop pips to volume units.
            // Source: https://help.ctrader.com/ctrader-algo/references/MarketData/Symbols/Symbol/VolumeForFixedRisk/
            double volume = Symbol.VolumeForFixedRisk(riskAmount, stopPips, RoundingMode.Down);
            volume = Symbol.NormalizeVolumeInUnits(volume, RoundingMode.Down);
            volume = Math.Min(volume, Symbol.VolumeInUnitsMax);

            if (volume + 1e-9 < MinimumEligibleUnits)
            {
                _skippedBelowMinimum++;
                Print("Skipped {0} signal at {1:O}: risk-sized volume {2:F4} is below 0.02 ETH.",
                    tradeType, Bars.OpenTimes[last], volume);
                if (_isForwardAudit)
                {
                    RecordForwardAudit(new
                    {
                        schema = "ethvoltrend-execution-audit-v1",
                        event_type = "signal_skipped_below_minimum",
                        recorded_at_utc = Server.Time.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                        signal_bar_open_utc = Bars.OpenTimes[last].ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                        side = tradeType.ToString(),
                        signal_bar_close = Bars.ClosePrices[last],
                        risk_sized_volume_eth = Symbol.VolumeInUnitsToQuantity(volume),
                        minimum_eligible_volume_eth = MinimumEligibleUnits,
                        account_balance_eur = Account.Balance,
                    });
                }
                return;
            }

            double signalBarClose = Bars.ClosePrices[last];
            DateTime signalBarOpenUtc = Bars.OpenTimes[last].ToUniversalTime();
            double bidAtSubmit = Symbol.Bid;
            double askAtSubmit = Symbol.Ask;
            double spreadAtSubmitPrice = askAtSubmit - bidAtSubmit;
            double spreadAtSubmitPips = spreadAtSubmitPrice / Symbol.PipSize;

            TradeResult result = ExecuteMarketOrder(
                tradeType, SymbolName, volume, Label, stopPips, null);

            if (!result.IsSuccessful || result.Position == null)
            {
                Print("Order failed at {0:O}: {1}", Bars.OpenTimes[last], result.Error);
                if (_isForwardAudit)
                {
                    RecordForwardAudit(new
                    {
                        schema = "ethvoltrend-execution-audit-v1",
                        event_type = "order_failed",
                        recorded_at_utc = Server.Time.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                        signal_bar_open_utc = signalBarOpenUtc.ToString("O", CultureInfo.InvariantCulture),
                        side = tradeType.ToString(),
                        risk_sized_volume_eth = Symbol.VolumeInUnitsToQuantity(volume),
                        signal_bar_close = signalBarClose,
                        bid_at_submit = bidAtSubmit,
                        ask_at_submit = askAtSubmit,
                        spread_at_submit_pips = spreadAtSubmitPips,
                        error = result.Error.ToString(),
                    });
                }
                return;
            }

            Position opened = result.Position;
            // Position.Margin is cTrader's used margin for this filled position.
            // Source: https://help.ctrader.com/ctrader-algo/references/Trading/Positions/Position/Margin/
            _maxMarginUsed = Math.Max(_maxMarginUsed, opened.Margin);
            _positionMetadata.Add(new Dictionary<string, object>
            {
                ["position_id"] = opened.Id,
                ["entry_time_utc"] = opened.EntryTime.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                ["side"] = opened.TradeType.ToString(),
                ["entry_price"] = opened.EntryPrice,
                ["volume_units"] = opened.VolumeInUnits,
                ["volume_lots"] = Symbol.VolumeInUnitsToQuantity(opened.VolumeInUnits),
                ["stop_loss_price"] = opened.StopLoss,
                ["stop_loss_pips"] = stopPips,
                ["margin_used_account_currency"] = opened.Margin,
                ["symbol_leverage"] = Symbol.Leverage,
                ["account_balance_at_entry"] = Account.Balance,
            });

            Print("Opened {0} | volume {1:F4} ETH | stop {2:F1} pips | margin used {3:F2} {4} | " +
                  "symbol leverage {5}", tradeType, opened.VolumeInUnits, stopPips,
                opened.Margin, Account.Asset.Name, Symbol.Leverage);

            if (_isForwardAudit)
            {
                _lastLoggedSwapByPosition[opened.Id] = opened.Swap;
                double directionalFillVsSignalPips = tradeType == TradeType.Buy
                    ? (opened.EntryPrice - signalBarClose) / Symbol.PipSize
                    : (signalBarClose - opened.EntryPrice) / Symbol.PipSize;
                double notionalQuote = opened.VolumeInUnits * opened.EntryPrice;
                double? notionalAccountCurrency = ConvertQuoteNotionalToAccountCurrency(notionalQuote);
                double? expectedMarginEurAtOneToThree = notionalAccountCurrency.HasValue
                    ? notionalAccountCurrency.Value / ExpectedSymbolLeverage
                    : null;

                RecordForwardAudit(new
                {
                    schema = "ethvoltrend-execution-audit-v1",
                    event_type = "position_opened",
                    recorded_at_utc = Server.Time.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                    account_number = Account.Number,
                    account_currency = Account.Asset.Name,
                    account_balance_eur = Account.Balance,
                    position_id = opened.Id,
                    side = opened.TradeType.ToString(),
                    signal_bar_open_utc = signalBarOpenUtc.ToString("O", CultureInfo.InvariantCulture),
                    signal_bar_close = signalBarClose,
                    bid_at_submit = bidAtSubmit,
                    ask_at_submit = askAtSubmit,
                    spread_at_submit_price_units = spreadAtSubmitPrice,
                    spread_at_submit_pips = spreadAtSubmitPips,
                    registered_spread_assumption_pips = RegisteredSpreadAssumptionPips,
                    fill_price = opened.EntryPrice,
                    directional_fill_vs_signal_pips = directionalFillVsSignalPips,
                    volume_eth = Symbol.VolumeInUnitsToQuantity(opened.VolumeInUnits),
                    volume_at_eligible_floor = Symbol.VolumeInUnitsToQuantity(opened.VolumeInUnits) <= MinimumEligibleUnits + 1e-9,
                    stop_loss_pips = stopPips,
                    entry_margin_eur = opened.Margin,
                    quote_notional_usd = notionalQuote,
                    quote_notional_account_currency_at_entry = notionalAccountCurrency,
                    expected_margin_eur_at_one_to_three = expectedMarginEurAtOneToThree,
                    entry_margin_vs_one_to_three_ratio = expectedMarginEurAtOneToThree.HasValue && expectedMarginEurAtOneToThree.Value > 0
                        ? (double?)(opened.Margin / expectedMarginEurAtOneToThree.Value)
                        : null,
                    symbol_leverage = Symbol.Leverage,
                    cumulative_swap_eur_at_open = opened.Swap,
                });
            }
        }

        protected override void OnTick()
        {
            if (!_isForwardAudit)
                return;

            if (!IsApprovedDemoAccount())
            {
                Print("ETHVolTrendH4 stopped because the account is no longer the approved EUR demo account {0}.",
                    ApprovedDemoAccountNumber);
                Stop();
                return;
            }

            foreach (Position position in Positions.FindAll(Label, SymbolName))
            {
                double lastSwap;
                if (!_lastLoggedSwapByPosition.TryGetValue(position.Id, out lastSwap))
                {
                    _lastLoggedSwapByPosition[position.Id] = position.Swap;
                    continue;
                }

                if (Math.Abs(position.Swap - lastSwap) < 1e-8)
                    continue;

                RecordForwardAudit(new
                {
                    schema = "ethvoltrend-execution-audit-v1",
                    event_type = "swap_changed",
                    recorded_at_utc = Server.Time.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                    position_id = position.Id,
                    cumulative_swap_eur = position.Swap,
                    change_since_last_log_eur = position.Swap - lastSwap,
                    account_currency = Account.Asset.Name,
                });
                _lastLoggedSwapByPosition[position.Id] = position.Swap;
            }
        }

        protected override void OnStop()
        {
            if (_isForwardAudit)
            {
                foreach (Position position in Positions.FindAll(Label, SymbolName))
                {
                    RecordForwardAudit(new
                    {
                        schema = "ethvoltrend-execution-audit-v1",
                        event_type = "bot_stopped_with_open_position",
                        recorded_at_utc = Server.Time.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                        position_id = position.Id,
                        entry_price = position.EntryPrice,
                        volume_eth = Symbol.VolumeInUnitsToQuantity(position.VolumeInUnits),
                        margin_used_eur = position.Margin,
                        cumulative_swap_eur = position.Swap,
                        account_balance_eur = Account.Balance,
                    });
                }

                Positions.Closed -= OnPositionClosed;
                RecordForwardAudit(new
                {
                    schema = "ethvoltrend-execution-audit-v1",
                    event_type = "stopped",
                    recorded_at_utc = Server.Time.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                    account_number = Account.Number,
                    account_balance_eur = Account.Balance,
                    account_equity_eur = Account.Equity,
                    open_positions_left_with_server_protection = Positions.FindAll(Label, SymbolName).Length,
                });
                return;
            }

            if (!IsBacktesting)
                return;

            foreach (Position position in Positions.FindAll(Label, SymbolName))
            {
                TradeResult result = ClosePosition(position);
                if (!result.IsSuccessful)
                    Print("End-of-test close failed for position {0}: {1}", position.Id, result.Error);
            }

            var metadata = new
            {
                schema = "ethvoltrend-margin-v1",
                run_complete = true,
                recorded_at_utc = DateTime.UtcNow.ToString("O", CultureInfo.InvariantCulture),
                symbol = SymbolName,
                timeframe = TimeFrame.ToString(),
                account_currency = Account.Asset.Name,
                starting_balance = _startingBalance,
                symbol_leverage = Symbol.Leverage,
                account_leverage = Account.PreciseLeverage,
                position_count = _positionMetadata.Count,
                skipped_below_minimum_count = _skippedBelowMinimum,
                max_single_position_margin_used = _maxMarginUsed,
                positions = _positionMetadata,
            };

            try
            {
                string path = Path.Combine(Environment.CurrentDirectory, "ETHVolTrendH4.json");
                File.WriteAllText(path, JsonSerializer.Serialize(metadata, new JsonSerializerOptions
                {
                    WriteIndented = true,
                }));
                Print("ETHVolTrendH4 run metadata written to {0}", path);
            }
            catch (Exception exception)
            {
                Print("ETHVolTrendH4 could not write required run metadata: {0}", exception.Message);
                Stop();
            }
        }

        private void OnPositionClosed(PositionClosedEventArgs args)
        {
            Position position = args.Position;
            if (!string.Equals(position.Label, Label, StringComparison.Ordinal) ||
                !string.Equals(position.SymbolName, SymbolName, StringComparison.Ordinal))
                return;

            double lastSwap;
            _lastLoggedSwapByPosition.TryGetValue(position.Id, out lastSwap);
            RecordForwardAudit(new
            {
                schema = "ethvoltrend-execution-audit-v1",
                event_type = "position_closed",
                recorded_at_utc = Server.Time.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                position_id = position.Id,
                side = position.TradeType.ToString(),
                entry_time_utc = position.EntryTime.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                close_observed_time_utc = Server.Time.ToUniversalTime().ToString("O", CultureInfo.InvariantCulture),
                entry_price = position.EntryPrice,
                volume_eth = Symbol.VolumeInUnitsToQuantity(position.VolumeInUnits),
                margin_used_eur = position.Margin,
                symbol_leverage = Symbol.Leverage,
                gross_profit_eur = position.GrossProfit,
                commissions_eur = position.Commissions,
                cumulative_swap_eur = position.Swap,
                net_profit_eur = position.NetProfit,
                swap_nonzero = Math.Abs(position.Swap) >= 1e-8,
                swap_change_since_last_log_eur = position.Swap - lastSwap,
                close_reason = args.Reason.ToString(),
                account_balance_eur = Account.Balance,
            });
            _lastLoggedSwapByPosition.Remove(position.Id);
        }

        private double? ConvertQuoteNotionalToAccountCurrency(double quoteNotional)
        {
            try
            {
                return Symbol.QuoteAsset.Convert(Account.Asset, quoteNotional);
            }
            catch (Exception exception)
            {
                Print("Execution audit could not convert quote notional for the 1:3 margin estimate: {0}", exception.Message);
                return null;
            }
        }

        private bool IsApprovedDemoAccount()
        {
            return !Account.IsLive &&
                   Account.Number == ApprovedDemoAccountNumber &&
                   string.Equals(Account.Asset.Name, "EUR", StringComparison.OrdinalIgnoreCase);
        }

        private void RecordForwardAudit(object record)
        {
            try
            {
                Print("EXEC_AUDIT {0}", JsonSerializer.Serialize(record));
            }
            catch (Exception exception)
            {
                Print("EXEC_AUDIT_SERIALIZATION_ERROR {0}", exception.Message);
            }
        }

        private bool ShouldExit(Position position, int last)
        {
            double close = Bars.ClosePrices[last];
            if (position.TradeType == TradeType.Buy)
                return close <= LowestLow(last, ExitLookback);

            return close >= HighestHigh(last, ExitLookback);
        }

        private double HighestHigh(int last, int lookback)
        {
            double value = double.MinValue;
            for (int i = last - lookback; i < last; i++)
                value = Math.Max(value, Bars.HighPrices[i]);
            return value;
        }

        private double LowestLow(int last, int lookback)
        {
            double value = double.MaxValue;
            for (int i = last - lookback; i < last; i++)
                value = Math.Min(value, Bars.LowPrices[i]);
            return value;
        }

        private static bool IsVolatilityExpanded(double currentAtr, double[] previousAtr)
        {
            if (double.IsNaN(currentAtr) || double.IsInfinity(currentAtr) || currentAtr <= 0)
                return false;
            if (previousAtr == null || previousAtr.Length != VolatilityLookback)
                return false;

            foreach (double value in previousAtr)
            {
                if (double.IsNaN(value) || double.IsInfinity(value) || value <= 0)
                    return false;
            }

            var sorted = (double[])previousAtr.Clone();
            Array.Sort(sorted);
            int middle = sorted.Length / 2;
            double median = (sorted[middle - 1] + sorted[middle]) / 2.0;
            return currentAtr > median;
        }

        private static EntrySignal GetEntrySignal(
            double close,
            double priorTwentyBarHigh,
            double priorTwentyBarLow,
            bool volatilityExpanded)
        {
            if (!volatilityExpanded)
                return EntrySignal.None;
            if (close > priorTwentyBarHigh)
                return EntrySignal.Buy;
            if (close < priorTwentyBarLow)
                return EntrySignal.Sell;
            return EntrySignal.None;
        }

        private static double StopLossPips(double atr, double pipSize)
        {
            if (double.IsNaN(atr) || double.IsInfinity(atr) || atr <= 0 ||
                double.IsNaN(pipSize) || double.IsInfinity(pipSize) || pipSize <= 0)
                return 0;

            return 2.0 * atr / pipSize;
        }
    }
}
