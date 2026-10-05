# Why 1837 and not 2600

Submission `56063196` replays a 719-action route recorded by team *Kaggriculture Agent*.
It scores **1836.9**; that team scores **2603.4**. This is the record of what was measured
to explain the difference, including the parts that came back negative.

Anchor: 1841.7 (03:09 UTC), 1834.3 (03:15), 1836.9 (03:35) on 2026-09-07, over 84+ ranked
games. Settled around ~1837, not still climbing. Previous submission: 897.8.

Reproduce every number here with the commands in each section. Corpus CSVs are mirrored
into `ai/research/corpus/` from `georgymamarin/kaggriculture-episodes` (public, refreshed
daily, apache-2.0 collection of public episode data — same rules standing under 2.11 /
2.6.a as the replays the panel already uses).

---

## H1 — the route is one frozen sample of a reactive policy  ✅ CONFIRMED

```bash
.venv/bin/python ../ai/analysis/route_families.py
```

Elite play is a **frozen opening and a reactive endgame**. Grouping the corpus by
`submission_id` (so a team shipping a new version cannot be mistaken for reactivity),
rating ≥2600, post-Aug-15 engine, submissions with ≥4 covered games — mean distinct
action streams per game:

| prefix | distinct streams / games | submissions emitting exactly one stream |
|---|---:|---:|
| through turn 100 | 0.05 | 1 / 6 |
| through turn 200 | 0.25 | 0 / 6 |
| through turn 300 | 0.43 | 0 / 6 |
| through turn 400 | 0.73 | 0 / 6 |
| full 719 | **1.00** | 0 / 6 |

**The team we copied does exactly this.** *Kaggriculture Agent* (team 16644724),
submission `56015190`, 4 corpus-covered games from Sept 4-5:

| cut | distinct streams / games |
|---|---:|
| turn 24 | 1 / 4 |
| turn 100 | 1 / 4 |
| turn 200 | 1 / 4 |
| turn 400 | 2 / 4 |
| turn 719 | **4 / 4** |

Frozen through turn 200, a different stream in every game by turn 719. **We baked one
sample of that distribution and ship it as the whole policy.** n=4 on one submission — a
direct measurement of the right team, agreeing with the population result, but four games.

**Ruled out: this is not hand-id encoding drift.** The hash covers raw action dicts whose
`hands` entries carry engine-assigned ids, so id churn alone could produce the same decay.
Normalising hand ids to positional indices moves the first-divergence turn on 24 same-team
episode pairs by **zero turns**, and the divergences land in the `market` order queue with
`farmer` and `hands` byte-identical. The reactivity is in purchasing, not bookkeeping.

## H2 — our route is a near-unique line  ✅ MEASURED, but not shown to cost us

Same command. Over 92,342 post-cutover seat-games with full 719-turn streams:

| cut | seat-games sharing our line | largest family | distinct families |
|---|---:|---:|---:|
| turn 24 | **2** | 30,255 | 2,108 |
| turn 100 | **2** | 14,032 | 4,474 |
| turn 200 | 1 | 5,639 | 13,446 |
| turn 400 | 1 | 1,652 | 46,993 |

The ladder shares one opening across 30,255 seat-games. We replay a line with **two**
siblings in the entire corpus.

**Do not read this as a deficiency.** It is a measured fact about where our route sits, and
nothing here shows the opening costing us: H4 below finds this off-consensus route *ahead*
at turn 300 in nearly every game. Rarity is a reason the route is worth provenance and
attention, not evidence that it is wrong. A next phase aimed at route re-selection would be
acting on this table against the panel's own evidence.

The join is guarded, not assumed: `route_families.py` exits if the locally recomputed hash
matches no corpus row at any cut, since a serialisation mismatch would be indistinguishable
from a genuinely unique route. It matches at turns 24, 100, 200 and 400.

Best-rated families at n≥40 — the pool a future route sweep would draw from:

| cut | family | n | submissions | mean rating | mean bank |
|---|---|---:|---:|---:|---:|
| turn 100 | `a65b8f51235313b8` | 90 | 2 | 2383 | 120,627 |
| turn 100 | `524de9879761e7de` | 243 | 12 | 2368 | 79,729 |
| turn 400 | `1aceaa41b09a1ab7` | 209 | 1 | **2394** | 79,630 |
| turn 400 | `a9064f50224cb207` | 68 | 1 | 2385 | **127,736** |

## H3 — `main.py` never aligns its hand list  ⚠️ REAL BUG, NEGLIGIBLE IMPACT

`main.py` replays `_TRACE[step]` verbatim (`main.py:331`, `main.py:338`). Unlike
`replay_agent.py` and `route_variant.py`, **it has no `align_hands`**, so it commands the
hand count of the recorded episode regardless of the hands it actually owns. Every
`align_hands` measurement in `README.md` was taken through the variants, never through the
shipped artifact.

**`align_hands`'s docstring is wrong about the consequence.** It says a mismatched hand list
"would be rejected wholesale by the engine and cost the whole turn". It is not: in
`kaggle_environments/envs/kaggriculture/kaggriculture.py`, `_apply_unit_action` returns
early when `_farmer_position` yields `None` (line 312-319, surplus index), and hands past
the end of the action list are simply never reached by the `enumerate(hands_actions)` loop.
The cost is **idle hand-turns**, bounded — not a lost turn.


```bash
.venv/bin/python ../ai/analysis/hand_mismatch.py --games 6
```

Measured on the new band, 6 games, 4,314 turns:

| episode | seat | mismatched turns | idle hand-turns | surplus commands |
|---|---:|---:|---:|---:|
| 106281944 | 0 | 23 / 719 | 0 | 69 |
| 106282215 | 1 | 0 / 719 | 0 | 0 |
| 106282863 | 0 | 0 / 719 | 0 | 0 |
| 106283773 | 0 | 0 / 719 | 0 | 0 |
| 106284295 | 1 | 0 / 719 | 0 | 0 |
| 106284698 | 0 | 0 / 719 | 0 | 0 |

**0.5% of turns, in one game of six, and every one of them surplus** — commands aimed at
hands we do not own, which the engine drops. **Zero idle hand-turns**: the route never left
a hand we owned without a command. So the missing alignment is a latent correctness bug
worth fixing on contact, and it is **not** the gap. Recorded as a negative result.

## H4 — the lead is built by turn 300 and given back after turn 400  ✅ CONFIRMED — this locates the gap

```bash
.venv/bin/python ../ai/analysis/lead_trace.py --games 24     # defaults to the band's tail
```

**A sampling trap, found and fixed.** `records[:n]` takes a band's *earliest* episodes, and a
fresh submission starts at rating 600 and climbs — so the first games are warm-ups against
opposition the settled agent never meets again. On that slice the agent looks like it wins
17/24 at +8,128 median; on the band as a whole it wins 48.3%. That is the README's
"do not pool rating bands" error one level down, *inside* a band. `lead_trace.py` now
defaults to the tail and `--from-start` opts back in. Numbers below are the tail: 24 games,
11W-13L, which tracks the full band's 48.3%.

Money lead (ours minus theirs) at checkpoints:

| turn | games where we lead | median lead |
|---:|---:|---:|
| 100 | 1 / 24 | -34 |
| 200 | 16 / 24 | +64 |
| **300** | **20 / 24** | **+609** |
| 400 | 17 / 24 | +825 |
| **500** | **8 / 24** | **-1,212** |
| 600 | 7 / 24 | -1,088 |
| 700 | 11 / 24 | -560 |
| final | 11 / 24 | -836 |

**We are ahead in 20 of 24 games at turn 300 and still ahead in 17 at turn 400. By turn 500
we are ahead in 8.** The crossover sits exactly where H1 says the meta stops being frozen.

**Ruled out: this is not a cash lead masking under-investment.** A frozen route that sells
early would show a money lead at turn 300 while trailing on built capital, and would lose for
that reason instead. Counting structures off the farm tiles (median difference, ours minus
theirs):

| turn | hands | plants | livestock |
|---:|---:|---:|---:|
| 300 | +0.0 | -2.0 | +0.0 |
| 400 | -1.0 | -1.0 | +0.0 |
| 700 | +0.0 | -5.0 | +0.0 |

Level on workforce and livestock, marginally behind on planted tiles. The turn-300 lead is
not being bought by liquidating the farm, and the collapse is not a capital deficit coming
due.

The turn-100 row is not a deficit worth chasing: -34 coins is the seating asymmetry.

Caveat on the metric: money alone understates a farm mid-harvest, so a checkpoint lead is not
a bank forecast. Both sides are read the same way at the same turn, so the *sign* and the
*trend* are fair; a single row's magnitude is not.

**This is the phase's answer.** The route is not weak — it is unfinished. It reaches turn 400
ahead in most games, and then reads a tape for 300 turns while the opponent adapts.

## H5 — banks collapse at this band  ❌ REFUTED (a planning assumption, corrected)

Planning extrapolated from **one** corpus-visible game (50,733 vs 48,918 against an
opponent rated 1884) that both players suppress each other's prices at this band, and that
a frozen sell schedule colliding on shared curves was the mechanism.

The full band does not support it. Banks here run **60k-110k**, comparable to the old band,
not collapsed:

```
.venv/bin/python tools/verify_replay.py 'data/episodes/1063*.json' --limit 6
  106300297  recorded  63503  67550     106301009  recorded  79043  89107
  106301206  recorded  82407  80132     106302126  recorded 102884  87448
  106303049  recorded  83107  76932     106303967  recorded 105762 106080
6/6 reproduced exactly
```

One game was not a band. Recorded as a refuted hypothesis so it is not re-derived.

What *is* true, and matters more, is the shape of the losses: they are narrow. The worst
matchups on this band lose by 1,800-6,800 coins on banks near 90,000, against the old
band's worst matchups losing by 41,000-53,000. We are not being outclassed; we are being
edged out repeatedly — which is what H4 locates in time and H1 explains.

## The in-band panel  ✅ CONTROL PASSES

```bash
.venv/bin/python tools/harvest_episodes.py --submissions 56063196 --out data/episodes  # 87 fetched, 0 failed
.venv/bin/python tools/verify_replay.py 'data/episodes/1063*.json' --limit 6            # 6/6 exact
.venv/bin/python tools/run_panel.py --a main.py --band 56063196 --workers 2 \
    --json-out ../ai/analysis/panel_56063196_main.json
```

```
band 56063196  (87 records)

  candidate   42W 0T 45L   winrate  48.3% [38.1, 58.6]
  as shipped  42W 45L      winrate  48.3%   (recorded on the ladder)
  margin      mean +5750 [-1891, +13392]
  delta       mean +0 [+0, +0]   sign p=1.000     <- control: exact, all 87
    seat 0: 23/48 wins    seat 1: 19/39 wins
```

The control reproduces the ladder to the coin on all 87 games, so everything above and
below is measured against the agent that is actually playing.

**48.3% is the expected state, not a failure.** Rating-aware matchmaking drives every agent
to ~50% on its own band. The information is in the spread, not the headline.

### H6 — the seat-1 route transplanted into seat 0 costs us  ❌ REFUTED

`main.py` reads `_TRACE[step]` with no seat conditioning (`main.py:331`, `main.py:338`) and
the baked route is a **seat-1** recording, so roughly half our ladder games replay it from
the wrong seat. `README.md` calls a seat-transplanted route a different policy, and the
evidence for shipping it anyway was a single 12-game probe.

Measured over the full band: **seat 0 → 23/48 (47.9%), seat 1 → 19/39 (48.7%).** No
asymmetry worth acting on. Baking a seat-0 route is not the next move. Recorded as a
negative result so it is not proposed again.

### The shape of the losses — which finding is the story

```bash
python3 -c "..."   # buckets over ai/analysis/panel_56063196_main.json
```

| margin | losses (45) | wins (42) |
|---|---:|---:|
| under 2,000 | **20** | 10 |
| 2,000-5,000 | 13 | 11 |
| 5,000-10,000 | 9 | 4 |
| 10,000-25,000 | 1 | 6 |
| over 25,000 | 2 | 11 |

**42 of 45 losses are under 10,000 coins on banks near 90,000, and 20 are under 2,000.**
We win big and lose small: the mean margin is **positive** (+5,750) while the win rate is
below 50%. That is the signature of an agent that overpowers weaker opponents and loses
coin-flips against its peers — and on this ladder only the coin-flips are priced, because
rating moves on wins, not on coins.

Dropping the two catastrophic games below:

| | record | win rate | mean margin |
|---|---|---:|---:|
| all 87 | 42W 45L | 48.3% | +5,750 |
| excluding the 2 dead games | 42W 43L | **49.4%** | **+8,989** |

The dead games are **most of the margin story and almost none of the rating story** — worth
1.1 points of win rate. So the narrow late losses are the phase's answer, and farm-death is
a separate, cheaper bug that should be fixed on contact rather than treated as the cause.

## The finding that was not in the plan: the farm dies  ⚠️ 2 of 87 games banked ~0

The two worst matchups are not narrow losses:

| episode | opponent | seat | us | them |
|---|---|---:|---:|---:|
| 106262732 | RyutoKeshi | 0 | **0** | 157,635 |
| 106299373 | icelemon2004 | 0 | **12,588** | 118,780 |

Both finished `DONE`, not `ERROR` — the agent ran the whole route (717 and 719 turns with
content). The delta control is `+0`, so **this is what happened on the ladder**, not a
harness artifact.

Tracing money and headcount through 106262732 against a normal game (106301009):

| turn | us, dead game | opp | our hands | their hands | | us, normal game | our hands |
|---:|---:|---:|---:|---:|---|---:|---:|
| 0 | 3,000 | 3,000 | 0 | 0 | | 3,000 | 0 |
| 2 | 6 | 53 | 5 | 5 | | 56 | 5 |
| 100 | 9 | 137 | 4 | 4 | | 35 | 4 |
| 200 | **0** | 1,223 | **0** | 9 | | 627 | 10 |
| 400 | **0** | 40,959 | **0** | 12 | | 31,338 | 11 |
| 700 | **0** | 153,439 | **0** | 11 | | 75,702 | 11 |

**The failure chain:**

1. The route's opening is leveraged — `BUY_PRODUCT WHEAT 43` at turn 1, then `SELL WHEAT 38`
   plus five `HIRE`s at turn 2 — and it lands the farm at **6 coins** by turn 2.
2. Against some opponents the shared price curves resolve slightly worse and payroll fails.
3. The workforce is dismissed. By turn 200 we hold zero hands.
4. **The next morning cannot buy its way out.** The engine clears `farm["hands"] = []` at
   the end of every day, so *all* agents re-hire each morning and the route does queue its
   `HIRE`s -- but it queues `BUY_SEED` orders **ahead** of them on 29 of its days. The
   market queue resolves in order and the engine silently drops whatever the farm cannot
   afford, so the seeds take what little money there is and the hires then fail on a cost
   of **1 coin** (`_hire_cost` is `fib(hires_today)`, starting at 1).
5. A farm with no hands earns almost nothing, so the following morning has less money
   still. The lock is bankruptcy below the price of a single hand. Plants decayed 18 -> 9
   -> 0 and livestock 4 -> 0, and the farm banked 0.

**Correction to an earlier reading of this.** The first pass through this called it "the
frozen route never re-hires". That is wrong: hands are cleared nightly by design and the
route re-hires 29 times. The defect is queue *order* under cash scarcity, not a missing
re-hire.

This is the same defect H3 measured as harmless: the surplus hand commands there were the
*symptom* of a farm that had lost hands, not a bookkeeping quirk. H3's verdict stands for
the healthy games — the alignment gap itself costs almost nothing — but the underlying
condition it was detecting is what kills these two.

### How common is it?

```bash
.venv/bin/python ../ai/analysis/hand_mismatch.py --games 30
```

30 in-band games, 21,570 turns. A turn is "mismatched" when the route commands a different
number of hands than the farm owns:

| episode | mismatched turns | surplus commands |
|---|---:|---:|
| 106262732 | **619 / 719** | 5,338 |
| 106251790 | 23 / 719 | 23 |
| 106264549 | 22 / 719 | 44 |
| the other 27 games | 0 / 719 | 0 |

**27 of 30 games are clean. Three show workforce loss, and one is dead for 86% of the game.**
Idle hand-turns are zero throughout — the route never leaves a hand we own without a
command, so the damage is entirely "hands we no longer have", never "hands we forgot to
use".

That distribution matters for what to build: this is not a slow leak to be tuned away, it
is a rare catastrophic branch. Roughly one game in thirty goes to near-zero, and on a ladder
decided by win rate that is a straight ~3% of games donated.

## H7 — cleo's market layer earns its place at this band  ❌ NO (still decorative)

```bash
export RV_RECORD=data/episodes/105940728.json RV_SEAT=1 RA_RECORD=$RV_RECORD RA_SEAT=1
.venv/bin/python tools/run_panel.py --a kaggriculture_agent/route_variant.py --band 56063196 --workers 2
.venv/bin/python tools/run_panel.py --a kaggriculture_agent/replay_agent.py  --band 56063196 --workers 2
```

| candidate | record | margin | delta vs the ladder result |
|---|---|---:|---|
| `main.py` (route + layer + handoff) | 42W 45L | +5,750 | **+0 [+0, +0]** — the control |
| `route_variant.py` (same, rebuilt from the record) | 42W 45L | +5,750 | **+0 [+0, +0]** |
| `replay_agent.py` (bare route, no layer, no handoff) | 42W 45L | +5,612 | -139 [-222, -56], sign p=0.161 |

Both runs scored all 87 games with no skipped rows, so the env-var record paths resolved in
the forked workers.

`route_variant.py` reproducing `main.py` at exactly `+0` is the bake self-test holding on a
band it was never measured on: the blob in `main.py` still decodes to the stream it was baked
from.

**The market layer and the terminal handoff are worth +139 coins together, and they flip
zero games** — the win/loss record is identical to the bare route's, game for game. The mean
difference has a CI excluding zero but a sign test at p=0.161, so a handful of games carry
it. Against `README.md`'s own acceptance bar (Wilson lower bound on win rate above 50% *and*
the margin CI excluding 0) this fails on the first clause outright.

That is +139 on this band against +68 on the old one — same order, same verdict. It stays
because removing it is a bigger diff than keeping it, not because it earns its place.

Measured **jointly**, not isolated: `replay_agent.py` lacks both the market layer and the
step-717 handoff, so this row differs from `route_variant.py` by two things. Splitting them
is a follow-up, and given +139 total there is not much to split.


---

## The answer

**We ship a frozen 719-turn tape. The ladder above us ships a frozen backbone plus a
reactive endgame. Our tape is competitive for the half of the game that is shared and
uncompetitive for the half that is not.**

Every measurement points at the same place:

- Elite submissions emit a distinct action stream in **every game** past turn 200 (H1), and
  the team we copied does exactly that — frozen through turn 200, four distinct streams in
  four games by turn 719.
- We are ahead in **20 of 24** games at turn 300 and **8 of 24** by turn 500 (H4), with no
  capital deficit to explain it.
- **42 of 45 losses are under 10,000 coins** on ~90,000 banks, and 20 are under 2,000. We
  are not being outplayed; we are being out-adjusted at the margin, late.

What is *not* the answer, each measured rather than argued:

| hypothesis | verdict |
|---|---|
| the rating had not converged | ruled out — 1841.7 / 1834.3 / 1836.9 over 40 minutes |
| the opening is off-consensus and that costs us | not supported — ahead at turn 300 anyway (H2, H4) |
| the seat-1 route replayed from seat 0 costs us | refuted — 47.9% vs 48.7% (H6) |
| banks collapse at this band | refuted — 60k-110k, a one-game extrapolation (H5) |
| `main.py`'s missing `align_hands` costs us | negligible on healthy games — 0 idle hand-turns in 30 (H3) |
| the farm-death games explain the rating | no — worth 1.1 points of win rate, though most of the margin |

## What the next phase should consider

Not built here; this phase was scoped to diagnosis and no submission was made.

1. **A re-hire rule.** The cheapest, most concrete fix on the table: when the farm holds
   fewer hands than the route assumes, hire instead of commanding phantoms. Costs ~1 game in
   30 going to near-zero today. Small, local, and testable on the existing panel.
2. **A reactive endgame from ~turn 400.** This is where the measurements point and it is the
   structure the ladder above us actually runs. It is also the large build, and it makes
   cleo's market layer load-bearing instead of decorative.
3. **Route re-selection — deliberately last.** The corpus offers backbones at mean rating
   2394 against our near-unique line, and it is tempting. But H4 says our opening already
   arrives at turn 400 ahead. Swapping the backbone optimises the half of the game we are
   winning. Do it after the endgame, or to seed the endgame, not instead of it.

The panel is the screen and the ladder is the verdict; the in-band panel now has an exact
`+0` control, so a candidate can be measured against the agent that is actually playing.

---

# The fix: `_fund_labour`

Added to `main.py` after the diagnosis above. Lifts the day's `HIRE`s past the discretionary
buys **only** when the arithmetic says those buys would starve them; sells keep the front of
the queue because they fund everything behind them.

## An entry-point landmine found on the way

`kaggle_environments.agent.get_last_callable` loads a file agent as
`[v for v in env.values() if callable(v)][-1]` — **the last callable defined in the module,
not the one named `agent`.** The first version of this fix defined `agent()` and then a
helper below it, so the engine called the helper and the guard never ran. Unit tests passed
throughout (they call `submission.agent(...)` by name) and the full 87-game panel came back
byte-identical to the unfixed run, which nearly got reported as "the fix does nothing".

Checked: `HEAD:main.py`, `closer_cleo.py`, the shipped `submission.tar.gz` and all six
`kaggriculture_agent/*.py` variants all resolve to `agent`. The defect was introduced and
caught in this session; nothing shipped with it. `tests/test_entrypoint.py` now asserts it
two ways, including by asking the engine's own loader. This is the same failure class as the
public v48 notebook's v47, whose submitted stream was PASS for all 719 turns.

## Two iterations, measured

| variant | identical | changed | record | mean margin |
|---|---:|---:|---|---:|
| unfixed `main.py` | — | — | 42W 45L | +5,750 |
| guard, sells not credited | 79 / 87 | 8 | 40W 47L | +8,409 |
| **guard, sells credited** | **84 / 87** | **3** | **41W 46L** | **+8,385** |

The first version ignored that a `SELL` queued ahead of the hires *raises* cash, so it read
solvent mornings as starvation and fired on healthy games — three of them moved by 1-3 coins
and two thin wins flipped. Crediting the head's sells at the current curve price
(`_cash_raised`, deliberately optimistic so the guard fires *less*) cut the collateral from
8 games to 1.

## Verdict: a correctness fix, not a strength gain

Final state, 87 in-band panel games:

- **84 of 87 byte-identical.** The guard is surgical.
- **Both dead games rescued**: -157,635 → -18,775 and -106,192 → -11,480 (+229,211 margin).
- **Both remain losses.** Rescuing them gains no win, only margin — and rating moves on wins.
- **One coin-flip flipped**: 106325361, +522 → -3,839.
- Record 42W-45L → **41W-46L**. Mean margin +5,750 → **+8,385**.

Against `README.md`'s acceptance bar (Wilson lower bound above 50% **and** margin CI
excluding 0) this **fails the first clause**: the win rate does not improve, it drops by one
game. One game on 87 is inside noise — Wilson is ±10 points here — so the honest reading is
"no measurable effect on win rate, large effect on margin, one failure mode removed".

A stopping rule was set before this run and is recorded here because it constrains what
happens next: three panel variants against the same 87 records is already close to tuning
against the screen, which is the selection-bias error one level up from the ones this file
documents. The remaining flipped game is a +522 margin on a ~90,000 bank — a coin-flip that
any queue perturbation moves. **It was not chased.**

## What is still open

`_fund_labour` is **prevention only**. It reorders a queue that already contains a `HIRE`. A
farm already at zero with no `HIRE` queued — the turn-200 state in 106262732 was
`[BUY_PRODUCT WHEAT 3]` — is not recovered. Prevention was sufficient for both observed
cases, so recovery is defence against a state that is now prevented, and it was left unbuilt
rather than adding a fourth panel run for it.

---

# Next phase, step 1: re-measure the existing market layer  ❌ EXHAUSTED

Before building a reactive endgame controller, the reuse-first question: cleo's market layer
is *already* parameterised, and every verdict on its knobs in `README.md` was measured against
`closer_cleo` itself -- the opponent that file now records as wrong. Re-run them on the panel.

Scaffolding (no new controller):

- `RV_SET` on `route_variant.py` rebinds any `main.py` market constant, same syntax as the
  existing `MV_SET`. Verified as an **exact no-op** against current `main.py` on split a:
  21W-23L, margin +7,958, to the coin.
- `--split a|b` on `run_panel.py` takes *alternating* records from the id-sorted band, so a
  config is chosen on one half and confirmed on the other. Alternating rather than cutting in
  two on purpose: a submission climbs from rating 600, so a band's two time-halves are
  different opposition -- the trap that flattered an earlier lead trace.

## Every knob, on split a (44 games). Control: 21W-23L, +7,958

| config | record | margin | vs control |
|---|---|---:|---:|
| *(control)* | 21W 23L | +7,958 | — |
| `_SORT_KEY=unit` | 20W 24L | +7,823 | **-135, one game worse** |
| `_SORT_KEY=gross` | 20W 24L | +7,932 | **-26, one game worse** |
| `_SELLS_FIRST=True` | 21W 23L | +7,962 | +4 |
| `_RACE_WEIGHT=0.5` | 21W 23L | +7,955 | -3 |
| `_RACE_WEIGHT=1.0` | 21W 23L | +7,961 | +3 |
| `_FRONT_RUN_HORIZON=3` | 21W 23L | +8,033 | +75 |
| `_SHED_PRESSURE=40` | 21W 23L | +7,958 | 0 (inert) |
| `_SHED_PRESSURE=120` | 21W 23L | +7,958 | 0 (inert) |
| `_RAMP_START=480` | 21W 23L | +7,958 | 0 (inert) |
| `_PROMOTE_IF_OPP_MONEY={}` | 21W 23L | +7,966 | +8 |

**Nine of ten configs change not one game outcome.** The two that do each lose one. The whole
spread of mean margin across every setting is 210 coins on ~8,000. Nothing goes to split b,
because nothing came close to the bar.

Three of the README's old verdicts reproduce against the right opponent: `_SORT_KEY='impact'`
is genuinely the best of three, `_RACE_WEIGHT` does nothing, and `_SHED_PRESSURE` / `_RAMP_START`
are structural zeros that never bind. One does *not* transfer: `_SELLS_FIRST=True` measured
-1,764 against cleo and is +4 here. A verdict taken against the wrong opponent does not survive
just because it was measured carefully.

## The dormant controller, and why it cannot be woken

`_RESERVE = {}` ships **empty**, and `_plan_sells` iterates it -- so cleo's actual reactive
mechanism (hold below a reservation price, dump when the town cannot absorb the supply still
coming) has been switched off the whole time. That is why the layer is worth only +139 coins:
its headline feature never runs.

Enabling it makes things much worse, on one panel game (106301009, control -10,064):

| `_RESERVE` | margin |
|---|---:|
| *(empty, control)* | -10,064 |
| `{"MELON": 0.1}` | -10,069 |
| `{"MELON": 0.5}` | -10,069 |
| `{"MELON","STRAWBERRY","MILK","WOOL"} @ 0.2` | **-59,007** |
| same four @ 0.5 | **-59,747** |

The cause is structural, not a bad level. `main.py:729` strips the route's own `SELL` orders
for any item in `_RESERVE` and hands that product to `_plan_sells`, which sells **only out of
the shed**. cleo's tape and its shed flow were built together; our harvested route's are not,
so the stripped sales are simply never re-issued. MELON alone is inert because the route holds
almost none; the other three carry the volume, and they lose ~50,000 coins.

**Verdict: retuning cleo's market layer is exhausted.** Every knob is inert, harmful, or worth
less than noise, and its one real mechanism is not transplantable to a route it was not written
for. A reactive endgame has to be built against *this* route's production rhythm. That is the
next build, and this table is the evidence that it cannot be avoided by tuning.

# Next phase, step 2: reactive sell timing  ❌ DEAD (monotone, not marginal)

Built `_modulate_sells` in `main.py`, disabled by default, to scale down the route's own SELL
quantities when the price looked crushed -- modulating rather than replacing, since replacing
is what killed `_RESERVE`. Swept on split a (44 games).

| config | record | margin |
|---|---|---:|
| *(control)* | 21W 23L | +7,958 |
| `FROM=400` | 15W 29L | +5,235 |
| `FROM=400, FLOOR=0.8` | 12W 32L | +4,461 |
| `FROM=300` | 12W 32L | +3,357 |
| `FROM=200` | 11W 33L | +3,140 |
| `FROM=400, KEEP=0.25` | 6W 38L | -8,859 |
| `FROM=400, FLOOR=0.8, KEEP=0.25` | 6W 38L | **-10,972** |

**Perfectly monotone in both knobs**: the earlier the hold starts and the more it holds back,
the worse. Nothing went to split b -- the criterion was set before reading and nothing cleared.

**A check run before the numbers landed explains why, and it matters more than the table.**
The gate `price < FLOOR * base` compares against the *initial* price, and market price falls
monotonically with cumulative inventory. It drops below `0.60 x base` after only +100 to +300
units for every saturating product, and both players sell hundreds. So past turn 400 the gate
is open essentially always: what was measured is not reactivity, it is a **blanket 50% sell
delay**. (WHEAT and EGG never trigger, correctly -- they are the two `log` products whose price
climbs with volume, the same asymmetry the egg thesis rests on.)

So the table is not evidence that reactive selling fails. It is evidence that **delaying sales
fails**, monotonically -- which is a stronger and more useful result, and it agrees with the
reference author twice over: `_reserve_price`'s own docstring says "a structurally oversupplied
product is a race to sell, not something to hold", and they shipped `_RESERVE` empty, disabling
their own hold mechanism.

`_modulate_sells` was **removed** rather than left disabled. A dead mechanism behind a default-
off constant is still code to read at 3am.

## Where that leaves the endgame

Two independent attempts to make *selling* reactive -- reserve prices and quantity modulation --
both lose badly and monotonically. Sell timing is not the lever, and this is now measured rather
than assumed.

The elite divergence measured in H1 is over the whole **market queue**, which is `BUY_SEED`,
`BUY_ANIMAL`, `BUY_LAND` and `HIRE` as well as `SELL`. Since holding stock back is
straightforwardly bad, the reactivity that separates a 2600 agent from ours is more likely in
**what it invests in and when** than in when it sells. That is the next hypothesis, and it is
untested.

# Next phase, step 3: investment timing  ❌ DEAD -- the band has converged

```bash
.venv/bin/python ../ai/analysis/investment_profile.py
```

Our side replays a frozen route (verified: 1 distinct value for hires, land, animals and
seeds across all 87 games), so outcome variation is carried by the opponent. The question is
therefore which parts of an opponent's spend profile track the margin they beat us by.

**None of them.** Median profile of opponents who beat us against those who did not:

| metric | opp beat us | opp lost | gap | ours |
|---|---:|---:|---:|---:|
| hires | 287 | 287 | +0 | 279 |
| land purchases | 2 | 2 | +0 | 2 |
| animals | 18 | 18 | +0 | 18 |
| seeds | 248 | 248 | +0 | 241 |
| COW / SHEEP | 9 / 9 | 9 / 9 | +0 | 9 / 9 |
| first land, turn | 150 | 150 | +0 | 150 |
| second land, turn | 265 | 265 | +0 | 265 |
| buys in each third | 79 / 38 / 17 | 78 / 38 / 18 | ~0 | 77 / 36 / 18 |

Winners and losers are **indistinguishable**, and both are nearly indistinguishable from us.
This band is a converged near-mirror: everyone buys the same things on the same turns. There
is no investment timing to exploit because there is no variation in it.

## The one real difference, and why it is not an edge either

We are not identical in one respect -- revenue efficiency:

| | ours | theirs |
|---|---:|---:|
| median bank | 83,959 | 83,107 |
| median units sold | **2,298** | **1,760** |
| coins per unit | **36.5** | **47.2** |

We move 31% more volume for the same money. The gap is concentrated in FERTILIZER (717 units
against 357), with MILK (+105) and WOOL (+43) behind it -- and fertilizer is the sharpest
saturator in the engine's table: 25,052 coins at 500 units, 25,752 at 1,200. The marginal 700
units are worth about **$1 each**.

Two reasons this does not convert into a fix:

1. **Slots are not contended.** Only **3.2%** of our turns reach the 10-order cap and 55% of
   turns queue nothing at all, so declining the worthless sells frees a resource nothing is
   waiting for.
2. **Revenue is monotone in volume.** Those units earn little, but they earn more than zero,
   so dropping them loses coins outright. The value would have to come from spending the land
   and labour that produced them on something better -- which is a *field plan* change, i.e. a
   different route, not a market-layer change.

And the banks are level regardless. Our route is a different path to the same money, not a
worse one.

## Where three dead hypotheses leave this

Sell timing (two mechanisms), and now investment timing, are all measured dead. The reason is
the same in each case and it is the finding: **at this rating the meta has converged to one
line, and we are already running an equivalent of it.** Being ahead at turn 400 -- H4's
result -- is worth nothing when everyone is; a converged mirror produces ~50% by construction,
which is exactly the 48.3% we score.

That undercuts the reason route re-selection was ranked last. It was ranked last because "our
opening already arrives at turn 400 ahead". True, and irrelevant if the whole band does. The
corpus holds backbones at mean rating **2394** against our line's two siblings, and an edge
has to come from outside the converged meta rather than from executing it slightly better.

**Route re-selection is now the strongest remaining lever.** It needs the corpus replay
parquet (`replays_2026-09.parquet`, 1.4 GB) and `pyarrow`, which every phase so far has
deliberately avoided -- that avoidance was correct while cheaper hypotheses were live, and
they are now spent.
