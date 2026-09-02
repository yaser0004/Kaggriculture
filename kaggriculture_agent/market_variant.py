"""Parameterised market layer over the closer_cleo tape, for sweeps.

closer_cleo's market layer is already fully parameterised -- ``_RACE_WEIGHT``,
``_SORT_KEY``, ``_SELLS_FIRST``, ``_PROMOTE``, ``_SHED_PRESSURE`` and the rest are
module constants, several shipped at neutral or disabled values. So a variant
does not need a reimplementation: load the module, rebind the constants, and
delegate to its ``agent``. That keeps the tape, the clone detection and the
terminal handling byte-identical to the reference and isolates the sweep to the
market layer alone.

Config arrives through the environment, because ``mp.Pool`` forks and mutating a
module global in the parent never reaches the workers:

    MV_SET="_RACE_WEIGHT=0.5,_SORT_KEY=gross"     # any module constant
    MV_DISPLACE=1                                  # opt-in front-run repair

Values are coerced to the type the constant already holds; tuples and dicts are
parsed as JSON.

No cross-turn state is added here. closer_cleo resets its own per-episode state
via ``if step == 0 or step <= _LAST_STEP`` in ``_base_agent``, and the
displacement patch below is stateless, so a pool worker reusing this module
cannot carry state between episodes.
"""
import importlib.util
import json
import os

_SEARCH = [
    "/kaggle_simulations/agent/closer_cleo.py",
    os.path.join(os.getcwd(), "closer_cleo.py"),
    "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/source/closer_cleo.py",
    "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/ai/research/refagents/closer_cleo.py",
    os.path.join(os.getcwd(), "ai/research/refagents/closer_cleo.py"),
]


def _load():
    for path in _SEARCH:
        if os.path.exists(path):
            spec = importlib.util.spec_from_file_location("closer_cleo_mv", path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
    raise FileNotFoundError("closer_cleo.py not found in " + repr(_SEARCH))


_CC = _load()


def _coerce(current, raw):
    """Coerce a string to the type the constant currently holds."""
    if isinstance(current, bool):
        return raw.strip().lower() in ("1", "true", "yes", "on")
    if isinstance(current, int) and not isinstance(current, bool):
        return int(raw)
    if isinstance(current, float):
        return float(raw)
    if isinstance(current, tuple):
        return tuple(json.loads(raw))
    if isinstance(current, (dict, list)):
        return json.loads(raw)
    return raw


def _apply_overrides():
    spec = os.environ.get("MV_SET", "").strip()
    if not spec:
        return {}
    applied = {}
    # Split on commas, but a JSON value may contain them, so only split where the
    # next fragment looks like a fresh `_NAME=` assignment.
    parts, buf = [], ""
    for fragment in spec.split(","):
        if buf and not (fragment.lstrip()[:1] == "_" and "=" in fragment):
            buf += "," + fragment
            continue
        if buf:
            parts.append(buf)
        buf = fragment
    if buf:
        parts.append(buf)

    for part in parts:
        name, _, raw = part.partition("=")
        name = name.strip()
        if not name or not hasattr(_CC, name):
            raise ValueError(f"MV_SET: no such constant {name!r} in closer_cleo")
        setattr(_CC, name, _coerce(getattr(_CC, name), raw.strip()))
        applied[name] = getattr(_CC, name)
    return applied


OVERRIDES = _apply_overrides()
DISPLACE = os.environ.get("MV_DISPLACE", "").strip().lower() in ("1", "true", "yes", "on")


def _front_run_displacing(action, obs, step):
    """closer_cleo's front-run, but able to displace a SELL when slots are full.

    The stock version returns early on ``len(orders) >= 10``. Measured over a
    mirror episode that gate blocks *every* real opportunity: front-run fires 0
    times in 717 calls, and all 11 turns with stock available sit at exactly 10
    orders. Displacing the lowest-value SELL unblocks them.

    A BUY is never displaced. That is the tier-9 lesson: sells fund the buys that
    follow them in the same queue, and hoisting a sell over a BUY_PRODUCT WHEAT
    leaves animals unfed for more than the reordering gains.
    """
    if _CC._CLONE_CONFIDENCE < 2 or _CC._FRONT_RUN_HORIZON <= 0:
        return
    orders = list(action.get("market") or [])

    already = {}
    for order in orders:
        if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL":
            already[order[1]] = already.get(order[1], 0) + max(0, int(order[2] or 0))

    planned = {}
    end = min(len(_CC._TRACE), step + _CC._FRONT_RUN_HORIZON + 1)
    for future_step in range(step + 1, end):
        distance = future_step - step
        for order in _CC._TRACE[future_step].get("market") or []:
            if not (
                isinstance(order, list) and len(order) >= 3
                and order[0] == "SELL" and order[1] in _CC._FRONT_RUN_ITEMS
            ):
                continue
            item = order[1]
            qty = max(0, int(order[2] or 0))
            if item not in planned:
                planned[item] = [distance, qty]
            else:
                planned[item][1] += qty

    shed = (obs.get("private") or {}).get("shed") or {}
    prices = (obs.get("market") or {}).get("prices") or {}
    choices = []
    for item, (distance, qty) in planned.items():
        available = max(0, int(shed.get(item, 0) or 0) - already.get(item, 0))
        qty = min(available, qty)
        if qty <= 0:
            continue
        price = float(prices.get(item, _CC._BASE_PRICE[item]) or 0)
        priority = (
            price * qty * _CC._GLUT_WEIGHT[item]
            + (_CC._FRONT_RUN_HORIZON + 1 - distance) * _CC._BASE_PRICE[item]
        )
        choices.append((priority, item, qty, price * qty))
    if not choices:
        return

    _, item, qty, gross = max(choices)
    if len(orders) < 10:
        orders.append(["SELL", item, qty])
        action["market"] = orders[:10]
        return

    worst = None
    for i, order in enumerate(orders):
        if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL":
            value = float(prices.get(order[1], 1) or 1) * max(0, int(order[2] or 0))
            if worst is None or value < worst[0]:
                worst = (value, i)
    if worst is not None and worst[0] < gross:
        orders[worst[1]] = ["SELL", item, qty]
        action["market"] = orders[:10]


if DISPLACE:
    _CC._front_run = _front_run_displacing


def agent(obs, config=None):
    return _CC.agent(obs, config)
