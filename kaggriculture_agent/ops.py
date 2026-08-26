"""Per-turn unit routing: farmer + hands task assignment and movement.

Design: every turn we rebuild the pending-work lists straight from the live
observation, pair them greedily with free units (nearest first, priority
classes ordered), and emit either the on-site action or one step toward the
target. Two-phase jobs (feeding from stored wheat, placing animals from the
shed) route through the shed-access tiles implicitly: a unit that isn't
carrying what it needs walks to the shed and picks up first, and the next
turn's recomputed tasks send it onward. No cross-turn memory required.
"""

from .constants import ANIMALS, CROPS, is_shed_adjacent, manhattan

MOVES = {
    "NORTH": (0, -1),
    "SOUTH": (0, 1),
    "EAST": (1, 0),
    "WEST": (-1, 0),
}

# per-turn sale caps keep us from crashing our own price (used by brain)
SELL_CAPS = {
    "MELON": 3,
    "STRAWBERRY": 6,
    "WOOL": 5,
    "MILK": 8,
    "EGG": 20,
    "TOMATO": 10,
    "CARROT": 25,
    "WHEAT": 30,
    "FERTILIZER": 12,
}


def _step_toward(src, dst):
    dx = dst[0] - src[0]
    dy = dst[1] - src[1]
    if dy < 0:
        return ["NORTH"]
    if dy > 0:
        return ["SOUTH"]
    if dx < 0:
        return ["WEST"]
    if dx > 0:
        return ["EAST"]
    return ["PASS"]


def _inv_of(private, idx):
    invs = private.get("inventories") or []
    return invs[idx] if idx < len(invs) else {}


def _wheat_carried(private, idx):
    return _inv_of(private, idx).get("WHEAT", 0)


def _fert_carried(private, idx):
    return _inv_of(private, idx).get("FERTILIZER", 0)


def _needs_fertilizer(tile, day):
    # Disabled for v1: fertilizer use on ongoing crops is theoretically
    # profitable (+$380/tile strawberry, +$140 tomato) but in practice our
    # labour-constrained fleet loses more harvests/waters than it gains. Keep
    # fertilizer as a pure cash crop until labour headroom is proven.
    return False


def scan_farm(tiles, day):
    """Classify every own-tile into pending work buckets."""
    work = {
        "feed": [],
        "care": [],
        "fert": [],  # collect from animals
        "water": [],
        "harvest": [],
        "animal_harvest": [],
        "weed": [],
        "empty_structures": [],
        "fertilize": [],
    }
    for y in range(len(tiles)):
        row = tiles[y]
        for x in range(len(row)):
            t = row[x]
            if not isinstance(t, dict):
                continue
            kind = t.get("kind")
            if "animal" in t:
                if not t.get("fed_today"):
                    work["feed"].append((x, y))
                if t.get("fed_today") and not t.get("cared_today"):
                    work["care"].append((x, y))
                if t.get("fertilizer_available") and t.get("fed_today"):
                    work["fert"].append((x, y))
                # animal produce must be collected before it caps out
                if t.get("yield_units", 0) > 0:
                    work["animal_harvest"].append((x, y))
            elif kind == "PLANT":
                cd = CROPS[t["crop"]]
                age = day - t.get("planted_day", day)
                if not t.get("watered_today"):
                    work["water"].append((x, y))
                if t.get("yield_units", 0) > 0 and age >= cd["first_yield_day"]:
                    work["harvest"].append((x, y))
                if _needs_fertilizer(t, day):
                    work["fertilize"].append((x, y))
            elif kind == "WEED":
                work["weed"].append((x, y))
            elif kind in ("COOP", "PASTURE") and "animal" not in t:
                work["empty_structures"].append((x, y))
    return work


def route(ctx):
    """Return per-unit actions for this turn."""
    tiles = ctx["tiles"]
    private = ctx["private"]
    farm = ctx["farm"]
    day = ctx["day"]
    hour = ctx["hour"]
    layout = ctx["plan"]["layout"]

    positions = [tuple(farm["farmer"])] + [tuple(h) for h in farm.get("hands", [])]
    n_units = len(positions)

    work = scan_farm(tiles, day)
    shed = private["shed"]

    # placement pairs: shed animal -> empty matching structure
    placements = []
    empty_by_kind = {"COOP": [], "PASTURE": []}
    for pos in work["empty_structures"]:
        kind = tiles[pos[1]][pos[0]]["kind"]
        empty_by_kind[kind].append(pos)
    for animal in ("COW", "SHEEP", "GOOSE"):
        want_structure = ANIMALS[animal]["structure"]
        while shed.get(animal, 0) > 0 and empty_by_kind[want_structure]:
            placements.append({"animal": animal, "pos": empty_by_kind[want_structure].pop(0)})

    # planting candidates from the morning layout (only if seeds exist);
    # respect the per-crop seed pool so the engine's atomic PLANT validation
    # never drops a whole turn's plantings
    plant_targets = []
    seeds = private["seeds"]
    if hour <= 19:
        pool = dict(seeds)
        for pos, purpose in sorted(layout.items()):
            if purpose in ("PASTURE", "COOP"):
                continue
            if tiles[pos[1]][pos[0]] is not None:
                continue
            if pool.get(purpose, 0) > 0:
                plant_targets.append(pos)
                pool[purpose] -= 1

    # tasks: (class, target_pos[, meta])
    # placement rides at feed priority: an animal waiting in the shed earns
    # nothing and blocks further purchases, while a crop can wait a day
    tasks = []
    for pos in work["feed"]:
        tasks.append(("feed", pos))
    for pl in placements:
        tasks.append(("place", pl["pos"], pl))
    for pos in work["water"]:
        tasks.append(("water", pos))
    for pos, purpose in layout.items():
        if purpose in ("PASTURE", "COOP") and tiles[pos[1]][pos[0]] is None:
            tasks.append(("build", pos, purpose))
    # animal produce first within the harvest class (stable sort): milk/wool
    # cap at max_held on the tile, so uncollected units are pure waste
    for pos in work["animal_harvest"]:
        tasks.append(("harvest", pos))
    for pos in work["harvest"]:
        tasks.append(("harvest", pos))
    for pos in work["fertilize"]:
        tasks.append(("fertilize", pos))
    for pos in plant_targets:
        tasks.append(("plant", pos, layout.get(pos)))
    for pos in work["care"]:
        tasks.append(("care", pos))
    for pos in work["fert"]:
        tasks.append(("fert", pos))
    for pos in work["weed"]:
        tasks.append(("weed", pos))

    class_rank = {
        "feed": 0,
        "place": 0,
        "water": 2,
        "build": 3,
        "harvest": 4,
        "fertilize": 4,
        "plant": 5,
        "care": 6,
        "fert": 7,
        "weed": 8,
    }
    tasks.sort(key=lambda t: class_rank[t[0]])

    unit_free = [True] * n_units
    assignment = {}
    taken_targets = set()

    def unit_carry(i):
        """What the unit can contribute right now."""
        inv = _inv_of(private, i)
        return inv

    for task in tasks:
        cls = task[0]
        tgt = task[1]
        if tgt in taken_targets:
            continue
        best_i, best_d = None, None
        for i in range(n_units):
            if not unit_free[i]:
                continue
            d = manhattan(positions[i], tgt)
            # feeding needs wheat on hand or reachable in the shed; slight bias
            if cls == "feed" and _wheat_carried(private, i) == 0 and shed.get("WHEAT", 0) == 0:
                continue
            if cls == "fertilize" and _fert_carried(private, i) == 0 and shed.get("FERTILIZER", 0) == 0:
                continue
            if cls == "place":
                pl = task[2]
                carrying = _inv_of(private, i).get(pl["animal"], 0)
                d += 0 if carrying else 2
            if best_d is None or d < best_d:
                best_i, best_d = i, d
        if best_i is None:
            continue
        # late-day guard: don't start long trips for low-priority work
        if class_rank[cls] >= 4 and hour + best_d + 1 > 22:
            continue
        unit_free[best_i] = False
        taken_targets.add(tgt)
        assignment[best_i] = task

    actions = []
    for i in range(n_units):
        p = positions[i]
        task = assignment.get(i)
        actions.append(_act(ctx, i, p, task))

    return actions


def _act(ctx, i, pos, task):
    """Emit the action for unit i: on-site op if at target, else a step."""
    tiles = ctx["tiles"]
    private = ctx["private"]
    shed = private["shed"]
    day = ctx["day"]

    # opportunistic zero-travel work: even a moving unit standing on something
    # useful should act instead of walking (except when mid-placement-carry)
    tile = tiles[pos[1]][pos[0]]
    carrying_animal_for_place = bool(task and task[0] == "place" and _inv_of(private, i).get(task[2]["animal"], 0))

    if isinstance(tile, dict) and "animal" in tile and not carrying_animal_for_place:
        if not tile.get("fed_today") and _wheat_carried(private, i) > 0:
            return ["FEED"]
        if tile.get("fed_today") and not tile.get("cared_today"):
            return ["CARE"]
        if tile.get("fertilizer_available"):
            return ["COLLECT_FERTILIZER"]
        if tile.get("yield_units", 0) > 0:
            return ["HARVEST"]

    if isinstance(tile, dict) and tile.get("kind") == "PLANT" and not (
        task and task[0] in ("place",)
    ):
        if _needs_fertilizer(tile, day) and _fert_carried(private, i) > 0:
            return ["FERTILIZE"]
        if not tile.get("watered_today"):
            return ["WATER"]
        cd = CROPS[tile["crop"]]
        if tile.get("yield_units", 0) > 0 and day - tile.get("planted_day", day) >= cd["first_yield_day"]:
            return ["HARVEST"]

    if task is None:
        return ["PASS"]

    cls = task[0]
    tgt = task[1]

    if manhattan(pos, tgt) == 0:
        return _onsite_action(cls, task, ctx, i, pos)

    # two-phase logistics: fetch from the shed first
    if cls == "feed" and _wheat_carried(private, i) == 0:
        if is_shed_adjacent(pos, len(tiles)):
            return ["PICKUP", "WHEAT", min(12, shed.get("WHEAT", 0))]
        return _step_toward(pos, _nearest_shed_access(pos, len(tiles)))
    if cls == "fertilize" and _fert_carried(private, i) == 0:
        if is_shed_adjacent(pos, len(tiles)):
            return ["PICKUP", "FERTILIZER", 1]
        return _step_toward(pos, _nearest_shed_access(pos, len(tiles)))
    if cls == "place":
        pl = task[2]
        if _inv_of(private, i).get(pl["animal"], 0) == 0:
            if is_shed_adjacent(pos, len(tiles)):
                return ["PICKUP", pl["animal"], 1]
            return _step_toward(pos, _nearest_shed_access(pos, len(tiles)))

    return _step_toward(pos, tgt)


def _onsite_action(cls, task, ctx, i, pos):
    tiles = ctx["tiles"]
    private = ctx["private"]
    t = tiles[pos[1]][pos[0]]

    if cls == "feed":
        return ["FEED"]
    if cls == "water":
        return ["WATER"]
    if cls == "harvest":
        return ["HARVEST"]
    if cls == "care":
        return ["CARE"]
    if cls == "fert":
        return ["COLLECT_FERTILIZER"]
    if cls == "fertilize":
        return ["FERTILIZE"]
    if cls == "weed":
        return ["DIG"]
    if cls == "build":
        return ["BUILD_PASTURE"] if task[2] == "PASTURE" else ["BUILD_COOP"]
    if cls == "plant":
        crop = task[2] if len(task) > 2 else ctx["plan"]["layout"].get(pos)
        if crop and private["seeds"].get(crop, 0) > 0:
            return ["PLANT", crop]
        return ["PASS"]
    if cls == "place":
        pl = task[2]
        if _inv_of(private, i).get(pl["animal"], 0) > 0:
            return ["PLACE", pl["animal"]]
        return ["PASS"]
    return ["PASS"]


def _nearest_shed_access(pos, board_size):
    cands = [(4, 4), (5, 4), (4, 5), (5, 5)] if board_size == 10 else None
    if not cands:
        half = board_size // 2
        cands = [(half - 1, half - 1), (half, half - 1), (half - 1, half), (half, half)]
    return min(cands, key=lambda c: manhattan(pos, c))


# framework note: agent entry point lives in brain.py / dist build (last callable)
