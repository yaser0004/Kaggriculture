"""Self-test for the harvested panel: does a replay reproduce its own episode?

Re-simulates a harvested record by feeding both recorded action streams back
into the engine at the episode's own seed. If the final banks come back equal to
what Kaggle recorded, extraction and alignment are right. If they do not, the
panel is measuring something other than the games we actually played and nothing
downstream is trustworthy -- the same role the closer_cleo mirror self-test plays
for tools/run_league.py.

    .venv/bin/python tools/verify_replay.py data/episodes/*.json --limit 5
"""

import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


from kaggriculture_agent.replay_agent import align_hands, stream_for


def make_agent(stream, seat):
    def agent(obs, config=None):
        step = int(obs.get("step", 0) or 0)
        if step >= len(stream):
            return {"farmer": ["PASS"], "hands": [], "market": []}
        return align_hands(stream[step], obs, seat)
    return agent


def check(path):
    from kaggle_environments import make

    with open(path) as fh:
        record = json.load(fh)
    config = {"episodeSteps": 720, "seed": record.get("seed")}
    if record.get("market_params"):
        config["marketParams"] = record["market_params"]
    env = make("kaggriculture", configuration=config, debug=False)
    env.run([make_agent(stream_for(record, 0), 0), make_agent(stream_for(record, 1), 1)])
    got = [s.reward or 0.0 for s in env.steps[-1]]
    want = [float(r or 0.0) for r in record["rewards"]]
    return record["episode_id"], want, got, got == want


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("records", nargs="+")
    ap.add_argument("--limit", type=int, default=5)
    args = ap.parse_args()

    paths = []
    for pattern in args.records:
        paths.extend(sorted(glob.glob(pattern)) if any(c in pattern for c in "*?[") else [pattern])
    paths = paths[:args.limit]

    exact = 0
    for path in paths:
        episode_id, want, got, ok = check(path)
        drift = [g - w for g, w in zip(got, want)]
        mark = "EXACT" if ok else f"DRIFT {drift[0]:+.0f} / {drift[1]:+.0f}"
        print(f"  {episode_id}  recorded {want[0]:>9.0f} {want[1]:>9.0f}   "
              f"replayed {got[0]:>9.0f} {got[1]:>9.0f}   {mark}")
        exact += ok
    print(f"\n{exact}/{len(paths)} reproduced exactly")
    return 0 if exact == len(paths) else 1


if __name__ == "__main__":
    sys.exit(main())
