"""Regenerate `main._SUPPLY` -- per-step remaining sell volume of the field plan.

`_reserve_price` and `_race_factor` ask "is this product structurally oversupplied
between here and the end of the season?", and the supply half of that ratio is how
much of the item *we* still have to sell. The plan's nominal quantities cannot
answer it: the shipped route carries 78 SELL orders of quantity 1000, which the
engine clamps to whatever the shed actually holds. Only realized volume is
meaningful, so this measures it by running the plan and counting committed units.

The count is taken by wrapping the engine's `_commit_unit`, which is the single
place a SELL unit succeeds. Diffing sheds instead would confuse a sale with a
`BUY_PRODUCT` of the same item, and reading the observation understates -- farm
actions drop harvest into the shed before the market resolves.

Re-run this whenever the field plan changes; the blob it prints is calibrated to
one route and is stale for any other.

    .venv/bin/python tools/measure_supply.py --seeds 9000,9001,9002 > /tmp/supply.txt
"""

import argparse
import base64
import json
import os
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

STEPS = 720


def _measure(agent_path, seed):
    """Realized SELL units per (step, item) for seat 0 of one self-play episode."""
    from kaggle_environments import make
    from kaggle_environments.envs.kaggriculture import kaggriculture as eng

    sold = {}
    state = {"step": 0, "farms": []}
    original_commit = eng._commit_unit
    # The environment registry binds `interpreter` at import time, so patching it
    # never reaches `env.run`. `_process_market` is looked up on the module at
    # call time, which is why the step/seat context is taken from there.
    original_market = eng._process_market

    def commit(op, item, price, farm, private, market, shed_capacity=100):
        ok = original_commit(op, item, price, farm, private, market, shed_capacity)
        if ok and op == "SELL":
            seat = next((i for i, f in enumerate(state["farms"]) if f is farm), None)
            if seat == 0:
                key = (state["step"], item)
                sold[key] = sold.get(key, 0) + 1
        return ok

    def process_market(st, env):
        obs0 = st[0].observation
        state["step"] = getattr(obs0, "step", 0) or 0
        state["farms"] = list(getattr(obs0, "farms", None) or [])
        return original_market(st, env)

    eng._commit_unit = commit
    eng._process_market = process_market
    try:
        env = make("kaggriculture",
                   configuration={"episodeSteps": STEPS, "seed": seed}, debug=False)
        env.run([agent_path, agent_path])
    finally:
        eng._commit_unit = original_commit
        eng._process_market = original_market
    return sold


def _suffix_sums(per_seed, items):
    """item -> [units still to be sold from step s onward], averaged over seeds."""
    supply = {}
    for item in items:
        totals = [0.0] * (STEPS + 1)
        for sold in per_seed:
            running = 0
            tail = [0] * (STEPS + 1)
            for step in range(STEPS - 1, -1, -1):
                running += sold.get((step, item), 0)
                tail[step] = running
            for step in range(STEPS + 1):
                totals[step] += tail[step]
        supply[item] = [int(round(v / len(per_seed))) for v in totals]
    return supply


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default=os.path.join(ROOT, "main.py"))
    ap.add_argument("--seeds", default="9000,9001,9002",
                    help="comma-separated seeds; weed spawns and the shop draw differ")
    args = ap.parse_args()

    import main as submission
    items = list(submission._MP)
    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    per_seed = [_measure(os.path.abspath(args.a), seed) for seed in seeds]
    supply = _suffix_sums(per_seed, items)

    for item in items:
        old = submission._SUPPLY.get(item, [0])[0]
        print(f"# {item:<11} season volume  now {supply[item][0]:>6}   shipped blob {old:>6}",
              file=sys.stderr)

    blob = base64.b85encode(zlib.compress(json.dumps(supply, separators=(",", ":")).encode(), 9))
    print("_SUPPLY = json.loads(zlib.decompress(base64.b85decode(")
    print(f"    {blob.decode()!r}\n)).decode(\"utf-8\"))")


if __name__ == "__main__":
    main()
