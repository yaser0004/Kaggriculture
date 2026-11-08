# Kaggriculture

Agent and tooling for the Kaggle **Kaggriculture** competition
(https://www.kaggle.com/competitions/kaggriculture). The competition closed on 2026-09-30 and
this repository is the archived result.

The full engineering record (measurements, dead ends, provenance, data archive) is in
[`docs/DETAILED_NOTES.md`](docs/DETAILED_NOTES.md).

## The game

Two players each run a farm for 720 turns and sell into one shared market. Prices fall as
either side sells, so the market couples the two economies. The match is decided by final
bank against the opponent. Each player submits a single self-contained `main.py` that the
Kaggle engine calls once per turn.

## Outcome

| | |
|---|---|
| Shipped agent | `main.py`, the public "More Wheat, Smarter Sales" agent with two local changes |
| Last recorded score | 2,179.9 over 112 games |
| Last recorded rank | 1,257 of 9,984 teams |
| Top-10 cutoff at the time | about 2,942 |

Only the latest two submissions count for the final evaluation, so the tracked pair was this
agent and the public Master Engine v3 tarball (about 1,830).

## What ships

`main.py` is the Apache-2.0 public agent `dmitriigluzdov/kaggriculture-more-wheat-smarter-sales`
(a long fork lineage; the notices in the file credit each contributor). Local changes:

- a thin `shipped_agent` wrapper at the end, because the engine calls the last callable in
  the file and upstream rebinds `agent` repeatedly;
- the shed-room margin `_SR_MARGIN` raised from 8 to 12. This is the only one of 28
  single-knob variants that helped. Confirmed on 40 fresh seeds, both seats, it adds a paired
  margin of +58 coins (95% interval +2 to +114): a tie-breaker, not a large gain.

The submission is `submission.tar.gz` (`main.py`, `LICENSE.txt`, `NOTICE.txt`), uploaded with
the `kaggle` CLI.

## How the project went

1. **Original heuristic agent** (`kaggriculture_agent/`, `agents/`): a planner-based farmer
   plus market layer written from the engine reference. It served as a development baseline.
2. **Tape route**: harvest action streams from top players' public replays, bake one into
   `main.py` and play it back with a tuned market layer. It measured +50k to +100k locally,
   but replayed routes bank about 90k live against the 128k-165k their source episodes
   banked, and the ladder never held above about 2,000. Top agents are reactive and share an
   action prefix for only the first 24-136 turns, so a recording cannot follow them.
3. **Pivot to the public lineage** (2026-09-23): thirteen public agents were pulled, scanned
   for network, subprocess and file I/O, and played in a 12-seed both-seat round robin
   (1,584 games). More Wheat scored 0.735 and the retired tape agent 0.000, so More Wheat
   replaced it. Live score rose from about 1,450 to about 2,180.

## What the results taught

- **Benchmark head to head, never against `pass`.** Standalone bank and head-to-head strength
  invert in this game. Early results measured on the wrong axis were discarded.
- **Always play both seats of every seed** and read the paired margin, which cancels seating
  exactly. A configuration that changes nothing must pair to exactly 0.
- **No local instrument predicted the ladder.** A five-agent public pool and a 120-game panel
  of recorded live games both mis-ranked several public agents by up to about 600 points.
  Local panels are only trustworthy within one lineage.
- **A rotated-out submission stops playing.** A new upload evicts the older tracked one, and a
  resubmit restarts at 600. Test uploads on 2026-09-24 cost the team row about 500 points.
- **The ceiling of the lineage is about 2,200-2,300.** The top teams run private reactive
  agents; replacing this lineage's herd lost 1.8k-9.2k coins a seed every way it was tried.
  A top-ten entry would need a new reactive agent, not a fork.
- **A submission must be self-contained.** One real failure came from an agent that loaded
  its tape from a file at runtime.

## Repository layout

```
main.py                  the submission
submission.tar.gz        main.py plus its licence and notice files
LICENSE.txt, NOTICE.txt  upstream Apache-2.0 licence and notices for main.py
closer_cleo.py           reference agent (tier 9), used as a benchmark opponent
rancher_rita.py          reference agent (tier 5)
kaggriculture_agent/     original heuristic agent and parameterised variants for sweeps
agents/                  historical experiments
tools/                   league and panel harnesses, replay harvesting, build helpers
tests/                   constant parity, robustness, entry point, built artifact
analysis/                dated write-ups, probes, screening scripts and their results
reference/               competition docs, engine reference, corpus metadata
models/                  trained behaviour-cloning weights
archive/                 compressed snapshots of the working data, in 8 MB parts
docs/                    detailed notes
```

`data/` (replays, corpus shards) is gitignored; its contents are either archived under
`archive/` or re-downloadable from Kaggle.

## Running

```bash
python -m venv .venv && .venv/bin/pip install kaggle-environments pytest
.venv/bin/python -m pytest tests/ -q
tar czf submission.tar.gz main.py LICENSE.txt NOTICE.txt

# paired both-seat head-to-head: candidate against the shipped agent
.venv/bin/python tools/run_league.py --a <candidate.py> --pool main.py --games 40 --seeds 9000 --workers 10
```

The dependency list above is the minimum the harness imports; the exact environment used
during the competition is not pinned in the repository. The harness self-test, the sweep
recipes and the table of configurations already tested and dead are in the detailed notes.

## Restoring the archive

Each archive is stored as 8 MB parts. Rejoin, verify and unpack from the directory it was
taken from:

```bash
cat archive/<name>.tar.zst.part* | zstd -dc --long=27 | tar -x
```

`archive/SHA256SUMS` lists the hash of each rejoined `.tar.zst`. Some archives restore into
the original workspace root rather than `source/`; see the detailed notes for the table.

## Licensing and provenance

`main.py` is Apache-2.0 and derived from public Kaggle notebooks. `closer_cleo.py` and
`rancher_rita.py` come from a public reference dataset under a split licence (see
`LICENSE-reference-agents.txt`); the embedded recorded action trace is not
covered by the MIT grant. Replays, notebooks and team names under `archive/` and `analysis/`
belong to other competitors and are kept as reference only.
