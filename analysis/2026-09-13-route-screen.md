# 2026-09-13 -- screening the new band's routes on the live harness

## What was wrong with the old funnel

The previous phase screened 1,834 tapes on `run_panel.py` -- frozen opponents -- ranking by
average panel score. It returned four finalists, three of which agree with each other on
670-705 of 720 actions. Oracle over them: **+236**. Ranking by average score against
non-reacting recordings is the objective that returns copies of one line.

Two changes fix it. Screen for **divergence before strength**, and screen strength on **live
paired self-play** against the shipped agent rather than on the panel.

## Divergence: the pool was never the problem

`ai/analysis/route_divergence.py` clusters by per-step agreement, not by whole-stream hash
(`dedupe_tapes.py` does the latter, which is why four "distinct" hashes were near-copies).
Over 812 clean opponent streams from 832 harvested records:

- **427 distinct families** below 0.90 agreement with the shipped route
- **99 of them from the unscreened new band `56159091`**, 55 outbanking us in their own game
- bimodal: 591 candidates at ~0.0 agreement, a cluster at 0.7-0.9, and **14 at exactly 1.0** --
  opponents playing our own route back at us

Diversity was always there. Nobody had measured for it.

## Strength: ten routes beat the shipped agent by 130k-170k

`ai/analysis/screen_live.py` drives `route_variant.py` against `main.py`, both seats, paired
margins, with `RV_SET=_RACE_WEIGHT=0.0` so a swapped route is not scored against a supply
model built for a different plan.

Stage 1, 99 candidates, 12 paired seeds, band 9000. Stage 2, the 24 survivors with a CI above
zero, 40 paired seeds, **fresh band 20000**:

| route | stage 1 | stage 2 | win rate | agree w/ shipped | team |
|---|---:|---:|---:|---:|---|
| `107937266_1` | +160,834 | **+165,749** | 100% | 0.739 | clora |
| `107736698_0` | +167,798 | +165,548 | 100% | 0.709 | Artificial Idiocy Lab |
| `107728468_1` | +170,967 | +161,413 | 100% | 0.759 | junseok lee |
| `107985108_1` | +170,882 | +161,308 | 100% | 0.752 | Emre Cirak |
| `107912140_1` | +166,036 | +160,420 | 100% | 0.711 | King Tian |
| `107958640_1` | +167,004 | +158,912 | 100% | 0.595 | Stanislav Tsepa |
| `107762354_1` | +163,466 | +156,369 | 100% | 0.769 | Beyond |
| `107996389_1` | +160,516 | +155,215 | 100% | 0.826 | icelemon2004 |
| `107957794_1` | +157,692 | +149,533 | 100% | 0.850 | east |
| `108017279_0` | +140,534 | +132,946 | 100% | 0.433 | suk1yak1 |
| --- cliff --- | | | | | |
| `107787043_0` | +14,768 | +15,083 | 100% | 0.765 | RngRng |

The set is stable across seed bands; only the order inside the top ten shuffles. Both seats
are covered by construction -- `run_league` deals `--a` both seats while `route_variant`
replays its recorded stream regardless, and 100% win rate over 80 episodes means each wins
from either seat. That is the failure mode that killed the previous seat-0 route.

Top ten pairwise agreement: median 0.66, range 0.34-0.87. Ten lines, not one family.

## Round-robin: the ranking is near-transitive

`tools/bake_route.py` into standalone agents (necessary -- `route_variant.py` takes its route
from an env var, and both agents in a worker share the environment, so a round-robin through it
plays mirrors). All baked with `_RACE_WEIGHT = 0.0`.

`107937266_1`, 24 paired seeds, band 30000: beats 8 of 9 rivals (+2,960 to +8,281), beats
`main.py` **+158,721** (48-0), pairs to exactly +0 against itself, and **loses to
`107912140_1` -2,704 (0-48)** -- the one inversion, and the 5k that separated them against
`main.py` was inside that measurement's noise.

## The mechanism: they out-trade us, they do not out-produce us

| matchup | combined pie | split |
|---|---:|---|
| `main.py` vs `main.py` | ~192k | 96k / 96k |
| candidate vs `main.py` | ~188k | **134k / 54k** |
| candidate vs candidate | ~160k | 80k / 80k |

Two candidates together grow a *smaller* pie than two copies of our route. Unit-action counts
confirm it -- `main.py` vs `107912140_1`: HARVEST 476/476, CARE 417/417, FEED 367/367,
COLLECT_FERTILIZER 367/367, PLANT:WHEAT 163/163, PICKUP:WHEAT 165/165. The builds have
converged; only movement and market execution differ. Regenerated `_SUPPLY` says the same:
realized volume is identical for six of nine products, differing only in WHEAT (305 -> 349/356)
and CARROT (84 -> 90/96).

So the 165k is won in the shared market, not in the field. Against a candidate, `main.py`'s
shed sits pinned at the 100 cap through the midgame -- it cannot sell, and loses the volume it
did produce. This is exactly the README's decode of the live meta: "the opening has converged
... the edge lives entirely in continuation and market execution."

## Router headroom, recomputed

Over the old four finalists the oracle was +236, which killed the idea. Over these ten, from
stage 2's per-seed margins:

```
best single route 107937266_1     +165,749
oracle, perfect per-seed choice   +193,802
headroom                           +28,053
```

Eight of ten win at least one seed; the top two take 10 of 40 each. Real per-seed variation.
**Discount it honestly:** that oracle is measured against `main.py`, and `main.py` stops being
the opponent the moment a new route ships. Against each other these routes sit within +3k-8k,
so the router's headroom against the actual ladder is smaller and currently unmeasured. It
belongs after the single-route swap, not before.

## Operational note

`--workers 12` stalled the challenger round-robin: 5.2 GB into swap, 641 MB free, most workers
at 0% CPU for 12 minutes. This is the failure mode README.md already documents ("Size
`--workers` against free memory, not against `nproc`") and it was ignored all session. Every
run before it completed, so the results stand -- swapping costs time, not correctness -- but
4-5 workers is the ceiling on this box while other tooling is resident.

## Decided: 107912140 seat 1 (King Tian) ships

Challenger round-robin, 24 paired seeds, band 30000, all at `_RACE_WEIGHT = 0.0`.
`107912140_1` is **undefeated**:

| opponent | paired margin | record |
|---|---:|---|
| `107937266_1` | +2,704 | 48-0 |
| `107762354_1` | +4,683 | 48-0 |
| `107736698_0` | +4,869 | 48-0 |
| `107958640_1` | +5,918 | 48-0 |
| `107728468_1` | +5,922 | 48-0 |
| `107996389_1` | +6,042 | 48-0 |
| `107985108_1` | +6,279 | 48-0 |
| `107957794_1` | +6,643 | 48-0 |
| `108017279_0` | +10,298 | 42-6 |
| `main.py` | +153,714 | 48-0 |
| itself | exactly +0, fired 0/24 | identity control |

Transitive ranking with it on top: `107937266_1` took 8 of 9 but lost to it 0-48.

## Shipped and verified

| check | result |
|---|---|
| route baked | `_TRACE` hash `74db53c1823e` matches the baked candidate |
| `_SUPPLY` regenerated for this route | WHEAT 305 -> 356, CARROT 84 -> 90, rest unchanged |
| `_RACE_WEIGHT` re-swept on this route | flat 1.0-2.0 (+33/+32/+38 at n=40); ships 1.5 |
| identity control at `_RACE_WEIGHT=0.0` | fired 0/40, exactly +0 |
| live control vs outgoing `main.py`, band 40000 | **+172,324 [+161,961, +182,688]**, 80-0, banks 142,192 vs 56,030 |
| holdout band `56063196` (n=314) | 297W-17L = **94.6%** [91.5, 96.6], delta +23,799, p=0.000; seats 164/173 and 133/141 |
| holdout band `56119603` (n=64) | 60W-4L = **93.8%** [85.0, 97.5], delta +18,713, p=0.000; seats 35/35 and 25/29 |
| determinism | 10 paired seeds re-run identical to the coin |
| isolation | tarball holds only `main.py`; mirror ties exactly on two seeds, both DONE, first action non-PASS |
| tests | 33 passed, 4 skipped |

Both holdout bands are uncontaminated -- the candidates all come from `56159091`.

## The number to actually believe

Live self-play says +172,324. The holdout panels say +19,000 to +24,000 of delta. Both are
measured correctly; they measure different things. The live figure is against our own outgoing
agent, which this route specifically dismantles. The previous swap promised +50,707 on its panel
and delivered **+427** of rating.

So: **the panel's +19k-24k is the honest expectation; +172k is an upper bound that flatters
us.** As played on the ladder those two bands went 43.3% and 53.1%; this route takes them to
94.6% and 93.8% against the same recorded opponents. That is a real upgrade of unknown rating
size, and a resubmit restarts at 600 and needs about a day of play before it means anything.

## Not done

- Not uploaded. Awaiting an explicit green light.
- Not committed. `main.py`, `README.md`, `submission.tar.gz`, `tools/run_league.py` (per-seed
  `margins`) are modified on disk.
- The market layer's other knobs (`_SORT_KEY`, `_SELLS_FIRST`, `_PROMOTE_IF_OPP_MONEY`) were all
  tuned on the outgoing route and are now stale by the same argument that made `_RACE_WEIGHT`
  need re-sweeping. Since the margin is won in the market, these may be worth more on this route
  than the +32 they were worth on the old one. Cheapest remaining lever.
- Router: +28,053 oracle headroom over the ten, discounted as noted. After this settles.

## Correction: `_front_run` was a mirror artifact, and it nearly shipped

Sweeping `_FRONT_RUN_HORIZON` through `route_variant.py --pool main.py` gave horizon 0 at
**-3,480** and horizon 3 at **+3,812**, "confirmed" +3,851 on a fresh seed band at 95.0%. Both
statistics cleared the acceptance bar. Both numbers are wrong.

`route_variant.py` with no `RV_RECORD` replays **main.py's own route**, so every one of those
runs was a mirror -- and in a mirror `_front_run`'s `_TRACE` lookahead predicts the opponent's
glut exactly, because the opponent *is* that trace. A fresh seed band does not fix a
structurally wrong opponent.

Re-measured against three independent screened routes, paired per seed, horizon 1 minus 0:

| opponent | value of `_front_run` |
|---|---:|
| `107937266_1` | +705 [+421, +989] |
| `107957794_1` | -330 [-507, -153] |
| `108017279_0` | -261 [-357, -165] |
| **pooled, n=72** | **+38 [-121, +197]** |

Zero, sign varying by opponent. Horizon 3 vs the same three: +59, -421, +2, identical win rates.
`_FRONT_RUN_HORIZON` stays at 1; nothing ships from this.

What *is* real and directly counted: the gate opens 693 of 717 calls against non-clone
opponents (0 of 4,302 on the outgoing route), appending 14-44 orders. **Opening the gate is not
the same as having a valid prediction** -- the detector correctly spots a converged opponent,
then consults our trace for what that opponent will dump, and converged is not identical.

Add to the standing list of wrong opponents (`pass`, `closer_cleo`, frozen panels): **self-play
with a shared `_TRACE`, whenever the thing measured reads `_TRACE` to model the opponent.**
`RV_SET` sweeps of `_SORT_KEY`, `_SELLS_FIRST`, `_PROMOTE_*`, `_RESERVE` and `_RACE_WEIGHT` are
unaffected -- none consults the opponent's future through our tape. Anything touching
`_front_run` or `_CLONE_CONFIDENCE` must be measured against a different route, which is what
`ai/generated/roundrobin/` is kept for.

## Addendum 2026-09-18: router oracle recomputed on the new screen -- dead again

Oracle over the 10 stage-2 survivors (40 paired seeds, band 20000, common
opponent King Tian at _RACE_WEIGHT=0.0): best single marching_zzz +158,879,
perfect per-seed choice +161,909, headroom +3,030 with marching taking 36/40
seeds. Last cycle's +28,053 already discounted itself; this one is an order of
magnitude smaller and measured against an opponent that no longer ships. A
router over frozen tapes is dead for the second time. Do not build it.
