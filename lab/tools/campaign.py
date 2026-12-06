#!/usr/bin/env python3
"""
Run a pre-registered parameter campaign through LabRunner.

A campaign is one strategy, a capped grid of parameter sets, and a screen
period. Each parameter set is baked into the defaults of a **generated slot
cBot** because cTrader 5.9.162 ignores the `parameterValues` argument to
`Backtesting.Start` (confirmed by test and vendor forum reports). All
configurations reuse one installed slot, `Lab_<Bot>_campaign`: rebuilding an
existing slot makes cTrader reload the new defaults without a restart. The
builder proves the reload took effect by comparing the run's recorded
parameters with the requested ones, and aborts on a mismatch.

Only the best screen-passing configurations are allowed to touch the
out-of-sample period. Every result is appended to a JSONL registry, so the
answer to "which configuration is consistent?" is a query, not a memory.

Usage
    # validate a spec without running anything
    /usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json --dry-run

    # run the screen, advance the top 3 to the OOS period
    /usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json

    # smoke test: first two configs only
    /usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json --limit 2

    # sandbox: write everything under /tmp/campaign-test, leave research untouched
    /usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json \
        --sandbox /tmp/campaign-test

    # exercise the OOS path even when the screen fails (sandbox only)
    /usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json \
        --sandbox /tmp/campaign-test --plumbing-test

Spec (JSON)
    {
      "campaign": "channel-break-screen-1",
      "bot": "ChannelBreakD1",
      "symbol": "EURUSD",
      "timeframe": "D1",
      "balance": 10000,
      "spread": 0.3,
      "commission": 30,
      "screen": {"start": "2025-01-01", "end": "2025-12-31"},
      "oos":    {"start": "2015-01-01", "end": "2024-12-31"},
      "max_configs": 12,
      "advance": 3,
      "auto_advance": true,
      "gates": {"screen_pf": 1.0, "oos_pf": 1.2, "oos_max_dd_pct": 15.0,
                "oos_top3_pct": 50.0, "min_trades": 100, "min_positive_years": 2},
      "grid": [
        {"label": "entry10-exit5", "params": {"EntryPeriod": 10, "ExitPeriod": 5}},
        {"label": "entry20-exit10", "params": {"EntryPeriod": 20, "ExitPeriod": 10}}
      ]
    }

Exit codes
    0  campaign finished (individual configurations may still be rejected)
    2  a run failed, or the spec is invalid
    3  the LabRunner plugin could not be started
"""

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
HOME = os.path.expanduser("~")
LABRUN = os.path.join(HERE, "labrun.py")
ENSURE = os.path.join(HERE, "labrunner", "ensure_runner.py")
ROBOTS = os.path.join(HOME, "cAlgo", "Sources", "Robots")
DOTNET = "/usr/local/share/dotnet/dotnet"
REGISTRY = os.path.join(LAB, "research", "runs.jsonl")
REPORT_DIR = os.path.join(LAB, "research", "campaigns")
LEADERBOARD = os.path.join(LAB, "research", "leaderboard.md")

DEFAULT_GATES = {
    "screen_pf": 1.0,
    "oos_pf": 1.2,
    "oos_max_dd_pct": 15.0,
    "oos_top3_pct": 50.0,
    "min_trades": 100,
    "min_positive_years": 2,
}

LABEL_RE = re.compile(r"^[A-Za-z0-9._-]+$")


# --------------------------------------------------------------------- spec

def load_spec(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate_spec(spec):
    errors = []

    for key in ("campaign", "bot", "symbol", "timeframe", "screen", "grid"):
        if key not in spec:
            errors.append(f"missing '{key}'")

    if errors:
        return errors

    if not isinstance(spec["screen"], dict):
        errors.append("screen must be an object with start and end")
    for key in ("start", "end"):
        if isinstance(spec["screen"], dict) and key not in spec["screen"]:
            errors.append(f"screen.{key} is required")

    if "oos" in spec and not isinstance(spec["oos"], dict):
        errors.append("oos must be an object with start and end")
    if isinstance(spec.get("oos"), dict):
        for key in ("start", "end"):
            if key not in spec["oos"]:
                errors.append(f"oos.{key} is required")

    grid = spec["grid"]
    if not isinstance(grid, list) or not grid:
        errors.append("grid must be a non-empty list")
        return errors

    def as_int(value, fallback, name):
        if value is None:
            return fallback
        if isinstance(value, bool) or not isinstance(value, int):
            errors.append(f"{name} must be an integer")
            return fallback
        return value

    max_configs = as_int(spec.get("max_configs"), 12, "max_configs")
    if max_configs > 12:
        errors.append(
            f"max_configs is {max_configs}; the lab cap is 12. A larger grid is a "
            "different, later campaign."
        )
    if len(grid) > max_configs:
        errors.append(
            f"grid has {len(grid)} configurations; max_configs is {max_configs}. "
            "Split the idea into another pre-registered campaign instead."
        )

    advance = as_int(spec.get("advance"), 3, "advance")
    if advance < 1:
        errors.append("advance must be at least 1")
    if advance > 3:
        errors.append(
            f"advance is {advance}; the lab cap is 3. Advancing more turns the "
            "campaign into a fishing trip."
        )

    if not os.path.exists(base_source(spec.get("bot", ""))):
        errors.append(f"no cBot source for '{spec.get('bot')}' under {ROBOTS}")

    seen_labels = set()
    for i, item in enumerate(grid):
        label = item.get("label")
        if not label:
            errors.append(f"grid[{i}] has no label")
            continue
        if not LABEL_RE.match(label):
            errors.append(f"grid[{i}] label '{label}' has invalid characters")
        if label in seen_labels:
            errors.append(f"duplicate label '{label}'")
        seen_labels.add(label)
        if not isinstance(item.get("params", {}), dict):
            errors.append(f"grid[{i}].params must be an object")

    if "gates" in spec and not isinstance(spec["gates"], dict):
        errors.append("gates must be an object")

    if spec.get("auto_advance", True) and "oos" not in spec:
        errors.append("auto_advance is on but no 'oos' period is defined")

    return errors


def gates_for(spec):
    gates = dict(DEFAULT_GATES)
    gates.update(spec.get("gates", {}))
    return gates


# --------------------------------------------------------------- variants

def sanitize(text):
    value = re.sub(r"[^A-Za-z0-9_]", "_", text)
    value = re.sub(r"_+", "_", value).strip("_")
    if not value or not value[0].isalpha():
        value = "v_" + value
    return value


def base_source(bot):
    return os.path.join(ROBOTS, bot, bot, f"{bot}.cs")


def variant_name(bot):
    """One reusable slot per strategy.

    Rebuilding an existing slot makes cTrader reload the new defaults without a
    restart (verified: EntryPeriod 20 -> 9 trades, 55 -> 6 trades in the same
    session). So a whole campaign reuses one installed bot, `Lab_<Bot>_campaign`,
    instead of leaving one robot per configuration in the algo list.
    """
    return f"Lab_{sanitize(bot)}_campaign"[:64]


def format_default(value, old_token):
    old_is_float = (
        "." in old_token
        or "e" in old_token.lower()
        or old_token.lower().endswith(("d", "f", "m"))
    )

    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        # Keep a double parameter double: 2 -> 2.0 when the original is 2.0.
        return repr(float(value)) if old_is_float else str(value)
    if isinstance(value, float):
        return repr(value)
    text = str(value)
    if old_token.startswith('"'):
        return json.dumps(text)
    # Bare token: enum or another C# expression.
    return text


def replace_default(source, name, value):
    lines = source.splitlines()

    for i, line in enumerate(lines):
        if not re.search(rf"\b{re.escape(name)}\s*\{{\s*get;\s*set;\s*\}}", line):
            continue
        if "public" not in line:
            continue

        for j in range(i, max(-1, i - 6), -1):
            match = re.search(r"DefaultValue\s*=\s*([^,\]]+)", lines[j])
            if "[Parameter(" in lines[j] and match:
                old = match.group(1).strip()
                new = format_default(value, old)
                lines[j] = lines[j][: match.start(1)] + new + lines[j][match.end(1):]
                return "\n".join(lines) + ("\n" if source.endswith("\n") else "")

    raise ValueError(
        f"parameter '{name}' not found next to a [Parameter] attribute"
    )


def render_variant(spec, config, base_bot):
    variant = variant_name(base_bot)
    source = open(base_source(base_bot), encoding="utf-8").read()

    # Rename the class, the position label and the log strings together.
    source = source.replace(base_bot, variant)

    for name, value in config.get("params", {}).items():
        source = replace_default(source, name, value)

    params_text = ", ".join(f"{k}={v}" for k, v in config.get("params", {}).items())
    header = (
        "// ============================================================================\n"
        "//  GENERATED by tools/campaign.py — do not edit.\n"
        f"//  Campaign: {spec['campaign']}\n"
        f"//  Config:   {config['label']}\n"
        f"//  Base:     {base_bot}\n"
        f"//  Params:   {params_text or 'defaults'}\n"
        "//\n"
        "//  cTrader 5.9.162 ignores Backtesting.Start parameterValues, so the\n"
        "//  configuration is baked into the defaults of the reusable\n"
        "//  Lab_<Bot>_campaign slot. The canonical strategy stays in the base\n"
        "//  cBot; this file is a generated build artifact.\n"
        "// ============================================================================\n\n"
    )
    return variant, header + source


def write_variant(variant, source_text):
    project_dir = os.path.join(ROBOTS, variant, variant)
    os.makedirs(project_dir, exist_ok=True)

    with open(os.path.join(project_dir, f"{variant}.cs"), "w", encoding="utf-8") as f:
        f.write(source_text)

    with open(os.path.join(project_dir, f"{variant}.csproj"), "w", encoding="utf-8") as f:
        f.write(
            "<Project Sdk=\"Microsoft.NET.Sdk\">\n"
            "  <PropertyGroup>\n"
            "    <TargetFramework>net6.0</TargetFramework>\n"
            "  </PropertyGroup>\n"
            "  <ItemGroup>\n"
            "    <PackageReference Include=\"cTrader.Automate\" Version=\"1.0.21\" ExcludeAssets=\"compile\" />\n"
            "    <Reference Include=\"cAlgo.API\">\n"
            "      <HintPath>/Applications/cTrader.app/Contents/MonoBundle/cAlgo.API.dll</HintPath>\n"
            "      <Private>false</Private>\n"
            "    </Reference>\n"
            "  </ItemGroup>\n"
            "</Project>\n"
        )

    guid = str(uuid.uuid4())
    with open(os.path.join(ROBOTS, variant, f"{variant}.sln"), "w", encoding="utf-8") as f:
        f.write(
            "\nMicrosoft Visual Studio Solution File, Format Version 12.00\n"
            "# Visual Studio Version 16\n"
            "VisualStudioVersion = 16.0.30011.22\n"
            "MinimumVisualStudioVersion = 10.0.40219.1\n"
            f"Project(\"{{FAE04EC0-301F-11D3-BF4B-00C04F79EFBC}}\") = \"{variant}\", "
            f"\"{variant}\\{variant}.csproj\", \"{{{guid}}}\"\n"
            "EndProject\n"
            "Global\n"
            "\tGlobalSection(SolutionConfigurationPlatforms) = preSolution\n"
            "\t\tDebug|Any CPU = Debug|Any CPU\n"
            "\t\tRelease|Any CPU = Release|Any CPU\n"
            "\tEndGlobalSection\n"
            "\tGlobalSection(ProjectConfigurationPlatforms) = postSolution\n"
            f"\t\t{{{guid}}}.Debug|Any CPU.ActiveCfg = Debug|Any CPU\n"
            f"\t\t{{{guid}}}.Debug|Any CPU.Build.0 = Debug|Any CPU\n"
            f"\t\t{{{guid}}}.Release|Any CPU.ActiveCfg = Release|Any CPU\n"
            f"\t\t{{{guid}}}.Release|Any CPU.Build.0 = Release|Any CPU\n"
            "\tEndGlobalSection\n"
            "\tGlobalSection(SolutionProperties) = preSolution\n"
            "\t\tHideSolutionNode = FALSE\n"
            "\tEndGlobalSection\n"
            "EndGlobal\n"
        )

    return project_dir


def build_variant(variant):
    project = os.path.join(ROBOTS, variant, variant, f"{variant}.csproj")
    result = subprocess.run(
        [DOTNET, "build", "-c", "Release", "-v", "q", project],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        return False, (result.stdout or "") + (result.stderr or "")
    if not os.path.exists(os.path.join(ROBOTS, f"{variant}.algo")):
        return False, f"build succeeded but {ROBOTS}/{variant}.algo is missing"
    return True, ""


def restart_ctrader():
    pids = subprocess.run(
        ["pgrep", "-f", "Applications/cTrader.app/Contents/MacOS/cTrader.Mac"],
        capture_output=True, text=True,
    ).stdout.split()
    if pids:
        subprocess.run(["kill", "-TERM", pids[0]], check=False)
        time.sleep(5)
    subprocess.run(["open", "-a", "cTrader"], check=False)
    time.sleep(18)


# ------------------------------------------------------------------ running

def period_label(period, symbol, timeframe, label):
    start = datetime.date.fromisoformat(period["start"])
    end = datetime.date.fromisoformat(period["end"])
    years = f"{start.year}" if start.year == end.year else f"{start.year}-{end.year}"
    return f"{years}-{symbol.lower()}-{timeframe.lower()}-{label}"


def run_config(robot, spec, period, out_dir):
    cmd = [
        sys.executable, LABRUN,
        "--robot", robot,
        "--symbol", spec["symbol"],
        "--timeframe", spec["timeframe"],
        "--start", period["start"],
        "--end", period["end"],
        "--balance", str(spec.get("balance", 10000)),
        "--spread", str(spec.get("spread", 0.3)),
        "--commission", str(spec.get("commission", 30)),
        "--timeout", "900",
        "--no-start",
        "--freeze",
        "--out", out_dir,
        "--force",
    ]

    print(f"  running {robot} ...", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    output = (result.stdout or "") + (result.stderr or "")

    if result.returncode != 0:
        return None, output

    summary_path = os.path.join(out_dir, "summary.json")
    if not os.path.exists(summary_path):
        return None, output + f"\nmissing {summary_path}"

    with open(summary_path, encoding="utf-8") as f:
        return json.load(f), output


# ----------------------------------------------------------------- scoring

def metrics_from(summary):
    yearly = summary.get("yearly", {})
    return {
        "net": summary["net"],
        "gross": summary["gross_before_costs"],
        "pf": summary["profit_factor"],
        "trades": summary["trades"],
        "max_dd_pct": abs(summary["max_drawdown_pct"]),
        "top3_pct": summary.get("top3_wins_pct_of_gross_profit"),
        "green_months": summary["green_months"],
        "total_months": summary["total_months"],
        "yearly": {year: row["net"] for year, row in sorted(yearly.items())},
        "positive_years": sum(1 for row in yearly.values() if row["net"] > 0),
        "total_years": len(yearly),
        "checks_ok": all(summary["checks"].values()),
    }


def screen_gate(metrics, gates):
    reasons = []
    if metrics["net"] <= 0:
        reasons.append("net <= 0")
    if metrics["gross"] <= 0:
        reasons.append("gross <= 0")
    if (metrics["pf"] or 0) < gates["screen_pf"]:
        reasons.append(f"pf < {gates['screen_pf']}")
    if not metrics["checks_ok"]:
        reasons.append("report checks failed")
    return len(reasons) == 0, reasons


def oos_gate(metrics, gates):
    reasons = []
    if metrics["net"] <= 0:
        reasons.append("net <= 0")
    if metrics["gross"] <= 0:
        reasons.append("gross <= 0")
    if (metrics["pf"] or 0) < gates["oos_pf"]:
        reasons.append(f"pf < {gates['oos_pf']}")
    if metrics["max_dd_pct"] > gates["oos_max_dd_pct"]:
        reasons.append(f"max dd > {gates['oos_max_dd_pct']}%")
    if metrics["top3_pct"] is not None and metrics["top3_pct"] > gates["oos_top3_pct"]:
        reasons.append(f"top-3 wins > {gates['oos_top3_pct']}% of gross profit")
    if metrics["positive_years"] < gates["min_positive_years"]:
        reasons.append(
            f"only {metrics['positive_years']}/{metrics['total_years']} positive years"
        )
    if not metrics["checks_ok"]:
        reasons.append("report checks failed")
    return len(reasons) == 0, reasons


def stale_params(summary, requested):
    """cTrader must have reloaded the rebuilt defaults; prove it, don't assume."""
    actual = summary.get("parameters") or {}
    bad = []
    for name, expected in requested.items():
        got = actual.get(name)
        same = (float(expected) == float(got)
                if isinstance(expected, (int, float)) and isinstance(got, (int, float))
                else expected == got)
        if not same:
            bad.append(f"{name}: expected {expected}, got {got}")
    return bad


def classify(record, gates):
    if record.get("run_error"):
        return "error"
    if not record["screen"]["pass"]:
        return "rejected"
    if record.get("oos") is None:
        return "screen-pass"
    if not record["oos"]["pass"]:
        return "rejected-oos"
    if record["oos"]["metrics"]["trades"] < gates["min_trades"]:
        return "needs-more-data"
    return "candidate"


# ------------------------------------------------------------------ output

def append_registry(path, record):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True) + "\n")


def load_registry(path):
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def display_path(path, base):
    """Keep report links short without producing ../../../../ chains."""
    full = os.path.abspath(path)
    root = os.path.abspath(base)
    if full == root or full.startswith(root + os.sep):
        return os.path.relpath(full, root)
    return full


def write_report(path, spec, records, gates, errors, base=LAB):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lines = []
    a = lines.append

    a(f"# Campaign — {spec['campaign']}")
    a("")
    if any(r.get("plumbing_test") for r in records):
        a("> **PLUMBING TEST — not research evidence.** The screen gate was "
          "bypassed on purpose to exercise the OOS path. These records are "
          "tagged `plumbing_test` and live outside the research registry.")
        a("")
    a(f"- Bot: `{spec['bot']}` (reusable slot `{variant_name(spec['bot'])}`, rebuilt per configuration)")
    a(f"- Market: {spec['symbol']} {spec['timeframe']}")
    a(f"- Screen: {spec['screen']['start']} → {spec['screen']['end']}")
    if spec.get("oos"):
        a(f"- Out of sample: {spec['oos']['start']} → {spec['oos']['end']}")
    a(f"- Grid: {len(spec['grid'])} configurations (cap {spec.get('max_configs', 12)})")
    a(f"- Advance: {spec.get('advance', 3)}")
    a(f"- Gates: screen PF ≥ {gates['screen_pf']}; OOS PF ≥ {gates['oos_pf']}, "
      f"DD ≤ {gates['oos_max_dd_pct']}%, top-3 wins ≤ {gates['oos_top3_pct']}% of gross, "
      f"≥ {gates['min_positive_years']} positive years, ≥ {gates['min_trades']} OOS trades "
      "for `candidate`")
    a("")
    a("Selection note: configurations are ranked on the screen period only. "
      "A winner here is a hypothesis, and the grid size is part of the result. "
      "Do not re-tune after the OOS period is seen.")
    a("")

    a("## Screen")
    a("")
    a("| Config | Parameters | Net | Gross | PF | Trades | Max DD | Status |")
    a("|---|---|---:|---:|---:|---:|---:|---|")
    for record in records:
        m = record["screen"]["metrics"]
        status = "pass" if record["screen"]["pass"] else "reject: " + "; ".join(record["screen"]["reasons"])
        params = ", ".join(f"{k}={v}" for k, v in record["params"].items()) or "defaults"
        a(f"| {record['config']} | {params} | {m['net']:.2f} | {m['gross']:.2f} | "
          f"{m['pf'] or 0:.3f} | {m['trades']} | {m['max_dd_pct']:.2f}% | {status} |")
    a("")

    advanced = [r for r in records if r.get("oos")]
    if advanced:
        a("## Out of sample")
        a("")
        a("| Config | Net | Gross | PF | Trades | Max DD | Positive years | Status |")
        a("|---|---:|---:|---:|---:|---:|---:|---|")
        for record in advanced:
            m = record["oos"]["metrics"]
            status = "pass" if record["oos"]["pass"] else "reject: " + "; ".join(record["oos"]["reasons"])
            a(f"| {record['config']} | {m['net']:.2f} | {m['gross']:.2f} | "
              f"{m['pf'] or 0:.3f} | {m['trades']} | {m['max_dd_pct']:.2f}% | "
              f"{m['positive_years']}/{m['total_years']} | {status} |")
        a("")

    a("## Tiers")
    a("")
    a("| Config | Tier | Screen repro | OOS repro |")
    a("|---|---|---|---|")
    for record in records:
        a(f"| {record['config']} | {record['tier']} | "
          f"`{display_path(record['screen']['repro'], base)}` | "
          + (f"`{display_path(record['oos']['repro'], base)}`" if record.get("oos") else "—")
          + " |")
    a("")

    if errors:
        a("## Errors")
        a("")
        for error in errors:
            a(f"- {error}")
        a("")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def write_leaderboard(path, registry):
    tier_rank = {
        "candidate": 0,
        "needs-more-data": 1,
        "screen-pass": 2,
        "rejected-oos": 3,
        "rejected": 4,
        "error": 5,
    }

    latest = {}
    for record in registry:
        latest[(record["campaign"], record["config"])] = record

    rows = sorted(
        latest.values(),
        key=lambda r: (
            tier_rank.get(r.get("tier"), 9),
            -(r.get("oos") or r["screen"])["metrics"]["net"],
        ),
    )

    os.makedirs(os.path.dirname(path), exist_ok=True)
    lines = [
        "# Campaign leaderboard",
        "",
        "Generated from `research/runs.jsonl`. One row per configuration; the latest",
        "run of a campaign/config wins. Screen-only rows are not evidence.",
        "",
        "| Campaign | Bot | Config | Screen net | Screen PF | OOS net | OOS PF | Tier |",
        "|---|---|---|---:|---:|---:|---:|---|",
    ]

    for record in rows:
        screen = record["screen"]["metrics"]
        oos = (record.get("oos") or {}).get("metrics")
        lines.append(
            f"| {record['campaign']} | {record['bot']} | {record['config']} | "
            f"{screen['net']:.2f} | {screen['pf'] or 0:.3f} | "
            + (f"{oos['net']:.2f} | {oos['pf'] or 0:.3f} |" if oos else "— | — |")
            + f" {record.get('tier', '?')} |"
        )

    lines.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


# -------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--spec", required=True, help="campaign JSON spec")
    ap.add_argument("--dry-run", action="store_true", help="validate and print the plan")
    ap.add_argument("--limit", type=int, help="run only the first N configurations")
    ap.add_argument("--skip-oos", action="store_true", help="do not run the OOS period")
    ap.add_argument("--sandbox", help="redirect repro/registry/report under this folder")
    ap.add_argument("--plumbing-test", action="store_true",
                    help="sandbox only: bypass the screen gate to exercise the OOS path; "
                         "records are tagged and are not research evidence")
    args = ap.parse_args()

    if args.plumbing_test and not args.sandbox:
        print("--plumbing-test requires --sandbox; refusing to write test records "
              "into the research registry")
        return 2

    if os.path.basename(args.spec).startswith("_") and not args.sandbox and not args.dry_run:
        print(f"{os.path.basename(args.spec)} is a template; run it with --sandbox "
              "or copy it to campaigns/<strategy>-<idea>.json first")
        return 2

    spec = load_spec(args.spec)
    errors = validate_spec(spec)
    if errors:
        for error in errors:
            print(f"spec error: {error}")
        return 2

    gates = gates_for(spec)
    grid = spec["grid"][: args.limit] if args.limit else spec["grid"]
    advance = int(spec.get("advance", 3))
    auto_advance = spec.get("auto_advance", True) and not args.skip_oos

    if args.sandbox:
        sandbox = os.path.abspath(os.path.expanduser(args.sandbox))
        out_root = os.path.join(sandbox, "repro")
        registry_path = os.path.join(sandbox, "runs.jsonl")
        report_path = os.path.join(sandbox, "campaigns", f"{spec['campaign']}.md")
        leaderboard_path = os.path.join(sandbox, "leaderboard.md")
    else:
        out_root = os.path.join(LAB, spec["bot"], "repro")
        registry_path = REGISTRY
        report_path = os.path.join(REPORT_DIR, f"{spec['campaign']}.md")
        leaderboard_path = LEADERBOARD

    print(f"campaign: {spec['campaign']}")
    print(f"  bot: {spec['bot']} {spec['symbol']} {spec['timeframe']}")
    print(f"  screen: {spec['screen']['start']} -> {spec['screen']['end']}")
    if spec.get("oos"):
        print(f"  oos: {spec['oos']['start']} -> {spec['oos']['end']}")
    print(f"  grid: {len(grid)} (cap {spec.get('max_configs', 12)}), advance {advance}")

    if args.dry_run:
        print("dry run; no variants built and no backtests started")
        print(f"  slot: {variant_name(spec['bot'])} (reused by every configuration)")
        for config in grid:
            params = ", ".join(f"{k}={v}" for k, v in config.get("params", {}).items()) or "defaults"
            print(f"  - {config['label']}: {params}")
        return 0

    variant = variant_name(spec["bot"])
    was_indexed = os.path.exists(os.path.join(ROBOTS, f"{variant}.algo"))
    records = []

    def prepare(config):
        """Bake one configuration into the slot and build it."""
        try:
            _, source_text = render_variant(spec, config, spec["bot"])
        except ValueError as exc:
            return False, f"{config['label']}: {exc}"
        write_variant(variant, source_text)
        return build_variant(variant)

    print(f"\nslot: {variant}" + ("" if was_indexed else " (new; one cTrader restart)"))

    for index, config in enumerate(grid):
        print(f"\n[{config['label']}]")
        ok, output = prepare(config)
        if not ok:
            print(output)
            errors.append(f"{config['label']}: variant build failed")
            return 2

        if index == 0:
            if not was_indexed:
                print("restarting cTrader so the new slot is indexed ...")
                restart_ctrader()
            result = subprocess.run([sys.executable, ENSURE])
            if result.returncode != 0:
                print("could not start the LabRunner plugin")
                errors.append("LabRunner plugin could not be started")
                return 3

        period = spec["screen"]
        out_dir = os.path.join(
            out_root, period_label(period, spec["symbol"], spec["timeframe"], config["label"])
        )

        summary, output = run_config(variant, spec, period, out_dir)
        if summary is None:
            print(output)
            errors.append(f"{config['label']}: screen run failed; stopping campaign")
            break

        mismatch = stale_params(summary, config.get("params", {}))
        if mismatch:
            print("stale configuration: " + "; ".join(mismatch))
            errors.append(f"{config['label']}: cTrader ran stale defaults: " + "; ".join(mismatch))
            break

        metrics = metrics_from(summary)
        passed, reasons = screen_gate(metrics, gates)
        if args.plumbing_test:
            passed, reasons = True, []

        record = {
            "ts": datetime.datetime.utcnow().isoformat() + "Z",
            "campaign": spec["campaign"],
            "plumbing_test": args.plumbing_test,
            "bot": spec["bot"],
            "variant": variant,
            "config": config["label"],
            "params": config.get("params", {}),
            "symbol": spec["symbol"],
            "timeframe": spec["timeframe"],
            "costs": {
                "balance": spec.get("balance", 10000),
                "spread": spec.get("spread", 0.3),
                "commission": spec.get("commission", 30),
            },
            "screen": {
                "period": dict(period),
                "metrics": metrics,
                "pass": passed,
                "reasons": reasons,
                "repro": out_dir,
            },
            "oos": None,
            "tier": "rejected",
        }

        records.append(record)
        print(f"  screen: net {metrics['net']:.2f}, pf {metrics['pf'] or 0:.3f}, "
              f"{metrics['trades']} trades -> {'pass' if passed else 'fail'}")

    passing = [r for r in records if r["screen"]["pass"]]
    passing.sort(
        key=lambda r: (r["screen"]["metrics"]["net"], r["screen"]["metrics"]["pf"] or 0),
        reverse=True,
    )

    if auto_advance and spec.get("oos") and passing and not errors:
        for record in passing[:advance]:
            print(f"\n[oos {record['config']}]")
            ok, output = prepare({"label": record["config"], "params": record["params"]})
            if not ok:
                print(output)
                errors.append(f"{record['config']}: OOS variant build failed")
                record["run_error"] = True
                record["tier"] = "error"
                break

            period = spec["oos"]
            out_dir = os.path.join(
                out_root,
                period_label(period, spec["symbol"], spec["timeframe"], record["config"]),
            )

            summary, output = run_config(variant, spec, period, out_dir)
            if summary is None:
                print(output)
                errors.append(f"{record['config']}: OOS run failed; stopping campaign")
                record["run_error"] = True
                record["tier"] = "error"
                break

            mismatch = stale_params(summary, record["params"])
            if mismatch:
                print("stale configuration: " + "; ".join(mismatch))
                errors.append(
                    f"{record['config']}: cTrader ran stale defaults: " + "; ".join(mismatch)
                )
                record["run_error"] = True
                record["tier"] = "error"
                break

            metrics = metrics_from(summary)
            passed, reasons = oos_gate(metrics, gates)
            record["oos"] = {
                "period": dict(period),
                "metrics": metrics,
                "pass": passed,
                "reasons": reasons,
                "repro": out_dir,
            }
            record["tier"] = classify(record, gates)
            print(f"  oos: net {metrics['net']:.2f}, pf {metrics['pf'] or 0:.3f}, "
                  f"{metrics['trades']} trades -> {'pass' if passed else 'fail'} "
                  f"[{record['tier']}]")

    for record in records:
        record["tier"] = classify(record, gates)
        append_registry(registry_path, record)

    write_report(report_path, spec, records, gates, errors,
                 base=sandbox if args.sandbox else LAB)
    write_leaderboard(leaderboard_path, load_registry(registry_path))

    print(f"\nreport: {report_path}")
    print(f"registry: {registry_path}")
    print(f"leaderboard: {leaderboard_path}")
    print(f"slot: {variant} (left installed; one reusable bot per strategy)")

    candidates = [r for r in records if r["tier"] == "candidate"]
    if candidates:
        print("\ncandidates:")
        for record in candidates:
            print(f"  {record['config']}: {record['oos']['metrics']['net']:.2f} OOS net")
    else:
        print("\nno configuration passed all gates")

    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
