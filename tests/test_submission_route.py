"""The submission's baked field plan is well formed and drives a legal action.

`main.py` carries its route as a compressed blob, so a bad bake is invisible
until an episode runs. These checks are the cheap version of that: the blob
decodes to the 719 actions a replay actually contains, and the agent answers
every step of a season -- including the terminal window and past the end of the
route -- with a shape the engine accepts.
"""

import importlib.util
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CROPS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]


@pytest.fixture(scope="module")
def submission():
    spec = importlib.util.spec_from_file_location("submission_under_test",
                                                  os.path.join(ROOT, "main.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _obs(step, player=0):
    farm = {"money": 3000, "tiles": [[None] * 10 for _ in range(10)], "farmer": [4, 4],
            "hands": [], "unlocked_quadrants": ["NW"], "hires_today": 0}
    return {
        "player": player, "step": step, "day": step // 24, "hour": step % 24,
        "farms": [dict(farm), dict(farm)],
        "private": {"shed": {}, "seeds": {}, "inventories": [{}]},
        "market": {"inventory": {k: 10000 for k in CROPS},
                   "prices": {k: 50 for k in CROPS}},
        "town": {"unlocked_shops": []},
    }


def test_trace_is_a_full_replay(submission):
    trace = submission._TRACE
    # A 720-row replay pairs each action with the observation it produced, so the
    # first row is a placeholder and 719 real actions remain.
    assert isinstance(trace, list) and len(trace) == 719
    for action in trace:
        assert set(action) == {"farmer", "hands", "market"}
        assert isinstance(action["farmer"], list) and action["farmer"]
        assert isinstance(action["hands"], list)
        assert isinstance(action["market"], list)


def test_action_shape_across_the_season(submission):
    for step in (0, 1, 87, 360, 716, 717, 718, 719, 800):
        action = submission.agent(_obs(step))
        assert set(action) == {"farmer", "hands", "market"}
        assert isinstance(action["farmer"], list) and action["farmer"]
        assert len(action["market"]) <= 10, f"step {step} exceeds the ten market slots"


def test_survives_a_degenerate_observation(submission):
    for obs in ({}, {"player": 0}, {"step": 5}):
        action = submission.agent(obs)
        assert isinstance(action, dict) and "farmer" in action


def test_both_seats_are_served(submission):
    for player in (0, 1):
        obs = _obs(120, player=player)
        assert submission.agent(obs)["farmer"]
