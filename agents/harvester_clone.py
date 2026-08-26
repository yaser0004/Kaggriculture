"""Harvester clone - replays the proven meta field plan tape with our market layer.

Field ops (farmer/hands) are taken verbatim from closer_cleo's _TRACE (720 steps,
8 cows/6 sheep, 3 quadrants, melon+strawberry). Market SELLs are replaced by
our reserve-priced, premium-first sells; other market buys (seeds/animals/land)
are kept from the tape.

This gives us the meta's ~$100k field efficiency plus a potentially better market.
"""

import os
import sys

# make kaggriculture_agent importable without __file__
try:
    from kaggriculture_agent.constants import market_price, MARKET_PARAMS
    from kaggriculture_agent.brain import _liquidation_frac, RESERVE_FRAC
    from kaggriculture_agent import ops as ops_mod
except ImportError:
    for _p in (os.getcwd(), os.path.join(os.getcwd(), "source")):
        if os.path.isdir(os.path.join(_p, "kaggriculture_agent")) and _p not in sys.path:
            sys.path.insert(0, _p)
    from kaggriculture_agent.constants import market_price, MARKET_PARAMS
    from kaggriculture_agent.brain import _liquidation_frac, RESERVE_FRAC
    from kaggriculture_agent import ops as ops_mod

import importlib.util

def _load_trace():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd(),
                     "..", "ai", "research", "refagents", "closer_cleo.py")
    # try multiple locations
    candidates = [
        os.path.join(os.getcwd(), "ai", "research", "refagents", "closer_cleo.py"),
        os.path.join(os.getcwd(), "..", "ai", "research", "refagents", "closer_cleo.py"),
        "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/ai/research/refagents/closer_cleo.py",
    ]
    for path in candidates:
        if os.path.exists(path):
            spec = importlib.util.spec_from_file_location("closer_cleo", path)
            m = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(m)
                return m._TRACE
            except Exception:
                continue
    raise FileNotFoundError("closer_cleo.py not found in any candidate path")

_TRACE = _load_trace()

def _plan_sells_like_brain(ctx):
    shed = ctx["private"]["shed"]
    inventories = ctx["market_inventory"]
    step = ctx["step"]
    liq = _liquidation_frac(step)
    candidates = []
    for item in ("MELON", "WOOL", "MILK", "STRAWBERRY", "FERTILIZER", "TOMATO", "CARROT", "EGG"):
        stock = shed.get(item, 0)
        if stock <= 0:
            continue
        base = MARKET_PARAMS[item][0]
        reserve = max(2, int(base * RESERVE_FRAC.get(item, 0.7) * liq))
        inv = inventories.get(item, 10000)
        k = 0
        cap = ops_mod.SELL_CAPS.get(item, 10)
        while k < stock and market_price(item, inv + k) >= reserve and k < cap:
            k += 1
        if k <= 0:
            continue
        gross = sum(market_price(item, inv + j) for j in range(k))
        candidates.append((gross / max(1, k), item, k))
    # wheat buffer
    n_animals = len(ctx.get("animals_owned", [])) + sum(shed.get(k, 0) for k in ("COW", "SHEEP", "GOOSE"))
    wheat_buffer = n_animals * 3
    wheat_stock = shed.get("WHEAT", 0) - wheat_buffer
    if wheat_stock > 0:
        base = MARKET_PARAMS["WHEAT"][0]
        reserve = max(2, int(base * RESERVE_FRAC["WHEAT"] * liq))
        inv = inventories.get("WHEAT", 10000)
        k = 0
        cap = min(wheat_stock, ops_mod.SELL_CAPS["WHEAT"])
        while k < cap and market_price("WHEAT", inv + k) >= reserve:
            k += 1
        if k > 0:
            gross = sum(market_price("WHEAT", inv + j) for j in range(k))
            candidates.append((gross / max(1, k), "WHEAT", k))
    candidates.sort(key=lambda c: -c[0])
    return [["SELL", item, k] for _, item, k in candidates]

def _agent(obs):
    step = obs.get("step", obs.get("day", 0) * 24 + obs.get("hour", 0))
    # tape is 720 steps; clamp
    tape_action = _TRACE[step] if 0 <= step < len(_TRACE) else {"farmer": ["PASS"], "hands": [], "market": []}
    # build minimal ctx for sell planning (reuse brain.build_ctx logic lightly)
    player = obs["player"]
    farm = obs["farms"][player]
    private = obs["private"]
    tiles = farm["tiles"]
    animals_owned = []
    for y in range(len(tiles)):
        for x in range(len(tiles[y])):
            t = tiles[y][x]
            if isinstance(t, dict) and t.get("animal"):
                animals_owned.append(t["animal"])
    ctx = {
        "private": private,
        "market_inventory": obs["market"]["inventory"],
        "market_prices": obs["market"]["prices"],
        "step": step,
        "animals_owned": animals_owned,
    }
    sells = _plan_sells_like_brain(ctx)
    # keep tape's non-sell market orders (seeds/animals/land/hire)
    tape_market = tape_action.get("market", [])
    tape_buys = [o for o in tape_market if o and o[0] in ("BUY_SEED", "BUY_ANIMAL", "BUY_PRODUCT", "BUY_LAND", "HIRE")]
    # combine: our sells first, then tape buys, cap 10
    market = (sells + tape_buys)[:10]
    return {"farmer": tape_action.get("farmer", ["PASS"]), "hands": tape_action.get("hands", []), "market": market}

def agent(obs):
    try:
        return _agent(obs)
    except Exception:
        return {"farmer": ["PASS"], "hands": [], "market": []}
