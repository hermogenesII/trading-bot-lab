// ============================================================================
//  LabRunner.cs — cTrader plugin that runs backtests from a config file
// ----------------------------------------------------------------------------
//  Why: cTrader's Backtesting tab needs manual symbol/timeframe/date/deposit
//  entry, and the agent cannot click the UI. A plugin can call
//  Backtesting.Start(...) directly and hand back the HTML + JSON report.
//
//  One-time setup:
//    1. Algo -> Plugins -> New -> name "LabRunner" -> C# -> From scratch.
//    2. Replace the generated .cs with this file, Build.
//    3. Add an instance, set "Auto Run" = true.
//
//  Then each run is driven by ~/cAlgo/Data/LabRunner/run.txt:
//      id=2026-12-06-01
//      robot=ChannelBreakD1
//      symbol=EURUSD
//      timeframe=Daily
//      start=2015-01-01
//      end=2025-12-31
//      balance=10000
//      spread=0.3
//      commission=30
//
//  The plugin polls the file, runs once per new id, and writes:
//      ~/cAlgo/Data/LabRunner/runs/<id>/report.html
//      ~/cAlgo/Data/LabRunner/runs/<id>/report.json
//      ~/cAlgo/Data/LabRunner/runs/<id>/params.json
//      ~/cAlgo/Data/LabRunner/runs/<id>/run.txt
//      ~/cAlgo/Data/LabRunner/runs/<id>/done.txt
//
//  Parameters: cTrader 5.9.162 ignores the `parameterValues` argument to
//  Backtesting.Start — a run always uses the cBot's declared defaults. The
//  campaign runner therefore bakes each parameter set into a generated
//  variant cBot. Do not add a `param.*` shortcut here: it would silently
//  record a configuration the backtest did not use.
// ============================================================================

using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using cAlgo.API;
using File = System.IO.File;

namespace cAlgo.Plugins
{
    [Plugin(AccessRights = AccessRights.FullAccess)]
    public class LabRunner : Plugin
    {
        [Parameter("Config File (blank = ~/cAlgo/Data/LabRunner/run.txt)", DefaultValue = "")]
        public string ConfigFile { get; set; }

        [Parameter("Poll Seconds", DefaultValue = 5, MinValue = 2)]
        public int PollSeconds { get; set; }

        [Parameter("Auto Run", DefaultValue = true)]
        public bool AutoRun { get; set; }

        private string _configPath;
        private string _statePath;
        private string _root;
        private string _lastRunId;
        private BacktestingProcess _process;

        protected override void OnStart()
        {
            _root = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
                "cAlgo", "Data", "LabRunner");
            Directory.CreateDirectory(_root);

            Log("OnStart");
            File.WriteAllText(
                Path.Combine(_root, "ready.txt"),
                DateTime.UtcNow.ToString("o") + "\tpid=" + Environment.ProcessId);

            _configPath = string.IsNullOrWhiteSpace(ConfigFile)
                ? Path.Combine(_root, "run.txt")
                : ConfigFile;

            _statePath = Path.Combine(_root, "state.txt");
            if (File.Exists(_statePath))
                _lastRunId = File.ReadAllText(_statePath).Trim();

            Log(string.Format("watching {0} every {1}s (auto={2})",
                _configPath, PollSeconds, AutoRun));

            Timer.Start(PollSeconds);
        }

        private void Log(string message)
        {
            try
            {
                File.AppendAllText(
                    Path.Combine(_root, "plugin.log"),
                    DateTime.UtcNow.ToString("o") + "\t" + message + Environment.NewLine);
            }
            catch
            {
                // logging must never break the run
            }
        }

        protected override void OnStop()
        {
            Timer.Stop();
            _process?.Terminate();
            _process = null;
            try { File.Delete(Path.Combine(_root, "ready.txt")); } catch { }
        }

        protected override void OnTimer()
        {
            try
            {
                Tick();
            }
            catch (Exception ex)
            {
                Log("OnTimer exception: " + ex);
            }
        }

        private void Tick()
        {
            if (!AutoRun)
                return;

            // One backtest at a time; the report folder is per bot and would
            // be overwritten by a second concurrent run.
            if (_process != null && !_process.IsCompleted)
                return;

            if (!File.Exists(_configPath))
                return;

            Dictionary<string, string> cfg;
            try
            {
                cfg = ReadConfig(_configPath);
            }
            catch (Exception ex)
            {
                Print("LabRunner: config read failed: {0}", ex.Message);
                return;
            }

            string runId = Get(cfg, "id", "");
            if (string.IsNullOrEmpty(runId) || runId == _lastRunId)
                return;

            _lastRunId = runId;
            Log("new run id " + runId);
            File.WriteAllText(_statePath, runId);

            StartRun(cfg, runId);
        }

        private void StartRun(Dictionary<string, string> cfg, string runId)
        {
            string robotName = Get(cfg, "robot", "");
            string symbol = Get(cfg, "symbol", "EURUSD");

            string outDir = Path.Combine(_root, "runs", runId);
            Log("StartRun begin robot=" + robotName + " symbol=" + symbol + " out=" + outDir);

            if (AlgoRegistry.Get(robotName, AlgoKind.Robot) is not RobotType robotType)
            {
                Print("LabRunner: robot '{0}' not found", robotName);
                Log("robot not found: " + robotName);
                WriteDone(outDir, "robot_not_found");
                return;
            }
            Log("robot resolved: " + robotType.Name + " params=" + robotType.Parameters.Count);

            if (!TryParseTimeFrame(Get(cfg, "timeframe", "Daily"), out TimeFrame tf))
            {
                Print("LabRunner: unknown timeframe '{0}'", Get(cfg, "timeframe", "Daily"));
                WriteDone(outDir, "bad_timeframe");
                return;
            }
            Log("timeframe " + tf);

            var settings = new BacktestingSettings
            {
                StartTimeUtc = ParseUtc(Get(cfg, "start", "2015-01-01")),
                EndTimeUtc = ParseUtc(Get(cfg, "end", "2025-12-31")),
                Balance = ParseDouble(Get(cfg, "balance", "10000")),
                DataMode = BacktestingDataMode.M1,
                SpreadPips = ParseDouble(Get(cfg, "spread", "0.3")),
                CommissionUsdPerMillionUsd = ParseDouble(Get(cfg, "commission", "30"))
            };

            // Backtesting.Start requires the full parameter array, in the
            // robot's declared order. cTrader 5.9.162 ignores the
            // `parameterValues` argument (confirmed by test and vendor forum),
            // so every value here is the robot's declared default. Parameter
            // experiments are run as generated variant cBots with baked
            // defaults; this plugin must never claim an override took effect.
            var parameterValues = new List<object>();
            var effective = new List<KeyValuePair<string, object>>();

            foreach (AlgoParameter parameter in robotType.Parameters)
            {
                parameterValues.Add(parameter.DefaultValue);
                effective.Add(new KeyValuePair<string, object>(parameter.Name, parameter.DefaultValue));
            }

            Directory.CreateDirectory(outDir);
            File.Copy(_configPath, Path.Combine(outDir, "run.txt"), true);
            File.WriteAllText(Path.Combine(outDir, "params.json"), ToJsonObject(effective));
            Log("params " + string.Join(", ", effective.ConvertAll(p => p.Key + "=" + p.Value)));
            Log("calling Backtesting.Start");

            Print("LabRunner: starting {0} {1} {2} {3:yyyy-MM-dd}->{4:yyyy-MM-dd} balance {5}",
                robotName, symbol, tf, settings.StartTimeUtc, settings.EndTimeUtc, settings.Balance);

            try
            {
                _process = Backtesting.Start(robotType, symbol, tf, settings, parameterValues.ToArray());
                _process.Completed += args => OnCompleted(args, outDir);
                Log("Backtesting.Start returned");
            }
            catch (Exception ex)
            {
                Print("LabRunner: start failed: {0}", ex.Message);
                Log("start failed: " + ex);
                WriteDone(outDir, "start_failed: " + ex.Message);
                _process = null;
            }
        }

        private void OnCompleted(BacktestingCompletedEventArgs args, string outDir)
        {
            try
            {
                Directory.CreateDirectory(outDir);

                if (!string.IsNullOrEmpty(args.HtmlReport))
                    File.WriteAllText(Path.Combine(outDir, "report.html"), args.HtmlReport);

                if (!string.IsNullOrEmpty(args.JsonReport))
                    File.WriteAllText(Path.Combine(outDir, "report.json"), args.JsonReport);

                string status = args.Process != null
                    ? args.Process.BacktestingError.ToString()
                    : "unknown";

                File.WriteAllText(
                    Path.Combine(outDir, "done.txt"),
                    DateTime.UtcNow.ToString("o") + "\terror=" + status + "\n");

                Print("LabRunner: done -> {0} (error {1})", outDir, status);
                Log("done error=" + status);
            }
            catch (Exception ex)
            {
                Print("LabRunner: write failed: {0}", ex.Message);
            }
            finally
            {
                _process = null;
            }
        }

        private void WriteDone(string outDir, string status)
        {
            try
            {
                Directory.CreateDirectory(outDir);
                File.WriteAllText(
                    Path.Combine(outDir, "done.txt"),
                    DateTime.UtcNow.ToString("o") + "\terror=" + status + "\n");
            }
            catch (Exception ex)
            {
                Print("LabRunner: done write failed: {0}", ex.Message);
            }
        }

        private static Dictionary<string, string> ReadConfig(string path)
        {
            var d = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);

            foreach (string raw in File.ReadAllLines(path))
            {
                string line = raw.Trim();
                if (line.Length == 0 || line.StartsWith("#"))
                    continue;

                int eq = line.IndexOf('=');
                if (eq <= 0)
                    continue;

                d[line.Substring(0, eq).Trim()] = line.Substring(eq + 1).Trim();
            }

            return d;
        }

        private static string Get(Dictionary<string, string> d, string key, string fallback)
        {
            return d.TryGetValue(key, out string value) && value.Length > 0
                ? value
                : fallback;
        }

        private static double ParseDouble(string s)
        {
            return double.Parse(s, CultureInfo.InvariantCulture);
        }

        private static DateTime ParseUtc(string s)
        {
            return DateTime.Parse(
                s,
                CultureInfo.InvariantCulture,
                DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal);
        }

        private static string ToJsonObject(List<KeyValuePair<string, object>> items)
        {
            var sb = new StringBuilder();
            sb.Append("{\n");

            for (int i = 0; i < items.Count; i++)
            {
                sb.Append("  ");
                sb.Append(JsonString(items[i].Key));
                sb.Append(": ");
                sb.Append(JsonValue(items[i].Value));

                if (i + 1 < items.Count)
                    sb.Append(',');

                sb.Append('\n');
            }

            sb.Append("}\n");
            return sb.ToString();
        }

        private static string JsonValue(object value)
        {
            if (value == null)
                return "null";

            if (value is bool b)
                return b ? "true" : "false";

            if (value is string s)
                return JsonString(s);

            if (value is double d)
                return d.ToString("R", CultureInfo.InvariantCulture);

            if (value is float f)
                return f.ToString("R", CultureInfo.InvariantCulture);

            if (value is int || value is long || value is short || value is byte)
                return Convert.ToString(value, CultureInfo.InvariantCulture);

            if (value.GetType().IsEnum)
                return JsonString(value.ToString());

            return JsonString(Convert.ToString(value, CultureInfo.InvariantCulture));
        }

        private static string JsonString(string s)
        {
            var sb = new StringBuilder("\"");

            foreach (char c in s)
            {
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    default:
                        if (c < 0x20)
                            sb.Append("\\u").Append(((int)c).ToString("x4"));
                        else
                            sb.Append(c);
                        break;
                }
            }

            sb.Append('"');
            return sb.ToString();
        }

        private static bool TryParseTimeFrame(string s, out TimeFrame tf)
        {
            switch (s.Trim().ToLowerInvariant())
            {
                case "d1":
                case "daily":
                    tf = TimeFrame.Daily;
                    return true;
                case "h4":
                    tf = TimeFrame.Hour4;
                    return true;
                case "h1":
                case "hour":
                    tf = TimeFrame.Hour;
                    return true;
                case "m30":
                    tf = TimeFrame.Minute30;
                    return true;
                case "m15":
                    tf = TimeFrame.Minute15;
                    return true;
                case "m5":
                    tf = TimeFrame.Minute5;
                    return true;
                default:
                    tf = TimeFrame.Daily;
                    return false;
            }
        }
    }
}
