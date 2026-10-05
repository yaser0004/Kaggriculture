"""Carry a screening stage's survivors into the next stage's candidates file.

The funnel is a fixed count at every step, never a threshold: Stage 1 keeps 200 of ~1,834,
Stage 2 keeps 25 of 200, Stage 3 keeps the 3-4 that go to the holdout. A fixed count bounds
the budget, and it also keeps the promotion rule honest -- a threshold invites moving the
threshold once the numbers are in.

**Stage 1's ordering is a recall filter, not a strength ranking.** Six panel games admit
only seven distinct win counts, so ties are enormous and `margin` does nearly all the real
ordering -- and margin against a frozen opponent is substantially a volume-suppression
proxy. That is fine for deciding what survives; it is not evidence about any candidate, and
nothing ordered this way belongs in a report.

`--by wins` is the coarse-stage rule (win count, then margin). `--by paired` ranks on the
paired win rate against the baseline's own games, which is the only ordering that means
anything once the panel is wide enough for it to be stable.

    .venv/bin/python analysis/promote.py --from screen_stage1.json --top 200 \
        --out candidates_stage2.json
"""

import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def _here(path):
    return path if os.path.isabs(path) else os.path.join(HERE, path)
# `stream` and `family_size` travel the whole funnel: they are how a finalist's report says
# whether one person played this line or a hundred and thirty did, and re-deriving a hash at
# Stage 3 would mean re-reading records the earlier stage already read.
CARRY = ("episode_id", "seat", "record", "day", "source", "team", "pre_rating", "family",
         "stream", "family_size")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", required=True, help="a screen_*.json")
    ap.add_argument("--top", type=int, required=True)
    ap.add_argument("--by", choices=("wins", "paired"), default="wins")
    ap.add_argument("--candidates", default=None,
                    help="the candidates file that stage was run over; promoting from a "
                         "stage that did not finish would silently rank a prefix of it")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    src = _here(args.src)
    results = json.load(open(src))
    if results.get("self_exclusion_misfires"):
        raise SystemExit(f"{src}: {results['self_exclusion_misfires']} self-exclusion "
                         "misfires -- that stage is not trustworthy, do not promote from it")

    rows = results["candidates"]
    if "self_exclusion_misfires" not in results:
        raise SystemExit(f"{src}: no completion marker -- that stage was interrupted and "
                         f"holds only {len(rows)} candidates, re-run it to the end first")
    if args.candidates:
        asked = json.load(open(_here(args.candidates)))
        if len(rows) != len(asked):
            raise SystemExit(f"{src}: {len(rows)} scored of {len(asked)} asked for -- "
                             "some candidates failed, fix them before promoting")
        # Re-join anything the screen did not echo back. A stage run before a field existed
        # still has it in its own candidates file, keyed the same way.
        source = {(str(c["episode_id"]), c["seat"]): c for c in asked}
        for r in rows:
            for key, value in source.get((str(r["episode_id"]), r["seat"]), {}).items():
                r.setdefault(key, value)
    if args.by == "wins":
        rows.sort(key=lambda r: (r["wins"], r["margin"]), reverse=True)
    else:
        rows.sort(key=lambda r: (r.get("paired_winrate", r["winrate"]), r["margin"]),
                  reverse=True)
    kept = rows[:args.top]

    out = _here(args.out)
    with open(out, "w") as fh:
        json.dump([{k: r[k] for k in CARRY if k in r} for r in kept], fh, indent=2)

    print(f"{len(rows)} screened, keeping {len(kept)} by {args.by}")
    for r in kept[:10]:
        print(f"  {r['episode_id']:>10} seat {r['seat']}  {r['wins']}/{r['n']} = "
              f"{r['winrate']*100:5.1f}%  margin {r['margin']:+8.0f}  "
              f"vs base {r.get('vs_base_pp', float('nan')):+.1f}pp  "
              f"family {r.get('family_size', '?')}")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
