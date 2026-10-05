# Why elite backbones do not transfer, and what the panel is actually measuring

Measured 2026-09-10, on 60 candidate routes chosen by pre-game rating >= 2900 from the
post-cutover corpus (`pick_backbones_v2.py`), fetched by episode id and panelled under
`main.py`'s market layer via `route_variant.py`.

## The instrument is sound

`route_variant.py` given `main.py`'s *own* route (105183038 seat 1) scores 65W-5L, 92.9%,
margin +22,586 on the high-band panel -- identical to the `main.py` baseline for that seat
(65/70, +22,586). The tool reproduces the artifact exactly, so a candidate's collapse is a
property of that candidate's tape, not of the harness. The own-band `+0` delta control also
passes on the refreshed band: `delta +0 [+0, +0]`, sign p=1.000, across all 64 games.

## The high-band panel is a volume contest, not a strength ranking

`--as-seat` scores a candidate against a frozen elite opponent. The opponent's actions are
byte-identical across runs -- same tape, same seed, same board -- so any change in *their*
bank is caused entirely by what we do. It changes a lot:

| candidate | frozen opp banks vs main.py | vs candidate | delta opp | pie (base -> cand) |
|---|---:|---:|---:|---|
| 90919357 s0 | 77,058 | 93,469 | +16,411 | 177,633 -> 177,466 |
| 90962661 s1 | 77,271 | 93,901 | +16,630 | 177,186 -> 179,929 |
| 91169131 s1 | 77,990 | 94,865 | +16,875 | 178,613 -> 181,172 |
| 91488096 s1 | 77,530 | 93,367 | +15,838 | 177,382 -> 178,121 |

Total extraction is near-constant at ~177.5k while the split moves by ~16k. `main.py` is not
out-producing these lines by 60 points of win rate; it is taking a larger share of a fixed pie
by moving more volume through the shared curves. **Do not quote "main.py beats elite
opposition 90%" as a strength claim.** Against a live opponent that suppression is bounded --
they would re-time their sells; against a tape it is free.

The live band does not behave this way: over the 64 games of submission 56119603 the pie runs
68,076 to 273,658 (sd 45,226), our share is 56.8% in wins and 47.9% in losses, and **28 of 64
games are decided by under 5,000 coins**. Small, consistent share gains are what convert there.

## Why the elite tapes lose: less volume, into saturating curves

Static profile of the 719-turn tapes, no simulation:

| tape | sell units | sell orders | farmer acts | what it sells |
|---|---:|---:|---:|---|
| **SHIPPED (105183038 s1)** | **1,780** | 237 | 653 | FERT 377, WHEAT 365, STRAW 354, MILK 333, WOOL 262 |
| 90919357 s0 (pre 3131) | 1,532 | 175 | 548 | -- |
| 91488096 s1 (pre 3120) | 1,318 | 166 | 548 | -- |
| 90895757 s1 | 1,299 | 163 | 544 | -- |
| 91112075 s1 | 5,628 | 596 | -- | STRAW 1,535, MILK 1,116, MELON 1,014, WOOL 928 |
| 91806432 s0 | 5,041 | 183 | -- | WHEAT 2,228, MILK 1,175, WOOL 1,096 |

Median candidate volume is 1,343 against our 1,780 -- the rating-selected pool sells 15-27%
less than what we ship. The two high-volume outliers are not free money either: saturation
distance from neutral inventory is STRAWBERRY 62, WOOL 59, MILK 76, MELON 158, while WHEAT and
EGG exceed 5,000. 91112075 pushing 1,535 STRAWBERRY sells ~1,473 of them at the floor, and it
banked 87,875 and lost its own game. Our tape's mix is the one that respects the curve
capacities, and its 336 bought WHEAT against 365 sold WHEAT is arbitrage in the one commodity
that does not saturate.

## The finding that matters: the elite band runs one policy, and a tape is not that policy

Across the rating-selected candidates the action *counts* are near-identical -- 548 farmer
actions, 5,095 hand actions, HIRE 263, BUY_PRODUCT 165, F:CARE 76 -- while `stream_h400`
puts them in 43 distinct families. Same structure, different tiles: one policy sampled on
many boards, not many policies.

That resolves the apparent paradox of a 3,131-rated tape losing to our ~2438-family tape.
Their rating is earned by a **reactive** policy; the replay keeps one sample of its behaviour
and throws away the adaptation that earned the rating. Our route is not better -- it was
*selected for replay performance* on this panel, and theirs was not.

## The screen's verdict: 0 of 60

Every one of the 60 rating-selected candidates was scored on the refreshed own band
(submission 56119603), seat-matched, against `main.py` on the identical subset.

* **0 of 60 beat their seat's baseline** (54.3% seat 0, 51.7% seat 1).
* **0 of 60 have `to_win > to_loss`** on the paired games.
* Best candidate: 93511698 s1 at 27.6%, margin -5,393, 2 conversions to win against 9 to loss.
* Worst: 91806432 s0 at 5.7%, margin -45,780.

Twenty of the sixty fall into eight groups whose margins are identical *to the coin* despite
distinct tape SHAs and, in several cases, distinct `stream_h400` families. Different tapes,
same outcome, means the outcome is not sensitive to the tape's detail -- the executed
behaviour converges even where the recorded behaviour does not.

**Not our market layer.** Candidate 90919357 s0 through pure `replay_agent.py`, no market
layer at all, scores 11.4% at margin -24,841 against route_variant's 11.4% at -25,044. The
tape fails on foreign boards by itself.

## The market layer is worth ~nothing on our own band

Same comparison run on the shipped route, paired over all 64 games:

| | seat 0 | seat 1 |
|---|---|---|
| `main.py` (tape + market layer) | 19/35 = 54.3%, margin +8,223 | 15/29 = 51.7%, +8,462 |
| pure tape replay (no market layer) | 21/35 = 60.0%, margin +8,145 | 15/29 = 51.7%, +8,324 |

Paired, the layer changes all 64 games -- it is not a no-op -- for a mean effect of
**+105 coins per game** on a ~162k pie, and a win-rate effect of **0 games flipped to a win,
2 to a loss** (p=0.5, not significant). Under a win-rate-primary bar the layer is not earning
its place; it is also not clearly costing one. This is the third independent measurement
pointing the same way, after "9 of 10 market-knob configs changed zero games, whole spread
210 coins" and the dead sell scheduler. **The shipped agent's performance is the tape.**

**Consequence for the plan.** Backbone re-selection has a ceiling set by this: no frozen tape
recovers reactivity, and the ratings that identify strong opponents do not identify strong
tapes. Rating is a bad selector for this purpose; volume-into-unsaturated-curves is a better
cheap pre-filter, and the own-band panel remains the arbiter. The reactive tracks -- the BC
agent, or a reactive layer over the tape -- are where the remaining headroom is.

## The BC agent is closed too

One panel run on the refreshed own band, both seats, against `main.py` on the same records:

| | win rate | margin | delta vs shipped |
|---|---|---|---|
| BC seat 0 | 0/35 = **0.0%** | -126,367 | -134,590, sign p=0.000 |
| BC seat 1 | 1/29 = **3.4%** | -127,188 | -135,650, sign p=0.000 |

Not a harness fault. In a direct mirror it finishes `DONE`, issues 453 market orders, and
**passes the farmer on 713 of 719 turns**, banking 1,845 against a 3,000 starting stake. The
policy collapsed to PASS. That is what the recorded "~91.8% validation accuracy" was measuring:
the action labels are overwhelmingly PASS, so a constant-PASS predictor scores highly on the
classification task while producing no farm. Accuracy on an imbalanced label set was never
evidence of economic competence, and it was never measured on the head-to-head axis.

Do not retrain from these labels without rebalancing and without an economic metric in the
loop. The artifact as it stands is dead.

## Where that leaves the plan

Measured dead, each independently: price-impact sell scheduling; market-knob retuning; waking
`_RESERVE`; `_modulate_sells`; investment timing; the egg thesis; a router over more tapes;
the seat-0 route; backbone re-selection by **rating** (0 of 60); behaviour cloning as trained.
The market layer itself is worth +105 coins/game and 0W/2L.

What has not been tried is selecting a tape on the axis that actually predicts panel
performance: **the panel itself, at scale**. Our shipped tape came from a ~2438-rated family
and beats 3,131-rated tapes, which says the property we need is not visible in any metadata we
have -- not rating, not recorded bank, not stream family. The one selector known to work is a
panel run. There are 16,425 September replays already on disk (~32,850 seat-tapes, no download
needed) and the whole post-cutover corpus is fetchable by episode id.
