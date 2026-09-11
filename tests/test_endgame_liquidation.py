"""The season ends at step 719 and unsold shed inventory is worth nothing.

Two separate mechanisms protect that, and neither is exercised by the other tests:

  * `_terminal_liquidation` runs alongside the tape from step 680 on. It only ever
    *appends* to the queue the tape wrote -- the standing invariant from the `_RESERVE`
    experiment is that a tape SELL is never removed, only ever reduced -- and it appends
    at most up to the engine's ten-order cap.
  * `_terminal_action` takes over entirely from step 717, driving the last eight turns
    from the observation instead of the tape, because the tape's own rows 717-718 assume
    the shed contents of the episode it was recorded in. It walks every hand to the shed,
    DROPs what they carry, and prices the whole shed including those drops.

The negative cases matter as much as the positive ones: an append that duplicates an item
already queued sells inventory the farm does not have, and one that ignores the cap pushes
the tape's own orders off the end of the queue.
"""

import copy
import importlib.util
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CROPS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL",
         "FERTILIZER"]
SHED_TILE = (4, 4)          # _shed_access(10) -> (4,4), (5,4), (4,5), (5,5)


@pytest.fixture(scope="module")
def submission():
    spec = importlib.util.spec_from_file_location("submission_endgame",
                                                  os.path.join(ROOT, "main.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _obs(step, shed=None, hands=(), inventories=(), player=0, farmer=(0, 0)):
    """A barren 10x10 farm: no tile carries a yield, so nothing competes with the
    walk-to-shed-and-drop path the terminal controller is being asked about."""
    farm = {"money": 10_000, "tiles": [[{} for _ in range(10)] for _ in range(10)],
            "farmer": list(farmer), "hands": [list(h) for h in hands],
            "unlocked_quadrants": ["NW", "NE", "SW", "SE"], "hires_today": 0}
    return {
        "player": player, "step": step, "day": step // 24, "hour": step % 24,
        "farms": [copy.deepcopy(farm), copy.deepcopy(farm)],
        "private": {"shed": dict(shed or {}), "seeds": {},
                    "inventories": [dict(i) for i in inventories] or [{}]},
        "market": {"inventory": {k: 10_000 for k in CROPS},
                   "prices": {k: 50 for k in CROPS}},
        "town": {"unlocked_shops": []},
    }


def _sells(action):
    return {order[1]: order[2] for order in (action.get("market") or [])
            if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL"}


def test_step_717_sells_the_whole_shed(submission):
    shed = {"WHEAT": 31, "MILK": 7, "MELON": 4}
    action = submission._terminal_action(_obs(717, shed=shed))
    assert _sells(action) == shed, "step 717 must queue every shed item at its full quantity"


def test_hand_on_a_shed_tile_drops_and_its_goods_reach_the_queue(submission):
    """The drop and the sell resolve on the same turn, so the quantity offered has to
    include what is still in the hand's inventory at the moment the queue is written."""
    obs = _obs(718, shed={"MELON": 2}, hands=[SHED_TILE],
               inventories=[{}, {"MELON": 5}])
    action = submission._terminal_action(obs)
    assert action["hands"][0] == ["DROP"], "a loaded hand standing on the shed must DROP"
    assert _sells(action).get("MELON") == 7, "the dropped goods must be in the sell queue"


def test_a_hand_away_from_the_shed_walks_toward_it(submission):
    obs = _obs(718, shed={}, hands=[(0, 0)], inventories=[{}, {"WOOL": 3}])
    step = submission._terminal_action(obs)["hands"][0]
    assert step[0] in ("EAST", "SOUTH"), (
        f"a loaded hand at (0,0) must head for the shed at {SHED_TILE}, got {step}")


def test_step_690_keeps_the_tapes_queue_and_appends_liquidation(submission):
    tape = {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", 12], ["HIRE"]]}
    action = copy.deepcopy(tape)
    submission._terminal_liquidation(action, _obs(690, shed={"WHEAT": 3, "WOOL": 6}), 690)
    assert action["market"][:2] == tape["market"], "the tape's own orders must survive intact"
    assert _sells(action) == {"WHEAT": 12, "WOOL": 6}, (
        "WHEAT is already queued so it is left alone; WOOL is appended in full")


def test_liquidation_is_inert_before_the_window(submission):
    action = {"farmer": ["PASS"], "hands": [], "market": [["HIRE"]]}
    submission._terminal_liquidation(action, _obs(679, shed={"WOOL": 6}), 679)
    assert action["market"] == [["HIRE"]], "liquidation must not fire before step 680"


def test_liquidation_never_exceeds_the_ten_order_cap(submission):
    """The engine reads ten orders. Appending past that would silently drop the tape's
    own trailing orders, which is a removal by another name."""
    tape = [["HIRE"]] * 9
    action = {"farmer": ["PASS"], "hands": [], "market": copy.deepcopy(tape)}
    shed = {item: 5 for item in CROPS}
    submission._terminal_liquidation(action, _obs(700, shed=shed), 700)
    assert len(action["market"]) == 10, f"queue grew to {len(action['market'])}"
    assert action["market"][:9] == tape, "the tape's orders must not be displaced"
