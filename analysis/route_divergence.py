"""Cluster harvested routes by per-step agreement, not by exact hash.

`dedupe_tapes.py` collapses a pool on the hash of the whole stream. That was the right
tool for the 131-tape converged family, and it is the wrong one for choosing routes to
route *between*: the four screened finalists are four distinct hashes that agree with each
other on 670-705 of 720 actions. Measured, the oracle over them is +236 -- a router has
nothing to switch to, because a near-copy contributes nothing however well it scores.

So this screens on divergence first and strength second. For every clean record it takes
the opponent's stream (the other seat is our own shipped route), scores per-step agreement
against the baked route, and groups what is left into families at a similarity threshold.
A family's representative is its best-banking member, since bank is how you choose what to
test even though it does not rank what to ship.

    .venv/bin/python analysis/route_divergence.py --threshold 0.90 --min-bank 40000
"""
import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EPISODES = os.path.join(HERE, "..", "..", "source", "data", "episodes")
OUR_TEAM = "Mohammad Yaser Hussain"
SHIPPED = ("107912140", 1)
ROW_OFFSET = 1          # replay_agent._ROW_OFFSET: steps[i].action pairs with steps[i-1].obs
BANK_FLOOR = 1000.0     # a side that banked nothing did not really play


def _signature(stream):
    """Per-step canonical-JSON strings, so agreement is a position-by-position count."""
    return tuple(json.dumps(a, sort_keys=True, separators=(",", ":")) for a in stream)


def _agreement(a, b):
    n = min(len(a), len(b))
    if n == 0:
        return 0.0
    return sum(1 for i in range(n) if a[i] == b[i]) / float(max(len(a), len(b)))


def _candidates(path):
    """Opponent streams from every clean record, with the bank they banked."""
    out = []
    for name in sorted(os.listdir(path)):
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(path, name)) as fh:
                rec = json.load(fh)
        except (OSError, ValueError) as exc:
            print(f"  {name}: unreadable ({exc})", file=sys.stderr)
            continue
        teams = rec.get("teams") or []
        rewards = rec.get("rewards") or []
        statuses = rec.get("statuses") or []
        if len(teams) != 2 or len(rewards) != 2:
            continue
        if any(s != "DONE" for s in statuses):
            continue
        if any((r or 0.0) < BANK_FLOOR for r in rewards):
            continue           # free-win contamination: replaying a dead opponent
        if OUR_TEAM not in teams:
            continue
        seat = 1 - teams.index(OUR_TEAM)
        if teams[seat] == OUR_TEAM:
            continue           # a self-match has no opponent stream to harvest
        stream = (rec["actions"][seat] or [])[ROW_OFFSET:]
        if len(stream) < 700:
            continue
        out.append({
            "episode": rec["episode_id"], "seat": seat, "team": teams[seat],
            "bank": float(rewards[seat] or 0.0), "our_bank": float(rewards[1 - seat] or 0.0),
            "submission": rec.get("submission_id"), "sig": _signature(stream),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", default=EPISODES)
    ap.add_argument("--threshold", type=float, default=0.90,
                    help="per-step agreement at or above which two routes are one family")
    ap.add_argument("--min-bank", type=float, default=0.0,
                    help="drop candidates whose own bank was below this")
    ap.add_argument("--out", default=os.path.join(HERE, "route_divergence.json"))
    args = ap.parse_args()

    cands = _candidates(args.episodes)
    print(f"clean opponent streams: {len(cands)}")

    shipped = next((c for c in cands if str(c["episode"]) == SHIPPED[0]
                    and c["seat"] == SHIPPED[1]), None)
    if shipped is None:
        # The shipped route is our own seat in its source episode, not an opponent's.
        with open(os.path.join(args.episodes, f"{SHIPPED[0]}.json")) as fh:
            rec = json.load(fh)
        shipped = {"episode": SHIPPED[0], "seat": SHIPPED[1],
                   "sig": _signature((rec["actions"][SHIPPED[1]] or [])[ROW_OFFSET:])}
    print(f"reference: {shipped['episode']} seat {shipped['seat']}, {len(shipped['sig'])} steps")

    for c in cands:
        c["vs_shipped"] = _agreement(c["sig"], shipped["sig"])

    kept = [c for c in cands if c["bank"] >= args.min_bank]
    near = [c for c in kept if c["vs_shipped"] >= args.threshold]
    distinct = [c for c in kept if c["vs_shipped"] < args.threshold]
    print(f"after --min-bank {args.min_bank:.0f}: {len(kept)}")
    print(f"  near-copies of the shipped route (>= {args.threshold:.2f}): {len(near)}")
    print(f"  candidates that could contribute to a router:              {len(distinct)}")

    buckets = collections.Counter()
    for c in kept:
        buckets[round(c["vs_shipped"], 1)] += 1
    print("\nagreement with the shipped route, binned:")
    for b in sorted(buckets):
        print(f"  {b:.1f}  {'#' * min(60, buckets[b])} {buckets[b]}")

    # Family clustering, greedy by bank: the strongest unassigned route seeds a family and
    # absorbs everything within the threshold of it. Greedy is enough here -- the question
    # is how many genuinely different lines exist, not the optimal partition.
    families = []
    for c in sorted(distinct, key=lambda x: -x["bank"]):
        for fam in families:
            if _agreement(c["sig"], fam["rep"]["sig"]) >= args.threshold:
                fam["members"].append(c)
                break
        else:
            families.append({"rep": c, "members": [c]})

    print(f"\ndistinct families among router candidates: {len(families)}")
    print(f"{'episode':>10} {'seat':>4} {'bank':>9} {'our bank':>9} {'vs ship':>8} {'size':>4}  team")
    for fam in families[:30]:
        r = fam["rep"]
        print(f"{r['episode']:>10} {r['seat']:>4} {r['bank']:>9,.0f} {r['our_bank']:>9,.0f} "
              f"{r['vs_shipped']:>8.3f} {len(fam['members']):>4}  {r['team'][:36]}")

    payload = [{k: v for k, v in f["rep"].items() if k != "sig"} | {"family_size": len(f["members"])}
               for f in families]
    with open(args.out, "w") as fh:
        json.dump(payload, fh, indent=2)
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
