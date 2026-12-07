# Basket session — one canonical bot, one pre-registered pair universe

Use this prompt when the hypothesis needs breadth, not a parameter grid. One bot, one
rule set, many pairs, one aggregate verdict. Do not use it to sweep parameters; that is
`campaign.md`.

## Role

You are running one basket experiment in `lab/`. You own one canonical cBot
and its `lab/bots/<Bot>/repro/<label>/` folder. You do not edit another bot, the video pipeline,
or `../video/`.

Demo money only. A frozen run is the only source of truth.

## Before you write code

Read, in this order:

1. `lab/CONTEXT.md`
2. `lab/research/review.md`
3. `lab/research/index.md`
4. `lab/research/candidates.md`

Then fill this in, in `lab/bots/<Bot>/README.md`, **before the first run**:

- Hypothesis and why the edge should be larger than the cost.
- Universe: the exact pair list. It does not change after the first result.
- Rules and every parameter, fixed.
- Verdict period and held-out period.
- Costs and account model.
- Aggregation method: how the independent pair runs become one portfolio number.
- Gates: gross, net, PF, drawdown, trade count, positive years, single-pair
  dependence, trade concentration, breadth.
- Falsification: what result closes the idea, and what you will not do (drop pairs,
  flip to long-only, tune on the held-out period).

If you cannot state the gates before the run, you are not ready to run it.

## Build and run

```bash
# 1. write the canonical cBot under ~/cAlgo/Sources/Robots/<Bot>/<Bot>/
# 2. mirror the exact source into lab/bots/<Bot>/src/<Bot>.cs
# 3. build once, then run the basket
/usr/bin/python3 lab/tools/basket.py \
  --bot <Bot> \
  --out lab/bots/<Bot>/repro/<verdict-label> \
  --build
```

For a brand-new bot, add `--restart-first` once so cTrader indexes the `.algo`:

```bash
/usr/bin/python3 lab/tools/basket.py \
  --bot <Bot> --out lab/bots/<Bot>/repro/<verdict-label> \
  --build --restart-first
```

The runner:

- starts the LabRunner plugin once and reuses it;
- runs each pair with the bot's declared defaults, freezes it, and verifies the
  recorded parameters match the pre-registration;
- writes `basket.json`, `basket.md`, `pairs.csv`, `yearly.csv`,
  `portfolio_equity.csv` and `SHA256SUMS`.

If a pair fails, the basket is incomplete (`tier: error`). Fix the cause and rerun with
`--resume`; do not hand-edit a pair's result.

## Judge

Read `basket.md` in this order:

1. **Tier and gates.** `candidate`, `needs-more-data`, `rejected`, or `error`.
2. **Aggregate gross and net before costs.** Negative gross means stop; costs did not
   cause it.
3. **Positive years and pair dependence.** Is the result broad, or one pair/year?
4. **Top-3 concentration.** Are three trades carrying the result?
5. **Drawdown.** Realized and intratrade bound. A bound above 15% is a review flag.
6. **Per-pair table.** Only after the aggregate. A losing pair is still part of the
   basket.

If the tier is `candidate`, run the held-out period as a second basket with a new
`--out` folder and add `--forward-check`. Do not change the bot, the universe, or the
rules between the two runs.

For a **negative control** (same mechanics, random entry) add `--control`. The report is
titled "Negative control" and the tier is `control`; it is a baseline, not a candidate,
and it never gets a held-out period.

Before writing any of it down, verify the folder:

```bash
/usr/bin/python3 lab/tools/verify_basket.py --basket lab/bots/<Bot>/repro/<label>
```

It recomputes the aggregate from the per-pair `trades.csv`, compares it with
`basket.json`, and re-checks every hash. Exit code 2 means a number or a file disagrees;
do not publish that folder.

## Report

Write into `lab/bots/<Bot>/README.md`:

- the tier and the aggregate table;
- the per-pair table and the yearly table;
- gross/net/commission/swap, PF, drawdown, positive years, concentration;
- the exact scope: bot, universe, timeframe, period, costs;
- what would falsify it next.

Add one row to `research/index.md` for the aggregate, with a link to the basket folder.
If the basket changes the lab's overall view, add a short section to
`research/review.md`; do not rewrite earlier results.

## Do not

- Do not add or remove a pair after seeing a result.
- Do not run a grid on the basket and report the best combination.
- Do not tune on the held-out period.
- Do not describe the aggregate as a margined portfolio; it is N independent silos.
- Do not quote a number that is not in a frozen folder.
