"""Production planning: land, herd, crop mix, hires, capital schedule.

The plan mirrors the proven meta shape (livestock-heavy, three quadrants,
strawberry+melon cash crops, wheat feed chain) but is generated dynamically
from day/money/shop-draws instead of replaying a fixed tape.
"""

from .constants import ANIMALS, CROPS, LAND_PRICES

# herd targets (meta-proven)
COW_TARGET = 8
SHEEP_TARGET = 6

# land thresholds: buy when money comfortably exceeds cost + operating reserve
LAND_THRESHOLDS = [2400, 4300, 16000]

FEED_PRICE_CAP = 48  # max $/unit we pay for feed wheat
WHEAT_BUFFER_DAYS = 1.5  # days of feed to keep unspent


def _days_left(day):
    return 29 - day


def land_action(farm):
    """Return ["BUY_LAND"] if the next quadrant's threshold is met."""
    n_extra = len(farm["unlocked_quadrants"]) - 1
    if n_extra >= len(LAND_PRICES):
        return None
    if farm["money"] >= LAND_THRESHOLDS[n_extra]:
        return ["BUY_LAND"]
    return None


def herd_targets(day, profile="normal"):
    """Animals worth owning by this point of the season (payback-aware).

    Against a livestock-heavy opponent, milk and wool prices are going to be
    dumped to the floor by their sales - pivot the herd to geese (eggs hold
    value: the log-shaped glut curve barely moves) plus a couple of cows for
    fertilizer and self-sufficiency.
    """
    if profile == "anti_livestock":
        cows, sheep, geese = 2, 0, 10
    else:
        cows, sheep, geese = COW_TARGET, SHEEP_TARGET, 0
    # payback gates: a cow bought on day d repays around day d+9
    if _days_left(day) < 14:
        cows = 0
    if _days_left(day) < 15:
        sheep = 0
    if _days_left(day) < 12:
        geese = min(geese, 4)
    return {"COW": cows, "SHEEP": sheep, "GOOSE": geese}


def crop_mix(farm, day, shops, animals, profile="normal"):
    """Desired seed counts to buy given phase of game.

    Mix logic:
      - wheat: feed-chain backbone; also the one staple whose price RISES when
        a livestock-heavy opponent buys feed
      - melon: early-mid cash crop; stop planting when harvest would land late
      - strawberry: main long-horizon cash crop on new quadrants - but only
        when nobody is dumping it (a livestock meta opponent sells ~270)
      - carrot / tomato / egg: the anti-livestock differentiation engine -
        products the meta never sells, with glut-tolerant price curves
    """
    want = {"WHEAT": 0, "CARROT": 0, "MELON": 0, "STRAWBERRY": 0, "TOMATO": 0}

    if profile == "anti_livestock":
        if day <= 1:
            want["WHEAT"] = 8
            want["CARROT"] = 6
            want["MELON"] = 6
        elif day <= 4:
            want["MELON"] = 10
            want["CARROT"] = 6
            want["WHEAT"] = 6
        elif day <= 13:
            want["CARROT"] = 12
            want["TOMATO"] = 10
            want["WHEAT"] = 8
            want["MELON"] = 6
        elif day <= 16:
            want["MELON"] = 10
            want["CARROT"] = 8
            want["TOMATO"] = 6
            want["WHEAT"] = 6
        elif day <= 17:
            want["TOMATO"] = 8
            want["CARROT"] = 6
            want["WHEAT"] = 6
    else:
        if day <= 1:
            want["WHEAT"] = 8
            want["CARROT"] = 2
            want["MELON"] = 7
        elif day <= 4:
            want["MELON"] = 12
            want["WHEAT"] = 6
        elif day <= 13:
            n_quad = len(farm["unlocked_quadrants"])
            want["STRAWBERRY"] = 22 if n_quad >= 3 else (12 if n_quad == 2 else 6)
            want["MELON"] = 8
            want["WHEAT"] = 8
        elif day <= 16:
            # second melon wave on freed tiles: $80 seed, ~$1k+ gross by day 27-29
            want["MELON"] = 10
            want["WHEAT"] = 6
        elif day <= 17:
            want["STRAWBERRY"] = 10
            want["WHEAT"] = 6

    # shop responsiveness: pet cafes make carrots spike; yarn makes wool spike
    shop_names = shops.get("unlocked_shops") or []
    if any(s == "PET_CAFE" for s in shop_names) and day <= 10:
        want["CARROT"] = want.get("CARROT", 0) + 6

    # never plant one-time crops that cannot be harvested before day 29
    # melon: full 6-unit yield at age 10, so viable through day 18-19
    if day + CROPS["MELON"]["first_yield_day"] > 28:
        want["MELON"] = 0
    if day + CROPS["CARROT"]["max_yield_day"] + 1 > 28:
        want["CARROT"] = 0
    if day > 17:
        want["STRAWBERRY"] = 0
    return want


def target_hands(day, backlog_size, money):
    """Fibonacci wages make labour nearly free; scale with workload."""
    if day == 0:
        return 3
    base = 8
    if backlog_size > 40:
        base = 10
    if money < 300:
        base = min(base, 6)
    return base


def feed_reserve(n_animals, wheat_in_shed):
    """Cash to hold back so the herd never starves (escape = unrecoverable)."""
    need = max(0.0, n_animals * WHEAT_BUFFER_DAYS - wheat_in_shed)
    return int(need * FEED_PRICE_CAP)


# --- spatial layout ---------------------------------------------------------

# primary zones unlock with land purchases; NW fallback hosts the opening herd
COW_ZONE = [(5 + i % 3, i // 3) for i in range(8)]          # NE rows 0-2
SHEEP_ZONE = [(i % 3, 5 + i // 3) for i in range(6)]        # SW cols 0-2
FALLBACK_PASTURES = [(1, 3), (2, 3), (1, 4), (2, 4),
                     (0, 3), (0, 4), (3, 3), (3, 4)]        # NW mid rows
WHEAT_ZONE = [(x, y) for y in (0, 1) for x in range(5)]     # NW top two rows
MELON_ZONE = [(x, y) for y in (2, 3, 4) for x in range(5)]  # NW lower rows


COOP_ZONE = [(5, 2), (6, 2), (7, 2), (8, 2), (5, 3), (6, 3), (7, 3), (8, 3)]  # NE band for geese
CARROT_ZONE = [(x, y) for x in range(5) for y in (2, 3)]  # NW upper-mid band for carrots
TOMATO_ZONE = [(x, y) for x in range(5) for y in (4,)]  # NW bottom row for tomatoes (ongoing, water+fert)


def build_layout(tiles, unlocked_quadrants, day, herd_target=14, profile="normal"):
    """Deterministic pos -> purpose map for the current board state."""
    unlocked = set(unlocked_quadrants)
    layout = {}

    def quadrant(pos):
        x, y = pos
        return ("N" if y < 5 else "S") + ("W" if x < 5 else "E")

    def empty(pos):
        return tiles[pos[1]][pos[0]] is None

    # --- animal structures ----------------------------------------------------
    if profile == "anti_livestock":
        coop_spots = [p for p in COOP_ZONE if quadrant(p) in unlocked]
        fallback = [p for p in FALLBACK_PASTURES if p not in coop_spots]
        while len(coop_spots) < herd_target and fallback:
            coop_spots.append(fallback.pop(0))
        for pos in coop_spots:
            if empty(pos):
                layout[pos] = "COOP"
        # keep 2 cows for fertilizer diversity - small pasture island
        small_pastures = [(0, 2), (1, 2)][: max(0, min(2, herd_target - len(coop_spots)))]
        for pos in small_pastures:
            if quadrant(pos) in unlocked and empty(pos):
                layout[pos] = "PASTURE"
    else:
        pasture_spots = []
        cow_primary = [p for p in COW_ZONE if quadrant(p) in unlocked]
        sheep_primary = [p for p in SHEEP_ZONE if quadrant(p) in unlocked]
        pasture_spots.extend(cow_primary)
        pasture_spots.extend(sheep_primary)
        fallback = [p for p in FALLBACK_PASTURES if p not in pasture_spots]
        while len(pasture_spots) < herd_target and fallback:
            pasture_spots.append(fallback.pop(0))
        for pos in pasture_spots:
            if empty(pos):
                layout[pos] = "PASTURE"

    # --- crops ----------------------------------------------------------------
    # profile-aware: anti_livestock leans carrot/tomato instead of strawberry/melon
    if profile == "anti_livestock":
        for pos in CARROT_ZONE:
            if pos in layout or quadrant(pos) not in unlocked or not empty(pos):
                continue
            if day <= 17:
                layout[pos] = "CARROT"
            else:
                layout[pos] = "WHEAT"
        for pos in TOMATO_ZONE:
            if pos in layout or quadrant(pos) not in unlocked or not empty(pos):
                continue
            if day <= 13:
                layout[pos] = "TOMATO"
            elif day <= 17:
                layout[pos] = "CARROT"
            else:
                layout[pos] = "WHEAT"
        for pos in WHEAT_ZONE:
            if pos in layout or quadrant(pos) not in unlocked or not empty(pos):
                continue
            layout[pos] = "WHEAT"
        # melons only early (first wave) when profile=anti_livestock - drop second wave
        for pos in MELON_ZONE:
            if pos in layout or quadrant(pos) not in unlocked or not empty(pos):
                continue
            layout[pos] = "MELON" if day <= 6 else "CARROT" if day <= 17 else "WHEAT"
    else:
        for pos in WHEAT_ZONE:
            if pos in layout or quadrant(pos) not in unlocked or not empty(pos):
                continue
            layout[pos] = "WHEAT"
        melon_active = day <= 18
        for pos in MELON_ZONE:
            if pos in layout or quadrant(pos) not in unlocked or not empty(pos):
                continue
            if melon_active:
                layout[pos] = "MELON"
            else:
                layout[pos] = "STRAWBERRY" if day <= 17 else "WHEAT"

    # every other unlocked empty tile: the long-horizon cash crop for this profile
    filler = "STRAWBERRY" if profile == "normal" else "CARROT"
    for y in range(10):
        for x in range(10):
            pos = (x, y)
            if pos in layout:
                continue
            t = tiles[y][x]
            if t is not None or quadrant(pos) not in unlocked:
                continue
            if day <= 17:
                layout[pos] = filler
            else:
                layout[pos] = "WHEAT"
    return layout


def shopping_list(obs_ctx):
    """Build the buy side of today's market queue."""
    farm = obs_ctx["farm"]
    private = obs_ctx["private"]
    day = obs_ctx["day"]
    shops = obs_ctx["town"]
    animals = obs_ctx["animals_owned"]
    shed = private["shed"]
    profile = obs_ctx.get("profile", "normal")

    orders = []
    n_animals = len(animals)
    # animals in the shed still need feeding once placed (same day), so the
    # feed plan must cover them too
    shed_herd = sum(shed.get(k, 0) for k in ("COW", "SHEEP", "GOOSE"))
    effective_herd = n_animals + shed_herd
    reserve = 100 + feed_reserve(effective_herd, shed.get("WHEAT", 0))
    spendable = farm["money"] - reserve

    # livestock first: a cow placed on day 0 pays for itself within days via
    # fertilizer collection alone, then compounds milk forever. This is the
    # single strongest opening in the game (meta-proven). Never buy while
    # animals are still waiting in the shed for placement.
    targets = herd_targets(day, profile)
    owned = {a: 0 for a in ("COW", "SHEEP", "GOOSE")}
    for a in animals:
        owned[a] = owned.get(a, 0) + 1
    for k in owned:
        owned[k] += shed.get(k, 0)
    # allow buying while some animals still await placement - structures are being
    # built in parallel; capping only by total owned (on-farm + shed) prevents
    # runaway buying but keeps the pipeline full (meta buys 3 cows turn 0)
    animal_budget = 4 if day == 0 else (3 if day <= 14 else 1)
    kind_order = ("GOOSE", "COW", "SHEEP") if profile == "anti_livestock" else ("COW", "SHEEP", "GOOSE")
    for kind in kind_order:
        deficit = min(targets.get(kind, 0) - owned[kind], animal_budget)
        while deficit > 0:
            cost = ANIMALS[kind]["cost"]
            if spendable < cost + 120:
                break
            orders.append(["BUY_ANIMAL", kind, 1])
            spendable -= cost
            deficit -= 1
            animal_budget -= 1
            if animal_budget <= 0:
                break

    land = land_action(farm)
    if land:
        orders.append(land)

    # seeds
    want = crop_mix(farm, day, shops, animals, profile)
    for crop in ("STRAWBERRY", "MELON", "TOMATO", "WHEAT", "CARROT"):
        have = private["seeds"].get(crop, 0)
        deficit = want.get(crop, 0) - have
        if deficit > 0:
            cost = CROPS[crop]["seed"] * deficit
            if spendable >= cost:
                orders.append(["BUY_SEED", crop, deficit])
                spendable -= cost

    # feed wheat when own supply can't cover the herd (incl. shed animals
    # about to be placed - they must eat the day they land). Emergency buys
    # ignore the price cap: losing an animal costs far more than overpaying
    # for wheat (a cow is $400 + future milk/fert).
    wheat_needed = effective_herd + 4 - shed.get("WHEAT", 0)
    price = obs_ctx["market_prices"].get("WHEAT", 25)
    emergency = any(
        isinstance(t, dict) and "animal" in t and t.get("consecutive_unfed", 0) >= 1
        for row in obs_ctx["tiles"]
        for t in row
        if isinstance(t, dict)
    )
    price_ok = price <= FEED_PRICE_CAP or (emergency and price <= 85)
    if wheat_needed > 0 and price_ok and spendable >= wheat_needed * price:
        orders.append(["BUY_PRODUCT", "WHEAT", wheat_needed])
    elif wheat_needed > 0 and emergency and spendable >= wheat_needed * 85:
        # still buy even if price > cap when animals will otherwise escape
        affordable = max(1, spendable // max(1, price))
        orders.append(["BUY_PRODUCT", "WHEAT", min(wheat_needed, affordable)])

    return orders
