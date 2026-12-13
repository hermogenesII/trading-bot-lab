using System;
using System.IO;
using System.Text.Json;
using cAlgo.API;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.None)]
    public class CostProbe : Robot
    {
        private const string Label = "CostProbe";

        protected override void OnStart()
        {
            if (!IsBacktesting)
            {
                Print("CostProbe is backtest-only; no position was opened.");
                Stop();
                return;
            }

            TradeResult trade = ExecuteMarketOrder(
                TradeType.Buy,
                SymbolName,
                Symbol.VolumeInUnitsMin,
                Label);

            var snapshot = new
            {
                recorded_at_utc = DateTime.UtcNow.ToString("O"),
                symbol = SymbolName,
                commission = Symbol.Commission,
                commission_type = Symbol.CommissionType.ToString(),
                swap_long = Symbol.SwapLong,
                swap_short = Symbol.SwapShort,
                swap_calculation_type = Symbol.SwapCalculationType.ToString(),
                lot_size = Symbol.LotSize,
                min_volume_units = Symbol.VolumeInUnitsMin,
                max_volume_units = Symbol.VolumeInUnitsMax,
                volume_step_units = Symbol.VolumeInUnitsStep,
                min_volume_lots = Symbol.VolumeInUnitsToQuantity(Symbol.VolumeInUnitsMin),
                max_volume_lots = Symbol.VolumeInUnitsToQuantity(Symbol.VolumeInUnitsMax),
                volume_step_lots = Symbol.VolumeInUnitsToQuantity(Symbol.VolumeInUnitsStep),
                digits = Symbol.Digits,
                pip_size = Symbol.PipSize,
                leverage = Symbol.Leverage,
                trade = new
                {
                    success = trade.IsSuccessful,
                    error = trade.Error.ToString(),
                    position_id = trade.Position?.Id,
                    volume_units = trade.Position?.VolumeInUnits,
                    volume_lots = trade.Position == null
                        ? (double?)null
                        : Symbol.VolumeInUnitsToQuantity(trade.Position.VolumeInUnits),
                },
            };

            string json = JsonSerializer.Serialize(snapshot, new JsonSerializerOptions
            {
                WriteIndented = true,
            });

            try
            {
                string path = Path.Combine(Environment.CurrentDirectory, "CostProbe.json");
                File.WriteAllText(path, json);
                Print("COSTPROBE_JSON={0}", json.Replace(Environment.NewLine, " "));
                Print("CostProbe metadata written to {0}", path);
            }
            catch (Exception exception)
            {
                Print("CostProbe could not write metadata JSON: {0}", exception.Message);
                Stop();
                return;
            }

            if (!trade.IsSuccessful)
            {
                Print("CostProbe minimum-volume order failed: {0}", trade.Error);
                Stop();
            }
        }

        protected override void OnStop()
        {
            if (!IsBacktesting)
                return;

            foreach (Position position in Positions.FindAll(Label, SymbolName))
                ClosePosition(position);
        }
    }
}
