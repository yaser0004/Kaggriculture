"""Robustness and latency tests for the submission agent."""

import time

import pytest


def _obs(**kw):
    base = {
        "player": 0,
        "day": 0,
        "hour": 0,
        "step": 0,
        "farms": [
            {"money": 3000, "tiles": [[None] * 10 for _ in range(10)], "farmer": [4, 4], "hands": [], "unlocked_quadrants": ["NW"], "hires_today": 0},
            {"money": 3000, "tiles": [["LOCKED"] * 10 for _ in range(10)], "farmer": [4, 4], "hands": [], "unlocked_quadrants": ["NW"], "hires_today": 0},
        ],
        "private": {"shed": {}, "seeds": {}, "inventories": [{}]},
        "market": {
            "inventory": {k: 10000 for k in ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]},
            "prices": {k: 50 for k in ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]},
        },
        "town": {"unlocked_shops": []},
    }
    base.update(kw)
    return base


def test_agent_handles_empty_obs():
    from kaggriculture_agent.brain import agent

    a = agent({})
    assert "farmer" in a and "hands" in a and "market" in a


def test_agent_handles_missing_keys():
    from kaggriculture_agent.brain import agent

    a = agent({"player": 0})
    assert a["farmer"] == ["PASS"]


def test_agent_never_throws():
    from kaggriculture_agent.brain import agent

    for bad in [{}, {"player": 0}, {"player": 99}, {"day": 29, "hour": 23, "player": 0}]:
        agent(bad)  # must not raise


def test_latency_p99_under_budget():
    from kaggriculture_agent.brain import agent

    obs = _obs(day=15, hour=12, step=372)
    # warm up
    for _ in range(5):
        agent(obs)
    times = []
    for _ in range(80):
        t0 = time.perf_counter()
        agent(obs)
        times.append((time.perf_counter() - t0) * 1000)
    times.sort()
    p99 = times[int(len(times) * 0.99)]
    assert p99 < 80, f"p99 {p99:.1f}ms exceeds 80ms budget"


def test_self_play_no_error():
    from kaggle_environments import make

    env = make("kaggriculture", configuration={"episodeSteps": 120}, debug=False)
    from kaggriculture_agent.brain import agent

    env.run([agent, agent])
    assert all(s.status == "DONE" for s in env.steps[-1])


def test_valid_action_shape():
    from kaggriculture_agent.brain import agent

    obs = _obs()
    a = agent(obs)
    assert isinstance(a["farmer"], list) and a["farmer"]
    assert isinstance(a["hands"], list)
    assert isinstance(a["market"], list)
    assert len(a["market"]) <= 10
