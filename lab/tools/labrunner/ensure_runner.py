#!/usr/bin/env python3
"""
Make sure the LabRunner plugin is running inside cTrader.

cTrader 5.9.162 does not auto-start plugins on launch: every session the plugin
switch must be cycled and the full-access "Allow" sheet confirmed. Those are
normal AppKit controls, so the AX driver clicks them.

Usage
    /usr/bin/python3 tools/labrunner/ensure_runner.py
    /usr/bin/python3 tools/labrunner/ensure_runner.py --timeout 60

Exit codes
    0  plugin is running (ready.txt written after we started it)
    3  could not start the plugin
"""

import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
AXDRIVE = os.path.join(os.path.dirname(HERE), "labclick", "axdrive")
HOME = os.path.expanduser("~")
ROOT = os.path.join(HOME, "cAlgo", "Data", "LabRunner")
READY = os.path.join(ROOT, "ready.txt")
CTRADER_PATTERN = "Applications/cTrader.app/Contents/MacOS/cTrader.Mac"


def ax(*args):
    return subprocess.run(
        [AXDRIVE, *args],
        capture_output=True,
        text=True,
    )


def ctrader_pid():
    result = subprocess.run(
        ["pgrep", "-f", CTRADER_PATTERN],
        capture_output=True,
        text=True,
    )
    pids = result.stdout.split()
    return int(pids[0]) if pids else None


def open_ctrader():
    subprocess.run(["open", "-a", "cTrader"], check=False)
    for _ in range(60):
        if ctrader_pid():
            break
        time.sleep(1)
    # The AX tree only exists once the main window has loaded.
    time.sleep(12)


def ready_after(stamp):
    try:
        return os.path.getmtime(READY) >= stamp - 1
    except OSError:
        return False


def ctrader_elapsed_seconds(pid):
    """Seconds since this cTrader process started, from `ps -o etime=`."""
    result = subprocess.run(
        ["ps", "-p", str(pid), "-o", "etime="],
        capture_output=True,
        text=True,
    )
    raw = result.stdout.strip()
    if not raw:
        return None

    days = 0
    if "-" in raw:
        day_part, raw = raw.split("-", 1)
        days = int(day_part)

    parts = [int(value) for value in raw.split(":")]
    if len(parts) == 2:
        hours, minutes, seconds = 0, parts[0], parts[1]
    elif len(parts) == 3:
        hours, minutes, seconds = parts
    else:
        return None

    return days * 86400 + hours * 3600 + minutes * 60 + seconds


def plugin_is_current(pid):
    """True when ready.txt was written by this cTrader instance.

    Toggling a plugin that is already running can open a modal sheet and hang
    the AX driver. The file is deleted on a normal plugin stop, but a hard
    crash can leave it behind, so compare its age with the process age.
    """
    try:
        ready_age = time.time() - os.path.getmtime(READY)
    except OSError:
        return False

    elapsed = ctrader_elapsed_seconds(pid)
    if elapsed is None:
        return False

    return ready_age <= elapsed + 5


def ensure(timeout=45, verbose=True, force_toggle=False):
    def say(message):
        if verbose:
            print(message)

    pid = ctrader_pid()
    if not pid:
        say("cTrader is not running; opening it ...")
        open_ctrader()
        pid = ctrader_pid()

    if pid and not force_toggle and plugin_is_current(pid):
        say("LabRunner is already running")
        return True

    # Open (or focus) Automate -> Settings -> Plugins. The toolbar button is
    # always on the main window and is the only way in without menu search.
    opened = False
    for _ in range(10):
        result = ax("press-text", "Running plugins:")
        if result.returncode == 0:
            opened = True
            break
        time.sleep(2)
    if not opened:
        print("could not open the Plugins settings panel")
        return False
    time.sleep(1.5)

    stamp = time.time()
    result = ax("toggle-plugin", "LabRunner")
    say(result.stdout.strip() or result.stderr.strip())
    if result.returncode != 0:
        return False

    # The first start of a session asks for unlimited access rights.
    for _ in range(15):
        allow = ax("sheet-allow")
        if allow.returncode == 0:
            say("approved the plugin access request")
            break
        time.sleep(1)

    deadline = time.time() + timeout
    while time.time() < deadline:
        if ready_after(stamp):
            say("LabRunner is ready")
            return True
        time.sleep(1)

    print(f"LabRunner did not report ready within {timeout}s")
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeout", type=int, default=45)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--force-toggle", action="store_true",
                    help="cycle the plugin even when it already reports ready")
    args = ap.parse_args()
    return 0 if ensure(args.timeout, verbose=not args.quiet,
                       force_toggle=args.force_toggle) else 3


if __name__ == "__main__":
    sys.exit(main())
