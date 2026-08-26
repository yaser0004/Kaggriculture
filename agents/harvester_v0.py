"""Harvester v0 - robust staple-loop baseline.

Strategy: hire a small crew, run wheat/carrot loops over the NW quadrant,
water daily, harvest at full bonus window, sell metered lots.
Purpose: validate the pipeline and beat starter/random decisively.

kaggle-environments notes:
- agent files are exec()d without __file__; never rely on it
- the LAST callable in the file is used as the agent, so `agent` must be last
"""

import os
import sys

try:
    from kaggriculture_agent.constants import CROPS, manhattan
except ImportError:
    for _p in (os.getcwd(), os.path.join(os.getcwd(), "source")):
        if os.path.isdir(os.path.join(_p, "kaggriculture_agent")) and _p not in sys.path:
            sys.path.insert(0, _p)
    from kaggriculture_agent.constants import CROPS, manhattan


def _fib(n):
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def _plan_market(farm, private, day):
    market = []
    shed = private["shed"]
    seeds = private["seeds"]
    money = farm["money"]

    # sell metered: at most 20 units per product per turn keeps the price up
    for item in ("WHEAT", "CARROT"):
        n = min(shed.get(item, 0), 20)
        if n > 0:
            market.append(["SELL", item, n])

    # keep seed stock topped up
    want_wheat = 6
    want_carrot = 4
    if seeds.get("WHEAT", 0) < want_wheat and money >= CROPS["WHEAT"]["seed"]:
        market.append(["BUY_SEED", "WHEAT", want_wheat - seeds.get("WHEAT", 0)])
    if seeds.get("CARROT", 0) < want_carrot and money >= CROPS["CARROT"]["seed"]:
        market.append(["BUY_SEED", "CARROT", want_carrot - seeds.get("CARROT", 0)])

    # hire crew each morning: cheap Fibonacci wages, huge action scaling
    hires_today = farm.get("hires_today", 0)
    target_hands = 2 if day == 0 else 5
    while len(market) < 9 and len(farm.get("hands", [])) + sum(1 for o in market if o[0] == "HIRE") < target_hands:
        cost = _fib(hires_today)
        if money < cost + 60:
            break
        market.append(["HIRE"])
        hires_today += 1
    return market


def _assign_tasks(obs, tiles, farm, private, day, n_units):
    """Greedy nearest-first task assignment across units."""
    positions = [tuple(farm["farmer"])] + [tuple(h) for h in farm.get("hands", [])]
    seeds = private["seeds"]

    tasks = []
    for y in range(10):
        for x in range(10):
            t = tiles[y][x]
            if not isinstance(t, dict):
                continue
            kind = t.get("kind")
            pos = (x, y)
            if kind == "WEED":
                tasks.append((30, pos, ["DIG"]))
            elif kind == "PLANT":
                cd = CROPS[t["crop"]]
                age = day - t["planted_day"]
                if not t["watered_today"]:
                    tasks.append((10, pos, ["WATER"]))
                if cd["ongoing"]:
                    if t["yield_units"] > 0 and age >= cd["first_yield_day"]:
                        tasks.append((5, pos, ["HARVEST"]))
                elif age >= cd["max_yield_day"] and t["yield_units"] > 0:
                    tasks.append((1, pos, ["HARVEST"]))

    empty = [(x, y) for y in range(10) for x in range(10) if tiles[y][x] is None]

    assignments = []
    unit_free = [True] * n_units

    def nearest_unit(pos):
        best_i, best_d = None, 999
        for i, p in enumerate(positions):
            if unit_free[i]:
                d = manhattan(p, pos)
                if d < best_d:
                    best_i, best_d = i, d
        return best_i, best_d

    tasks.sort(key=lambda t: (t[0], manhattan(positions[0], t[1])))
    for prio, pos, op in tasks:
        i, d = nearest_unit(pos)
        if i is None:
            break
        unit_free[i] = False
        assignments.append((i, pos, op, d))

    crop_pref = ("WHEAT", "CARROT")
    planted_counts = {}
    for pos in empty:
        ci = next((i for i, ufree in enumerate(unit_free) if ufree), None)
        if ci is None:
            break
        crop = None
        for c in crop_pref:
            if seeds.get(c, 0) > planted_counts.get(c, 0):
                crop = c
                break
        if crop is None:
            break
        planted_counts[crop] = planted_counts.get(crop, 0) + 1
        unit_free[ci] = False
        assignments.append((ci, pos, ["PLANT", crop], manhattan(positions[ci], pos)))

    actions = [["PASS"] for _ in range(n_units)]
    for i, pos, op, d in assignments:
        if d == 0:
            actions[i] = op
        else:
            px, py = positions[i]
            tx, ty = pos
            if ty < py:
                actions[i] = ["NORTH"]
            elif ty > py:
                actions[i] = ["SOUTH"]
            elif tx < px:
                actions[i] = ["WEST"]
            else:
                actions[i] = ["EAST"]
    return actions


def _agent(obs):
    player = obs["player"]
    farm = obs["farms"][player]
    private = obs["private"]
    day = obs["day"]
    tiles = farm["tiles"]
    n_units = 1 + len(farm.get("hands", []))
    actions = _assign_tasks(obs, tiles, farm, private, day, n_units)
    market = _plan_market(farm, private, day)
    return {"farmer": actions[0], "hands": actions[1:], "market": market}


def agent(obs):
    try:
        return _agent(obs)
    except Exception:
        return {"farmer": ["PASS"], "hands": [], "market": []}
