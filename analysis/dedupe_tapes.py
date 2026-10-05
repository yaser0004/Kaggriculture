"""Collapse a candidate pool to one representative per distinct line.

The Stage 0 pilot drew the same 719-action stream twice out of twenty tapes, from two
different episodes played by two different pairs of players four days apart. Hashing the
whole pool explains why: 1,834 tapes hold 1,556 distinct lines, and the largest single
family is 131 tapes -- 7.1% of the pool, the converged meta line.

Screening without collapsing that would break the funnel rather than merely waste time.
Stage 1 keeps the top 200 by (wins, margin); a 131-tape family scores identically by
construction, so it would take up to two thirds of the survivors, Stages 2 and 3 would
spend their whole budget re-measuring one line, and the holdout would be handed several
identical finalists.

**The family key is (stream hash, seat), not the hash alone.** A stream is only a policy in
the seat it was recorded in -- that is the invariant `run_panel.py --seat` exists to
enforce. 52 of these streams occur in *both* seats, the dominant line among them, so keying
on the hash alone would collapse two genuinely different candidates into one and leave one
seat of each never screened.

The representative is the lowest episode id in its family, so the choice is deterministic
and does not smuggle in a second selector. `family_size` travels with it: a line 131 people
play is a different claim from a line one person played, both for whether a result is real
and for what the opposition will look like next week.

    .venv/bin/python analysis/dedupe_tapes.py --candidates candidates_stage1.json \
        --measured screen_stage0.json --out candidates_stage1_deduped.json
"""

import argparse
import collections
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def _here(path):
    return path if os.path.isabs(path) else os.path.join(HERE, path)


def stream_hash(record_path, seat, cache):
    if record_path not in cache:
        if len(cache) > 40:            # records are ~230 KB; hold a working set, not all
            cache.clear()
        with open(record_path) as fh:
            cache[record_path] = json.load(fh)["actions"]
    stream = cache[record_path][seat]
    return hashlib.sha256(json.dumps(stream, sort_keys=True).encode()).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", required=True)
    ap.add_argument("--measured", default=None,
                    help="a screen_*.json whose candidates were already scored at full "
                         "panel width; their families are dropped rather than re-screened "
                         "at six games, which would be a worse measurement of the same line")
    ap.add_argument("--out", required=True)
    ap.add_argument("--families-out", default=None)
    args = ap.parse_args()

    cache = {}
    tapes = []
    for c in json.load(open(_here(args.candidates))):
        tapes.append(dict(c, stream=stream_hash(c["record"], c["seat"], cache)))

    families = collections.defaultdict(list)
    for tape in tapes:
        families[(tape["stream"], tape["seat"])].append(tape)

    done = set()
    if args.measured:
        for c in json.load(open(_here(args.measured)))["candidates"]:
            done.add((stream_hash(c["record"], c["seat"], cache), c["seat"]))

    kept = []
    for key in sorted(families):
        if key in done:
            continue
        family = families[key]
        rep = min(family, key=lambda t: int(t["episode_id"]))
        kept.append(dict(rep, family_size=len(family)))

    with open(_here(args.out), "w") as fh:
        json.dump(kept, fh, indent=2)
    if args.families_out:
        with open(_here(args.families_out), "w") as fh:
            json.dump({f"{h}:{s}": [t["episode_id"] for t in v]
                       for (h, s), v in families.items()}, fh, indent=2)

    sizes = sorted((len(v) for v in families.values()), reverse=True)
    print(f"{len(tapes)} tapes -> {len(families)} distinct (line, seat) candidates")
    print(f"  largest families: {sizes[:10]}")
    print(f"  singletons: {sum(1 for s in sizes if s == 1)}")
    if done:
        print(f"  already measured at full width, dropped: {len(done & set(families))}")
    print(f"\nwrote {_here(args.out)}  ({len(kept)} to screen)")


if __name__ == "__main__":
    main()
