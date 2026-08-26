"""Market economics: exact price math, sale planning, drain forecasting."""

from .constants import MARKET_I0, MARKET_PARAMS, SHOPS, TOWN_CENTER_PRODUCTS, market_price


def sale_revenue(item, inventory, units):
    """Exact revenue for selling `units` of item starting from `inventory`.

    Engine quotes each unit at pre-sell inventory: unit i is priced at
    market_price(item, inventory + i). Sales at the $1 floor don't add supply,
    but quoting as if they do is conservative and simpler; the difference is
    zero whenever price > floor, which is the regime worth modeling.
    """
    if units <= 0:
        return 0
    total = 0
    inv = inventory
    for _ in range(units):
        p = market_price(item, inv)
        total += p
        inv += 1
        if p <= 1:
            pass  # floor sales: engine would not add inventory; keep quote anyway
    return total


def units_until_floor(item, inventory):
    """How many units can be sold before the price hits the $1 floor."""
    lo, hi = 0, 1_000_000
    if market_price(item, inventory) <= 1:
        return 0
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if market_price(item, inventory + mid) > 1:
            lo = mid
        else:
            hi = mid - 1
    return lo


def town_drain_per_day(item, unlocked_shops):
    """Units/day the town removes from `item`'s market inventory.

    Shop instances tick every 4 turns => 6 ticks/day; the town centre ticks
    every 24 turns => once/day.
    """
    drain = shop_demand_per_tick(item, unlocked_shops) * 6
    if item in TOWN_CENTER_PRODUCTS:
        drain += 1
    return drain


def shop_demand_per_tick(item, unlocked_shops):
    """Units removed per 4-turn tick (shops) plus per-day center share."""
    n = 0
    for shop in unlocked_shops or []:
        products = SHOPS.get(shop)
        if products and item in products:
            n += 2 if len(products) == 1 else 1
    return n


def breakeven_inventory(item, price):
    """Inventory level at which market_price(item, inv) falls to `price`.

    Binary search over [0, 60k]; prices are monotone non-increasing in inventory.
    """
    if market_price(item, MARKET_I0) <= price:
        # scarcity side may exceed base; search downward first
        lo, hi = 0, MARKET_I0
        while lo < hi:
            mid = (lo + hi) // 2
            if market_price(item, mid) >= price:
                hi = mid
            else:
                lo = mid + 1
        if market_price(item, lo) >= price:
            return lo
        return MARKET_I0
    lo, hi = MARKET_I0, 80_000
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if market_price(item, mid) >= price:
            lo = mid
        else:
            hi = mid - 1
    return lo


def max_units_for_revenue_cap(item, inventory, revenue_cap):
    """Largest n whose cumulative sale revenue stays under revenue_cap."""
    n = 0
    total = 0
    inv = inventory
    while n < 5000:
        p = market_price(item, inv)
        if p <= 1 or total + p > revenue_cap:
            break
        total += p
        inv += 1
        n += 1
    return n


def params_for(item):
    return MARKET_PARAMS[item]
