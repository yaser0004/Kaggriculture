"""Screen candidate backbones on a panel, one subprocess per candidate.

Each candidate is a (episode_id, seat) pair from pick_backbones_v2.py, replayed as the
farmer/hands backbone under main.py's market layer via route_variant.py. Scoring reuses
run_panel.py unchanged -- the panel is the validated instrument and this only drives it.

Two panels, deliberately kept apart (README, "Mind the rating band"):

  --mode own    our own harvested band, seat-matched. A route recorded in seat N is only
                that policy in seat N, so the candidate is scored on the records where we
                held seat N and the baseline is scored on that same subset.
  --mode high   the corpus routes themselves, via run_panel's --as-seat. Every record is a
                game between two elite players; we take the candidate's seat and the other
                side's recorded stream plays against us. This is the only panel that asks
                whether a line can beat the band *above* ours. It flatters us -- a replayed
                opponent cannot react -- so it steers, it does not decide.

Screening at scale is staged: each stage reads the previous stage's survivors through
`--candidates` and widens the panel through `--sample`, so a cheap recall filter runs over
everything and the expensive panel only ever sees what survived. Every per-candidate run is
cached under `screen_work/<tag>/` beside a `.meta.json` naming the exact command that
produced it, and a re-run loads the cache only when that command matches -- a six-hour
stage survives an interruption, and a Stage 1 result can never be mistaken for a Stage 2
one at the same path.

**The candidate's own source episode is always dropped**, in both modes. That game is the
candidate's own recording played back against itself and says nothing about generalisation.
It used to be dropped only on `--mode high`; with our harvested records as candidates the
source episode is frequently *in* the own-band panel. The drop is fire-counted against the
baseline's record list, because an exclusion that silently does nothing still reports a
clean number -- that is how a tautological control got shipped once already.

    .venv/bin/python analysis/screen_backbones.py --mode high --workers 4
"""

import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "..", "..", "source")


def wilson(p, n, z=1.96):
    if not n:
        return 0.0, 0.0
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    s = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5)
    return (c - s) / d, (c + s) / d


def panel_cmd(agent, seat, mode, band, split, sample, workers, out_json, limit):
    cmd = [os.path.join(SOURCE, ".venv/bin/python"), "tools/run_panel.py",
           "--a", agent, "--workers", str(workers), "--json-out", out_json]
    if mode == "high":
        cmd += ["--panel", "data/corpus_routes", "--band", "all", "--as-seat", str(seat)]
    else:
        cmd += ["--band", band, "--seat", str(seat)]
        if split:
            cmd += ["--split", split]
    if sample:
        cmd += ["--sample", str(sample)]
    if limit:
        cmd += ["--limit", str(limit)]
    return cmd


def run(agent, seat, mode, band, split, sample, workers, record, out_json, limit):
    cmd = panel_cmd(agent, seat, mode, band, split, sample, workers, out_json, limit)
    # The cache key is the command itself, not the filename. Two stages differ only in
    # --sample, so keying on the path alone would let a 6-record Stage 1 result be served
    # to a 40-record Stage 2 and nothing would look wrong. --workers is filtered out: it
    # cannot change a result, and the likeliest reason a six-hour stage needs resuming is
    # memory pressure, whose fix is to restart with fewer workers.
    key = {"cmd": [x for i, x in enumerate(cmd[1:])
                   if x != "--workers" and cmd[i] != "--workers"],
           "record": record}
    meta_path = out_json + ".meta.json"
    if os.path.exists(out_json) and os.path.exists(meta_path):
        with open(meta_path) as fh:
            if json.load(fh) == key:
                with open(out_json) as fh:
                    return json.load(fh), "resumed"
    env = dict(os.environ)
    if record:
        env["RV_RECORD"] = record
        env["RV_SEAT"] = str(seat)
    proc = subprocess.run(cmd, cwd=SOURCE, env=env, capture_output=True, text=True,
                          timeout=7200)
    if proc.returncode != 0 or not os.path.exists(out_json):
        return None, (proc.stderr or proc.stdout).strip()[-300:]
    with open(meta_path, "w") as fh:
        json.dump(key, fh)
    with open(out_json) as fh:
        return json.load(fh), None


def summarise(rows, exclude=None):
    rows = [r for r in rows if not exclude or str(r["episode_id"]) != str(exclude)]
    if not rows:
        return None
    wins = sum(1 for r in rows if r["me"] > r["opp"])
    n = len(rows)
    lo, hi = wilson(wins / n, n)
    margin = sum(r["me"] - r["opp"] for r in rows) / n
    errs = sum(1 for r in rows if r.get("status") == "ERROR")
    return {"n": n, "wins": wins, "winrate": wins / n, "lo": lo, "hi": hi,
            "margin": margin, "errors": errs,
            "by_episode": {str(r["episode_id"]): r["me"] - r["opp"] for r in rows}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", default=os.path.join(HERE, "backbone_candidates.json"))
    ap.add_argument("--mode", choices=("own", "high"), default="high")
    ap.add_argument("--band", default="56119603", help="own-band panel: which submission")
    ap.add_argument("--split", choices=("a", "b"), default=None)
    ap.add_argument("--sample", type=int, default=None,
                    help="score each candidate on N evenly-spaced panel records; the knob "
                         "that makes a stage cheap. Passed straight to run_panel.py")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None, help="smoke-test knob only")
    ap.add_argument("--tag", default=None,
                    help="name this stage; sets the cache directory and the output file")
    ap.add_argument("--only", default=None, help="comma-separated episode_id:seat to rerun")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    if args.sample is not None and args.limit is not None:
        ap.error("--sample and --limit are mutually exclusive (--limit is not a measurement)")

    tag = args.tag or (args.mode + (("_" + args.band) if args.mode == "own" else "")
                       + (args.split or "") + (f"_s{args.sample}" if args.sample else ""))
    out_path = args.out or os.path.join(HERE, f"screen_{tag}.json")
    work = os.path.join(HERE, "screen_work", tag)
    os.makedirs(work, exist_ok=True)

    candidates = json.load(open(args.candidates))
    if args.only:
        keep = {tuple(x.split(":")) for x in args.only.split(",")}
        candidates = [c for c in candidates
                      if (str(c["episode_id"]), str(c["seat"])) in keep]

    results = {"mode": args.mode, "band": args.band, "split": args.split,
               "sample": args.sample, "tag": tag, "baseline": {}, "candidates": []}

    # The baseline is main.py on exactly the subset each seat's candidates are scored on.
    for seat in sorted({c["seat"] for c in candidates}):
        t0 = time.time()
        rows, err = run("main.py", seat, args.mode, args.band, args.split, args.sample,
                        args.workers, None,
                        os.path.join(work, f"baseline_seat{seat}.json"), args.limit)
        if rows is None:
            print(f"BASELINE seat {seat}: FAILED {err}", flush=True)
            continue
        s = summarise(rows)
        results["baseline"][str(seat)] = s
        print(f"BASELINE main.py seat {seat}: {s['wins']}/{s['n']} = {s['winrate']*100:.1f}% "
              f"[{s['lo']*100:.1f}, {s['hi']*100:.1f}]  margin {s['margin']:+.0f}  "
              f"({time.time()-t0:.0f}s)", flush=True)

    misfires = 0
    for i, c in enumerate(candidates, 1):
        eid, seat = str(c["episode_id"]), c["seat"]
        # Candidates now come from several pools -- corpus routes, the September shard, our
        # own harvested records -- so each one names the record it is replayed from.
        record = c.get("record") or os.path.join("data", "corpus_routes", f"{eid}.json")
        if not os.path.exists(os.path.join(SOURCE, record)):
            print(f"[{i}/{len(candidates)}] {eid} seat {seat}: NO RECORD", flush=True)
            continue
        t0 = time.time()
        rows, err = run(os.path.join("kaggriculture_agent", "route_variant.py"), seat,
                        args.mode, args.band, args.split, args.sample, args.workers, record,
                        os.path.join(work, f"{eid}_s{seat}.json"), args.limit)
        if rows is None:
            print(f"[{i}/{len(candidates)}] {eid} seat {seat}: FAILED {err}", flush=True)
            continue
        resumed = err == "resumed"
        # A candidate meets its own source episode whenever that episode is in the panel --
        # on the high panel always, on our own band whenever the tape came from data/episodes.
        # That game is the candidate's own recording played back and tells us nothing.
        stats = summarise(rows, exclude=eid)
        if stats is None:
            print(f"[{i}/{len(candidates)}] {eid} seat {seat}: EMPTY after self-exclusion",
                  flush=True)
            continue
        base = results["baseline"].get(str(seat))
        # Everything the candidate arrived with travels forward. Naming the fields here
        # instead meant a new one -- the stream hash, the family size -- was silently
        # dropped and had to be re-joined a stage later.
        rec = {**c, "episode_id": eid, "seat": seat, "record": record, **stats}
        rec["self_excluded"] = len(rows) - stats["n"]
        if base:
            # Fire-count the exclusion against a list built by a different run: the source
            # episode is in this panel exactly when the baseline scored it, so anything but
            # a 1-for-1 match means the drop did not do what it claims.
            expected = 1 if eid in base["by_episode"] else 0
            if rec["self_excluded"] != expected:
                misfires += 1
                print(f"  !! self-exclusion misfire on {eid}: dropped "
                      f"{rec['self_excluded']}, expected {expected}", flush=True)
            paired = [(rec["by_episode"][k], base["by_episode"][k])
                      for k in rec["by_episode"] if k in base["by_episode"]]
            rec["paired_n"] = len(paired)
            rec["to_win"] = sum(1 for a, b in paired if a > 0 >= b)
            rec["to_loss"] = sum(1 for a, b in paired if b > 0 >= a)
            # Both win rates on the paired intersection. The candidate's own subset has its
            # source episode removed and the baseline's does not, so comparing the two
            # headline rates would compare different denominators.
            if paired:
                rec["paired_winrate"] = sum(1 for a, _ in paired if a > 0) / len(paired)
                base_paired = sum(1 for _, b in paired if b > 0) / len(paired)
                rec["vs_base_pp"] = (rec["paired_winrate"] - base_paired) * 100
        results["candidates"].append(rec)
        print(f"[{i}/{len(candidates)}] {eid} seat {seat}: "
              f"{stats['wins']}/{stats['n']} = {stats['winrate']*100:5.1f}% "
              f"[{stats['lo']*100:.1f}, {stats['hi']*100:.1f}]  "
              f"margin {stats['margin']:+8.0f}  "
              f"{'W' + str(rec.get('to_win','?')) + '/L' + str(rec.get('to_loss','?')):>10}  "
              f"({time.time()-t0:.0f}s{', resumed' if resumed else ''})", flush=True)
        with open(out_path, "w") as fh:
            json.dump(results, fh, indent=2)
    results["self_exclusion_misfires"] = misfires

    with open(out_path, "w") as fh:
        json.dump(results, fh, indent=2)
    if misfires:
        print(f"\n!! {misfires} self-exclusion misfires -- this stage is not trustworthy",
              flush=True)
    print(f"\nwrote {out_path}", flush=True)


if __name__ == "__main__":
    main()
