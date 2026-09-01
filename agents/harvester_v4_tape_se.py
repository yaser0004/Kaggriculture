"""Harvester v4 - tape + early 4th quadrant + ongoing fertilize.

v2 tape: 147k vs pass, 71k tie vs meta, ladder 600
v3 tape+fert: 150k vs pass (+3k)
v4 adds early SE (4th quadrant) at $9k instead of $16k: when money >9000 and
day >=10 and SE still locked, inject BUY_LAND even though tape wouldn't.
SE adds 25 tiles for late strawberries (22) + wheat, but costs $4k and needs
labour. Expected: +$15-20k vs pass if planted by day 12-13 (2 strawberry
harvests: 22*2*120=$5k, plus wheat). Risk: if money tight, delays herd.

Also keeps v3's ongoing fertilize (strawberry/tomato double).
"""
import importlib.util
import os

def _load_trace():
    for p in [
        "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/ai/research/refagents/closer_cleo.py",
        os.path.join(os.getcwd(), "ai/research/refagents/closer_cleo.py"),
        os.path.join(os.getcwd(), "../ai/research/refagents/closer_cleo.py"),
        "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/source/closer_cleo.py",
        os.path.join(os.getcwd(), "source/closer_cleo.py"),
        "closer_cleo.py",
    ]:
        if os.path.exists(p):
            spec = importlib.util.spec_from_file_location("closer_cleo", p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            return m._TRACE
    raise FileNotFoundError("closer_cleo.py not found")

_TRACE = _load_trace()

def _needs_fertilizer(tile, day):
    crop = tile.get("crop")
    if crop not in ("STRAWBERRY", "TOMATO"):
        return False
    if tile.get("fertilized_until_day", -1) >= day:
        return False
    first = 10 if crop == "STRAWBERRY" else 8
    interval = 2 if crop == "STRAWBERRY" else 1
    age = day - tile.get("planted_day", day)
    days_since_first = age - first
    if days_since_first < -1:
        return False
    return (days_since_first + 1) % interval == 0 or days_since_first % interval == 0

def _manhattan(a,b):
    return abs(a[0]-b[0])+abs(a[1]-b[1])
_SHED = [(4,4),(5,4),(4,5),(5,5)]
def _nearest_shed(pos):
    return min(_SHED, key=lambda c: _manhattan(pos,c))
def _is_shed(pos):
    return pos in _SHED

def _agent(obs):
    step = obs.get("step", obs.get("day",0)*24+obs.get("hour",0))
    tape = _TRACE[step] if 0 <= step < len(_TRACE) else {"farmer":["PASS"],"hands":[],"market":[]}
    # inject early SE buy if tape wouldn't but we can afford and it pays off
    # only when tape's market doesn't already contain BUY_LAND and we have SE locked
    player = obs["player"]
    farm = obs["farms"][player]
    day = obs.get("day",0)
    # tape buys SE at $16k threshold; we lower to $9k from day 10
    if "SE" not in farm["unlocked_quadrants"] and day >= 10 and farm["money"] > 9500:
        has_land_order = any(o and o[0]=="BUY_LAND" for o in tape.get("market",[]))
        if not has_land_order and len(tape.get("market",[])) < 10:
            # copy tape market and append
            new_market = list(tape.get("market",[])) + [["BUY_LAND"]]
            tape = dict(tape)
            tape["market"] = new_market
    # opportunistic fertilize when tape farmer PASS
    if tape.get("farmer",["PASS"])[0] != "PASS":
        return tape
    private = obs["private"]
    has_fert = private["shed"].get("FERTILIZER",0)>0 or any(inv.get("FERTILIZER",0)>0 for inv in private.get("inventories",[]))
    if not has_fert:
        return tape
    tiles = farm["tiles"]
    farmer_pos = tuple(farm["farmer"])
    best=None
    bestd=None
    for y in range(10):
        for x in range(10):
            t=tiles[y][x]
            if not isinstance(t, dict) or t.get("kind")!="PLANT":
                continue
            if not _needs_fertilizer(t, day):
                continue
            d=_manhattan(farmer_pos,(x,y))
            if bestd is None or d<bestd:
                best=(x,y); bestd=d
    if best is None:
        return tape
    inv0 = private.get("inventories",[{}])[0] if private.get("inventories") else {}
    carrying = inv0.get("FERTILIZER",0)>0
    if farmer_pos==best and carrying:
        return {"farmer":["FERTILIZE"],"hands":tape.get("hands",[]),"market":tape.get("market",[])}
    if not carrying:
        if _is_shed(farmer_pos):
            return {"farmer":["PICKUP","FERTILIZER",1],"hands":tape.get("hands",[]),"market":tape.get("market",[])}
        tgt=_nearest_shed(farmer_pos)
        dx,dy=tgt[0]-farmer_pos[0],tgt[1]-farmer_pos[1]
        mv="EAST" if dx>0 else "WEST" if dx<0 else "SOUTH" if dy>0 else "NORTH" if dy<0 else "PASS"
        return {"farmer":[mv],"hands":tape.get("hands",[]),"market":tape.get("market",[])}
    dx,dy=best[0]-farmer_pos[0],best[1]-farmer_pos[1]
    mv="EAST" if dx>0 else "WEST" if dx<0 else "SOUTH" if dy>0 else "NORTH" if dy<0 else "PASS"
    return {"farmer":[mv],"hands":tape.get("hands",[]),"market":tape.get("market",[])}

def agent(obs):
    try:
        return _agent(obs)
    except Exception:
        return {"farmer":["PASS"],"hands":[],"market":[]}
