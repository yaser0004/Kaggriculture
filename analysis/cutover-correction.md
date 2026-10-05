# The engine cutover is 2026-08-07, not ~2026-08-15

Measured 2026-09-10. This corrects a constant that has been gating every corpus query in the
project and was throwing away the strongest material in the dataset.

## What the marker actually is

`configuration.townCenterSellInterval` flips **12 -> 24**. Everything else in the
configuration block is identical across the boundary (`boardSize` 10, `episodeSteps` 720,
`farmHandCostMult` 1, `maxMarketOrdersPerTurn` 10, `shedCapacity` 100, `startingMoney` 3000,
`townShopSellInterval` 4, `townShopUnlockInterval` 3, `turnsPerDay` 24,
`weedSpawnChance` 0.005), so a config diff alone looks like nothing changed. It is the one
field that matters.

## The probe

One top-rated episode per day, both recorded action streams replayed through today's engine at
the episode's own seed (`tools/verify_replay.py`'s check), banks compared to what Kaggle
recorded:

| day | episode | rating | `townCenterSellInterval` | replay through today's engine |
|---|---|---:|---:|---|
| 2026-08-05 | 90273999 | 2984 | 12 | DRIFT -41,672 / -42,021 |
| 2026-08-06 | 90298534 | 2996 | 12 | DRIFT -89,233 / -82,096 |
| 2026-08-07 | 90808946 | 3084 | 24 | **EXACT** |
| 2026-08-08 | 90919357 | 3139 | 24 | **EXACT** |
| 2026-08-09 | 91164788 | 3029 | 24 | **EXACT** |
| 2026-08-10 | 91500851 | 2850 | 24 | **EXACT** |
| 2026-08-11 | 92086206 | 3009 | 24 | **EXACT** |
| 2026-08-12 | 92165014 | 3059 | 24 | **EXACT** |
| 2026-08-13 | 92535253 | 3040 | 24 | **EXACT** |
| 2026-08-14 | 92905367 | 2923 | 24 | drift +240 / +0 |
| 2026-08-15 | 93184719 | 2953 | 24 | **EXACT** |
| 2026-08-16 | 93459905 | 2783 | 24 | **EXACT** |
| 2026-08-17 | 93800751 | 2942 | 24 | **EXACT** |
| 2026-09-03 | 105004889 | 2754 | 24 | **EXACT** |

11 of 13 post-boundary probes reproduce to the coin. 92905367 drifts +240 on seat 0 only and
is worth a second look before that episode is used, but it does not move the boundary.

## What it cost

The `>= 2026-08-15` filter excluded 08-07 .. 08-14, which is where the strongest play in the
dataset sits. Pool of seat-games with a live opponent, by the rating the submission carried
*into* the game:

| pre-game rating | seat-games | distinct teams |
|---|---:|---:|
| >= 2600 | 8,405 | 929 |
| >= 2700 | 4,750 | 623 |
| >= 2800 | 2,064 | 370 |
| >= 2900 | 708 | 155 |
| >= 3000 | 89 | 32 |

Against the old filter joined to the shards actually on disk, which yielded 27 seat-games at
>= 2700 and 3 at >= 2800. The top of the leaderboard today is SpaTaro at 2,960.5; the pool now
reaches 3,131.

## Two related corrections

**`main.py:_remaining_drain` models the town centre at `step % 12`.** That is not merely
wrong, it is the *pre-cutover* engine. It is a fossil of the old config, dead today because
both callers are disabled. Do not wake it without rewriting it to interval 24, one unit each,
and to the engine's draw-with-replacement shop instancing.

**`rating_0` / `rating_1` in `episodes.csv` are post-episode.** Across 655 consecutive games
of one submission the rating in a row moved with that same row's result 655 times and against
it 0. Ranking seat-games by that field selects games the player won, and in a shared market a
win means the opponent did badly -- the same outcome-coupling that killed the "+27.3pp on
strong opponents" claim. The selector must be the rating the submission carried *into* the
game, i.e. its rating after its previous episode. `ai/analysis/pick_backbones_v2.py` does this;
`pick_backbones.py` does not and is superseded.
