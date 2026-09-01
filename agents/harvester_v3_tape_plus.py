"""Harvester v3 - tape + selective ongoing fertilize.

Base is the proven closer_cleo tape (147k vs pass, 71k tie vs meta). v3 adds
opportunistic FERTILIZE on strawberry/tomato (ongoing) during their production
windows, using fertilizer that would otherwise be sold at ~$55. Doubling from
1→2 per tick nets +$120 (strawberry) / +$60 (tomato) per tile per interval after
the $100 cost, and only fires when the tape's farmer is PASS (idle) and we have
fertilizer in hand/shed, so it never disrupts the tape's critical path.

Expected gain: 22 strawberry tiles × ~2 fertilized ticks each = +44 units × $120
≈ +$5k, plus 5 tomato tiles × 2 ticks × $60 ≈ +$600, minus fertilizer cost
and 2 days labour - net +$4-5k over v2, enough to turn ties into wins vs the
meta cluster at shared-market $71k.

MIT tape from ai/research/refagents/closer_cleo.py.
"""
import importlib.util
import os

def _load_trace():
    candidates = [
        "/kaggle_simulations/agent/closer_cleo.py",
        "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/ai/research/refagents/closer_cleo.py",
        os.path.join(os.getcwd(), "ai/research/refagents/closer_cleo.py"),
        os.path.join(os.getcwd(), "../ai/research/refagents/closer_cleo.py"),
        "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/source/closer_cleo.py",
        os.path.join(os.getcwd(), "source/closer_cleo.py"),
        "closer_cleo.py",
        os.path.join(os.getcwd(), "closer_cleo.py"),
    ]
    # __file__ may not be defined when exec'd by kaggle_environments
    try:
        f = globals().get("__file__")
        if f:
            candidates.append(os.path.join(os.path.dirname(os.path.abspath(f)), "closer_cleo.py"))
            candidates.append(os.path.join(os.path.dirname(os.path.abspath(f)), "../ai/research/refagents/closer_cleo.py"))
    except Exception:
        pass
    for p in candidates:
        if os.path.exists(p):
            spec = importlib.util.spec_from_file_location("closer_cleo", p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            return m._TRACE
    raise FileNotFoundError("closer_cleo.py not found")

_TRACE = _load_trace()

# minimal ongoing fertilize check (same as ops._needs_fertilizer but inlined to avoid package dep)
def _needs_fertilizer(tile, day):
    crop = tile.get("crop")
    if crop not in ("STRAWBERRY", "TOMATO"):
        return False
    if tile.get("fertilized_until_day", -1) >= day:
        return False
    # strawberry: every 2 days from day 10, tomato: daily from day 8
    first = 10 if crop == "STRAWBERRY" else 8
    interval = 2 if crop == "STRAWBERRY" else 1
    age = day - tile.get("planted_day", day)
    days_since_first = age - first
    if days_since_first < -1:
        return False
    return (days_since_first + 1) % interval == 0 or days_since_first % interval == 0

def _manhattan(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])

_SHED_TILES = [(4,4),(5,4),(4,5),(5,5)]

def _nearest_shed(pos):
    return min(_SHED_TILES, key=lambda c: _manhattan(pos, c))

def _is_shed_adjacent(pos):
    return pos in _SHED_TILES

def _agent(obs):
    step = obs.get("step", obs.get("day", 0) * 24 + obs.get("hour", 0))
    tape = _TRACE[step] if 0 <= step < len(_TRACE) else {"farmer": ["PASS"], "hands": [], "market": []}
    # only inject when tape's farmer is idle - never disrupt its critical path
    if tape.get("farmer", ["PASS"])[0] != "PASS":
        return tape
    player = obs["player"]
    farm = obs["farms"][player]
    private = obs["private"]
    day = obs.get("day", 0)
    # need fertilizer in shed or in farmer inventory
    has_fert = private["shed"].get("FERTILIZER", 0) > 0 or any(inv.get("FERTILIZER",0)>0 for inv in private.get("inventories",[]))
    if not has_fert:
        return tape
    # find nearest ongoing plant needing fertilizer
    tiles = farm["tiles"]
    farmer_pos = tuple(farm["farmer"])
    best = None
    best_dist = None
    for y in range(10):
        for x in range(10):
            t = tiles[y][x]
            if not isinstance(t, dict) or t.get("kind") != "PLANT":
                continue
            if not _needs_fertilizer(t, day):
                continue
            d = _manhattan(farmer_pos, (x,y))
            if best_dist is None or d < best_dist:
                best = (x,y)
                best_dist = d
    if best is None:
        return tape
    # if carrying fertilizer, go fertilize; else go fetch it
    inv0 = private.get("inventories", [{}])[0] if private.get("inventories") else {}
    carrying = inv0.get("FERTILIZER", 0) > 0
    if farmer_pos == best and carrying:
        # standing on target and carrying -> fertilize (tape market kept as is)
        return {"farmer": ["FERTILIZE"], "hands": tape.get("hands", []), "market": tape.get("market", [])}
    if not carrying:
        if _is_shed_adjacent(farmer_pos):
            return {"farmer": ["PICKUP", "FERTILIZER", 1], "hands": tape.get("hands", []), "market": tape.get("market", [])}
        # move toward shed to fetch
        shed_target = _nearest_shed(farmer_pos)
        dx = shed_target[0] - farmer_pos[0]
        dy = shed_target[1] - farmer_pos[1]
        move = "EAST" if dx>0 else "WEST" if dx<0 else "SOUTH" if dy>0 else "NORTH" if dy<0 else "PASS"
        return {"farmer": [move], "hands": tape.get("hands", []), "market": tape.get("market", [])}
    # carrying but not there -> move toward plant
    dx = best[0] - farmer_pos[0]
    dy = best[1] - farmer_pos[1]
    move = "EAST" if dx>0 else "WEST" if dx<0 else "SOUTH" if dy>0 else "NORTH" if dy<0 else "PASS"
    return {"farmer": [move], "hands": tape.get("hands", []), "market": tape.get("market", [])}

def agent(obs):
    try:
        return _agent(obs)
    except Exception:
        return {"farmer": ["PASS"], "hands": [], "market": []}
