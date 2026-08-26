"""Parallel head-to-head league runner.

Usage:
    .venv/bin/python tools/run_league.py --a agents/harvester_v0.py --pool starter,random \
        --games 40 --seeds 9000 --workers 10

Runs paired episodes (both seats) of agent A vs each pool opponent across the
seed range and reports win rates with Wilson intervals.
"""

import argparse
import json
import math
import multiprocessing as mp
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def _episode(job):
    a_path, b_ref, seed, seat = job
    from kaggle_environments import make

    env = make("kaggriculture", configuration={"episodeSteps": 720}, debug=False)
    agents = [a_path, b_ref] if seat == 0 else [b_ref, a_path]
    try:
        env.run(agents)
        rewards = [s.reward or 0.0 for s in env.steps[-1]]
        statuses = [s.status for s in env.steps[-1]]
    except Exception as e:  # noqa: BLE001 - harness must survive any agent crash
        return {"error": str(e), "seed": seed, "seat": seat}
    my_reward = rewards[seat]
    opp_reward = rewards[1 - seat]
    errors = [i for i, st in enumerate(statuses) if st == "ERROR"]
    return {
        "seed": seed,
        "seat": seat,
        "me": my_reward,
        "opp": opp_reward,
        "win": my_reward > opp_reward,
        "tie": my_reward == opp_reward,
        "error_seats": errors,
        "my_status": statuses[seat],
    }


def wilson(p, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (center - half, center + half)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True, help="path to our agent file")
    ap.add_argument("--pool", default="starter,random", help="comma-separated opponents (file paths or built-in names)")
    ap.add_argument("--games", type=int, default=40, help="seeds per opponent (each played from both seats)")
    ap.add_argument("--seeds", type=int, default=9000, help="base seed")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 2))
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args()

    pool = [p.strip() for p in args.pool.split(",") if p.strip()]
    jobs = []
    for opp in pool:
        for i in range(args.games):
            for seat in (0, 1):
                jobs.append((os.path.abspath(args.a), opp, args.seeds + i, seat))

    t0 = time.time()
    results = []
    with mp.Pool(args.workers) as mp_pool:
        for r in mp_pool.imap_unordered(_episode, jobs):
            results.append(r)

    by_opp = {}
    for opp, r in zip([o for o in pool for _ in range(args.games * 2)], results):
        by_opp.setdefault(opp, []).append(r)

    print(f"\n{args.a}  |  {len(jobs)} episodes in {time.time()-t0:.0f}s ({args.workers} workers)\n")
    summary = {}
    for opp in pool:
        rs = by_opp.get(opp, [])
        errs = [r for r in rs if "error" in r or r.get("error_seats")]
        ok = [r for r in rs if "error" not in r and not r.get("error_seats")]
        n = len(ok)
        wins = sum(1 for r in ok if r["win"])
        ties = sum(1 for r in ok if r["tie"])
        wr = wins / n if n else 0.0
        lo, hi = wilson(wr, n)
        me_avg = sum(r["me"] for r in ok) / n if n else 0
        opp_avg = sum(r["opp"] for r in ok) / n if n else 0
        flag = " <-- ERRORS" if errs else ""
        print(
            f"vs {opp:<28} W {wins:>3} T {ties:>3} L {n-wins-ties:>3}  "
            f"winrate {wr*100:5.1f}% [{lo*100:.1f}, {hi*100:.1f}]  bank {me_avg:>9.0f} vs {opp_avg:>9.0f}{flag}"
        )
        summary[opp] = {"n": n, "wins": wins, "ties": ties, "winrate": wr, "wilson": [lo, hi], "errors": len(errs)}

    if args.json_out:
        with open(args.json_out, "w") as f:
            json.dump(summary, f, indent=2)
        print(f"\nwrote {args.json_out}")


if __name__ == "__main__":
    main()
