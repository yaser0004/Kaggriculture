# 2026-09-12 -- staged-dancing-pudding, Tracks A/B/C

Harness throughout: `tools/run_league.py --a <candidate> --pool main.py`, live paired
self-play, both seats of every seed, margin over firing seeds only.

## Track A -- the harness already existed

`run_league.py --a main.py --pool main.py` reports exact ties. No seat filter needed:
`--a` is dealt both seats and `paired_margins` requires both.

`route_variant.py` now treats `RV_RECORD` as optional, which creates the missing identity
control: no route swap, no `RV_SET`, must pair to exactly +0.

| control | result |
|---|---|
| `route_variant.py` (no RV_RECORD) vs `main.py`, 40 seeds | fired 0/40, mean +0, banks identical |
| modified `main.py` vs `HEAD:main.py`, 40 seeds | fired 0/40, mean +0, banks identical |

The second proves the calibration fixes below are inert for the shipped configuration.

## Track C -- dead on day 1

`policy_variant.py` (stock `rancher_rita` POLICY) vs `main.py`, 12 seeds:
**-229,190 [-246,917, -211,464]**, 0-24, bank 15,478 vs 130,073.

Four tuning directions, 6 seeds each -- every one *worse*, three of them near-total collapse:

| POLICY override | our bank | paired |
|---|---:|---:|
| stock | 15,478 | -229,190 |
| `land=12, hands=16` | 27 | -285,943 |
| `harvest_asap, max_sell_orders=10, max_orders=20` | 13,004 | -252,905 |
| `fertilize_crops, fert_stock=20, collect_fertilizer` | 824 | -335,969 |
| `land=12, hands=16, strawberry/wheat, harvest_asap` | 0 | -311,805 |

The ladder scheduler sits on a narrow ridge: every direction that scales it starves the farm.
Closing 229k by coordinate descent over POLICY is not a 16-day proposition. **Gate fired.**

## Track B -- two calibration bugs fixed, one knob worth +56

Both bugs sat inside the dormant code and both pushed the same way -- making an oversupplied
product look absorbable.

1. `_remaining_drain` ticked the town center every 12 steps at 1x/2x/4x by day. The engine
   ticks it every 24 steps, flat (`townCenterSellInterval` 24). It also deduplicated
   `unlocked_shops`, which the engine draws *with replacement*. Season error ~4.7x.
2. `_SUPPLY` was calibrated on c27 self-play under a field plan replaced twice since.
   Measured volume under the shipped route: WHEAT 847 -> 305, FERTILIZER 213 -> 351,
   CARROT 0 -> 84, EGG 0 -> 78. Two products the layer could not see at all.

### `_RESERVE` is dead -- and it is the takeover that kills it

`_RESERVE` does not add sells; `_market_agent` *strips* the route's own SELL orders for any
item in it. Every single-item takeover loses, and frac 0.0 and 0.5 give near-identical
results, so the reserve price is not what is failing -- the controller's schedule is simply
worse than the route's. 12 seeds each:

| item | frac 0.5 | frac 0.0 |
|---|---:|---:|
| CARROT | -162 | -162 |
| EGG | -175 | -175 |
| MELON | -2,995 | -2,988 |
| STRAWBERRY | -4,155 | -2,864 |
| FERTILIZER | -14,238 | -14,238 |
| MILK | -15,368 | -14,654 |
| WOOL | -117,510 | -118,075 |
| WHEAT | -231,873 | -231,873 |

### Live knobs, 12 seeds

| config | paired | note |
|---|---:|---|
| `_RACE_WEIGHT=1.0` | +61 [+9, +114] | the only positive |
| `_PROMOTE_AFTER={"WHEAT":240}` | fired 0/12 | `_PROMOTE_IF_OPP_MONEY` is tested first |
| `_PROMOTE=[]` | fired 0/12 | empty means all, as documented |
| `_PROMOTE_IF_OPP_MONEY={}` | -462 | the "trap" is load-bearing; leave it |
| `_SORT_KEY=gross` | -388 | old cleo verdict reproduces, smaller |
| `_SORT_KEY=unit` | -1,103 | same |
| `_SORT_SELLS=False` | -2,806 | |
| `_SELLS_FIRST=True` | -13,996 | same |

### `_RACE_WEIGHT` curve, 40 seeds, band 9000

0.75 +22 [-10,+54] | 1.0 +40 [+7,+73] | 1.25 +50 [+10,+90] | **1.5 +61 [+15,+106]** |
2.0 +11 | 3.0 +19 | 5.0 -54

Out of sample: band 12000, 40 seeds gave +36 [-10, +81] (underpowered). Band 20000,
**120 seeds: +56 [+40, +72], 77.9% [72.3, 82.7], fired 120/120, sign p=0.000.**

Clears the acceptance bar out of sample. It is also 0.06% of a 92k bank, against a game
whose median elite margin is 2,496 coins. Free, real, and far too small to move rating.

## Track D -- additive-only, and it has no gradient

`_RESERVE`'s -231,873 rules out reschedule mutations. The route leaves 6,201 of 7,190 market
slots free and issues no market order at all on 300 of 719 steps, so additive mutations have
room. `kaggriculture_agent/flush_variant.py` measures their ceiling -- sell everything the
shed holds, every step:

| flushed | paired margin |
|---|---:|
| everything | -292,346 (bank 13,098 vs 159,271) |
| all but WHEAT, FERTILIZER | -1,475 [-1,901, -1,048] |
| MILK, WOOL | -735 |
| STRAWBERRY, MELON | -781 |
| CARROT, TOMATO, EGG | +27 [-0, +54], p=0.359 |

Wheat and fertilizer are feed and inputs; flushing them starves the farm. Excluding them the
best additive flush is indistinguishable from zero. Nothing to hill-climb.

## Shipped

`_RACE_WEIGHT = 1.5` in `main.py`. Controls re-run after the change: `main.py` vs
`HEAD:main.py`, band 20000, 120 seeds -> +56 [+40, +72], 77.9% [72.3, 82.7], sign p=0.000 --
the variant measurement reproduces through the file the engine actually loads. Tarball
rebuilt; isolation check passes (both seats DONE, exact tie 105,675, first action non-PASS).
Timing: 0.06 ms mean, 0.39 ms worst call against a 1 s budget. 33 passed, 4 skipped.

## Where this leaves the phase

Every layer on top of the route is worth tens of coins; the route is the agent. Track B
returned +56 (0.06% of bank), C is dead, D has no gradient under the only safe operator.
The +1,011 rating gap is not in the market layer, and the remaining lever the evidence points
at is a better route -- submission 56159091's 126 ranked games are an unread, stronger
protected band.
