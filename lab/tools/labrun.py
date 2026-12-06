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
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
LAB_ROOT = os.path.join(HOME, "cAlgo", "Data", "LabRunner")
CONFIG = os.path.join(LAB_ROOT, "run.txt")
RUNS = os.path.join(LAB_ROOT, "runs")
BOT_SOURCE_ROOT = os.path.join(HOME, "cAlgo", "Sources", "Robots")


def atomic_write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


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
    ap.add_argument("--timeframe", default="Daily")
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
    ap.add_argument("--no-start", action="store_true",
                    help="do not auto-start the LabRunner plugin")
    ap.add_argument("--restart", action="store_true",
                    help="restart cTrader first (needed for a brand-new bot)")
    args = ap.parse_args()

    if args.build:
        build(args.robot)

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

    stamp = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{stamp}-{args.robot}"
    config = (
        f"id={run_id}\n"
        f"robot={args.robot}\n"
        f"symbol={args.symbol}\n"
        f"timeframe={args.timeframe}\n"
        f"start={args.start}\n"
        f"end={args.end}\n"
        f"balance={args.balance}\n"
        f"spread={args.spread}\n"
        f"commission={args.commission}\n"
    )

    atomic_write(CONFIG, config)
    print(f"queued {run_id}")
    print(f"  {args.robot} {args.symbol} {args.timeframe} "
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
        if args.force:
            cmd += ["--force"]
        r = subprocess.run(cmd)
        return r.returncode

    return 0


if __name__ == "__main__":
    sys.exit(main())
