"""The shipped agent plus an unconditional flush, as an additive-only probe.

`_RESERVE` measured catastrophically (-231,873 on WHEAT) because `_market_agent`
*strips* the route's own SELL orders for any item it controls. That result says
the route's sell timing carries the agent's value and rescheduling it loses -- so
a field-plan search may only *add* orders, never move or resize one.

This is the ceiling of that operator: for every listed item, append a SELL for
whatever the shed still holds beyond what this turn already sells, in the slots
the route left free (it leaves 6,201 of them). If never holding anything is
worse than the route's schedule, additive flush has no gradient to climb and a
hill-climber over it would be wasted days.

    FV_ITEMS=MILK,WOOL     # default: every product
    FV_FROM_STEP=240       # default 0; flush only from this step onward

A measurement tool, not a submission: it imports `main.py` from the checkout.
"""
import importlib.util
import os
import sys

_ROOT_CANDIDATES = [
    os.getcwd(),
    "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/source",
]


def _root():
    for path in _ROOT_CANDIDATES:
        if os.path.exists(os.path.join(path, "main.py")):
            return path
    raise FileNotFoundError("main.py not found in " + repr(_ROOT_CANDIDATES))


_ROOT = _root()
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
_spec = importlib.util.spec_from_file_location("main_fv", os.path.join(_ROOT, "main.py"))
_CC = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_CC)

_MAX_ORDERS = 10
_ITEMS = tuple(
    i.strip() for i in os.environ.get("FV_ITEMS", ",".join(_CC._MP)).split(",") if i.strip()
)
_FROM_STEP = int(os.environ.get("FV_FROM_STEP", "0"))
_unknown = [i for i in _ITEMS if i not in _CC._MP]
if _unknown:
    raise ValueError(f"FV_ITEMS: no such product {_unknown}")


def agent(obs, config=None):
    action = _CC.agent(obs, config)
    step = int(obs.get("step", 0) or 0)
    if step < _FROM_STEP or step >= 717:
        return action  # the terminal controller liquidates from the observation
    orders = list(action.get("market") or [])
    if len(orders) >= _MAX_ORDERS:
        return action
    already = {}
    for order in orders:
        if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL":
            already[order[1]] = already.get(order[1], 0) + max(0, int(order[2] or 0))
    shed = (obs.get("private") or {}).get("shed") or {}
    for item in _ITEMS:
        if len(orders) >= _MAX_ORDERS:
            break
        spare = int(shed.get(item, 0) or 0) - already.get(item, 0)
        if spare > 0:
            orders.append(["SELL", item, spare])
    action["market"] = orders
    return action
