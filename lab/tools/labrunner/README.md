# LabRunner — run cTrader backtests without touching the UI

`LabRunner` is a local cTrader **plugin**. It watches a config file, calls
`Backtesting.Start(...)`, and writes the finished HTML/JSON report to a known
folder. `tools/labrun.py` drives it end-to-end: start plugin, queue run, wait,
freeze.

Verified against **cTrader 5.9.162 on macOS 27.3** with
ChannelBreakD1 / EURUSD / D1 / 2025: net **−413.82**, PF **0.281**, 9 trades —
byte-for-byte the same as the frozen manual run.

## Layout

```
~/cAlgo/Sources/Plugins/LabRunner/
    LabRunner.sln
    LabRunner/
        LabRunner.csproj     # compiles against cTrader's runtime cAlgo.API.dll
        LabRunner.cs
~/cAlgo/Sources/Plugins/LabRunner.algo      # built, discovered by cTrader
lab/tools/labrunner/LabRunner.cs   # repo copy (source of truth)
lab/tools/labrunner/ensure_runner.py
lab/tools/labclick/axdrive         # Accessibility driver
```

## Build

```bash
cd ~/cAlgo/Sources/Plugins/LabRunner/LabRunner
/usr/local/share/dotnet/dotnet build -c Release
```

The project must stay nested as `.../LabRunner/LabRunner/`: the SDK build task
derives the `.algo` name from the **parent** directory name.

`LabRunner.csproj` deliberately does **not** compile against the NuGet
reference assembly:

```xml
<PackageReference Include="cTrader.Automate" Version="1.0.21" ExcludeAssets="compile" />
<Reference Include="cAlgo.API">
  <HintPath>/Applications/cTrader.app/Contents/MonoBundle/cAlgo.API.dll</HintPath>
  <Private>false</Private>
</Reference>
```

The 1.0.21 package is newer than the runtime API. Compiling against the package
accepts members that do not exist at runtime and fails late with
`MissingMethodException` inside the plugin (silent from the outside). Two
examples found this way:

| Not in cTrader 5.9.162 runtime | Use instead |
|---|---|
| `BacktestingSettings.Commission` | `CommissionUsdPerMillionUsd` |
| `CommissionType`, `ApplyCommissionAutomatically`, `PreciseConversion` | not present — omit |

`Backtesting.Start(...)` and `AlgoRegistry.Get(...)` **do** exist at runtime.

## Per-session start (no clicks)

cTrader does not auto-start plugins on launch. Every session the plugin switch
must be cycled and the full-access sheet confirmed
(“Plugin requires unlimited access rights” → **Allow**). Both are ordinary
AppKit controls, so `ensure_runner.py` drives them through the AX API:

```bash
/usr/bin/python3 tools/labrunner/ensure_runner.py
```

It opens **Automate → Settings → Plugins**, toggles LabRunner to ON, approves
the request sheet, and waits for `~/cAlgo/Data/LabRunner/ready.txt`.

Why not raw clicks: macOS 27 grants Accessibility per *destination* app. This
agent has `OpenCode → cTrader` (System Settings → Privacy & Security →
System & App Protection Override → OpenCode → cTrader → At Any Time). That
covers the AX API but **not** global `CGEventPost`. `axdrive` therefore presses
controls directly instead of synthesising mouse events.

If AX access is ever revoked, re-add it: the dialog is *“Choose Apps for
OpenCode to Control” → cTrader → At Any Time*. A real `.app` helper
(`tools/labclick/LabClick.app`) is included for requesting the permission from
a bundled process; bare CLI binaries are not registered by macOS 26/27.

## One-command run

```bash
/usr/bin/python3 lab/tools/labrun.py \
  --robot ChannelBreakD1 \
  --symbol EURUSD --timeframe Daily \
  --start 2025-01-01 --end 2025-12-31 \
  --build --freeze
```

`labrun.py`:

1. optionally `dotnet build` the cBot;
2. ensures LabRunner is running (`ensure_runner.py`);
3. writes `~/cAlgo/Data/LabRunner/run.txt` with a new `id`;
4. waits for `runs/<id>/done.txt`;
5. requires `error=None` and `report.html`;
6. optionally calls `freeze_run.py`.

`--no-start` skips step 2. Full run including plugin restart and 9-trade
backtest: ~48 s.

## Config + outputs

```ini
id=20261206T092231Z-ChannelBreakD1
robot=ChannelBreakD1
symbol=EURUSD
timeframe=Daily
start=2025-01-01
end=2025-12-31
balance=10000
spread=0.3
commission=30
```

```
~/cAlgo/Data/LabRunner/ready.txt          # fresh OnStart marker
~/cAlgo/Data/LabRunner/plugin.log         # OnStart / new run / errors
~/cAlgo/Data/LabRunner/runs/<id>/run.txt
~/cAlgo/Data/LabRunner/runs/<id>/params.json  # effective parameter values
~/cAlgo/Data/LabRunner/runs/<id>/report.html
~/cAlgo/Data/LabRunner/runs/<id>/report.json
~/cAlgo/Data/LabRunner/runs/<id>/done.txt   # error=None on success
```

## Limits and safety

- **Defaults only.** `Backtesting.Start` runs the bot with its **default**
  parameter values. This is not a design choice: cTrader **5.9.162 ignores** the
  `parameterValues` argument (reproduced here: three different arrays produced the
  identical 75 trades). The plugin records the defaults it actually used in
  `params.json` so a frozen run cannot claim an override that did not happen.
  Parameter grids are run by `tools/campaign.py`, which rebuilds one reusable
  `Lab_<Bot>_campaign` slot with the values baked in; see `research/campaign.md`.
- **One run at a time.** `ensure_runner.py` restarts the plugin, which would
  abort a backtest in progress. Do not call it concurrently with a run.
- **Demo only.** The plugin can start a backtest; it cannot place a live order.
  The cTrader session is Spotware **Demo**.
- **No fake results.** A run counts only when `done.txt` says `error=None` and
  `report.html` exists.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Plugin row has a warning icon, “Running plugins: 0” | Access request not approved. `ensure_runner.py` cycles the switch and presses Allow. |
| `MissingMethodException` in `plugin.log` | Plugin was compiled against the NuGet reference, not the runtime `cAlgo.API.dll`. Fix the `HintPath`. |
| `axdrive` says “AX access denied” | The destination-scoped grant OpenCode → cTrader is missing. Re-add it in System Settings. |
| LabRunner missing from Plugins | The `.sln` beside the project is required for cTrader to find the source. |
| Build names the `.algo` wrong | Project must be `Plugins/LabRunner/LabRunner/LabRunner.csproj`. |
