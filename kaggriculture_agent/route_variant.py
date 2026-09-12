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

    RV_RECORD=data/episodes/104972731.json    # optional; omit to keep the baked route
    RV_SEAT=1                                 # whose stream in that record
    RV_SET="_SORT_KEY=gross,_RACE_WEIGHT=0.5"  # rebind any main.py market constant

Leaving RV_RECORD unset is the identity control: with no route swap and no
RV_SET, this file must pair to exactly +0 against `main.py` itself. Run it
before believing any sweep that travels through RV_SET, because a broken
rebind and a knob that does nothing both report "fired 0/40, mean +0".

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
    """The harvested route named by RV_RECORD, or None to keep main.py's own."""
    path = os.environ.get("RV_RECORD", "").strip()
    if not path:
        return None
    seat = int(os.environ.get("RV_SEAT", "0"))
    if seat not in (0, 1):
        raise ValueError(f"RV_SEAT must be 0 or 1, got {seat!r}")
    with open(path) as fh:
        record = json.load(fh)
    stream = stream_for(record, seat)
    if not stream:
        raise ValueError(f"{path}: seat {seat} stream is empty")
    return stream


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


def _split_assignments(spec):
    """Split on commas, except those inside a JSON value.

    A fragment starts a new assignment only when it looks like `_NAME=`; anything
    else is a continuation of the value being accumulated. Same rule as
    market_variant.py's MV_SET, kept identical so one sweep syntax covers both.
    """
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
    return parts


def _apply_overrides(module):
    """Rebind main.py's market constants from RV_SET, for sweeping the layer.

    The knobs the reference layer ships -- _SORT_KEY, _RACE_WEIGHT, _SELLS_FIRST,
    _PROMOTE, _SHED_PRESSURE and the rest -- were all swept once against closer_cleo,
    which README.md now records as the wrong opponent. Re-running them against the
    in-band panel needs no new controller, only a way to rebind the constants a
    forked worker will see.
    """
    spec = os.environ.get("RV_SET", "").strip()
    if not spec:
        return {}
    applied = {}
    for part in _split_assignments(spec):
        name, _, raw = part.partition("=")
        name = name.strip()
        if not name or not hasattr(module, name):
            raise ValueError(f"RV_SET: no such constant {name!r} in main.py")
        setattr(module, name, _coerce(getattr(module, name), raw.strip()))
        applied[name] = getattr(module, name)
    return applied


_CC = _load_main()
_ROUTE = _load_route()
if _ROUTE is not None:
    _CC._TRACE = _ROUTE

# main.py must read its field plan from `_TRACE` alone. A seat-conditioned resolver once
# shadowed this injection: `_TRACE0` stayed unpatched, so every seat-0 game silently replayed
# the baked route instead of RV_RECORD. The sweep still produced a clean-looking panel, which
# is the dangerous part -- it read as a control that agreed with the artifact. Fail loudly.
_shadow = [n for n in dir(_CC) if n.startswith("_TRACE") and n != "_TRACE"]
if _shadow:
    raise RuntimeError(
        "main.py exposes " + ", ".join(_shadow) + " beside _TRACE; this variant patches only "
        "_TRACE, so those seats would replay the baked route and the sweep would be a no-op"
    )
OVERRIDES = _apply_overrides(_CC)


def agent(obs, config=None):
    action = _CC.agent(obs, config)
    # The route assumes the hire count of its own episode. Replayed against a
    # different opponent the market resolves differently, so a HIRE can fail on
    # cash it had and we do not; the hand list has to match the hands we own.
    return align_hands(action, obs, int(obs.get("player", 0) or 0))
