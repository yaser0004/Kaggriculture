# 2026-09-12 -- is a route router worth building?

## Why the question

`README.md` "What the live meta actually runs" decodes a published top-of-ladder artifact that
embeds **six complete routes and switches between them on which town shop unlocked and when**.
We ship one route in both seats. That is the clearest structural gap left after the market
layer returned +56, Track C measured 229k behind and additive route mutation showed no
gradient -- so the router looked like the next move.

## The switching signal is real

Shop draws are seeded and public (`obs.town.unlocked_shops`). Over 24 seeds the first shop to
unlock was spread across all eight kinds -- BAKERY 6, PIZZA_SHOP 4, BRUNCH_SPOT 4,
SMOOTHIE_SHOP 3, ICE_CREAM_SHOP 2, YARN_STORE 2, FARMERS_MARKET 2, PET_CAFE 1, with 8 distinct
prefixes. A router keyed on it would fire on nearly every game.

## But there is nothing to switch to

The four screened finalists, each played through `route_variant.py` against `main.py`, 40
paired seeds, both seats, same seed set:

| route | paired margin vs `main.py` |
|---|---:|
| `107046935` (the baked route) | fired 0/40, **+0** -- another identity control, and it passed |
| `107109643` | -4,977 [-5,358, -4,595] |
| `107112419` | -19,235 [-22,531, -15,938] |
| `107065542` | -97,030 [-105,220, -88,840] |

Per-seed argmax: `107046935` on 37 of 40 seeds, `107112419` on 3. Only **3 of 120 route-seeds**
have any alternative beating the shipped route, all on `107112419` (+5,402 / +2,898 / +1,158),
all plausibly seeds where two near-copies nearly tie.

**Oracle -- best route per seed, with perfect foresight: +236.** A real router captures a
fraction of an oracle, and a fraction of +236 is smaller than the `_RACE_WEIGHT` crumb.

## Why, and what would change it

A router's value is bounded by route **diversity x individual strength**, and we have one
strong route plus three weaker near-copies: the README already records that `107046935` and
`107112419` agree on 705 of 720 actions, `107065542` on 670. The funnel selected on average
panel score, which is exactly the objective that returns near-copies of one line.

So the router is not dead as a design -- it is dead at the current route inventory. The gate is
whether the 178 newly harvested games from band `56159091` (our strongest opposition yet, 2002.7)
yield routes that are both **distinct** and **individually strong**. Ask it in that order:

1. Pairwise action agreement against `107046935` and each other, *before* any strength screen.
   A candidate agreeing on ~700 of 720 actions cannot contribute to a router however it scores.
2. Strength on the live paired harness, not the panel: `route_variant.py --pool main.py`,
   ~3.5 min per candidate at 40 seeds.
3. Recompute the oracle. If the best distinct additions still cap it in the low hundreds, the
   router is dead for this competition and should be recorded as such, not built.

**Sweep candidates with `RV_SET=_RACE_WEIGHT=0.0`.** `_SUPPLY` is calibrated to `main.py`'s
route, so a swapped route runs against a supply model built for a different plan. It changed
nothing at -97k, but it will matter when ranking candidates separated by hundreds of coins.
Zeroing the weight removes the miscalibrated term from the comparison; regenerating `_SUPPLY`
per candidate with `measure_supply.py` is the more correct and more expensive alternative.

## Uncommitted

`tools/run_league.py` gained per-seed `margins` in its `--json-out` summary -- the oracle needs
individual pairings, not the aggregate. On disk, not committed. The four per-route JSON dumps
are alongside this file.
