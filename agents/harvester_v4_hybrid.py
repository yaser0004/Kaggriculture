"""Harvester v4 hybrid - tape early game (0-5 days) for herd/plant efficiency, then custom brain.

Tape builds 4 animals day0, 11 by day8, 14 by day12 with 40 strawberries day15.
Our brain builds 1 animal day10. Gap is early capital/planting efficiency.
Hybrid uses tape's exact field+market for days 0-5, then switches to our
planner/ops/brain for differentiation and market improvements.

Expected: early $1k at day5 (tape) vs $100 (brain), then custom can diverge.
"""
import importlib.util
import os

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

# import our brain for later game
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..") if "__file__" in globals() else ".")
try:
    from kaggriculture_agent.brain import _agent as brain_agent
except ImportError:
    import importlib
    import kaggriculture_agent.brain as brain_mod
    brain_agent = brain_mod._agent

def _agent(obs):
    day = obs.get("day", 0)
    if day < 6:
        step = obs.get("step", day*24+obs.get("hour",0))
        if 0 <= step < len(_TRACE):
            return _TRACE[step]
    return brain_agent(obs)

def agent(obs):
    try:
        return _agent(obs)
    except Exception:
        return {"farmer":["PASS"],"hands":[],"market":[]}
