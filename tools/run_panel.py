"""Score an agent against the panel of opponents we actually faced on the ladder.

Every local benchmark before this one played `closer_cleo.py`, a reference-dataset
agent nobody near the top of the leaderboard runs. This plays the real thing:
each harvested episode contributes the opponent's recorded 719-action stream,
replayed in the seat it actually held, at that episode's own seed, with our
candidate in the other seat.

Because the record also stores what our shipped agent scored in that same
episode, each row is a natural comparison -- same opponent, same seed, same seat
-- and the panel reports both the candidate's margin and its improvement on the
result we actually got.

    .venv/bin/python tools/run_panel.py --a main.py --workers 4

**A replayed opponent cannot react.** It issues its recorded orders on the
recorded turns whatever we do, and market prices here are driven by both players'
volume on shared curves, so every price realised against it is off by an amount
whose sign is not predictable. Treat the panel as a screen. The ladder is the
verdict. See "Measurement discipline" in README.md.
"""

import argparse
import glob
import json
import multiprocessing as mp
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

# Reuse the league's statistics rather than restating them, so the panel and the
# head-to-head harness always agree on what a confidence interval means.
from run_league import mean_ci, sign_test, wilson  # noqa: E402


def _episode(job):
    agent_path, record_path, me = job
    from kaggle_environments import make
    from kaggriculture_agent.replay_agent import align_hands, stream_for

    with open(record_path) as fh:
        record = json.load(fh)
    teams = record["teams"]
    if me not in teams:
        return {"skip": f"{me!r} not in {teams!r}", "record": record_path}
    our_seat = teams.index(me)
    opp_seat = 1 - our_seat

    stream = stream_for(record, opp_seat)

    def opponent(obs, config=None):
        step = int(obs.get("step", 0) or 0)
        if step >= len(stream):
            return {"farmer": ["PASS"], "hands": [], "market": []}
        return align_hands(stream[step], obs, opp_seat)

    config = {"episodeSteps": 720, "seed": record.get("seed")}
    if record.get("market_params"):
        config["marketParams"] = record["market_params"]
    env = make("kaggriculture", configuration=config, debug=False)
    agents = [agent_path, opponent] if our_seat == 0 else [opponent, agent_path]
    try:
        env.run(agents)
        rewards = [s.reward or 0.0 for s in env.steps[-1]]
        statuses = [s.status for s in env.steps[-1]]
    except Exception as exc:  # noqa: BLE001 - the panel must survive a crashing agent
        return {"error": str(exc), "record": record_path}

    recorded = [float(r or 0.0) for r in record["rewards"]]
    return {
        "episode_id": record["episode_id"],
        "opponent": teams[opp_seat],
        "our_seat": our_seat,
        "me": rewards[our_seat],
        "opp": rewards[opp_seat],
        "recorded_me": recorded[our_seat],
        "recorded_opp": recorded[opp_seat],
        "status": statuses[our_seat],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True, help="path to the candidate agent")
    ap.add_argument("--panel", default="data/episodes", help="directory of harvested records")
    ap.add_argument("--me", default="Mohammad Yaser Hussain", help="our team name in the records")
    ap.add_argument("--limit", type=int, default=None)
    # Memory, not cores, is the constraint: one episode holds ~240 MB and the box
    # swaps long before it saturates nproc. See README, "Sweeping the field plan".
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args()

    records = sorted(glob.glob(os.path.join(args.panel, "*.json")))[:args.limit]
    if not records:
        ap.error(f"no records in {args.panel}")
    agent_path = os.path.abspath(args.a)
    jobs = [(agent_path, r, args.me) for r in records]

    t0 = time.time()
    results = []
    with mp.Pool(args.workers) as pool:
        for r in pool.imap_unordered(_episode, jobs):
            results.append(r)

    ok = [r for r in results if "me" in r]
    bad = [r for r in results if "me" not in r]
    errs = [r for r in ok if r["status"] == "ERROR"]

    print(f"\n{args.a}  |  {len(ok)} panel games in {time.time()-t0:.0f}s "
          f"({args.workers} workers)")
    if bad:
        print(f"  {len(bad)} records skipped or errored")
    if errs:
        print(f"  !! {len(errs)} games where our agent ERRORed")

    margins = [r["me"] - r["opp"] for r in ok]
    # The recorded margin is what our shipped agent actually got against this same
    # opponent, seed and seat, so the difference isolates the candidate's effect.
    deltas = [(r["me"] - r["opp"]) - (r["recorded_me"] - r["recorded_opp"]) for r in ok]
    wins = sum(1 for m in margins if m > 0)
    ties = sum(1 for m in margins if m == 0)
    n = len(ok)
    lo, hi = wilson(wins / n, n) if n else (0, 0)
    m_mean, m_lo, m_hi = mean_ci(margins)
    d_mean, d_lo, d_hi = mean_ci(deltas)

    rec_wins = sum(1 for r in ok if r["recorded_me"] > r["recorded_opp"])
    print(f"\n  candidate   {wins}W {ties}T {n-wins-ties}L   "
          f"winrate {wins/n*100:5.1f}% [{lo*100:.1f}, {hi*100:.1f}]")
    print(f"  as shipped  {rec_wins}W {n-rec_wins}L   winrate {rec_wins/n*100:5.1f}%   (recorded on the ladder)")
    print(f"  margin      mean {m_mean:+.0f} [{m_lo:+.0f}, {m_hi:+.0f}]")
    print(f"  delta       mean {d_mean:+.0f} [{d_lo:+.0f}, {d_hi:+.0f}]   sign p={sign_test(deltas):.3f}")

    for seat in (0, 1):
        rows = [r for r in ok if r["our_seat"] == seat]
        if not rows:
            continue
        w = sum(1 for r in rows if r["me"] > r["opp"])
        print(f"    seat {seat}: {w}/{len(rows)} wins")

    worst = sorted(ok, key=lambda r: r["me"] - r["opp"])[:5]
    print("\n  worst 5 matchups:")
    for r in worst:
        print(f"    {r['episode_id']}  vs {r['opponent'][:28]:<28} seat {r['our_seat']}  "
              f"{r['me']:>8.0f} vs {r['opp']:>8.0f}  ({r['me']-r['opp']:+.0f})")

    if args.json_out:
        with open(args.json_out, "w") as fh:
            json.dump(ok, fh, indent=2)
        print(f"\nwrote {args.json_out}")


if __name__ == "__main__":
    main()
