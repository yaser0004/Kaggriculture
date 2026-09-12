"""`main._remaining_drain` must agree with the engine's own consumption loop.

The function it replaced ticked the town center every 12 steps with multipliers
rising to 4x, and deduplicated the shop list. The engine ticks the center every
24 steps at a flat rate and treats a repeated shop as real extra demand, so the
old model overstated drain by roughly 4.7x over a season -- always in the
direction that makes an oversupplied product look absorbable.

The shop side is checked at the instance cap, where nothing further unlocks and
the model has no expectation term left. That is the only part of the function
that is exact; the unlock forecast is a model by construction and is checked
only for the properties it must hold (monotone, bounded by the cap).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import main
from kaggle_environments.envs.kaggriculture import kaggriculture as eng


def _engine_drain(item, step, shops):
    """The engine's `_town_consume` cadence, replayed for one item."""
    total = 0
    for s in range(step, 720):
        if s % 4 == 0:
            for name in shops:
                products = eng.SHOPS[name]
                if item in products:
                    total += 2 if len(products) == 1 else 1
        if s % 24 == 0 and item in eng.TOWN_CENTER_PRODUCTS:
            total += 1
    return total


def test_matches_engine_at_the_instance_cap():
    full = ["YARN_STORE", "BAKERY", "BAKERY", "PET_CAFE",
            "FARMERS_MARKET", "PIZZA_SHOP", "SMOOTHIE_SHOP", "BAKERY"]
    assert len(full) == eng.MAX_SHOP_INSTANCES
    for item in eng.TOWN_CENTER_PRODUCTS:
        for step in (0, 137, 400, 719):
            assert main._remaining_drain(item, step, full) == _engine_drain(item, step, full)


def test_duplicate_shops_are_not_deduplicated():
    # Same instance count, so the unlock forecast is identical and only the
    # standing shops differ. A model that deduplicated would score these equal.
    doubled = main._remaining_drain("WOOL", 0, ["YARN_STORE", "YARN_STORE"])
    single = main._remaining_drain("WOOL", 0, ["YARN_STORE", "BAKERY"])
    assert doubled - single == _engine_drain("WOOL", 0, ["YARN_STORE"]) - _engine_drain("WOOL", 0, [])


def test_fertilizer_is_never_consumed():
    assert main._remaining_drain("FERTILIZER", 0, ["BAKERY"] * 8) == 0.0


def test_unlock_forecast_is_monotone_and_capped():
    empty = [main._remaining_drain("WHEAT", s, []) for s in range(0, 720, 24)]
    assert empty == sorted(empty, reverse=True)
    capped = ["FARMERS_MARKET"] * eng.MAX_SHOP_INSTANCES
    # Nothing more can unlock, so the forecast must add nothing on top.
    assert main._remaining_drain("WHEAT", 0, capped) == _engine_drain("WHEAT", 0, capped)
