"""BC Agent - uses trained model_weights.npz for inference.

Loads the 1706->256->128->35 MLP and does pure NumPy forward pass (<2.5ms).
Maps predicted label to engine action via the same mapping as training.
"""
import os
import sys
import numpy as np

# make kaggriculture_agent importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..") if "__file__" in globals() else ".")

try:
    from kaggriculture_agent.constants import CROPS, ANIMALS
except ImportError:
    # fallback for Kaggle exec without package
    CROPS = {
        "WHEAT": {"seed": 10, "first_yield_day": 2, "max_yield_day": 4, "interval": 0, "max_yield": 6, "ongoing": False},
        "CARROT": {"seed": 20, "first_yield_day": 2, "max_yield_day": 3, "interval": 0, "max_yield": 4, "ongoing": False},
        "TOMATO": {"seed": 50, "first_yield_day": 8, "max_yield_day": 8, "interval": 1, "max_yield": 4, "ongoing": True},
        "STRAWBERRY": {"seed": 100, "first_yield_day": 10, "max_yield_day": 10, "interval": 2, "max_yield": 4, "ongoing": True},
        "MELON": {"seed": 80, "first_yield_day": 10, "max_yield_day": 12, "interval": 0, "max_yield": 6, "ongoing": False},
    }

# load weights
_weights = None
def _load_weights():
    global _weights
    if _weights is not None:
        return _weights
    # try multiple paths
    for p in ["data/model_weights.npz", "../data/model_weights.npz", "model_weights.npz", "/tmp/model_weights.npz"]:
        if os.path.exists(p):
            data = np.load(p)
            _weights = (data["w1"], data["b1"], data["w2"], data["b2"], data["w_out"], data["b_out"])
            return _weights
    # try absolute
    for p in ["/media/yaser/Drive300GB/PC_Projects/Kaggriculture/source/data/model_weights.npz",
              "/kaggle_simulations/agent/model_weights.npz"]:
        if os.path.exists(p):
            data = np.load(p)
            _weights = (data["w1"], data["b1"], data["w2"], data["b2"], data["w_out"], data["b_out"])
            return _weights
    raise FileNotFoundError("model_weights.npz not found")

def _obs_to_features(obs):
    # same as train_bc.obs_to_features but inlined for submission (no import)
    day = obs.get("day", 0)
    hour = obs.get("hour", 0)
    player = obs.get("player", 0)
    farm = obs["farms"][player]
    tiles = farm["tiles"]
    market = obs["market"]
    private = obs["private"]
    feats = []
    # 10x10x14
    for y in range(10):
        for x in range(10):
            tile = tiles[y][x]
            v = [0]*14
            if tile is None:
                v[0]=1
            elif tile == "LOCKED":
                v[1]=1
            elif isinstance(tile, dict):
                kind = tile.get("kind")
                if kind == "PLANT":
                    crop = tile.get("crop")
                    idx = {"WHEAT":2,"CARROT":3,"TOMATO":4,"STRAWBERRY":5,"MELON":6}.get(crop,2)
                    v[idx]=1
                    age = day - tile.get("planted_day", day)
                    v[13] = max(0, min(1, age/16.0))
                elif kind == "WEED":
                    v[7]=1
                elif kind in ("COOP","PASTURE"):
                    if "animal" in tile:
                        aidx = {"GOOSE":10,"COW":11,"SHEEP":12}.get(tile["animal"],10)
                        v[aidx]=1
                    else:
                        v[8 if kind=="COOP" else 9]=1
            feats.extend(v)
    # 10x10x2 future
    for y in range(10):
        for x in range(10):
            t = tiles[y][x]
            if isinstance(t, dict) and t.get("kind")=="PLANT":
                age = day - t.get("planted_day", day)
                cd = CROPS.get(t.get("crop"), {"first_yield_day":2})
                feats.append(max(-1, min(1, (cd["first_yield_day"]-age)/16.0)))
                feats.append(1.0 if t.get("watered_today") else 0.0)
            else:
                feats.extend([0.0,0.0])
    # 60 market
    for prod in ["WHEAT","CARROT","TOMATO","STRAWBERRY","MELON","EGG","MILK","WOOL","FERTILIZER"]:
        feats.append(market["inventory"].get(prod,10000)/10000.0 - 1.0)
    for prod in ["WHEAT","CARROT","TOMATO","STRAWBERRY","MELON","EGG","MILK","WOOL","FERTILIZER"]:
        feats.append(market["prices"].get(prod,100)/250.0)
    feats.extend([0.0]*42)
    # 46 agent
    feats.append(farm["farmer"][0]/10.0)
    feats.append(farm["farmer"][1]/10.0)
    feats.append(len(farm.get("hands",[]))/10.0)
    feats.append(farm["money"]/20000.0)
    feats.append(day/30.0)
    feats.append(hour/24.0)
    feats.append(private["shed"].get("WHEAT",0)/100.0)
    feats.append(private["shed"].get("FERTILIZER",0)/100.0)
    feats.extend([0.0]*(46-8))
    arr = np.array(feats, dtype=np.float32)
    assert arr.shape[0]==1706
    return arr

_label_to_action = {
    0: ["NORTH"], 1: ["SOUTH"], 2: ["EAST"], 3: ["WEST"], 4: ["PASS"],
    5: ["PLANT","WHEAT"], 6: ["PLANT","CARROT"], 7: ["PLANT","TOMATO"], 8: ["PLANT","STRAWBERRY"], 9: ["PLANT","MELON"],
    10: ["WATER"], 11: ["HARVEST"], 12: ["FERTILIZE"], 13: ["DIG"],
    14: ["BUILD_COOP"], 15: ["BUILD_PASTURE"], 16: ["FEED"], 17: ["CARE"], 18: ["COLLECT_FERTILIZER"],
    19: ["PICKUP","WHEAT",1], 20: ["PLACE","COW"], 21: ["DROP"],
}

def _predict(obs):
    w1,b1,w2,b2,w_out,b_out = _load_weights()
    feats = _obs_to_features(obs)
    h1 = np.maximum(0, feats.dot(w1) + b1)
    h2 = np.maximum(0, h1.dot(w2) + b2)
    logits = h2.dot(w_out) + b_out
    # softmax not needed, argmax
    return int(np.argmax(logits))

def _action_from_label(label, obs):
    # 22-34 are market actions, need to handle separately
    if label >= 22:
        # market actions - for now, use simple market logic from brain
        # we will just return PASS for farmer and handle market via brain's market layer
        # to keep it simple, map 22-34 to market orders
        market_map = {
            22: ["BUY_SEED","WHEAT",1], 23: ["BUY_SEED","CARROT",1], 24: ["BUY_SEED","TOMATO",1], 25: ["BUY_SEED","STRAWBERRY",1], 26: ["BUY_SEED","MELON",1],
            27: ["BUY_ANIMAL","GOOSE",1], 28: ["BUY_ANIMAL","COW",1], 29: ["BUY_ANIMAL","SHEEP",1],
            30: ["BUY_PRODUCT","WHEAT",1], 31: ["BUY_PRODUCT","FERTILIZER",1],
            32: ["HIRE"], 33: ["BUY_LAND"], 34: ["SELL","WHEAT",1],
        }
        return None, market_map.get(label)
    # farmer/hands action
    return _label_to_action.get(label, ["PASS"]), None

def _agent(obs):
    # Use BC model for farmer, heuristic market + ops for hands/market
    # This gives us tape-like farmer movement with sensible economy
    label = _predict(obs)
    farmer_act, _ = _action_from_label(label, obs)
    # hands: use brain's ops for hands (nearest task) - keep farmer as BC, hands as heuristic
    try:
        from kaggriculture_agent.brain import build_ctx
        from kaggriculture_agent import ops as ops_mod
        ctx = build_ctx(obs)
        # get heuristic hands via ops (but override farmer with BC)
        heuristic_actions = ops_mod.route(ctx)
        # heuristic_actions[0] is farmer heuristic, we keep BC farmer, rest are hands
        hands = heuristic_actions[1:] if len(heuristic_actions) > 1 else []
        # market: use brain's market (reserve-priced, premium-first)
        from kaggriculture_agent.brain import _market_orders
        market = _market_orders(ctx)
    except Exception:
        # fallback: simple market
        player = obs["player"]
        farm = obs["farms"][player]
        n_hands = len(farm.get("hands", []))
        hands = [["PASS"] for _ in range(n_hands)]
        market = []
        private = obs["private"]
        for prod in ["WHEAT","CARROT","TOMATO","STRAWBERRY","MELON","EGG","MILK","WOOL","FERTILIZER"]:
            if private["shed"].get(prod,0) > 0 and len(market) < 10:
                if not any(m[0]=="SELL" for m in market):
                    market.append(["SELL", prod, min(5, private["shed"][prod])])
                    break
        return {"farmer": farmer_act if farmer_act else ["PASS"], "hands": hands, "market": market[:10]}
    return {"farmer": farmer_act if farmer_act else ["PASS"], "hands": hands, "market": market[:10]}

def agent(obs):
    try:
        return _agent(obs)
    except Exception:
        return {"farmer":["PASS"],"hands":[],"market":[]}
