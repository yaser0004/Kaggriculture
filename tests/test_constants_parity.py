"""Parity tests: our constants and market model must equal the engine's."""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from kaggriculture_agent import constants as C


def _load_engine():
    try:
        from kaggle_environments.envs.kaggressive import kaggriculture  # noqa: F401
    except ImportError:
        pass
    from kaggle_environments.envs.kaggriculture import kaggriculture as eng

    return eng


def test_crops_match():
    eng = _load_engine()
    assert set(eng.CROPS) == set(C.CROPS)
    for crop, cd in eng.CROPS.items():
        ours = C.CROPS[crop]
        for k, v in cd.items():
            assert ours[k] == v, f"{crop}.{k}: engine={v} ours={ours[k]}"


def test_animals_match():
    eng = _load_engine()
    for animal, ad in eng.ANIMALS.items():
        ours = C.ANIMALS[animal]
        for k, v in ad.items():
            assert ours[k] == v, f"{animal}.{k}: engine={v} ours={ours[k]}"


def test_market_params_match():
    eng = _load_engine()
    for item, p in eng.MARKET_PARAMS.items():
        base, T, bf, bt, af, at = (
            p["base"], p["T"], p["below_func"], p["below_target"],
            p["above_func"], p["above_target"],
        )
        ours = C.MARKET_PARAMS[item]
        assert ours == (base, T, bf, bt, af, at), f"{item}: {ours} vs {(base, T, bf, bt, af, at)}"


def test_market_price_matches_engine_everywhere():
    eng = _load_engine()
    rng_vals = list(range(0, 50000, 97)) + [9999, 10000, 10001, 10499, 10500, 10600, 11000, 13000, 20000, 49999]
    for item in C.PRODUCTS:
        for inv in rng_vals:
            theirs = eng.market_price(item, inv)
            ours = C.market_price(item, inv)
            assert ours == theirs, f"{item}@{inv}: engine={theirs} ours={ours}"


def test_hire_costs_match():
    eng = _load_engine()
    for n in range(20):
        assert C.hire_cost(n) == eng._hire_cost(n)


def test_shops_match():
    eng = _load_engine()
    for shop, products in eng.SHOPS.items():
        assert tuple(products) == C.SHOPS[shop], shop


def test_shape_functions():
    # spot-check hinge against the engine's implementation
    eng = _load_engine()
    for x in (0, 50, 200, 400, 401, 800):
        for T in (100, 332, 450):
            a = eng._shape("hinge", x, T)
            b = C.shape("hinge", x, T)
            assert math.isclose(a, b, rel_tol=1e-9), (x, T, a, b)
