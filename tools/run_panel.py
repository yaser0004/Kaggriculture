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

**Scoring above our own band.** `--as-seat N` drops the `--me` lookup and plays seat N of
every record against the other seat's recorded stream. That admits corpus episodes we
never played, which is the only way to ask whether a candidate can *climb* rather than
hold the band matchmaking hands it. Read the numbers differently there: `recorded_me` is
the bank of the (stronger) player whose seat we took, so `delta` answers "did we beat the
player who actually sat here, against this same opponent". It flatters us -- that player
faced a live opponent and we face a recording that cannot react to us -- so treat it as a
direction finder and let the own-band panel decide what ships.

**`--sample` measures, `--limit` does not.** `--limit` slices `records[:n]` after the
id sort, i.e. the band's *earliest* episodes -- and a submission enters the ladder at
rating 600 and climbs, so those are its weakest opposition. It is a smoke-test knob and
must never carry a number anyone reads. `--sample N` takes N evenly-spaced records from
the same sorted list, deterministically, so a subset is representative of the band's whole
rating arc. The two are mutually exclusive.

**Mind the rating band.** Matchmaking is rating-aware, so each submission met the
opposition its own score deserved. Our 379-rated first submission drew opponents
the current agent beats 19-0 at +116k a game; pooling those with the real ones
moved the headline margin from -4,547 to +4,982 and flipped its sign. So the
default is the newest submission's episodes -- the band we actually face now --
and the per-submission table is always printed, because a panel that silently
mixes bands is the same error as averaging structural zeros.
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
    agent_path, record_path, me, as_seat = job
    from kaggle_environments import make
    from kaggriculture_agent.replay_agent import align_hands, stream_for

    with open(record_path) as fh:
        record = json.load(fh)
    teams = record["teams"]
    if as_seat is None:
        if me not in teams:
            return {"skip": f"{me!r} not in {teams!r}", "record": record_path}
        our_seat = teams.index(me)
    else:
        # Corpus episodes are games we never played, so there is no team of ours to look
        # up. --as-seat names the seat we take and the other side's recorded stream plays
        # against us. That is the only way to panel opposition above our own band, and
        # climbing means beating the band above, not holding the one matchmaking gives us.
        our_seat = as_seat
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
        "submission": str(record.get("submission_id", "?")),
        "opponent": teams[opp_seat],
        "our_seat": our_seat,
        "me": rewards[our_seat],
        "opp": rewards[opp_seat],
        "recorded_me": recorded[our_seat],
        "recorded_opp": recorded[opp_seat],
        "status": statuses[our_seat],
    }


def _panel_index(panel_dir, records):
    """basename -> [submission_id, teams], cached beside the records.

    Selecting a band needs only two fields of each record, but `json.load` over the whole
    panel is ~2.3 s of fixed cost on every invocation -- and the screening funnel invokes
    this script once per candidate, ~1,800 times in its coarse stage, against six games of
    real work each. The cache is keyed on the exact set of basenames, so harvesting a new
    record invalidates it rather than being quietly left out, and it is rebuilt from the
    records themselves whenever it does not match or does not parse.
    """
    names = sorted(os.path.basename(p) for p in records)
    cache = os.path.join(panel_dir, ".index.json")
    try:
        with open(cache) as fh:
            index = json.load(fh)
        if sorted(index) == names and all(
                isinstance(v, list) and len(v) == 2 and isinstance(v[1], list)
                for v in index.values()):
            return index
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    index = {}
    for path in records:
        with open(path) as fh:
            record = json.load(fh)
        index[os.path.basename(path)] = [str(record.get("submission_id", "?")),
                                         list(record.get("teams") or [])]
    # Two panel runs can share a panel directory, so the scratch name carries the pid:
    # os.replace is atomic but two processes writing one .part file is not.
    tmp = f"{cache}.{os.getpid()}.part"
    try:
        with open(tmp, "w") as fh:
            json.dump(index, fh)
        os.replace(tmp, cache)
    except OSError:
        pass        # a panel directory we cannot write to is not a reason to fail the run
    return index


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True, help="path to the candidate agent")
    ap.add_argument("--panel", default="data/episodes", help="directory of harvested records")
    ap.add_argument("--me", default="Mohammad Yaser Hussain", help="our team name in the records")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--seat", type=int, choices=(0, 1), default=None,
                    help="only score episodes where our side held this seat")
    ap.add_argument("--as-seat", type=int, choices=(0, 1), default=None,
                    help="play this seat of every record and replay the other seat's "
                         "stream, ignoring --me. For corpus episodes we never played, "
                         "which is how a candidate is scored against a higher band")
    ap.add_argument("--band", default="latest",
                    help="which submissions' episodes to score: 'latest' (default, the "
                         "current rating band), 'all', or a comma-separated list of ids")
    # Memory, not cores, is the constraint: one episode holds ~240 MB and the box
    # swaps long before it saturates nproc. See README, "Sweeping the field plan".
    ap.add_argument("--split", choices=("a", "b"), default=None,
                    help="score only half the band: 'a' selects on it, 'b' confirms")
    ap.add_argument("--sample", type=int, default=None,
                    help="score N evenly-spaced records of the selection, applied after "
                         "--band/--seat/--split. The measurement knob; --limit is not")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args()
    if args.as_seat is not None and args.seat is not None:
        # --seat filters records by where *we* sat, which needs --me to be in the record.
        # --as-seat is for records we are not in at all, so the two cannot both apply.
        ap.error("--as-seat and --seat are mutually exclusive")
    if args.sample is not None and args.limit is not None:
        # --limit takes the band's earliest (weakest) games; letting it slice a sample
        # would silently turn a measurement back into a smoke test.
        ap.error("--sample and --limit are mutually exclusive")
    if args.sample is not None and args.sample < 1:
        ap.error("--sample must be at least 1")

    records = sorted(glob.glob(os.path.join(args.panel, "*.json")))
    if not records:
        ap.error(f"no records in {args.panel}")

    index = _panel_index(args.panel, records)
    submission_of = {}
    seat_of = {}
    for path in records:
        submission, teams = index[os.path.basename(path)]
        submission_of[path] = submission
        seat_of[path] = teams.index(args.me) if args.me in teams else None
    if args.band == "latest":
        keep = {max(submission_of.values())}
    elif args.band == "all":
        keep = set(submission_of.values())
    else:
        keep = {b.strip() for b in args.band.split(",") if b.strip()}
    records = [r for r in records if submission_of[r] in keep]
    if not records:
        ap.error(f"no records for band {args.band!r}")
    # A candidate that replays a recorded route is only valid in the seat that route
    # held; the same stream in the other seat is a different policy. --seat keeps the
    # panel to the records where our side sat there.
    if args.seat is not None:
        records = [r for r in records if seat_of[r] == args.seat]
        if not records:
            ap.error(f"no records in band {args.band!r} where we held seat {args.seat}")
    # Sweeping many configs against one band and shipping the best is selection bias --
    # the same error as picking a route on the band it was selected on. --split takes
    # alternating records from the id-sorted band, so a config can be chosen on one half
    # and confirmed on the other. Alternating rather than cutting in two on purpose: a
    # submission starts at rating 600 and climbs, so the first and second halves of a band
    # in time order are different opposition, while alternating halves are not.
    if args.split:
        records = records[0::2] if args.split == "a" else records[1::2]
    # Evenly spaced over the id-sorted band rather than a head slice or an RNG draw: the
    # band spans a submission's whole climb from 600, so a subset has to cover that arc,
    # and it has to be the same subset every run for two stages to be comparable.
    if args.sample is not None and args.sample < len(records):
        stride = len(records) / args.sample
        records = [records[int(i * stride)] for i in range(args.sample)]
    records = records[:args.limit]
    half = f" split {args.split}" if args.split else ""
    sampled = f" sample {args.sample}" if args.sample else ""
    print(f"band {args.band}{half}{sampled}: submissions {', '.join(sorted(keep))}  "
          f"({len(records)} records)")
    agent_path = os.path.abspath(args.a)
    jobs = [(agent_path, r, args.me, args.as_seat) for r in records]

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

    # Always break the result down by the submission that played the episode.
    # The delta control is only meaningful for episodes the candidate itself
    # played: elsewhere it measures the candidate against an older agent.
    by_sub = {}
    for r in ok:
        by_sub.setdefault(r["submission"], []).append(r)
    if len(by_sub) > 1:
        print("\n  by source submission (rating bands differ -- do not pool blindly):")
        for sub, rows in sorted(by_sub.items(), key=lambda kv: -len(kv[1])):
            m = [r["me"] - r["opp"] for r in rows]
            d = [(r["me"] - r["opp"]) - (r["recorded_me"] - r["recorded_opp"]) for r in rows]
            w = sum(1 for x in m if x > 0)
            ctrl = "control +0" if not any(d) else f"delta {sum(d)/len(d):+.0f}"
            print(f"    {sub}  n={len(rows):>4}  {w/len(rows)*100:5.1f}%  "
                  f"margin {sum(m)/len(m):+8.0f}  {ctrl}")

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
