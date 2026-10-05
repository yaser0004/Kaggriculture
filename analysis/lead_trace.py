"""When in the game does the shipped route lose its lead?

H1 says elite agents are frozen through ~turn 200 and reactive afterwards, and that we
ship one frozen sample of such a policy. If that is what costs us the ladder, the losses
should be decided *late* -- level or ahead through the shared-backbone turns, then bleeding
out over the stretch where the opponent is adapting and we are still reading a tape.

The alternative -- behind from the opening -- would mean the backbone itself is wrong and
the reactive endgame is not the thing to build.

Records money per turn for both seats and reports where the sign of the lead settles.

    .venv/bin/python analysis/lead_trace.py --games 12
"""
import argparse
import glob
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE = os.path.join(ROOT, "source")
sys.path.insert(0, SOURCE)

ME = "Mohammad Yaser Hussain"
# The agent is called for steps 0..718, so 719 is never observed; 700 is the last read.
CHECKPOINTS = (100, 200, 300, 400, 500, 600, 700)


def run(record_path):
    from kaggle_environments import make
    from kaggriculture_agent.replay_agent import align_hands, stream_for

    with open(record_path) as fh:
        record = json.load(fh)
    if ME not in record["teams"]:
        return None
    our_seat = record["teams"].index(ME)
    opp_seat = 1 - our_seat
    stream = stream_for(record, opp_seat)
    lead = {}
    cap = {}

    def opponent(obs, config=None):
        step = int(obs.get("step", 0) or 0)
        if step >= len(stream):
            return {"farmer": ["PASS"], "hands": [], "market": []}
        return align_hands(stream[step], obs, opp_seat)

    import importlib.util
    spec = importlib.util.spec_from_file_location("main_lt", os.path.join(SOURCE, "main.py"))
    main_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(main_mod)

    def assets(farm):
        """Built capital, so a cash lead is not mistaken for a winning position.

        A frozen route that cashes out early looks ahead on money at turn 300 and loses
        anyway; that is a different failure from being out-adapted, and it implies a
        different fix. Counting what the farm owns separates the two.

        `tiles[y][x]` is None (empty, unlocked), the string "LOCKED", or a structure dict
        carrying "kind" -- PLANT for a crop, or the animal's structure with an "animal"
        key once stocked. There is no farm["animals"] list; livestock is read off the tiles.
        """
        counts = {"hands": len(farm.get("hands") or []), "plants": 0, "livestock": 0}
        for row in farm.get("tiles") or []:
            for tile in row:
                if not isinstance(tile, dict):
                    continue
                if tile.get("animal"):
                    counts["livestock"] += 1
                elif tile.get("kind") == "PLANT":
                    counts["plants"] += 1
        return counts

    def ours(obs, config=None):
        step = int(obs.get("step", 0) or 0)
        farms = obs.get("farms") or []
        if len(farms) == 2:
            # Money alone understates a farm mid-harvest, but both sides are read the
            # same way at the same turn, so the *difference* stays a fair comparison.
            lead[step] = (float(farms[our_seat].get("money", 0) or 0)
                          - float(farms[opp_seat].get("money", 0) or 0))
            if step in CHECKPOINTS:
                mine, theirs = assets(farms[our_seat]), assets(farms[opp_seat])
                cap[step] = {k: mine[k] - theirs[k] for k in mine}
        return main_mod.agent(obs, config)

    config = {"episodeSteps": 720, "seed": record.get("seed")}
    if record.get("market_params"):
        config["marketParams"] = record["market_params"]
    env = make("kaggriculture", configuration=config, debug=False)
    env.run([ours, opponent] if our_seat == 0 else [opponent, ours])
    rewards = [s.reward or 0.0 for s in env.steps[-1]]
    return {
        "episode": record["episode_id"], "seat": our_seat,
        "final": rewards[our_seat] - rewards[opp_seat],
        "lead": {c: lead.get(c) for c in CHECKPOINTS},
        "cap": cap,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--band", default="56063196")
    ap.add_argument("--games", type=int, default=12)
    ap.add_argument("--panel", default=os.path.join(SOURCE, "data", "episodes"))
    # Episode ids run in time order, and a fresh submission starts at rating 600 and
    # climbs. So the *earliest* episodes of a band are warm-up games against opposition
    # the settled agent never sees again -- the same band-pooling error one level down.
    # Default to the tail: the games played once the rating had settled.
    ap.add_argument("--from-start", action="store_true",
                    help="sample the band's earliest (warm-up) episodes instead of its latest")
    args = ap.parse_args()
    os.chdir(SOURCE)

    records = []
    for path in sorted(glob.glob(os.path.join(args.panel, "*.json"))):
        with open(path) as fh:
            if str(json.load(fh).get("submission_id")) == args.band:
                records.append(path)
    records = records[:args.games] if args.from_start else records[-args.games:]

    rows = [r for r in (run(p) for p in records) if r]
    print(f"band {args.band}: {len(rows)} games   (money lead, ours minus theirs)\n")
    head = "  ".join(f"t{c:<6}" for c in CHECKPOINTS)
    print(f"{'episode':>10} {'seat':>4}  {head}  {'final':>9}")
    for r in rows:
        cells = "  ".join(f"{(r['lead'][c] if r['lead'][c] is not None else 0):+7.0f}"
                          for c in CHECKPOINTS)
        print(f"{r['episode']:>10} {r['seat']:>4}  {cells}  {r['final']:+9.0f}")

    print("\nshare of games where we are ahead, by turn:")
    for c in CHECKPOINTS:
        vals = [r["lead"][c] for r in rows if r["lead"][c] is not None]
        if not vals:
            continue
        ahead = sum(1 for v in vals if v > 0)
        print(f"  t{c:<5} ahead in {ahead:2d}/{len(vals):2d}   median lead {statistics.median(vals):+8.0f}")
    finals = [r["final"] for r in rows]
    print(f"  final  ahead in {sum(1 for v in finals if v>0):2d}/{len(finals):2d}   "
          f"median {statistics.median(finals):+8.0f}")

    print("\nbuilt capital, ours minus theirs (median over games):")
    print(f"  {'turn':>6} {'hands':>8} {'plants':>8} {'livestock':>9}")
    for c in CHECKPOINTS:
        vals = [r["cap"][c] for r in rows if c in r["cap"]]
        if not vals:
            continue
        med = {k: statistics.median(v[k] for v in vals) for k in ("hands", "plants", "livestock")}
        print(f"  {c:>6} {med['hands']:>+8.1f} {med['plants']:>+8.1f} {med['livestock']:>+9.1f}")


if __name__ == "__main__":
    main()
