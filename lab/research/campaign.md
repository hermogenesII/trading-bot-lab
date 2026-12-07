# Campaign protocol — parameter grids and cross-year advancement

A **campaign** is one strategy, one pre-registered grid of parameter sets, one screen
period, and at most a few configurations advanced to out-of-sample years. It is how the
lab answers "is any configuration of this idea consistent?" instead of "did one backtest
look good?".

This file is both the human protocol and the instruction to give an agent. The
copy-paste block for ChatGPT/Codex is at the end.

---

## 1. What the layers mean

| Layer | What it is | When it changes |
|---|---|---|
| **cBot** | Strategy logic, canonical source | The strategy changes |
| **Configuration** | One parameter set for that cBot | A value changes |
| **Variant** | `Lab_<Bot>_campaign`: a reusable copy of the cBot whose defaults are rebuilt per configuration | Rebuilt automatically per configuration |
| **Campaign** | A pre-registered grid × screen period | You start a new experiment |

The canonical cBot is never edited during a campaign. cTrader 5.9.162 **ignores** the
`parameterValues` argument to `Backtesting.Start` (tested, and reported by other users),
so `tools/campaign.py` bakes each parameter set into the defaults of a generated slot,
`Lab_<Bot>_campaign`, and rebuilds that one slot per configuration. Rebuilding an
existing slot makes cTrader reload the new defaults without a restart (verified), and
the runner compares the parameters the run actually used with the requested values,
aborting if they differ. A brand-new slot is indexed with one cTrader restart.

The result is one reusable `Lab_<Bot>_campaign` bot per strategy, not one bot per
configuration. It remains installed after the campaign — it is a build target, not a
strategy, and the frozen `source.cs` plus `parameters` in `summary.json` are the record
of what ran. Do not edit it by hand; the runner overwrites it on the next campaign.

Do not hand-edit the slot. It is overwritten on the next run, and the run aborts if its
recorded parameters do not match the requested set.

cTrader persists its bot list in `~/cTrader/.config/Spotware/Settings/*/Default.ctr201`
and re-emits `.algo` files from it on start. Deleting a `Lab_*.algo` or its project folder
does not remove the bot from that list; it reappears. To purge an unwanted bot, delete it
in cTrader's Automate panel. The single-slot design means a normal campaign adds no new
bots, so this only affects leftovers from the earlier multi-variant experiments.

---

## 2. Files

```
lab/
  campaigns/
    _template.json             # copy this, rename it to <strategy>-<idea>.json
  tools/campaign.py            # rebuilds the slot, runs, scores, freezes
  research/
    campaign.md                # this file
    runs.jsonl                 # append-only registry, one JSON object per record
    leaderboard.md             # generated view of the latest registry record per config
    campaigns/<campaign>.md    # generated campaign report
  bots/<BotName>/repro/<period>-<pair>-<tf>-<config>/
```

`runs.jsonl` is append-only. The leaderboard uses the latest record for each
`campaign`/`config` pair, which is why a screen-only record is allowed to appear before
its OOS record. Never edit registry lines; start a new campaign instead.

---

## 3. Spec

```json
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
  "gates": {
    "screen_pf": 1.0,
    "oos_pf": 1.2,
    "oos_max_dd_pct": 15.0,
    "oos_top3_pct": 50.0,
    "min_trades": 100,
    "min_positive_years": 2
  },
  "grid": [
    {"label": "entry20-exit10", "params": {"EntryPeriod": 20, "ExitPeriod": 10}},
    {"label": "entry40-exit15", "params": {"EntryPeriod": 40, "ExitPeriod": 15}}
  ]
}
```

Rules enforced by the runner:

- `grid` must be non-empty and at most `max_configs` (default **12**). A larger grid is
  refused, not silently truncated: curve-fitting is a spec error.
- Labels must be unique and match `[A-Za-z0-9._-]+`.
- Every parameter name must exist on the cBot, or the variant build fails and the
  campaign stops.
- `bot` must have a source at `~/cAlgo/Sources/Robots/<Bot>/<Bot>/<Bot>.cs`.
- `auto_advance` requires an `oos` period.

Parameters not named in a configuration keep the cBot's declared default. Every
effective value — named or default — is recorded in the frozen `summary.json` under
`parameters` and in `RUN.md`.

---

## 4. Gates

**Screen (selection).** All must hold:

- the report's own checks pass;
- `gross_before_costs > 0`;
- `net > 0`;
- `profit_factor >= screen_pf` (default 1.0).

Trade count is recorded but **not** used to reject here: a screen with 20 trades can
still be worth advancing, as long as the OOS gate treats it as provisional.

**Out of sample (verdict).** All must hold:

- the report's own checks pass;
- `gross_before_costs > 0`, `net > 0`;
- `profit_factor >= oos_pf` (default 1.2);
- `max_drawdown_pct <= oos_max_dd_pct` (default 15%);
- top-3 wins `<= oos_top3_pct` of gross profit (default 50%);
- at least `min_positive_years` positive calendar years (default 2);
- `trades >= min_trades` (default 100) to be called a candidate; below that the tier is
  `needs-more-data`, not a pass.

**Tiers**

| Tier | Meaning |
|---|---|
| `rejected` | Failed the screen; never touched OOS |
| `screen-pass` | Passed the screen, OOS not run |
| `rejected-oos` | Failed at least one OOS gate |
| `needs-more-data` | Passed OOS, but fewer than `min_trades` trades |
| `candidate` | Passed everything; still a hypothesis, not a promise |
| `error` | A run failed; inspect before retrying |

A `candidate` on one pair/timeframe is still scoped to that pair/timeframe. To call it
reliable, it needs a second market or a forward period that was not used in the campaign.

---

## 5. Guardrails

1. **Cap the grid at 12 configurations per campaign.** Prefer 2–3 parameters. A
   10-parameter grid is a curve-fit with extra steps.
2. **Pre-register before the first run.** Write the spec file first; do not add a
   configuration after seeing a result.
3. **Screen on one year only.** 2025 is the current screen year because that is the year
   the lab already uses. When several campaigns have consumed that year, rotate the
   screen year and record the change here.
4. **Do not re-tune after OOS is seen.** A change is a new campaign with a new name and a
   new spec. The old records stay.
5. **Advance at most 3.** Ranking is by screen net, then screen PF. The selection itself
   is part of the overfitting risk, which is why the grid size and the number of
   advanced configs are written into the report.
6. **Freeze failures too.** The registry is only useful if it contains the rejects.
7. **Costs are fixed** at the baseline in `CONTEXT.md` §4 unless the campaign is about
   costs, in which case the deviation is named in the spec and the verdict.
8. **One campaign at a time.** cTrader has one queue; parallel campaigns interleave runs
   and make the provenance ambiguous.

---

## 6. Commands

```bash
cd lab

# 1. Validate the spec without building or running anything
/usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json --dry-run

# 2. Run the campaign (rebuilds the slot per config, runs screen, advances)
/usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json

# 3. Smoke test the first two configurations only
/usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json --limit 2

# 4. Pipeline test: sandbox only, bypass the screen gate to exercise OOS
/usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json \
    --sandbox /tmp/campaign-test --plumbing-test
```

`--plumbing-test` refuses to run without `--sandbox` and tags every record
`"plumbing_test": true`. A plumbing record is never research evidence.

The runner exits `0` when the campaign finishes (individual configs may be rejected),
`2` on a bad spec, stale defaults, or a failed run, and `3` when the LabRunner plugin
cannot be started. A campaign reuses the strategy's `Lab_<Bot>_campaign` slot. If that
slot does not exist yet, the runner restarts cTrader once to index it; later campaigns
rebuild it in place and need no restart. Save any open cTrader work before the first
campaign for a new strategy.

After a campaign:

1. Read `research/campaigns/<campaign>.md` — the scorecard for every configuration.
2. Freeze the verdict for any `candidate` in `<Bot>/README.md`.
3. Add one row per **frozen run** to `research/index.md` (not one row per grid entry;
   the campaign report already holds the grid).
4. Add the campaign line to `<Bot>/README.md`: grid size, screen year, advanced count,
   outcome.
5. Do not edit `runs.jsonl` or `leaderboard.md`; the runner owns them.

---

## 7. Failure modes

| Symptom | Cause | Action |
|---|---|---|
| `spec error: no cBot source` | Bot name does not match `~/cAlgo/Sources/Robots/<Bot>` | Fix the name or create the cBot |
| `parameter 'X' not found` | Grid names a parameter the cBot does not expose | Fix the spec; do not add a dummy parameter |
| Variant build failed | Generated source does not compile | Inspect the printed compiler output; usually a bad enum/string value |
| `unknown_param` in LabRunner | Stale `run.txt` from an older workflow | Delete `~/cAlgo/Data/LabRunner/run.txt` and retry |
| All configs identical | The slot did not reload, or you ran the canonical bot | The runner aborts on stale parameters; check `params.json`. Restart cTrader and rerun if it was stale |
| `LabRunner is ready` never appears | Plugin not loaded or AX approval lost | Re-run `tools/labrunner/ensure_runner.py`; re-add the AX grant |
| A `Lab_<Bot>_campaign` bot is visible in Automate | Normal: it is the reusable build target | Leave it. Do not edit or rename it; delete it only if you also delete later campaigns' ability to run without a restart |

---

## 8. Reporting template

```markdown
## Campaign <name> — <bot> <symbol> <timeframe>

- Screen: <year>; OOS: <years>
- Grid: <N> configurations (cap 12); advanced: <k>
- Parameters varied: <names>
- Screen passes: <n>/<N>
- OOS: <tier per advanced config>
- Verdict: <rejected / candidate / needs more data>, scoped to <pair> <tf>
- Registry: `research/runs.jsonl`; report: `research/campaigns/<name>.md`
```

---

## 9. Instruction for ChatGPT / Codex

Paste this at the start of a session. It assumes the agent can run shell commands in
this workspace.

```text
You are operating the cTrader demo lab in lab/. Read CONTEXT.md,
research/protocol.md, and research/campaign.md before doing anything.

Non-negotiables
- Demo only. Never live money.
- The canonical cBot per strategy is never edited during a campaign. Parameter
  experiments rebuild the strategy's single `Lab_<Bot>_campaign` slot with the
  values baked into its defaults; the runner aborts if the run used other values.
- Every quoted number must come from a frozen repro/ folder with passing checks.
- Screen on one year only. Advance at most 3 configurations. Never re-tune after
  the out-of-sample period has been seen.
- Record every configuration, including failures, in research/runs.jsonl. Never
  edit registry lines by hand.

Workflow
1. Pick one strategy from research/candidates.md. If no canonical cBot exists,
   write it, register its rules in <Bot>/README.md, build it, and run one clean
   baseline before any grid.
2. Write campaigns/<name>.json: bot, symbol, timeframe, fixed costs, screen
   period, OOS period, max_configs <= 12, advance <= 3, gates, and the grid.
   Write this file before the first run and do not add to it later.
3. Validate: /usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json --dry-run
4. Run: /usr/bin/python3 tools/campaign.py --spec campaigns/<name>.json
5. Report research/campaigns/<name>.md: every configuration, not just the winner.
   State the grid size and how many advanced.
6. Freeze the verdict for any candidate in <Bot>/README.md and add its frozen run
   to research/index.md.
7. If no configuration passes, say so plainly and stop. Do not tune on the screen
   year a second time; a new idea is a new campaign.

Constraints
- Baseline costs: 0.3 pip spread, EUR30/million commission, swap on, 10,000 EUR.
- Under 100 OOS trades is "needs more data", not proof.
- A candidate is scoped to its pair and timeframe until it passes on a second
  market or a later period that was not used for selection.
```

---

## 10. A note on multiple testing

Even with a 12-configuration cap, the best of 12 is not the same evidence as one
pre-registered configuration. The lab accepts this tension because the alternative —
testing one arbitrary default and calling the strategy dead — is also weak. The controls
are: pre-register the grid, keep the screen year fixed, do not re-tune after OOS, and
treat `candidate` as "worth another market", never as "profitable strategy".
