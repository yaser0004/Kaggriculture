"""Choose screening candidates from the freshest tapes we hold, without a rating filter.

`pick_backbones_v2.py` ranked the corpus by the rating a submission carried into a game.
That selector is now measured dead: of its 60 picks, 0 beat baseline on the panel, and
correlating all 60 against their static features put pre-game rating at rho = -0.267 --
*anti*-predictive -- while episode recency came in at +0.591. By era the panel win rate
runs 90xxxxxx 11.2%, 91xxxxxx 11.3%, 92xxxxxx 18.7%, 93xxxxxx 20.8%. Whatever makes a
tape good is not in any metadata we hold, so this script stops trying to guess it: it
orders the pool by the one feature that correlates and lets the panel do the selecting.

Two sources, both fresher than anything screened so far:

  --mode september   the on-disk shard `data/corpus_new/replays_2026-09.parquet`, sampled
                     evenly per calendar day. Equal per day, not proportional: 09-05 holds
                     3x the clean episodes of 09-03, and the pilot's second question is
                     whether there is a recency gradient *inside* September, which a
                     proportional draw would smear. Both seats are emitted -- neither
                     player is us, so both are candidate tapes.
  --mode harvested   the opponent's stream from every clean record in `data/episodes`.
                     These are Sept 7-10, the freshest tapes in existence, and one per
                     record only: the other seat is our own shipped route.

Clean, in both modes, is the `pick_backbones_v2.py` rule: PUBLIC, COMPLETED, and both
sides banked over the floor. A side that banked nothing did not really play, and
replaying a dead opponent is a free win -- that contamination is how a worthless seat-0
route once got selected. `harvest_episodes.extract` refuses an episode where an agent hit
an engine ERROR, so that half of the filter is already enforced at extraction.

Each candidate carries the `record` path it will be replayed from, relative to `source/`,
because the two modes land in different directories and `screen_backbones.py` drives
`route_variant.py` with whatever path the candidate names.

    .venv/bin/python analysis/pick_september.py --mode september --n 600
    .venv/bin/python analysis/pick_september.py --mode harvested
"""

import argparse
import collections
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "..", "..", "source")
DAYS = ("2026-09-01", "2026-09-02", "2026-09-03", "2026-09-04",
        "2026-09-05", "2026-09-06")


def clean_rows(episodes_csv, min_bank, days):
    """Every clean episode of the named days, keyed by episode id."""
    out = {}
    with open(episodes_csv) as fh:
        for r in csv.DictReader(fh):
            if "PUBLIC" not in r.get("type", "") or r.get("state") != "COMPLETED":
                continue
            day = r["end_time"][:10]
            if day not in days:
                continue
            try:
                banks = (float(r["bank_0"]), float(r["bank_1"]))
            except (KeyError, ValueError):
                continue
            if min(banks) <= min_bank:
                continue
            out[r["episode_id"]] = {"day": day, "banks": banks,
                                    "teams": (r["team_0"], r["team_1"])}
    return out


def shard_ids(shard_dir):
    """Ids actually present in the on-disk shards, so nothing sampled needs a download."""
    import pyarrow.parquet as pq

    ids = set()
    for name in sorted(os.listdir(shard_dir)):
        if not (name.startswith("replays_") and name.endswith(".parquet")):
            continue
        handle = pq.ParquetFile(os.path.join(shard_dir, name))
        for group in range(handle.num_row_groups):
            column = handle.read_row_group(group, columns=["episode_id"]).column(0)
            ids.update(str(x) for x in column.to_pylist())
    return ids


def spread(items, n):
    """N evenly-spaced items of a sorted list, deterministically. Same rule as
    run_panel.py's --sample: a fixed subset, so two runs are comparable."""
    if n >= len(items):
        return list(items)
    stride = len(items) / n
    return [items[int(i * stride)] for i in range(n)]


def trim(candidates, total):
    """Cut a tape list to `total`, spread evenly over the days and balanced across seats.

    Spreading over the tape list directly does not work: tapes come out in episode order
    with both seats adjacent, so evenly-spaced positions land on a seat pattern set by the
    stride rather than by anything meaningful -- 20 tapes came out 12 seat-0 to 6 seat-1.
    Spread over *episodes* and alternate the seat taken, which balances both axes.
    """
    by_day = collections.defaultdict(dict)
    for c in candidates:
        by_day[c["day"]].setdefault(c["episode_id"], {})[c["seat"]] = c
    days = sorted(by_day)
    base, extra = divmod(total, len(days))
    out, flip = [], 0
    for i, day in enumerate(days):
        episodes = by_day[day]
        want = base + (1 if i < extra else 0)
        for eid in spread(sorted(episodes, key=int), want):
            seats = episodes[eid]
            out.append(seats.get(flip % 2) or next(iter(seats.values())))
            flip += 1
    return out


def september(args, me):
    pool = clean_rows(args.episodes, args.min_bank, set(DAYS))
    held = shard_ids(args.shards)
    pool = {eid: row for eid, row in pool.items() if eid in held}
    by_day = collections.defaultdict(list)
    for eid, row in pool.items():
        by_day[row["day"]].append(eid)
    print(f"clean September episodes on disk: {len(pool)}")

    per_day = max(1, args.n // len(DAYS))
    chosen = []
    for day in DAYS:
        ids = sorted(by_day.get(day, []), key=int)
        picked = spread(ids, per_day)
        print(f"  {day}: {len(ids):>5} clean -> {len(picked)} sampled")
        chosen.extend(picked)

    candidates = []
    for eid in chosen:
        row = pool[eid]
        for seat in (0, 1):
            if row["teams"][seat] == me:
                continue          # our own route is not a candidate tape
            candidates.append({
                "episode_id": eid, "seat": seat, "day": row["day"],
                "record": f"data/corpus_sept/{eid}.json",
                "team": row["teams"][seat], "bank": row["banks"][seat],
                "opp_bank": row["banks"][1 - seat], "source": "september",
            })
    return candidates


def harvested(args, me):
    """The opponent's tape from each of our own ranked games.

    Cleanliness is read off the record here, not off `episodes.csv`. The csv is a snapshot
    of the external corpus and lags our own match history by days -- it stops at 09-08 while
    these run to 09-10, so requiring membership in it would throw away 627 of 634 tapes,
    precisely the freshest ones this mode exists to collect. The csv's two conditions are
    already enforced upstream: `harvest_episodes.list_episodes` takes PUBLIC episodes only,
    and `extract` refuses any replay where an agent hit an engine ERROR. The csv is still
    consulted, but only to date a tape when it happens to cover it.
    """
    meta = clean_rows(args.episodes, args.min_bank,
                      {f"2026-09-{d:02d}" for d in range(1, 31)} |
                      {f"2026-08-{d:02d}" for d in range(1, 32)})
    candidates, dropped = [], collections.Counter()
    for name in sorted(os.listdir(args.panel)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(args.panel, name)) as fh:
            record = json.load(fh)
        eid = str(record["episode_id"])
        teams = record.get("teams") or []
        if me not in teams:
            dropped["not ours"] += 1
            continue
        if [s for s in (record.get("statuses") or []) if s != "DONE"]:
            dropped["status not DONE"] += 1
            continue
        rewards = [float(x or 0.0) for x in record.get("rewards") or [0, 0]]
        if min(rewards) <= args.min_bank:
            dropped["a side banked nothing"] += 1
            continue
        seat = 1 - teams.index(me)
        candidates.append({
            "episode_id": eid, "seat": seat,
            "day": meta[eid]["day"] if eid in meta else None,
            "record": f"data/episodes/{eid}.json",
            "team": teams[seat], "bank": rewards[seat], "opp_bank": rewards[1 - seat],
            "source": "harvested",
        })
    for reason, count in dropped.most_common():
        print(f"  dropped {count}: {reason}")
    return candidates


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("september", "harvested"), required=True)
    ap.add_argument("--episodes", default=os.path.join(SOURCE, "data", "episodes.csv"))
    ap.add_argument("--shards", default=os.path.join(SOURCE, "data", "corpus_new"))
    ap.add_argument("--panel", default=os.path.join(SOURCE, "data", "episodes"))
    ap.add_argument("--me", default="Mohammad Yaser Hussain")
    ap.add_argument("--min-bank", type=float, default=1000.0,
                    help="drop episodes where either side banked at or below this")
    ap.add_argument("--n", type=int, default=600,
                    help="september mode: how many episodes, split evenly across the days")
    ap.add_argument("--tapes", type=int, default=None,
                    help="trim the emitted tapes to this many, evenly per day. The pilot "
                         "draws from the same --n pool as the full stage, so its records "
                         "are extracted once and reused rather than sampled separately")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    candidates = (september if args.mode == "september" else harvested)(args, args.me)
    if args.tapes:
        candidates = trim(candidates, args.tapes)
        # A day with fewer episodes than its share would silently shrink the draw, and a
        # pilot that quietly ran 14 tapes instead of 20 would be read against a gate
        # written for 20.
        assert len(candidates) == args.tapes, (
            f"asked for {args.tapes} tapes, trim returned {len(candidates)}")
    out = args.out or os.path.join(HERE, f"candidates_{args.mode}.json")
    with open(out, "w") as fh:
        json.dump(candidates, fh, indent=2)

    days = collections.Counter(c["day"] or "undated" for c in candidates)
    seats = collections.Counter(c["seat"] for c in candidates)
    print(f"\n{len(candidates)} candidate tapes  "
          f"(seat 0: {seats[0]}, seat 1: {seats[1]})")
    for day in sorted(days):
        print(f"  {day}: {days[day]}")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
