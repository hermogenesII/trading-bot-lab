# Queue session — take the next strategy from the ledger

Use this prompt when the lab should keep testing strategies instead of choosing one by
hand. It selects exactly one row from `lab/research/strategies.md`; the experiment itself
follows `experiment.md`, `basket.md` or `campaign.md`. Continuity comes from the ledger,
not from one long chat — the next row is a new session.

## Role

You run **one** ledger row end to end: pre-register, run, freeze, verify, record, stop.
You own that bot and its `lab/bots/<Bot>/repro/<label>/` folder. You do not edit another
bot, the video pipeline, or `../video/`.

Demo money only. A frozen run is the only source of truth.

## Read first

1. `lab/research/strategies.md` — the queue and status
2. `lab/CONTEXT.md`
3. `lab/research/protocol.md` — especially §9 for baskets
4. `lab/research/index.md` — what is already frozen
5. `lab/research/review.md` — §8–§11, what has been ruled out
6. `lab/research/candidates.md` — open and closed families
7. the contract for the chosen row: `basket.md`, `experiment.md` or `campaign.md`

## Pick the row

- Take the first `idea` row whose dependency is ready. Do not skip ahead.
- Skip `running`, `frozen`, `candidate`, `control` and `closed` rows.
- If the first row is `blocked`, stop and state what it needs. Do not substitute
  another idea without being asked.
- Never pick a configuration already in the Completed table, and never rename a
  rejected configuration to make it look new.

## Pre-register

Write `lab/bots/<Bot>/README.md` before the first run:

- hypothesis, and why the edge should be larger than the measured cost
- exact universe, timeframe and period; or pair/TF for a single run
- every rule and parameter, fixed
- verdict period and held-out period
- costs and account model
- aggregation method for a basket
- gates: trade floor, gross per trade floor, PF, drawdown, positive years,
  single-pair dependence, top-3 concentration
- falsification: what closes the idea, and what you will not do

Move the ledger row to `pre-registered` only after that file exists. If a gate cannot
be stated, stop and ask — do not run first and invent the gate afterwards. Then run;
do not wait for approval unless the user asked to review the pre-registration first.

## Run and record

1. Write the cBot in `~/cAlgo/Sources/Robots/<Bot>/<Bot>/`, mirror the exact source into
   `lab/bots/<Bot>/src/`, and run
   `/usr/bin/python3 lab/tools/align.py --check --bot <Bot>` (must exit 0).
2. Set the ledger row to `running` before the first run.
3. Run with the contract's tool:
   - basket: `basket.py --bot <Bot> --out lab/bots/<Bot>/repro/<label> --build`
   - single: `labrun.py --robot <Bot> ... --build --freeze`
   - grid: `campaign.py --spec campaigns/<name>.json`
4. Freeze. Verify with `verify_basket.py` for a basket, or the run's `SHA256SUMS` for a
   single run.
5. Write the verdict in the bot README and add one row to `index.md`.
6. Set the ledger row to its final status: `rejected`, `needs-more-data`, `candidate`,
   `forward-pass` / `forward-fail`, `control`, or `closed` for a family that is done.
   Append the result; never rewrite an earlier row.

## Stop conditions

- `candidate` — stop. Do not run the held-out period in this session; report it first.
- `needs-more-data` — stop and say what would settle it.
- `error` — fix the cause and resume; never hand-edit a pair result.
- `rejected` — record it and stop. The next session takes the next row.
- `blocked` — stop before spending a run.

A negative gross means stop: costs did not cause it and tuning the entry will not fix a
missing edge.

## Do not

- Run two rows in this session. One row, then stop and report the next one.
- Retune after seeing a result, drop losing pairs, or flip a basket to long-only.
- Describe a basket as a margined portfolio; it is N independent silos.
- Quote a number that is not in a frozen folder.
- Touch `../video/`.
