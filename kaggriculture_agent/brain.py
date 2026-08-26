"""Brain: observation -> action. Market layer + planner + ops glue."""

from . import economy
from . import ops as ops_mod
from . import planner
from .constants import ANIMALS, CROPS, MARKET_PARAMS, PRODUCTS, hire_cost, market_price

# reserve price as a fraction of base, per product; premium goods hold firmer
RESERVE_FRAC = {
    "MELON": 0.72,
    "STRAWBERRY": 0.75,
    "WOOL": 0.70,
    "MILK": 0.72,
    "EGG": 0.60,
    "TOMATO": 0.65,
    "CARROT": 0.70,
    "WHEAT": 0.68,
    "FERTILIZER": 0.62,
}

LIQUIDATION_START = 576  # step at which reserves begin decaying (day 24)
LIQUIDATION_END = 716


def _liquidation_frac(step):
    if step <= LIQUIDATION_START:
        return 1.0
    span = max(1, LIQUIDATION_END - LIQUIDATION_START)
    frac = max(0.05, 1.0 - (step - LIQUIDATION_START) / span)
    return frac


def _plan_sells(ctx):
    """Premium-first, metered sells with reserve pricing and ramp-out."""
    shed = ctx["private"]["shed"]
    prices = ctx["market_prices"]
    inventories = ctx["market_inventory"]
    n_animals = len(ctx["animals_owned"])
    step = ctx["step"]
    liq = _liquidation_frac(step)

    # keep fertilizer for upcoming fertilize tasks (melon/wheat windows + ongoing crops)
    fert_reserve = 0
    if liq > 0.2:
        # count fertilize-eligible plants today
        try:
            from .ops import _needs_fertilizer

            fert_reserve = sum(
                1
                for row in ctx["tiles"]
                for t in row
                if isinstance(t, dict) and t.get("kind") == "PLANT" and _needs_fertilizer(t, ctx["day"])
            )
            fert_reserve = min(fert_reserve + 2, 8)
        except Exception:
            fert_reserve = 3

    candidates = []
    for item in ("MELON", "WOOL", "MILK", "STRAWBERRY", "FERTILIZER", "TOMATO", "CARROT", "EGG"):
        stock = shed.get(item, 0)
        if item == "FERTILIZER":
            stock = max(0, stock - fert_reserve)
        if stock <= 0:
            continue
        base = MARKET_PARAMS[item][0]
        reserve = max(2, int(base * RESERVE_FRAC.get(item, 0.7) * liq))
        inv = inventories.get(item, 10000)
        # largest prefix whose marginal price clears the reserve
        k = 0
        while k < stock and market_price(item, inv + k) >= reserve and k < ops_mod.SELL_CAPS.get(item, 10):
            k += 1
        if k <= 0:
            continue
        gross = sum(market_price(item, inv + j) for j in range(k))
        candidates.append((gross / max(1, k), item, k))

    # wheat last: it doubles as the herd's feed buffer (shed animals included)
    n_animals = len(ctx["animals_owned"]) + sum(shed.get(k, 0) for k in ("COW", "SHEEP", "GOOSE"))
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


def _hire_orders(ctx):
    farm = ctx["farm"]
    day = ctx["day"]
    hour = ctx["hour"]
    backlog = ctx["backlog"]
    money = farm["money"]
    orders = []
    if hour > 14:
        return orders
    target = planner.target_hands(day, backlog, money)
    hands_now = len(farm.get("hands", [])) + sum(1 for o in orders if o[0] == "HIRE")
    hires_today = farm.get("hires_today", 0)
    while hands_now < target and len(orders) < 4:
        cost = hire_cost(hires_today)
        if money < cost + 120:
            break
        orders.append(["HIRE"])
        hires_today += 1
        hands_now += 1
    return orders


def _market_orders(ctx):
    sells = _plan_sells(ctx)
    selling_items = {o[1] for o in sells}
    buys = planner.shopping_list(ctx)
    buys = [b for b in buys if not (b[0] == "BUY_PRODUCT" and b[1] in selling_items)]
    hires = _hire_orders(ctx)

    # execution order inside the 10-slot cap: sells first (fund everything,
    # premium quotes first), then herd-critical buys, seeds, cheap hires,
    # land last (it can always wait a turn)
    def buy_tier(o):
        if o[0] == "BUY_PRODUCT":
            return 0  # feed wheat - the herd dies without it
        if o[0] == "BUY_ANIMAL":
            return 1
        if o[0] == "BUY_SEED":
            return 2
        return 3  # BUY_LAND

    buys.sort(key=buy_tier)
    orders = list(sells) + buys
    # squeeze hires in before land if slots remain
    tail = []
    for b in list(orders[len(sells):]):
        if b[0] == "BUY_LAND":
            tail.append(b)
    orders = [o for o in orders if o not in tail]
    for h in hires:
        orders.append(h)
    for t in tail:
        orders.append(t)
    return orders[:10]


def _classify_opponent(opp_farm, day):
    """Opponent profile: livestock-heavy meta vs cropper vs unknown.

    The meta reveals itself within hours: pastures built on turn 0 and animals
    placed by hour ~6. Check every step; threshold is deliberately low so we
    pivot before wasting capital on glutted products.
    Runtime: O(100) tiles, negligible.
    """
    tiles = opp_farm.get("tiles") or []
    livestock_structs = 0
    animals = 0
    for row in tiles:
        for t in row:
            if isinstance(t, dict):
                if "animal" in t:
                    animals += 1
                elif t.get("kind") in ("PASTURE", "COOP"):
                    livestock_structs += 1
    if livestock_structs + animals >= 3:
        return "anti_livestock"
    return "normal"


def build_ctx(obs):
    player = obs["player"]
    farm = obs["farms"][player]
    private = obs["private"]
    tiles = farm["tiles"]
    day = obs.get("day", 0)
    hour = obs.get("hour", 0)
    step = obs.get("step", day * 24 + hour)

    animals_owned = []
    for y in range(len(tiles)):
        for x in range(len(tiles[y])):
            t = tiles[y][x]
            if isinstance(t, dict) and t.get("animal"):
                animals_owned.append(t["animal"])

    work = ops_mod.scan_farm(tiles, day)
    backlog = (
        len(work["feed"]) + len(work["water"]) + len(work["harvest"])
        + len(work["care"]) + len(work["fert"]) + len(work["weed"])
        + len(private["seeds"])  # rough proxy: planting demand
    )

    opp_farm = obs["farms"][1 - player]
    profile = _classify_opponent(opp_farm, day)

    herd_now = len(animals_owned)
    herd_targets = planner.herd_targets(day, profile)
    shed_animals = sum(private["shed"].get(k, 0) for k in ("COW", "SHEEP", "GOOSE"))
    herd_target = max(herd_now + shed_animals, sum(herd_targets.values()))

    plan = {
        "layout": planner.build_layout(
            tiles, farm["unlocked_quadrants"], day, herd_target=herd_target, profile=profile
        ),
        "profile": profile,
    }

    return {
        "player": player,
        "farm": farm,
        "private": private,
        "tiles": tiles,
        "day": day,
        "hour": hour,
        "step": step,
        "town": obs.get("town", {}),
        "market_prices": obs["market"]["prices"],
        "market_inventory": obs["market"]["inventory"],
        "animals_owned": animals_owned,
        "backlog": backlog,
        "plan": plan,
        "profile": profile,
        "opponent_farm": opp_farm,
    }


def _agent(obs):
    ctx = build_ctx(obs)
    actions = ops_mod.route(ctx)
    market = _market_orders(ctx)
    return {"farmer": actions[0], "hands": actions[1:], "market": market}


def agent(obs):
    try:
        return _agent(obs)
    except Exception:
        return {"farmer": ["PASS"], "hands": [], "market": []}
