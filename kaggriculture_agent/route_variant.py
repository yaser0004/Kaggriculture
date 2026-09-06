"""A harvested opponent route under the shipped agent's market layer.

`replay_agent.py` replays a harvested route exactly as recorded: whatever the
opponent sold, on the turn they sold it. This variant keeps that route's
farmer/hands backbone but hands its SELL orders to `main.py`'s market
controller, which reorders sells by price impact, front-runs a detected clone
and liquidates at the end. Comparing the two isolates what the market layer is
worth on top of a route -- the layer is the reference dataset author's own work
and the one part of the shipped agent that is not the shared meta line.

The swap is a rebind, not a fork: `main.py` reads its field plan from the module
global `_TRACE` and everything downstream (`_front_run`'s lookahead included)
follows it, so pointing that name at a harvested stream is enough.

Config travels by environment variable because `mp.Pool` forks and mutating a
module global in the parent never reaches the workers:

    RV_RECORD=data/episodes/104972731.json    # required
    RV_SEAT=1                                 # whose stream in that record

This is a measurement tool and it reads a record from disk. A submission may not
(competition rules 2.12, No Ingress or Egress); the route ships baked into the
file, the way `main.py` already carries `_TRACE`.
"""
import importlib.util
import json
import os
import sys

# kaggle_environments loads an agent by exec-ing its source, so there is no
# __file__ here and no package context. Resolve both dependencies by path, the
# way market_variant.py already does.
_ROOT_CANDIDATES = [
    os.getcwd(),
    "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/source",
]


def _root():
    for path in _ROOT_CANDIDATES:
        if os.path.exists(os.path.join(path, "main.py")):
            return path
    raise FileNotFoundError("main.py not found in " + repr(_ROOT_CANDIDATES))


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_ROOT = _root()
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
_RA = _module("replay_agent_rv", os.path.join(_ROOT, "kaggriculture_agent", "replay_agent.py"))
align_hands, stream_for = _RA.align_hands, _RA.stream_for


def _load_main():
    return _module("main_rv", os.path.join(_ROOT, "main.py"))


def _load_route():
    path = os.environ.get("RV_RECORD", "").strip()
    if not path:
        raise ValueError("RV_RECORD is required: path to a harvested episode record")
    seat = int(os.environ.get("RV_SEAT", "0"))
    if seat not in (0, 1):
        raise ValueError(f"RV_SEAT must be 0 or 1, got {seat!r}")
    with open(path) as fh:
        record = json.load(fh)
    stream = stream_for(record, seat)
    if not stream:
        raise ValueError(f"{path}: seat {seat} stream is empty")
    return stream


_CC = _load_main()
_CC._TRACE = _load_route()


def agent(obs, config=None):
    action = _CC.agent(obs, config)
    # The route assumes the hire count of its own episode. Replayed against a
    # different opponent the market resolves differently, so a HIRE can fail on
    # cash it had and we do not; the hand list has to match the hands we own.
    return align_hands(action, obs, int(obs.get("player", 0) or 0))
