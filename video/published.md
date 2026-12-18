# Published videos

The videos are hosted on YouTube and Facebook. This file is the index: one row
per episode, pointing at the frozen run — or, for a multi-run film, the manifest
that names every run — the episode is built from.

A published episode is **not** stored in this repo. `out/` is local scratch and
is gitignored. What is stored here is the evidence — the frozen run, its
`SHA256SUMS`, the exact settings — so a viewer can check the claim.

| # | Episode | Run | YouTube | Facebook | Published |
|---|---|---|---|---|---|
| 01 | 20/50 EMA Cross · EUR/USD H1 · 2024 | [`lab/bots/TrendRiderBot/repro/2024-eurusd-h1/`](../lab/bots/TrendRiderBot/repro/2024-eurusd-h1/) | — | — | — |
| 02 | 50/200 EMA Pullback · EUR/USD H4 · 2025 | [`lab/bots/TrendPullbackH4/repro/2025-eurusd-h4/`](../lab/bots/TrendPullbackH4/repro/2025-eurusd-h4/) | — | — | — |
| — | 7 strategies, 1 coin flip · 9 runs · 2015–2025 | [`video/summaries/all-runs.json`](summaries/all-runs.json) | — | — | **shelved** |

**One episode, one strategy.** A film follows a single frozen run, so a viewer
can open the folder behind the numbers on screen. A nine-run ladder was built
once and then rejected for exactly that reason — the ladder is a summary of
seven strategies, and there is no single run behind it. The build and its numbers
are kept (`docs/publish-kit-02-all-runs.md`) as the evidence for the decision; it
is not an upload. Episode 02 is instead one strategy in the shape of episode 01:
[`lab/bots/TrendPullbackH4/repro/2025-eurusd-h4/`](../lab/bots/TrendPullbackH4/repro/2025-eurusd-h4/),
copy in `docs/publish-kit-2025.md`.

Links are filled in when an episode goes live, together with the README Watch
table.

**Draft:** Episode 01 is on YouTube as **Private** (video id `gRo_2uUZzCU`,
uploaded 2026-12-18, copy from `upload-sheet-2024.md`). It stays out of the
table until a posting time is chosen.

## Before posting

- The run must be frozen and its `SHA256SUMS` must verify.
- The description carries the "not live trading" line and the data-revision caveat.
- The pinned comment carries the repo link.
- `video/docs/publish-kit-<year>.md` holds the exact copy used.

## When the numbers disagree

If a re-freeze changes the result, the episode is **not** edited to match. Add a
row noting the re-freeze and why, or publish a follow-up. A published video is a
claim about one run at one point in time.
