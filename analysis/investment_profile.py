"""What do the opponents who beat us do differently -- and is it investment?

Sell timing is measured dead (two mechanisms, both monotone losses). The elite divergence
found in the corpus is over the whole market queue, which is BUY_SEED, BUY_ANIMAL, BUY_LAND
and HIRE as well as SELL. So the open hypothesis is that the reactivity separating a 2600
agent from ours is in *what it invests in and when*.

This is the cheap first cut at it, off the harvested band alone -- no parquet, no new
dependency. Our side replays a frozen route, so it is near-constant across the band and the
outcome variation is carried almost entirely by the opponent. That makes the useful question
a within-opponent one: across the opponents we actually faced, which parts of their spend
profile track the margin they beat us by?

Timing uses replay_agent.stream_for, so a step here is the turn the action was *chosen* on,
not the raw replay row.

    .venv/bin/python analysis/investment_profile.py --band 56063196
"""

import argparse
import collections
import glob
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE = os.path.join(ROOT, "source")
sys.path.insert(0, SOURCE)

from kaggriculture_agent.replay_agent import stream_for  # noqa: E402

ME = "Mohammad Yaser Hussain"
DAY = 24


def profile(stream):
    """Aggregate one seat's market queue into a spend/build profile."""
    p = collections.Counter()
    first = {}
    for step, action in enumerate(stream):
        for order in (action.get("market") or []):
            if not (isinstance(order, list) and order):
                continue
            op = order[0]
            item = order[1] if len(order) >= 2 else ""
            qty = int(order[2] or 0) if len(order) >= 3 else 1
            if op == "HIRE":
                p["hire"] += 1
            elif op == "BUY_LAND":
                p["land"] += 1
                first.setdefault("land%d" % p["land"], step)
            elif op == "BUY_ANIMAL":
                p["animal"] += qty
                p["animal_" + item] += qty
                first.setdefault("animal", step)
            elif op == "BUY_SEED":
                p["seed"] += qty
                p["seed_" + item] += qty
            elif op == "BUY_PRODUCT":
                p["buyprod"] += qty
                p["buyprod_" + item] += qty
            elif op == "SELL":
                p["sell"] += qty
                p["sell_" + item] += qty
        # spend concentration: how much buying happens in each third of the game
        third = min(2, step // 240)
        for order in (action.get("market") or []):
            if isinstance(order, list) and order and order[0].startswith("BUY"):
                p["buy_t%d" % third] += 1
    for k, v in first.items():
        p["first_" + k] = v
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--band", default="56063196")
    ap.add_argument("--panel", default=os.path.join(SOURCE, "data", "episodes"))
    args = ap.parse_args()

    rows = []
    for path in sorted(glob.glob(os.path.join(args.panel, "*.json"))):
        with open(path) as fh:
            rec = json.load(fh)
        if str(rec.get("submission_id")) != args.band or ME not in rec["teams"]:
            continue
        me = rec["teams"].index(ME)
        opp = 1 - me
        margin = float(rec["rewards"][opp] or 0) - float(rec["rewards"][me] or 0)
        rows.append({"opp": profile(stream_for(rec, opp)),
                     "us": profile(stream_for(rec, me)),
                     "opp_margin": margin,
                     "opp_won": margin > 0})

    won = [r for r in rows if r["opp_won"]]
    lost = [r for r in rows if not r["opp_won"]]
    print(f"band {args.band}: {len(rows)} games -- opponent beat us in {len(won)}, lost {len(lost)}\n")

    us = rows[0]["us"]
    print("our own profile (frozen route, near-constant across the band):")
    print(f"  hires {us['hire']}  land {us['land']}  animals {us['animal']}  "
          f"seeds {us['seed']}  buy_product {us['buyprod']}  sells {us['sell']}")
    spread = {k: len({r["us"][k] for r in rows}) for k in ("hire", "land", "animal", "seed")}
    print(f"  distinct values across the band: {spread}  (1 = perfectly frozen)\n")

    keys = ["hire", "land", "animal", "seed", "buyprod", "sell",
            "buy_t0", "buy_t1", "buy_t2",
            "animal_COW", "animal_SHEEP", "animal_GOOSE",
            "seed_WHEAT", "seed_STRAWBERRY", "seed_MELON", "seed_CARROT", "seed_TOMATO",
            "buyprod_WHEAT", "buyprod_FERTILIZER",
            "first_land1", "first_land2", "first_land3", "first_animal"]
    print(f"{'metric':22s} {'opp beat us':>12} {'opp lost':>10} {'gap':>9}   {'ours':>7}")
    for k in keys:
        a = [r["opp"][k] for r in won if k in r["opp"]]
        b = [r["opp"][k] for r in lost if k in r["opp"]]
        if len(a) < 5 or len(b) < 5:
            continue
        ma, mb = statistics.median(a), statistics.median(b)
        mark = "  <<<" if mb and abs(ma - mb) / max(1.0, abs(mb)) > 0.15 else ""
        print(f"{k:22s} {ma:>12.0f} {mb:>10.0f} {ma-mb:>+9.0f}   {us.get(k,0):>7}{mark}")


if __name__ == "__main__":
    main()
