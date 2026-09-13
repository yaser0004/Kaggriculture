"""Parallel head-to-head league runner.

Usage:
    .venv/bin/python tools/run_league.py --a agents/harvester_v0.py --pool starter,random \
        --games 40 --seeds 9000 --workers 10

Runs paired episodes (both seats) of agent A vs each pool opponent across the
seed range.

Two statistics are reported per opponent:

  win rate, with a 95% Wilson interval -- the headline, but blunt. A few-hundred
  coin edge on a ~90k bank needs hundreds of games to move it.

  paired margin -- for each seed, (me - opp) at seat 0 plus (me - opp) at seat 1.
  Seating cancels exactly in that sum, which makes it far more sensitive. A seed
  where the variant never fires pairs to exactly 0; those are absent
  measurements, not evidence of no effect, so the mean and CI are taken over
  firing seeds only and the fire rate is reported separately.

Both statistics use 95% confidence. Accept a config only when the Wilson lower
bound clears 50% AND the paired-margin CI excludes 0.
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

    # The seed MUST reach the configuration. Without it every episode is an
    # independent random game, so the two seats of a "pair" are different
    # matches and paired differencing is meaningless.
    env = make(
        "kaggriculture",
        configuration={"episodeSteps": 720, "seed": seed},
        debug=False,
    )
    agents = [a_path, b_ref] if seat == 0 else [b_ref, a_path]
    try:
        env.run(agents)
        rewards = [s.reward or 0.0 for s in env.steps[-1]]
        statuses = [s.status for s in env.steps[-1]]
    except Exception as e:  # noqa: BLE001 - harness must survive any agent crash
        return {"error": str(e), "opp": b_ref, "seed": seed, "seat": seat}
    my_reward = rewards[seat]
    opp_reward = rewards[1 - seat]
    errors = [i for i, st in enumerate(statuses) if st == "ERROR"]
    return {
        "opp": b_ref,
        "seed": seed,
        "seat": seat,
        "me": my_reward,
        "opp_bank": opp_reward,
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


def mean_ci(values, z=1.96):
    """Mean and 95% normal CI. Returns (mean, lo, hi); CI is degenerate below n=2."""
    n = len(values)
    if n == 0:
        return (0.0, 0.0, 0.0)
    mean = sum(values) / n
    if n < 2:
        return (mean, mean, mean)
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    half = z * math.sqrt(var / n)
    return (mean, mean - half, mean + half)


def sign_test(values):
    """Two-sided sign test p-value. Zeros are dropped as uninformative."""
    pos = sum(1 for v in values if v > 0)
    neg = sum(1 for v in values if v < 0)
    n = pos + neg
    if n == 0:
        return 1.0
    k = max(pos, neg)
    tail = sum(math.comb(n, i) for i in range(k, n + 1)) / (2 ** n)
    return min(1.0, 2 * tail)


def paired_margins(results):
    """seed -> (me-opp at seat 0) + (me-opp at seat 1), for seeds with both seats."""
    by_seed = {}
    for r in results:
        by_seed.setdefault(r["seed"], {})[r["seat"]] = r["me"] - r["opp_bank"]
    return {
        seed: seats[0] + seats[1]
        for seed, seats in by_seed.items()
        if 0 in seats and 1 in seats
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True, help="path to our agent file")
    ap.add_argument("--pool", default="starter,random", help="comma-separated opponents (file paths or built-in names)")
    ap.add_argument("--games", type=int, default=40, help="seeds per opponent (each played from both seats)")
    ap.add_argument("--seeds", type=int, default=9000, help="base seed")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 2))
    ap.add_argument("--json-out", default=None)
    ap.add_argument(
        "--env",
        action="append",
        default=[],
        metavar="KEY=VAL",
        help="env var for the variant agent, set before the pool forks; repeatable. "
             "Module-global mutation does not survive fork, so this is how config "
             "reaches the workers -- one invocation per config.",
    )
    args = ap.parse_args()

    for pair in args.env:
        key, _, value = pair.partition("=")
        if not key:
            ap.error(f"--env expects KEY=VAL, got {pair!r}")
        os.environ[key] = value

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

    # Group by the opponent carried in the result. imap_unordered does not
    # preserve job order, so zipping against the job list misattributes results
    # whenever the pool holds more than one opponent.
    by_opp = {}
    for r in results:
        by_opp.setdefault(r["opp"], []).append(r)

    env_note = f"  |  env {' '.join(args.env)}" if args.env else ""
    print(f"\n{args.a}  |  {len(jobs)} episodes in {time.time()-t0:.0f}s ({args.workers} workers){env_note}\n")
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
        opp_avg = sum(r["opp_bank"] for r in ok) / n if n else 0

        pairs = paired_margins(ok)
        firing = [m for m in pairs.values() if m != 0]
        fire_rate = len(firing) / len(pairs) if pairs else 0.0
        m_mean, m_lo, m_hi = mean_ci(firing)
        p_sign = sign_test(list(pairs.values()))
        decisive = lo > 0.5 and firing and (m_lo > 0 or m_hi < 0)

        flag = "  <-- ERRORS" if errs else ""
        print(f"vs {opp}{flag}")
        print(
            f"    winrate  {wr*100:5.1f}% [{lo*100:5.1f}, {hi*100:5.1f}]   "
            f"W {wins} T {ties} L {n-wins-ties}   bank {me_avg:.0f} vs {opp_avg:.0f}"
        )
        print(
            f"    paired   fired {len(firing)}/{len(pairs)} seeds ({fire_rate*100:.0f}%)   "
            f"mean {m_mean:+.0f} [{m_lo:+.0f}, {m_hi:+.0f}]   sign p={p_sign:.3f}"
        )
        print(f"    verdict  {'ACCEPT' if decisive else 'not separated from zero'}\n")

        summary[opp] = {
            "n": n, "wins": wins, "ties": ties, "winrate": wr, "wilson": [lo, hi],
            "errors": len(errs), "seeds_paired": len(pairs), "seeds_fired": len(firing),
            "fire_rate": fire_rate, "margin_mean": m_mean, "margin_ci": [m_lo, m_hi],
            "sign_p": p_sign, "decisive": decisive,
            # Per-seed margins, so several configs measured on one seed set can be
            # compared seed by seed -- an oracle over routes needs the individual
            # pairings, not the aggregate.
            "margins": {str(seed): m for seed, m in sorted(pairs.items())},
        }

    if args.json_out:
        with open(args.json_out, "w") as f:
            json.dump(summary, f, indent=2)
        print(f"wrote {args.json_out}")


if __name__ == "__main__":
    main()
