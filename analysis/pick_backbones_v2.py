"""Choose backbone candidates from the post-cutover corpus, ranked by pre-game rating.

Supersedes pick_backbones.py, which read a stale corpus snapshot and ranked on the rating
recorded *on* the episode. That field is post-episode -- across 655 consecutive games of one
submission it moved with that same game's result 655 times and against it 0 -- so ranking by
it quietly selects games the player won, which in a shared market means games where the
opponent did badly. Same defect as ranking by bank, one level less obvious. Here the selector
is the rating the submission carried *into* the game: its rating after its previous episode.

Two other filters matter as much as the ranking:

  * **The engine cutover is between 2026-08-06 and 2026-08-07**, not the ~08-15 previously
    assumed. `townCenterSellInterval` flips 12 -> 24 across that boundary; probing one
    top-rated episode per day, every day from 08-07 replays back to its recorded banks
    exactly under today's engine and 08-06 drifts by ~-89k. The old 08-15 line was throwing
    away 08-07..08-14, which is where the strongest play in the whole dataset sits.
  * **A dead opponent is a free win.** Episodes where either side banked <=1000 are dropped;
    that contamination is how a previous seat-0 route got selected and then measured worthless.

One game per team, the median-bank game among that team's qualifying games -- a typical game
of that line rather than its luckiest. Rating picks what to *test*; the panel picks what ships.

    .venv/bin/python analysis/pick_backbones_v2.py --min-rating 2900 --top 60
"""

import argparse
import collections
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "..", "..", "source")
CUTOVER = "2026-08-07"


def seat_games(episodes_csv, min_bank):
    """Every post-cutover seat-game, tagged with the rating its submission brought in."""
    rows = []
    with open(episodes_csv) as fh:
        for r in csv.DictReader(fh):
            if "PUBLIC" not in r.get("type", "") or r.get("state") != "COMPLETED":
                continue
            if r["end_time"][:10] < CUTOVER:
                continue
            try:
                rows.append((r["end_time"], r["episode_id"],
                             (r["sub_0"], r["sub_1"]),
                             (float(r["rating_0"]), float(r["rating_1"])),
                             (float(r["bank_0"]), float(r["bank_1"])),
                             (r["team_0"], r["team_1"])))
            except (KeyError, ValueError):
                continue
    rows.sort()

    previous = {}
    out = []
    for end_time, episode_id, subs, rating, bank, team in rows:
        for seat in (0, 1):
            entering = previous.get(subs[seat])
            previous[subs[seat]] = rating[seat]
            if entering is None:
                continue          # first game we can see for this submission
            if min(bank) <= min_bank:
                continue          # a side that banked nothing did not really play
            out.append({"episode_id": episode_id, "seat": seat, "pre_rating": entering,
                        "post_rating": rating[seat], "bank": bank[seat],
                        "opp_bank": bank[1 - seat], "team": team[seat], "sub": subs[seat],
                        "day": end_time[:10]})
    return out


def families(path, keys, cut):
    """Optional: the stream-prefix digest of each candidate, to show how far the elite band
    has converged. Never used for selection -- it is a diagnostic, not a filter."""
    if not os.path.exists(path):
        return {}
    wanted = set(keys)
    found = {}
    with open(path) as fh:
        for r in csv.DictReader(fh):
            key = (r["episode_id"], int(r["seat"]))
            if key in wanted:
                found[key] = r.get(cut)
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", default=os.path.join(SOURCE, "data", "episodes.csv"))
    ap.add_argument("--hashes", default=os.path.join(HERE, "..", "research", "corpus",
                                                     "stream_hashes.csv"))
    ap.add_argument("--cut", default="stream_h400")
    ap.add_argument("--min-rating", type=float, default=2900.0)
    ap.add_argument("--min-bank", type=float, default=1000.0,
                    help="drop episodes where either side banked at or below this")
    ap.add_argument("--top", type=int, default=60, help="how many distinct teams to take")
    ap.add_argument("--out", default=os.path.join(HERE, "backbone_candidates.json"))
    args = ap.parse_args()

    pool = seat_games(args.episodes, args.min_bank)
    print(f"post-cutover seat-games with a pre-game rating and two live players: {len(pool)}")
    qualified = [s for s in pool if s["pre_rating"] >= args.min_rating]
    by_team = collections.defaultdict(list)
    for s in qualified:
        by_team[s["team"]].append(s)
    print(f"pre-rating >= {args.min_rating:.0f}: {len(qualified)} seat-games "
          f"across {len(by_team)} teams")

    picks = []
    for team, games in by_team.items():
        games.sort(key=lambda s: s["bank"])
        picks.append(games[len(games) // 2])       # median bank: a typical game of the line
    picks.sort(key=lambda s: -s["pre_rating"])
    chosen = picks[:args.top]

    digests = families(args.hashes, [(c["episode_id"], c["seat"]) for c in chosen], args.cut)
    for c in chosen:
        c["family"] = digests.get((c["episode_id"], c["seat"]))

    seen = collections.Counter(c["family"] for c in chosen if c["family"])
    print(f"\n{'episode':>10} {'st':>3} {'preRat':>8} {'postRat':>8} {'bank':>8} "
          f"{'oppBank':>8}  {'day':10} team")
    for c in chosen:
        print(f"{c['episode_id']:>10} {c['seat']:>3} {c['pre_rating']:>8.0f} "
              f"{c['post_rating']:>8.0f} {c['bank']:>8.0f} {c['opp_bank']:>8.0f}  "
              f"{c['day']:10} {c['team']}")
    if seen:
        dup = {k: v for k, v in seen.items() if v > 1}
        print(f"\n{len(seen)} distinct {args.cut} families among {sum(seen.values())} hashed "
              f"picks" + (f"; shared lines: {sorted(dup.values(), reverse=True)}" if dup
                          else "; every pick is a different line"))
    else:
        print(f"\nno stream hashes cover these episodes -- families unknown")

    with open(args.out, "w") as fh:
        json.dump(chosen, fh, indent=2)
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
