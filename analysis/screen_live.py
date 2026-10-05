"""Screen candidate routes on live paired self-play, one subprocess per candidate.

`screen_backbones.py` drives `run_panel.py`, which replays a frozen opponent. That panel
chose the four finalists now shipping, and it chose three near-copies of one line -- the
oracle over them is +236. This driver screens the same way the market layer is now swept:
`route_variant.py` against `main.py`, both seats of every seed, paired margins. Slower per
candidate than a panel game, and the instrument the project actually trusts.

`RV_SET=_RACE_WEIGHT=0.0` by default, and deliberately. `main._SUPPLY` is calibrated to
`main.py`'s own route, so a swapped route is scored against a supply model built for a
different plan. Zeroing the weight takes that term out of the comparison; the alternative is
regenerating `_SUPPLY` per candidate with `tools/measure_supply.py`, which is more correct
and far more expensive. Ranking does not need it.

Each run is cached beside a `.meta.json` naming the exact command that produced it, so a
multi-hour stage survives an interruption and a 12-seed result can never be read as a
40-seed one at the same path.

    .venv/bin/python analysis/screen_live.py --submission 56159091 --games 12 --tag s1
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.abspath(os.path.join(HERE, "..", "..", "source"))


def _run(cand, args, work):
    tag = f"{cand['episode']}_{cand['seat']}"
    out = os.path.join(work, f"{tag}.json")
    meta_path = os.path.join(work, f"{tag}.meta.json")
    record = os.path.join("data", "episodes", f"{cand['episode']}.json")
    cmd = [os.path.join(SOURCE, ".venv", "bin", "python"), "tools/run_league.py",
           "--a", "kaggriculture_agent/route_variant.py", "--pool", "main.py",
           "--games", str(args.games), "--seeds", str(args.seeds),
           "--workers", str(args.workers), "--json-out", out]
    env_spec = {"RV_RECORD": record, "RV_SEAT": str(cand["seat"]), "RV_SET": args.rv_set}
    meta = {"cmd": cmd[1:], "env": env_spec}

    if os.path.exists(out) and os.path.exists(meta_path):
        try:
            if json.load(open(meta_path)) == meta:
                return json.load(open(out)), "cached"
        except ValueError:
            pass
    if not os.path.exists(os.path.join(SOURCE, record)):
        return None, "no record"

    proc = subprocess.run(cmd, cwd=SOURCE, capture_output=True, text=True,
                          env={**os.environ, **env_spec})
    if proc.returncode != 0 or not os.path.exists(out):
        return None, (proc.stderr or proc.stdout or "failed").strip().splitlines()[-1][:90]
    with open(meta_path, "w") as fh:
        json.dump(meta, fh, indent=2)
    return json.load(open(out)), "ran"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", default=os.path.join(HERE, "route_divergence.json"))
    ap.add_argument("--submission", default=None, help="screen only this band's candidates")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--games", type=int, default=12, help="paired seeds per candidate")
    ap.add_argument("--seeds", type=int, default=9000)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--rv-set", default="_RACE_WEIGHT=0.0")
    ap.add_argument("--tag", default="s1")
    args = ap.parse_args()

    work = os.path.join(HERE, "screen_live", args.tag)
    os.makedirs(work, exist_ok=True)

    cands = json.load(open(args.candidates))
    if args.submission:
        cands = [c for c in cands if str(c.get("submission")) == args.submission]
    cands.sort(key=lambda c: -c["bank"])
    if args.limit:
        cands = cands[:args.limit]
    print(f"{len(cands)} candidates, {args.games} paired seeds each, RV_SET={args.rv_set!r}")
    print(f"cache {work}\n", flush=True)

    rows, t0 = [], time.time()
    for i, cand in enumerate(cands, 1):
        summary, how = _run(cand, args, work)
        if summary is None:
            print(f"{i:>4}/{len(cands)} {cand['episode']}_{cand['seat']}  FAIL {how}", flush=True)
            continue
        stats = next(iter(summary.values()))
        rows.append({**{k: v for k, v in cand.items() if k != "sig"},
                     "margin": stats["margin_mean"], "ci": stats["margin_ci"],
                     "winrate": stats["winrate"], "wilson": stats["wilson"],
                     "fire_rate": stats["fire_rate"], "sign_p": stats["sign_p"]})
        r = rows[-1]
        print(f"{i:>4}/{len(cands)} {cand['episode']}_{cand['seat']}  "
              f"margin {r['margin']:>+10,.0f} [{r['ci'][0]:>+9,.0f}, {r['ci'][1]:>+9,.0f}]  "
              f"wr {r['winrate']*100:5.1f}%  fire {r['fire_rate']*100:3.0f}%  "
              f"agree {cand['vs_shipped']:.3f}  {how}", flush=True)

    rows.sort(key=lambda r: -r["margin"])
    out = os.path.join(HERE, f"screen_live_{args.tag}.json")
    with open(out, "w") as fh:
        json.dump(rows, fh, indent=2)
    print(f"\n{len(rows)} scored in {time.time()-t0:.0f}s -> {out}")
    print("\ntop 15 by paired margin against the shipped agent:")
    for r in rows[:15]:
        print(f"  {r['episode']}_{r['seat']}  {r['margin']:>+10,.0f}  "
              f"wr {r['winrate']*100:5.1f}%  agree {r['vs_shipped']:.3f}  {r['team'][:30]}")
    positive = [r for r in rows if r["ci"][0] > 0]
    print(f"\ncandidates beating the shipped route with a CI above zero: {len(positive)}")


if __name__ == "__main__":
    main()
