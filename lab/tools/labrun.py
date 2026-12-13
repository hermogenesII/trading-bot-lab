#!/usr/bin/env python3
"""
Run one cTrader backtest through the LabRunner plugin, without the UI.

The plugin watches ~/cAlgo/Data/LabRunner/run.txt. Writing a config with a new
`id` starts exactly one run. The plugin writes the report and a done marker to
~/cAlgo/Data/LabRunner/runs/<id>/.

Usage
    /usr/bin/python3 tools/labrun.py --robot ChannelBreakD1 \
        --symbol EURUSD --timeframe Daily \
        --start 2025-01-01 --end 2025-12-31

    # build first, then run, then freeze the report
    /usr/bin/python3 tools/labrun.py --robot TrendPullbackH4 --build --freeze

Exit codes
    0  run finished with error=None
    2  run finished with an error
    3  no plugin / no done marker before the timeout
"""

import argparse
import datetime
import os
import re
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
LAB_ROOT = os.path.join(HOME, "cAlgo", "Data", "LabRunner")
CONFIG = os.path.join(LAB_ROOT, "run.txt")
STATE = os.path.join(LAB_ROOT, "state.txt")
RUNS = os.path.join(LAB_ROOT, "runs")
BOT_SOURCE_ROOT = os.path.join(HOME, "cAlgo", "Sources", "Robots")

# cTrader display labels and CLI shorthands map to LabRunner.cs tokens here.
TIMEFRAME_TOKENS = {
    "d1": "d1",
    "daily": "d1",
    "h4": "h4",
    "hour4": "h4",
    "h1": "h1",
    "hour1": "h1",
    "hour": "h1",
    "m30": "m30",
    "minute30": "m30",
    "m15": "m15",
    "minute15": "m15",
    "m5": "m5",
    "minute5": "m5",
}


def atomic_write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def normalize_timeframe(display_name):
    key = display_name.strip().lower()
    try:
        return TIMEFRAME_TOKENS[key]
    except KeyError as exc:
        accepted = "d1|daily|h4|h1|hour|m30|m15|m5"
        raise ValueError(
            f"unsupported timeframe {display_name!r}; accepted runner tokens: {accepted}"
        ) from exc


def validate_run_id_format(run_id):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", run_id or ""):
        raise ValueError("run ID must contain only letters, digits, dot, underscore, or hyphen")
    return run_id


def validate_run_id(run_id, state_path=STATE, runs_dir=RUNS):
    validate_run_id_format(run_id)
    if os.path.exists(state_path):
        with open(state_path, encoding="utf-8") as f:
            if f.read().strip() == run_id:
                raise ValueError(f"run ID {run_id!r} was already consumed by LabRunner")
    if os.path.exists(os.path.join(runs_dir, run_id)):
        raise ValueError(f"run ID {run_id!r} already has a LabRunner run folder")
    return run_id


def build_run_config(run_id, robot, symbol, timeframe, start, end, balance, spread, commission):
    validate_run_id_format(run_id)
    token = normalize_timeframe(timeframe)
    return (
        f"id={run_id}\n"
        f"robot={robot}\n"
        f"symbol={symbol}\n"
        f"timeframe={token}\n"
        f"start={start}\n"
        f"end={end}\n"
        f"balance={float(balance)}\n"
        f"spread={float(spread)}\n"
        f"commission={float(commission)}\n"
    )


def build(bot):
    project = os.path.join(BOT_SOURCE_ROOT, bot, bot, f"{bot}.csproj")
    if not os.path.exists(project):
        raise SystemExit(f"no project at {project}")
    dotnet = "/usr/local/share/dotnet/dotnet"
    if not os.path.exists(dotnet):
        raise SystemExit("dotnet not found at /usr/local/share/dotnet/dotnet")
    print(f"building {bot} ...")
    r = subprocess.run([dotnet, "build", "-c", "Release", "-v", "q", project])
    if r.returncode != 0:
        raise SystemExit("build failed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--robot", required=True, help="cBot class name")
    ap.add_argument("--symbol", default="EURUSD")
    ap.add_argument("--timeframe", default="Daily",
                    help="display label or LabRunner token; run.txt always gets the normalized token")
    ap.add_argument("--run-id", help="explicit unique LabRunner run ID")
    ap.add_argument("--start", default="2015-01-01")
    ap.add_argument("--end", default="2025-12-31")
    ap.add_argument("--balance", type=float, default=10000)
    ap.add_argument("--spread", type=float, default=0.3)
    ap.add_argument("--commission", type=float, default=30)
    ap.add_argument("--timeout", type=int, default=3600, help="seconds")
    ap.add_argument("--build", action="store_true", help="dotnet build first")
    ap.add_argument("--freeze", action="store_true", help="freeze with freeze_run.py")
    ap.add_argument("--out", help="freeze output folder")
    ap.add_argument("--force", action="store_true", help="overwrite freeze folder")
    ap.add_argument("--metadata-file",
                    help="JSON artifact to clear before the run and include when freezing")
    ap.add_argument("--metadata-name",
                    help="frozen artifact filename (default: costprobe.json)")
    ap.add_argument("--no-start", action="store_true",
                    help="do not auto-start the LabRunner plugin")
    ap.add_argument("--restart", action="store_true",
                    help="restart cTrader first (needed for a brand-new bot)")
    args = ap.parse_args()

    stamp = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    requested_run_id = args.run_id or f"{stamp}-{args.robot}"
    try:
        run_id = validate_run_id(requested_run_id)
        config = build_run_config(
            run_id, args.robot, args.symbol, args.timeframe, args.start, args.end,
            args.balance, args.spread, args.commission,
        )
    except ValueError as error:
        ap.error(str(error))

    if args.build:
        build(args.robot)

    metadata_file = None
    if args.metadata_file:
        if not args.freeze:
            raise SystemExit("--metadata-file requires --freeze")
        metadata_file = os.path.abspath(os.path.expanduser(args.metadata_file))
        if os.path.exists(metadata_file):
            os.remove(metadata_file)
    elif args.metadata_name:
        raise SystemExit("--metadata-name requires --metadata-file")

    if args.restart:
        pid = subprocess.run(["pgrep", "-f", "Applications/cTrader.app/Contents/MacOS/cTrader.Mac"],
                             capture_output=True, text=True).stdout.split()
        if pid:
            subprocess.run(["kill", "-TERM", pid[0]], check=False)
            time.sleep(5)
        subprocess.run(["open", "-a", "cTrader"], check=False)
        time.sleep(18)

    if not args.no_start:
        ensure = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "labrunner", "ensure_runner.py")
        result = subprocess.run([sys.executable, ensure])
        if result.returncode != 0:
            print("could not start the LabRunner plugin")
            return 3

    atomic_write(CONFIG, config)
    print(f"queued {run_id}")
    print(f"  {args.robot} {args.symbol} {normalize_timeframe(args.timeframe)} "
          f"{args.start} -> {args.end} balance {args.balance}")

    done = os.path.join(RUNS, run_id, "done.txt")
    deadline = time.time() + args.timeout
    while time.time() < deadline:
        if os.path.exists(done):
            break
        time.sleep(2)
    else:
        print(f"\nNo done marker after {args.timeout}s: {done}")
        print("Is the LabRunner plugin instance added and Auto Run enabled?")
        return 3

    status = open(done, encoding="utf-8").read().strip()
    print(f"done: {status}")
    error = "None"
    if "error=" in status:
        error = status.split("error=", 1)[1].strip()

    report = os.path.join(RUNS, run_id, "report.html")
    if error != "None" or not os.path.exists(report):
        print(f"run failed (error={error}); no report at {report}")
        return 2

    print(f"report: {report}")
    if args.freeze:
        cmd = [
            sys.executable,
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "freeze_run.py"),
            "--bot", args.robot,
            "--report", report,
        ]
        if args.out:
            cmd += ["--out", args.out]
        if metadata_file:
            cmd += ["--metadata-file", metadata_file]
            if args.metadata_name:
                cmd += ["--metadata-name", args.metadata_name]
        if args.force:
            cmd += ["--force"]
        r = subprocess.run(cmd)
        return r.returncode

    return 0


if __name__ == "__main__":
    sys.exit(main())
