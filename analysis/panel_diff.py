"""Per-episode diff between two panel runs.

The panel's `delta` column is a control only while the candidate is the agent that
played the band. Change `main.py` and it becomes the effect -- and an effect dominated
by whichever games moved most. What decides whether a fix is safe is the opposite
question: how many games it left alone.

    python3 analysis/panel_diff.py before.json after.json
"""
import json
import sys


def load(path):
    return {r["episode_id"]: r for r in json.load(open(path)) if "me" in r}


def main():
    before, after = load(sys.argv[1]), load(sys.argv[2])
    shared = sorted(set(before) & set(after))
    changed, moved = [], 0
    for eid in shared:
        b, a = before[eid], after[eid]
        if (b["me"], b["opp"]) != (a["me"], a["opp"]):
            changed.append((a["me"] - a["opp"]) - (b["me"] - b["opp"]))
            moved += 1
    bw = sum(1 for e in shared if before[e]["me"] > before[e]["opp"])
    aw = sum(1 for e in shared if after[e]["me"] > after[e]["opp"])
    print(f"{len(shared)} shared episodes")
    print(f"  identical:  {len(shared) - moved}")
    print(f"  changed:    {moved}")
    print(f"  record:     {bw}W {len(shared)-bw}L  ->  {aw}W {len(shared)-aw}L")
    if changed:
        gained = sum(1 for d in changed if d > 0)
        print(f"  of the changed: {gained} improved, {len(changed)-gained} regressed")
        print(f"  net margin change over changed games: {sum(changed):+.0f}")
    print("\n  every changed game (margin before -> after):")
    for eid in shared:
        b, a = before[eid], after[eid]
        if (b["me"], b["opp"]) == (a["me"], a["opp"]):
            continue
        flip = ""
        if (b["me"] > b["opp"]) != (a["me"] > a["opp"]):
            flip = "  <-- FLIPPED WIN" if a["me"] > a["opp"] else "  <-- FLIPPED LOSS"
        print(f"    {eid} vs {a['opponent'][:22]:22s} seat {a['our_seat']}  "
              f"{b['me']-b['opp']:+9.0f} -> {a['me']-a['opp']:+9.0f}{flip}")


if __name__ == "__main__":
    main()
