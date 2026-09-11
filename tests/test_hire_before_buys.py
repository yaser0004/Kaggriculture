"""Labour must be funded before discretionary purchases when cash is short.

The engine resolves a turn's market queue in order and silently drops any order
the farm cannot afford, and it clears `farm["hands"]` at the end of every day --
so every agent re-hires each morning. The baked route opens 29 of its days with
`BUY_SEED` orders ahead of its `HIRE`s, which is free when cash is plentiful and
fatal when it is not: the seeds drain the money, the hires fail, and a farm with
no hands earns too little to buy its way back the next morning. One in thirty
in-band panel games died that way, banking ~0 against an opponent's 157,635.

These check the guard that reorders the queue, and that it stays out of the way
when there is enough money for both.
"""

import importlib.util
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CROPS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]


@pytest.fixture(scope="module")
def submission():
    spec = importlib.util.spec_from_file_location("submission_hire_guard",
                                                  os.path.join(ROOT, "main.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _obs(step, money, hands=0, player=0):
    farm = {"money": money, "tiles": [[None] * 10 for _ in range(10)], "farmer": [4, 4],
            "hands": [[1, 1]] * hands, "unlocked_quadrants": ["NW"], "hires_today": 0}
    return {
        "player": player, "step": step, "day": step // 24, "hour": step % 24,
        "farms": [dict(farm), dict(farm)],
        "private": {"shed": {}, "seeds": {}, "inventories": [{}]},
        "market": {"inventory": {k: 10000 for k in CROPS},
                   "prices": {k: 50 for k in CROPS}},
        "town": {"unlocked_shops": []},
    }


def _ops(action):
    return [o[0] for o in (action.get("market") or []) if isinstance(o, list) and o]


def _head(recorded):
    """The ops a route step queues ahead of its first HIRE."""
    ops = [o[0] for o in (recorded.get("market") or []) if isinstance(o, list) and o]
    return ops, (ops[:ops.index("HIRE")] if "HIRE" in ops else None)


def _starved_step(submission, seat):
    """A route step that queues a BUY ahead of a HIRE *and nothing to pay for it*.

    The absence of a leading SELL is part of the shape, not an incidental detail.
    `_fund_labour` credits a sell queued ahead of the hires on purpose -- that sell
    funds them -- so a morning that opens `SELL, BUY, HIRE` is solvent by the guard's
    own arithmetic and the guard is right to leave it alone. Selecting on the BUY
    alone picked such a morning for a route whose every buy is preceded by a sell,
    and asserted the guard should fire on a queue that was never in trouble.
    """
    for step, recorded in enumerate(submission._TRACE):
        ops, head = _head(recorded)
        if head is None:
            continue
        if any(o.startswith("BUY") for o in head) and "SELL" not in head:
            return step
    pytest.skip("this route never queues an unfunded BUY ahead of a HIRE")


def _funded_step(submission):
    """A step whose queue opens with a SELL, then a BUY, then the HIREs."""
    for step, recorded in enumerate(submission._TRACE):
        ops, head = _head(recorded)
        if head is None:
            continue
        if "SELL" in head and any(o.startswith("BUY") for o in head):
            return step
    pytest.skip("this route never funds a morning's buys with a leading sell")


@pytest.mark.parametrize("seat", (0, 1))
def test_hire_precedes_buys_when_cash_is_short(submission, seat):
    step = _starved_step(submission, seat)
    ops = _ops(submission.agent(_obs(step, money=1, player=seat)))
    assert "HIRE" in ops, "a handless farm must still try to hire"
    buys = [i for i, op in enumerate(ops) if op.startswith("BUY")]
    assert not buys or ops.index("HIRE") < min(buys), (
        f"step {step}: HIRE must resolve before any BUY when broke, got {ops}")


def test_sells_still_lead_the_queue(submission):
    """Sells fund the hires that follow them, so promoting labour must not
    displace them -- that is the tier-9 lesson and it still binds."""
    seat = 1
    for step, recorded in enumerate(submission._TRACE):
        ops_in = [o[0] for o in (recorded.get("market") or []) if isinstance(o, list) and o]
        if "SELL" in ops_in and "HIRE" in ops_in:
            ops = _ops(submission.agent(_obs(step, money=1, player=seat)))
            if "SELL" in ops and "HIRE" in ops:
                assert ops.index("SELL") < ops.index("HIRE"), (
                    f"step {step}: a SELL must still resolve before a HIRE, got {ops}")
            return
    pytest.skip("this route never queues a SELL and a HIRE on the same turn")


@pytest.mark.parametrize("seat", (0, 1))
def test_rich_farm_keeps_the_route_order(submission, seat):
    """The guard is for cash starvation only. With money to spare the queue must
    come back exactly as the route wrote it, or the fix is a behaviour change."""
    step = _starved_step(submission, seat)
    recorded = [list(o) for o in (submission._TRACE[step].get("market") or [])]
    got = submission.agent(_obs(step, money=100000, player=seat)).get("market") or []
    assert [list(o) for o in got] == recorded, (
        f"step {step}: a solvent farm must keep the route's own order")


def test_a_leading_sell_keeps_the_routes_order(submission):
    """The guard must not fire when a sell already funds the morning.

    This is the other half of `_fund_labour`'s contract and the half that cost games:
    treating every buy-before-hire morning as starvation perturbed healthy queues and
    lost two of them outright. A queue that opens with a SELL has to come back in the
    route's own order even with an empty purse.
    """
    step = _funded_step(submission)
    ops = _ops(submission.agent(_obs(step, money=1, player=0)))
    recorded = [o[0] for o in (submission._TRACE[step].get("market") or [])
                if isinstance(o, list) and o]
    assert ops == recorded, (
        f"step {step}: a sell-funded queue must keep the route's order, "
        f"got {ops} for {recorded}")


def test_fund_labour_promotes_hire_on_a_starved_queue(submission):
    """The guard itself, independent of whichever route is baked.

    The route-driven tests above skip whenever the baked field plan happens to fund
    every morning with a leading sell, which is exactly what the current one does. The
    protection still has to hold for the next route, so exercise `_fund_labour` on a
    queue built here rather than on one the tape happens to contain.
    """
    action = {"farmer": ["PASS"], "hands": [],
              "market": [["BUY_SEED", "WHEAT", 20], ["HIRE"], ["HIRE"]]}
    submission._fund_labour(action, _obs(step=100, money=1))
    ops = _ops(action)
    assert ops.index("HIRE") < ops.index("BUY_SEED"), (
        f"a broke farm must hire before it buys seed, got {ops}")


def test_fund_labour_leaves_a_solvent_queue_alone(submission):
    """Negative case: with money to spare the route's order must survive untouched."""
    market = [["BUY_SEED", "WHEAT", 20], ["HIRE"], ["HIRE"]]
    action = {"farmer": ["PASS"], "hands": [], "market": [list(o) for o in market]}
    submission._fund_labour(action, _obs(step=100, money=1_000_000))
    assert action["market"] == market, "a funded queue must keep the route's order"
