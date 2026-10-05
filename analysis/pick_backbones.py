"""Choose alternative backbones to test against the in-band panel.

Three hypotheses died on the finding that this rating band has converged: everyone buys
the same things on the same turns, and we already run an equivalent line. An edge has to
come from outside that consensus, which means a different backbone.

Selection rule, and it matters: candidates are ranked by the **rating** of the play they
come from, never by recorded bank. Bank is the selector this project has been burned by
twice -- across ten harvested routes bank ran 132k-167k while panel delta ran -2,525 to
+50,707, and the highest-banking route placed second. Rating is a property of the team,
not of the individual route, so it too only picks what to *test*; the panel picks what to
ship.

Prefers lines run by many distinct submissions at high rating -- a consensus elite backbone
rather than one team's idiosyncratic game -- and requires September play, which is entirely
post the engine cutover.

SUPERSEDED by pick_backbones_v2.py, on two counts measured 2026-09-10:

  * The cutover is between 2026-08-06 and 2026-08-07, not ~08-15 -- `townCenterSellInterval`
    flips 12 -> 24 there, and every day from 08-07 replays back to its recorded banks exactly
    under today's engine. Restricting to September threw away 08-07..08-31, which holds the
    strongest play in the dataset.
  * `rating_N` here is the rating *after* the episode, so ranking by it selects games the
    player won -- outcome-coupled in a shared market, the same defect as ranking by bank.

Kept for the family-clustering code and as a record of the selection rule. See
ai/analysis/cutover-correction.md.

    .venv/bin/python analysis/pick_backbones.py --top 12
"""

import argparse
import collections
import csv
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(HERE, "..", "research", "corpus")


def load():
    seats = {}
    with open(os.path.join(CORPUS, "episodes.csv")) as fh:
        for row in csv.DictReader(fh):
            if "PUBLIC" not in row.get("type", ""):
                continue
            day = row["end_time"][:10]
            if day < "2026-09-01":
                continue
            for seat in ("0", "1"):
                try:
                    seats[(row["episode_id"], seat)] = {
                        "rating": float(row["rating_" + seat]),
                        "bank": float(row["bank_" + seat]),
                        "team": row["team_" + seat], "sub": row["sub_" + seat], "day": day,
                    }
                except (KeyError, ValueError):
                    pass
    with open(os.path.join(CORPUS, "stream_hashes.csv")) as fh:
        hashes = {(r["episode_id"], r["seat"]): r for r in csv.DictReader(fh)}
    with open(os.path.join(CORPUS, "teams.csv")) as fh:
        names = {r["team_id"]: r["team_name"] for r in csv.DictReader(fh)}
    return seats, hashes, names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", default="stream_h400",
                    help="prefix depth defining a family (h400 = same line through turn 400)")
    ap.add_argument("--min-family", type=int, default=8)
    ap.add_argument("--top", type=int, default=12)
    # Deliberately not backbone_candidates.json: that is pick_backbones_v2.py's live output
    # and this superseded tool must not be able to clobber it by being run out of habit.
    ap.add_argument("--out", default=os.path.join(HERE, "backbone_candidates_legacy.json"))
    args = ap.parse_args()

    seats, hashes, names = load()
    pool = [(k, v) for k, v in seats.items() if hashes.get(k, {}).get("turns") == "719"]
    print(f"September pool: {len(pool)} seat-games with a full 719-turn stream")

    families = collections.defaultdict(list)
    for key, meta in pool:
        families[hashes[key][args.cut]].append((key, meta))

    ranked = []
    for digest, members in families.items():
        if len(members) < args.min_family:
            continue
        ratings = [m["rating"] for _, m in members]
        subs = {m["sub"] for _, m in members}
        # Representative: the member at the family's median rating, so the extracted stream
        # is a typical game of that line rather than its luckiest.
        pick = sorted(members, key=lambda km: km[1]["rating"])[len(members) // 2]
        ranked.append({
            "family": digest, "cut": args.cut, "n": len(members), "submissions": len(subs),
            "mean_rating": statistics.mean(ratings), "max_rating": max(ratings),
            "mean_bank": statistics.mean(m["bank"] for _, m in members),
            "episode_id": pick[0][0], "seat": int(pick[0][1]),
            "team": names.get(pick[1]["team"], pick[1]["team"]),
            "rating": pick[1]["rating"], "bank": pick[1]["bank"], "day": pick[1]["day"],
        })
    ranked.sort(key=lambda r: -r["mean_rating"])
    chosen = ranked[:args.top]

    print(f"{len(ranked)} families with n>={args.min_family} at {args.cut}; top {len(chosen)}:\n")
    print(f"{'family':18s} {'n':>4} {'subs':>5} {'meanRat':>8} {'meanBank':>9} "
          f"{'episode':>11} {'st':>3}  team")
    for r in chosen:
        print(f"{r['family']:18s} {r['n']:>4} {r['submissions']:>5} {r['mean_rating']:>8.0f} "
              f"{r['mean_bank']:>9.0f} {r['episode_id']:>11} {r['seat']:>3}  {r['team'][:26]}")
    with open(args.out, "w") as fh:
        json.dump(chosen, fh, indent=2)
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
