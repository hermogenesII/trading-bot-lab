#!/usr/bin/env python3
"""
Keep the repo's bot sources and cTrader's deployed copies in step.

cTrader builds from `~/cAlgo/Sources/Robots/<Bot>/<Bot>/<Bot>.cs`; the lab tools
(`labrun.py`, `campaign.py`, `basket.py`, `freeze_run.py`) all read and write
that folder too. The repo holds a mirror at `lab/bots/<Bot>/src/<Bot>.cs`, and
every frozen run holds the exact source it was built from at
`repro/<label>/source.cs`.

Three copies, one of which is truth. This tool makes the drift visible and
fixable:

    --check      deployed != mirror for any bot            -> exit 2
    --deploy     copy the mirror over the deployed source
    --adopt      copy the deployed source back into the mirror

`--check` also reports, per frozen run, whether the source the run was built
from still matches the mirror. That is history, not an error: a run recorded
against an older source is fine, it just means the bot has moved on since.

Usage
    /usr/bin/python3 lab/tools/align.py --check
    /usr/bin/python3 lab/tools/align.py --deploy --bot TrendRiderBot
    /usr/bin/python3 lab/tools/align.py --adopt

Exit codes
    0  everything in step
    1  a bot is missing a source on one side
    2  drift
"""

import argparse
import glob
import hashlib
import os
import re
import shutil
import sys

HOME = os.path.expanduser("~")
BOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bots")
DEPLOYED = os.path.join(HOME, "cAlgo", "Sources", "Robots")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def deployed_path(bot):
    return os.path.join(DEPLOYED, bot, bot, f"{bot}.cs")


def mirror_path(bot):
    return os.path.join(BOTS, bot, "src", f"{bot}.cs")


def bots(only=None):
    names = sorted(
        d for d in os.listdir(BOTS)
        if os.path.isdir(os.path.join(BOTS, d))
    )
    return [n for n in names if only is None or n == only]


def frozen_sources(bot):
    """(label, hash) for every frozen run that recorded its source."""
    out = []
    for path in sorted(glob.glob(os.path.join(BOTS, bot, "repro", "*", "source.cs"))):
        out.append((os.path.basename(os.path.dirname(path)), sha256(path)))
    return out


def implementation_not_authorized(bot):
    """Whether the registration explicitly forbids creating a cBot source."""
    readme = os.path.join(BOTS, bot, "README.md")
    if not os.path.isfile(readme):
        return False
    with open(readme, encoding="utf-8") as f:
        contents = f.read().lower()
    status_forbids_implementation = "blocked before implementation" in contents
    opening = "\n".join(contents.splitlines()[:8])
    explicit_no_source = re.search(r"\bdo not\b.{0,120}\bwrite a cbot\b", opening, re.DOTALL)
    return status_forbids_implementation or explicit_no_source


def check(only=None):
    drift = missing = 0
    for bot in bots(only):
        mirror, dep = mirror_path(bot), deployed_path(bot)

        if not os.path.exists(mirror) and not os.path.exists(dep) and implementation_not_authorized(bot):
            print(f"{bot:22} expected absent  implementation blocked/rejected; no source on either side")
            continue

        if not os.path.exists(mirror):
            print(f"{bot:22} MISSING mirror  {mirror}")
            missing += 1
            continue
        if not os.path.exists(dep):
            print(f"{bot:22} MISSING deployed  {dep}")
            missing += 1
            continue

        m = sha256(mirror)
        d = sha256(dep)
        if m != d:
            print(f"{bot:22} DRIFT  mirror {m[:12]}  deployed {d[:12]}")
            drift += 1
            continue

        runs = frozen_sources(bot)
        stale = [label for label, h in runs if h != m]
        note = f"  ({len(stale)} frozen run(s) built from an older source)" if stale else ""
        print(f"{bot:22} ok  {m[:12]}{note}")

    if missing:
        print(f"\n{missing} bot(s) have a source on only one side.")
        raise SystemExit(1)
    if drift:
        print(f"\n{drift} bot(s) drifted. `--adopt` to take the deployed copy, "
              f"`--deploy` to push the mirror.")
        raise SystemExit(2)
    print("\nall bot sources in step.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    action = ap.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true",
                        help="compare mirror against deployed; exit 2 on drift")
    action.add_argument("--deploy", action="store_true",
                        help="copy the repo mirror over the deployed source")
    action.add_argument("--adopt", action="store_true",
                        help="copy the deployed source back into the mirror")
    ap.add_argument("--bot", help="limit to one bot")
    args = ap.parse_args()

    if args.check:
        check(args.bot)
        return

    for bot in bots(args.bot):
        mirror, dep = mirror_path(bot), deployed_path(bot)
        src, dst = (mirror, dep) if args.deploy else (dep, mirror)
        if not os.path.exists(src):
            print(f"{bot:22} skip  no source at {src}")
            continue
        if os.path.exists(dst) and sha256(src) == sha256(dst):
            print(f"{bot:22} ok    already identical")
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        print(f"{bot:22} {'deployed' if args.deploy else 'adopted'}  {sha256(dst)[:12]}")


if __name__ == "__main__":
    main()
