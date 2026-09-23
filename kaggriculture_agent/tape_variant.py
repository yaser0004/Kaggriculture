"""Tape variant wrapper for sweep - reads TAPE_VARIANT env var.

Variants:
  pure: verbatim tape
  fert: tape + ongoing fertilize (v3)
  se9000: tape + early SE at 9k
  hire11: tape + extra hires to reach 11 when backlog>30
  full: fert + se9000 + hire11
"""
import os
import importlib.util

# kaggle_environments may exec this file without __file__; the cwd entries cover that case.
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() else os.getcwd()


def _load_trace():
    for p in [
        os.path.join(_REPO, "closer_cleo.py"),
        os.path.join(os.getcwd(), "closer_cleo.py"),
        os.path.join(os.getcwd(), "source", "closer_cleo.py"),
    ]:
        if os.path.exists(p):
            spec = importlib.util.spec_from_file_location("closer_cleo", p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            return m._TRACE
    raise FileNotFoundError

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
_SHED=[(4,4),(5,4),(4,5),(5,5)]
def _nearest_shed(pos):
    return min(_SHED, key=lambda c: _manhattan(pos,c))
def _is_shed(pos):
    return pos in _SHED

VARIANT = os.environ.get("TAPE_VARIANT", "pure")

def _agent(obs):
    step = obs.get("step", obs.get("day",0)*24+obs.get("hour",0))
    tape = _TRACE[step] if 0 <= step < len(_TRACE) else {"farmer":["PASS"],"hands":[],"market":[]}
    # inject variant logic
    player = obs["player"]
    farm = obs["farms"][player]
    private = obs["private"]
    day = obs.get("day",0)
    # SE early: if variant in se9000/full and tape wouldn't buy SE but we can
    if VARIANT in ("se9000","full") and "SE" not in farm["unlocked_quadrants"] and day >= 8 and farm["money"] > 9500:
        if not any(o and o[0]=="BUY_LAND" for o in tape.get("market",[])) and len(tape.get("market",[])) < 10:
            tape = dict(tape)
            tape["market"] = list(tape.get("market",[])) + [["BUY_LAND"]]
    # hire11: if variant needs extra hires, inject when backlog large
    if VARIANT in ("hire11","full"):
        # estimate backlog: count unwatered + ready + unfed
        tiles = farm["tiles"]
        backlog = 0
        for row in tiles:
            for t in row:
                if isinstance(t, dict):
                    if t.get("kind")=="PLANT" and not t.get("watered_today"):
                        backlog+=1
                    if "animal" in t and not t.get("fed_today"):
                        backlog+=1
        if backlog > 25 and len(farm.get("hands",[])) < 11 and farm["money"] > 200:
            # find hires_today cost
            hires_today = farm.get("hires_today",0)
            # fib cost
            a,b=1,1
            for _ in range(hires_today):
                a,b=b,a+b
            cost=a
            if farm["money"] > cost+50 and len(tape.get("market",[])) < 10:
                tape = dict(tape)
                tape["market"] = list(tape.get("market",[])) + [["HIRE"]]
    # fertilize: only for fert/full variants, when tape farmer PASS
    if VARIANT in ("fert","full"):
        if tape.get("farmer",["PASS"])[0] != "PASS":
            return tape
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
    return tape

def agent(obs):
    try:
        return _agent(obs)
    except Exception:
        return {"farmer":["PASS"],"hands":[],"market":[]}
