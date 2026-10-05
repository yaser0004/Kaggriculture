"""How often does the shipped route command hands the farm does not have?

`main.py` replays `_TRACE[step]` verbatim -- unlike `replay_agent.py` and
`route_variant.py`, it has no `align_hands`. The recorded stream carries the hand
count of *its* episode; replayed against a different opponent a HIRE can fail on cash
the recording had, so the two counts can drift apart.

The engine's behaviour on a mismatch is a silent per-hand no-op, not a rejected turn:
`_apply_unit_action` returns early when `_farmer_position` is None (surplus index), and
hands past the end of the action list simply receive nothing. So the cost is idle
hand-turns, bounded, not a lost turn -- which is worth measuring rather than assuming,
because the route's measured strength is only the route's own if it is being executed
rather than silently truncated.

    .venv/bin/python analysis/hand_mismatch.py --games 6
"""
import argparse
import collections
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE = os.path.join(ROOT, "source")
sys.path.insert(0, SOURCE)

ME = "Mohammad Yaser Hussain"


def run(record_path, main_mod):
    from kaggle_environments import make
    from kaggriculture_agent.replay_agent import align_hands, stream_for

    with open(record_path) as fh:
        record = json.load(fh)
    if ME not in record["teams"]:
        return None
    our_seat = record["teams"].index(ME)
    opp_seat = 1 - our_seat
    stream = stream_for(record, opp_seat)

    def opponent(obs, config=None):
        step = int(obs.get("step", 0) or 0)
        if step >= len(stream):
            return {"farmer": ["PASS"], "hands": [], "market": []}
        return align_hands(stream[step], obs, opp_seat)

    tally = collections.Counter()
    idle = surplus = 0

    def instrumented(obs, config=None):
        nonlocal idle, surplus
        step = min(int(obs.get("step", 0) or 0), len(main_mod._TRACE) - 1)
        want = len(main_mod._TRACE[step].get("hands") or [])
        farms = obs.get("farms") or []
        player = int(obs.get("player", 0) or 0)
        have = len((farms[player].get("hands") or []) if player < len(farms) else [])
        if want != have:
            tally["mismatched_turns"] += 1
            idle += max(0, have - want)        # hands we own that get no command
            surplus += max(0, want - have)     # commands aimed at hands we do not own
        tally["turns"] += 1
        return main_mod.agent(obs, config)

    config = {"episodeSteps": 720, "seed": record.get("seed")}
    if record.get("market_params"):
        config["marketParams"] = record["market_params"]
    env = make("kaggriculture", configuration=config, debug=False)
    agents = [instrumented, opponent] if our_seat == 0 else [opponent, instrumented]
    env.run(agents)
    rewards = [s.reward or 0.0 for s in env.steps[-1]]
    return {
        "episode": record["episode_id"], "seat": our_seat,
        "turns": tally["turns"], "mismatched_turns": tally["mismatched_turns"],
        "idle_hand_turns": idle, "surplus_commands": surplus,
        "me": rewards[our_seat], "opp": rewards[opp_seat],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--band", default="56063196")
    ap.add_argument("--games", type=int, default=6)
    ap.add_argument("--panel", default=os.path.join(SOURCE, "data", "episodes"))
    args = ap.parse_args()

    os.chdir(SOURCE)   # main.py's loader resolves paths relative to the repo root
    import importlib.util
    spec = importlib.util.spec_from_file_location("main_hm", os.path.join(SOURCE, "main.py"))
    main_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(main_mod)

    records = []
    for path in sorted(glob.glob(os.path.join(args.panel, "*.json"))):
        with open(path) as fh:
            if str(json.load(fh).get("submission_id")) == args.band:
                records.append(path)
    records = records[:args.games]
    print(f"band {args.band}: {len(records)} games\n")

    rows = [r for r in (run(p, main_mod) for p in records) if r]
    hdr = f"{'episode':>10} {'seat':>4} {'mismatch/turns':>15} {'idle hand-turns':>16} {'surplus cmds':>13}"
    print(hdr)
    for r in rows:
        print(f"{r['episode']:>10} {r['seat']:>4} {r['mismatched_turns']:>7}/{r['turns']:<7} "
              f"{r['idle_hand_turns']:>16} {r['surplus_commands']:>13}")
    tot_t = sum(r["turns"] for r in rows)
    tot_m = sum(r["mismatched_turns"] for r in rows)
    print(f"\n{tot_m} mismatched turns of {tot_t} ({tot_m/tot_t*100:.1f}%) over {len(rows)} games")
    print(f"idle hand-turns {sum(r['idle_hand_turns'] for r in rows)}, "
          f"surplus commands {sum(r['surplus_commands'] for r in rows)}")


if __name__ == "__main__":
    main()
