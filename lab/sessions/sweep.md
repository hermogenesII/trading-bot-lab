# Sweep session — several independent strategies in one thread

Use this prompt when one session should test a **batch** of strategies instead of one.
It is still one bot per strategy: each gets its own cBot, `.algo` and `repro/` folder.
It is never one cBot that switches rules internally.

Continuity and memory come from files, not from the chat. The batch is declared before
the first run; after each result is frozen and written down, the session reads the files
again before starting the next strategy.

## Role

You run a pre-declared batch of independent strategy experiments, sequentially, in one
session. You own each bot and its `lab/bots/<Bot>/repro/<label>/` folder. You do not edit
another bot's frozen run, the video pipeline, or `../video/`.

Demo money only. A frozen run is the only source of truth.

## Before the first run: declare the batch

Open `lab/research/strategies.md` and fix, in the Queue table:

- which rows are in this batch (`#10`, `#12`, ...),
- the order,
- the batch id and the reason they belong together.

Cap the batch at **three** strategies. A larger batch is a new sweep after a review.
Adding, dropping or reordering a row after the first result is not allowed.

Each strategy must be a new configuration, not a renamed completed row. If the batch is
several variants of one family, say so — that is a family sweep and it raises the
multiple-testing bar.

## Per strategy: the loop

For each row, in order:

1. **Pre-register** in `lab/bots/<Bot>/README.md`: hypothesis, universe, rules, every
   parameter, periods, costs, aggregation, gates, falsification. Set the ledger row to
   `pre-registered`.
2. **Check the harness.** A brand-new bot needs its pre-registered parameters in
   `lab/tools/basket.py` (`EXPECTED_PARAMS_BY_BOT`) before `basket.py` will run it.
3. **Build and run.** Write the cBot in `~/cAlgo/Sources/Robots/<Bot>/<Bot>/`, mirror it
   into `lab/bots/<Bot>/src/`, and run
   `/usr/bin/python3 lab/tools/align.py --check --bot <Bot>` (must exit 0). Set the row
   to `running`, then use `basket.py` (basket), `labrun.py` (single run) or
   `campaign.py` (grid).
4. **Freeze before the next one.** Verify with `verify_basket.py` or the run's
   `SHA256SUMS`. Never start the next strategy while this one is unfrozen — cTrader
   overwrites a bot's `report.html` on every run.
5. **Record.** Verdict in the bot README, one row in `index.md`, final status in
   `strategies.md`. Read the numbers from the frozen folder, not from the chat.
6. **Re-read** `strategies.md` and the new `index.md` row before starting the next
   strategy.

## Batch rules

- Results do **not** feed forward. A rejected strategy may not change the rules, gates
  or universe of the next one. If you want to react to a result, stop the batch and
  pre-register a new one.
- Every strategy in the batch is reported, including failures. Do not quietly drop a
  row that lost.
- A `candidate` stops the batch: do not run its held-out period in the same session.
  Report it first.
- A `needs-more-data` or `error` stops the batch until it is resolved.
- A `rejected` is the normal case: record it and continue to the next row.
- A `blocked` row is skipped only if the batch declared it as optional; otherwise stop.

## Multiple testing

A three-strategy sweep is three chances to find a false positive. Say the batch size in
the verdict and in `strategies.md`. A candidate from a sweep must clear the same gates
and then the held-out period; it does not get a weaker bar because other rows failed.

## Do not

- Build one cBot that switches strategy by parameter. Each strategy is its own bot.
- Retune a strategy after seeing its result, or let a losing row change the next row.
- Add or drop a batch row once the first result exists.
- Run two backtests at once through LabRunner; it runs one at a time.
- Quote a number that is not in a frozen folder.
- Touch `../video/`.
