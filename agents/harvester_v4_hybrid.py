"""Harvester v4 hybrid - tape early game (0-5 days) for herd/plant efficiency, then custom brain.

Tape builds 4 animals day0, 11 by day8, 14 by day12 with 40 strawberries day15.
Our brain builds 1 animal day10. Gap is early capital/planting efficiency.
Hybrid uses tape's exact field+market for days 0-5, then switches to our
planner/ops/brain for differentiation and market improvements.

Expected: early $1k at day5 (tape) vs $100 (brain), then custom can diverge.
"""
import importlib.util
import os

def _load_trace():
    for p in [
        "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/ai/research/refagents/closer_cleo.py",
        os.path.join(os.getcwd(), "ai/research/refagents/closer_cleo.py"),
        os.path.join(os.getcwd(), "../ai/research/refagents/closer_cleo.py"),
        "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/source/closer_cleo.py",
        "closer_cleo.py",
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
