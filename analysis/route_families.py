"""Where does the shipped route sit in the ladder's action space?

Reads the public corpus's small CSVs (georgymamarin/kaggriculture-episodes, mirrored
into ai/research/corpus/) and answers two questions the 276-record self-panel could not:

  1. Is the shipped route's line the one the ladder converged on, or an outlier?
  2. Is the team we copied playing a frozen route, or a reactive policy we sampled once?

The stream hash is the corpus's own definition (ai/research/corpus/features.py): sha256
over canonical-JSON actions, NUL between turns, raw row 0 skipped, first 16 hex, cut at
turns 24/100/200/400/719. Recomputing it locally is what lets our own harvested records
join against 90k+ corpus seat-games; the join is asserted, not assumed.
"""
import collections
import csv
import hashlib
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS = os.path.join(ROOT, "research", "corpus")
EPISODES = os.path.join(ROOT, "..", "source", "data", "episodes")

PREFIXES = (24, 100, 200, 400, 719)
CUTOVER = "2026-08-16"   # engine 1.32.7 landed Aug 15; earlier play is a different game
SHIPPED = ("105940728", 1)
SOURCE_TEAM = "Kaggriculture Agent"


def stream_hashes(actions):
    """The corpus hash over one seat's raw action stream, cut at each prefix."""
    h = hashlib.sha256()
    out = {}
    for turn, action in enumerate(actions):
        if not turn:
            continue          # raw row 0 is the engine's opening pass, skipped by convention
        h.update(json.dumps(action or {}, sort_keys=True, separators=(",", ":")).encode())
        h.update(b"\0")
        if turn in PREFIXES:
            out["stream_h%d" % turn] = h.hexdigest()[:16]
    return out


def load_corpus():
    seats = {}
    with open(os.path.join(CORPUS, "episodes.csv")) as fh:
        for row in csv.DictReader(fh):
            if "PUBLIC" not in row.get("type", ""):
                continue
            day = row["end_time"][:10]
            for seat in ("0", "1"):
                try:
                    seats[(row["episode_id"], seat)] = {
                        "rating": float(row["rating_" + seat]),
                        "bank": float(row["bank_" + seat]),
                        "team": row["team_" + seat],
                        "sub": row["sub_" + seat],
                        "day": day,
                    }
                except (KeyError, ValueError):
                    pass          # a seat with no rating yet is not a data point
    with open(os.path.join(CORPUS, "stream_hashes.csv")) as fh:
        hashes = {(r["episode_id"], r["seat"]): r for r in csv.DictReader(fh)}
    with open(os.path.join(CORPUS, "teams.csv")) as fh:
        names = {r["team_id"]: r["team_name"] for r in csv.DictReader(fh)}
    return seats, hashes, names


def check_join(hashes):
    """Our recomputation must reproduce the corpus's own hashes, or nothing below joins.

    None of our harvested episodes are in the corpus (coverage is priority-based), so the
    check runs the other way: the shipped route's recomputed prefixes must land in real
    corpus families. A hash we computed differently would match nothing at every cut, which
    is indistinguishable from a genuinely unique route -- so this is the guard that keeps
    "our line is rare" from being an artifact of a serialisation mismatch.
    """
    record = json.load(open(os.path.join(EPISODES, "%s.json" % SHIPPED[0])))
    mine = stream_hashes(record["actions"][SHIPPED[1]])
    hit = {cut: sum(1 for r in hashes.values() if r.get(cut) == mine[cut]) for cut in mine}
    if not any(hit.values()):
        sys.exit("JOIN FAILED: no corpus row matches any prefix of the shipped route; "
                 "the local hash does not reproduce the corpus definition")
    return mine, hit


def main():
    seats, hashes, names = load_corpus()
    mine, hit = check_join(hashes)
    print("shipped route %s seat %d" % SHIPPED)
    for cut in sorted(mine, key=lambda c: int(c[8:])):
        print("  %-12s %s   corpus rows sharing it: %d" % (cut, mine[cut], hit[cut]))

    pool = [(k, v) for k, v in seats.items()
            if v["day"] >= CUTOVER and hashes.get(k, {}).get("turns") == "719"]
    print("\npool: %d seat-games (post-cutover, full 719)" % len(pool))

    print("\n=== how rare is our line? ===")
    for cut in ("stream_h24", "stream_h100", "stream_h200", "stream_h400"):
        fam = collections.defaultdict(list)
        for k, v in pool:
            fam[hashes[k][cut]].append(v)
        ours = fam.get(mine[cut], [])
        biggest = max(fam.values(), key=len)
        print("  %-12s ours n=%-6d | largest family n=%-6d (%d distinct families)"
              % (cut, len(ours), len(biggest), len(fam)))

    print("\n=== best-rated families (n>=40) -- the pool a future route sweep draws from ===")
    for cut in ("stream_h100", "stream_h400"):
        fam = collections.defaultdict(list)
        for k, v in pool:
            fam[hashes[k][cut]].append(v)
        ranked = sorted(((h, v) for h, v in fam.items() if len(v) >= 40),
                        key=lambda kv: -statistics.mean(x["rating"] for x in kv[1]))
        print("  %s:" % cut)
        for h, v in ranked[:5]:
            print("    %s n=%-5d subs=%-4d meanRating=%6.0f meanBank=%7.0f"
                  % (h, len(v), len({x["sub"] for x in v}),
                     statistics.mean(x["rating"] for x in v),
                     statistics.mean(x["bank"] for x in v)))

    print("\n=== is the team we copied frozen or reactive? ===")
    team_id = next((t for t, n in names.items() if n == SOURCE_TEAM), None)
    if team_id is None:
        print("  %r is not in teams.csv" % SOURCE_TEAM)
        return
    theirs = [(k, v) for k, v in seats.items() if v["team"] == team_id]
    bysub = collections.defaultdict(list)
    for k, v in theirs:
        if hashes.get(k, {}).get("turns") == "719":
            bysub[v["sub"]].append(k)
    print("  team %s (%s): %d seat-games in corpus, %d with hashes"
          % (SOURCE_TEAM, team_id, len(theirs), sum(len(v) for v in bysub.values())))
    for sub, keys in sorted(bysub.items(), key=lambda kv: -len(kv[1])):
        if len(keys) < 2:
            continue
        counts = " ".join("%s %d/%d" % (c[8:], len({hashes[k][c] for k in keys}), len(keys))
                          for c in ("stream_h24", "stream_h100", "stream_h200",
                                    "stream_h400", "stream_h719"))
        print("    sub %s: distinct streams per cut -- %s" % (sub, counts))
    print("  (a cut reading 1/N is frozen through that turn; N/N is a distinct stream "
          "every game)")


if __name__ == "__main__":
    main()
