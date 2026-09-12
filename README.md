# Kaggriculture

Competition agent for the Kaggle **Kaggriculture** environment: a two-player, 720-turn
farming economy where both players sell into one shared market. Final bank against the
opponent decides the match.

## What ships today

`main.py` is the submission: tier 9 of the public
[Kaggriculture Reference Agents](https://www.kaggle.com/datasets/raykkretzschmar/kaggriculture-reference-agents)
dataset (`closer_cleo.py`), with its field plan replaced by a harvested ladder route, one
repaired function, and the market layer's `_RACE_WEIGHT` hook switched on at 1.5 once the two
constants it reads were corrected. The clone detection and the terminal handling are the
reference agent's, untouched.

The `_RACE_WEIGHT` change is worth **+56 paired margin [+40, +72]** over 120 fresh seeds of
live self-play against the previous `main.py` -- real, out of sample, and 0.06% of a 92,000
bank. See "Waking the dormant market layer"; the section that matters more is the one after
it, which measures why the route's own sell schedule cannot be improved on by rescheduling.

**The route is what wins.** `_TRACE` holds the 719-action stream team *Sufi Afifi* played
from seat 0 of episode 107046935, replayed from whichever seat we are dealt. It was chosen by
screening 1,834 harvested and corpus tapes through a four-stage funnel (see "Screening tapes
at scale"), and it replaces the 105183038 route the previous submission carried.

Four measurements, three of them independent of the panel it was selected on:

| test | opponent | result |
|---|---|---|
| selection band `56063196`, seat 0 (n=173) | replayed | **165/173 = 95.4%**, +34.7pp over `main.py` |
| **protected holdout `56119603`, seat 0 (n=35)** | replayed | **33/35 = 94.3%**, +40.0pp, W14/L0, **McNemar p = 1.2e-4** |
| **head-to-head vs `main.py`, 40 seeds both seats** | **live, reacts** | **92.5%** (74W-6L), paired **+19,664** [+16,270, +23,058], sign p = 2e-8 |
| seat-1 transplant, band `56063196` (n=141) | replayed | 132/141 = 93.6% |

The transplant row matters because `main.py` carries one `_TRACE` and plays it in whichever
seat it is dealt, so a seat-0 route spends half its games in a seat it was never recorded in.
All four finalists transfer: 132/141, 131/141, 165/173, 165/173 in the opposite seat, against
`main.py`'s own recorded 40.4% and 45.7% there.

The holdout band was not read until four finalists had been chosen on the selection band, and
all four passed it with **zero games flipped to a loss** (the other three: 33/35, 25/29, 25/29,
p between 1.2e-4 and 2.0e-3). With four finalists the bar was Bonferroni-corrected to
p < 0.0125; every one cleared it by one to two orders of magnitude. The winner re-ran
**35/35 reproducible to the coin**.

**Read that as two independent confirmations, not four.** Comparing the finalists action by
action, three of them are near-copies: 107046935 and 107112419 agree on **705 of 720 actions**,
107046935 and 107065542 on 670, 107065542 and 107112419 on 673. Only 107109643 is a genuinely
different line, agreeing with the others on about 480 of 720. So the holdout was cleared by two
lines, one of them tested three ways -- which is still a pass, and the Bonferroni divisor of
four was conservative in the safe direction, but four separate seals it is not.

That near-identity is itself the finding: those three streams were played by three *different*
teams (Sufi Afifi, Max Podd, team_fn). The same convergence that puts 131 byte-identical tapes
in the candidate pool shows up here at finer grain -- strong players in this band are running
small variations of one line. It also means a second submission built on 107065542 or 107112419
would ship substantially the policy already on the ladder; 107109643 is the only finalist that
would diversify.

**The head-to-head is the measurement that matters most**, because every panel number above is
scored against a recording that cannot react to us -- this file's own stated limit, and the
reason the previous route's McNemar p=0.0046 has not yet shown up on the ladder. Against a
live, reacting `main.py` the route still wins 92.5% and banks +19,664 a game. Its worst
holdout game banked 50,354 against `main.py`'s worst of 33,591, so it is not trading
robustness for average.

**What it is not.** A tape cannot react. The top of the leaderboard mostly does not play tapes
at all: across 58 team-seats belonging to the current top 50, the median common action prefix
between two games by the same team is **1 action of 719**. Twelve team-seats do replay a fixed
stream, at LB 2869-2994, so tape replay is viable high up -- but a tape taken from a *reactive*
team measures nothing, which is why binghua's stream (#6 on the leaderboard, LB 2994) scores
9.2% here, the worst of all 31 finalists. This route's ceiling is roughly the best player whose
policy is tape-extractable, not the best player.

**Where we actually stand.** Rank 2000 of 8593 on the public leaderboard, score 1579.2
(submission `56063196`, 375 ranked games). The top 10% starts at 2321 and the leader is at
3135. The route's own author, *Sufi Afifi*, currently sits at rank 596 / LB 2468, and the
other finalists' authors run rank 169-1074 -- so the funnel is selecting lines from players
600 to 1800 places above us. That is the size of the prize if a replayed tape carries its
author's strength, and the open question is how much of it does.

**The ladder is still the verdict.** Submission `56119603` cleared this same panel at McNemar
p = 0.0046 and currently sits at 1530.4 -- below its predecessor's 1579.2, though at 113 games
against 375 it has not converged and no verdict can be read from it yet. That is the standing
reason not to treat any number in this section as a forecast.

**The ladder score is decaying.** 56063196 scored 1,841.7 on arrival and 1,836.9 once
settled at 84 games; at 276 games it reads **1,744.2**. No resubmission happened in between,
so that is 192 further games costing 93 points. Any comparison in this file against "1837"
describes a number the agent no longer holds.

**One route serves both seats, and the seat-0 route was worse.** A seat-0 recording
(Ryoya Tsuruoka seat 0, episode 105134324) was baked alongside this one behind a `_trace(obs)`
resolver. Removing it took seat 0 from **30/48 to 34/48** and the band from 55W-32L to
59W-28L. Its source episode also finished 169,771/0 against an opponent that had died, which
is the free-win contamination `tools/harvest_episodes.py` drops on purpose.

**The control that said otherwise was not a control.** A `route_variant.py` sweep injecting
105183038 scored 55W-32L and matched the two-seat artifact in all 87 games, which read as
proof the seat split was neutral. It was not: `route_variant.py` patches `_TRACE` and only
`_TRACE`, so while `main.py` carried a resolver, every seat-0 game ignored `RV_RECORD` and
replayed the baked `_TRACE0`. The sweep agreed with the artifact because it *was* the
artifact. This is the same failure shape as the entry-point landmine below -- an override that
silently does nothing and reports a clean number -- and `route_variant.py` now raises on any
`_TRACE*` global beside `_TRACE` rather than measuring a no-op.

**cleo's market layer is along for the ride.** On the old band, the same route with the layer
stripped scored +50,639 against +50,707 with it: **+68 coins** on a ~50,000 effect. On band
56063196 the layer and the step-717 terminal handoff together were worth **+139 coins and
flipped zero games** under the previous route -- 42W-45L either way, game for game -- which
fails this file's own acceptance bar on its first clause. It is kept because keeping it is the
smaller diff and it is already tested, not because it earns its place.

Two of its premises looked like they had moved with the tape. Measured, they had not.

`_front_run` predicts an opponent's glut by reading *our own* `_TRACE` a turn ahead, which
reads like a broken inference now that `_TRACE` is one team's route rather than a line many
teams run. It is not, because the mechanism gates itself: it fires only at clone confidence
>= 2, and confidence only rises when the opponent's public farm signature matches ours -- which
happens when they are running our field plan, which is exactly when reading our own `_TRACE`
predicts them correctly. Instrumented over six panel games (wrap `_front_run`, count calls and
appends): **4,302 calls, the gate opened 0 times, 0 orders appended, peak clone confidence 0.**
Against real ladder opponents the mechanism is inert, and the one case where it fires is the
case where its assumption holds.

`agent()` does still hand steps 717+ to cleo's `_terminal_action`, so the route's own last two
rows never execute. That is deliberate, not an oversight: both paths liquidate, but
`_terminal_action` is observation-driven -- harvest standing yield, drop to the shed, sell by
value -- while the route's rows 717-718 are fixed `CARE`/movement plus blanket `SELL`s written
for the farm *its* episode had. After 717 turns against a different opponent, that is not our
farm. The observation-driven controller is the more robust of the two, and its contribution is
inside the measured +68.

**A known defect: the farm can die and never recover.** In 2 of the 87 in-band panel games
the agent banked ~0 and ~12,588 against opponents banking 157,635 and 118,780. Both finished
`DONE`, not `ERROR`, and the panel's `+0` control means these are the ladder results, not a
harness artifact.

The chain is **queue order under cash scarcity**, not a missing re-hire. The engine clears
`farm["hands"] = []` at the end of every day, so all agents re-hire each morning and the
route does queue its `HIRE`s -- but on 29 of its days it queues `BUY_SEED` orders *ahead* of
them. A turn's market queue resolves in order and the engine silently drops whatever the farm
cannot afford. So when the opening leaves the purse thin -- `BUY_PRODUCT WHEAT 43` at turn 1,
then `SELL WHEAT 38` and five `HIRE`s at turn 2, landing at ~6 coins -- the seeds take the
money and the hires fail on a cost of **1 coin** (`_hire_cost` is `fib(hires_today)`, from 1).
A farm with no hands earns almost nothing, so the next morning is poorer still: the lock is
bankruptcy below the price of a single hand. In the worst case 619 of 719 turns were spent
commanding hands that no longer existed, plants decayed 18 -> 9 -> 0, livestock 4 -> 0.

Measured frequency: 3 of 30 games show workforce loss, 1 of 30 is catastrophic. It is worth
~1.1 points of win rate (48.3% -> 49.4% excluding those two games) but a large share of the
mean margin (+5,750 -> +8,989), which is why it shows up as an outlier rather than as a
trend. See `../ai/analysis/gap-diagnosis.md`.

`_fund_labour` in `main.py` addresses this: when the arithmetic says the buys queued ahead of
a `HIRE` would starve it, the hires are lifted past them. Sells keep the front of the queue --
they fund everything behind them, which is the tier-9 lesson and it still binds. It is
**prevention only**: it reorders a queue that already contains a `HIRE`, and does nothing for
a farm already at zero with no `HIRE` queued. Recovery from that state is not implemented and
remains open.

Related, and separate: `main.py` has **no `align_hands`**, unlike `replay_agent.py` and
`route_variant.py`. Every `align_hands` measurement in this file was taken through those
variants, never through the shipped artifact. On healthy games the gap costs almost nothing
(0 idle hand-turns across 30 games); it is the dead-farm games where it compounds.

**Still a screen, not a verdict.** Every panel opponent is a frozen replay that cannot react
to us, and prices here move on both players' volume. See "Measurement discipline" below.

**The repair.** `_front_run` is cleo's anti-clone mechanism: when it detects a mirrored build
it sells a premium line one turn ahead of the clone's expected glut. It began with

```python
orders = list(action.get("market", []) or [])
if len(orders) >= 10:
    return
```

and market queues cap at ten orders. Instrumenting a mirror episode: the function is called
717 times, passes its confidence gate 480 times, and **appends an order 0 times**. Every one
of the 11 turns where stock was actually available sat at exactly 10 orders — so in every
mirror episode instrumented, the tier-9 headline feature was unreachable.

(Against a non-clone the `_CLONE_CONFIDENCE < 2` gate closes first and the slot cap never
comes into play, so this is a statement about mirror matches specifically. Those are the
matches that decide the leaderboard.)

The fix displaces the least valuable SELL rather than giving up — and never a BUY, because
that is the tier-9 lesson and it still binds: sells fund the buys that follow them in the same
queue. Measured against the unmodified agent over 200 both-seat seeds:

```
winrate  62.7% [57.9, 67.3]   W 251 T 14 L 135
paired   fired 115/200 (57%)  mean +656 [+496, +815]   sign p=0.000
```

Regression over the ladder, 12 paired seeds each: broker_bea 95.8%, ledger_lena 95.8%,
slotter_silas 91.7%, rancher_rita 100%, melon_mateo 100%.

Every one of those figures was taken against `closer_cleo` and its reference ladder, which is
not the opposition this competition runs. The repair shipped, cleared its acceptance bar, and
moved the leaderboard by nothing. It stays because it is already in the file and measures
neutral-to-positive, not because it is evidence about the ladder.

Cleo is the right *machinery* to keep, and not for the obvious reason. Standalone bank and
head-to-head strength invert in this game — from the dataset's own `baseline_league.csv`:

| agent | tier | standalone bank | vs closer_cleo |
|---|---|---|---|
| `broker_bea` | 6 | 164,265 | 0-6 |
| `ledger_lena` | 7 | 164,540 | 1-5 |
| `slotter_silas` | 8 | 162,999 | 0-6 |
| `closer_cleo` | 9 | **148,546** | — |

Cleo banks the least of the four and beats all three head-to-head. Anything that optimises
standalone bank is optimising the wrong number.

The route sweep reproduced that lesson one level up. Across ten harvested routes, recorded
bank spanned 132k-167k while panel delta spanned -2,525 to +50,707, and the highest-banking
route of all placed second. Bank is a prior for choosing which routes to *test*. It is never
the selector.

## Provenance and licensing

Tiers 6-9 of the reference dataset are not entirely the dataset author's work, and the
licence is correspondingly split. Read `ai/research/refagents/NOTICE` before reusing any of
it. In short:

- The base85 `_TRACE` is **not** under the MIT grant, and no longer even the dataset's
  content. It is now one team's recorded play (below); what shipped before was the shared
  public meta line, a 712-turn farmer/hand sequence played by 104 distinct teams, which
  belonged to no one team.
- The market/SELL layer, the scheduler and everything written around the plan **are** MIT
  (SPDX-FileCopyrightText: 2026 Rayk Kretzschmar).

### The shipped route's provenance

Recorded here and in the provenance block above the blob in `main.py`, because rule 2.8
obliges a winner to open-source and describe their solution, and reconstructing where a route
came from after the fact is impossible.

| field | value |
|---|---|
| episode | 107046935 |
| team | Sufi Afifi |
| seat | 0 |
| episode seed | 296865885 |
| recorded banks | Sufi Afifi 77,652 / Mohammad Yaser Hussain 49,259 |

That episode is one of our own ranked games: *Sufi Afifi* beat us in it, and the route is the
stream they played from seat 0. The routes this replaced, kept for the record: episode
105183038, team *Ryoya Tsuruoka*, seat 1, seed 1160306773, recorded banks maxout 130,519 /
Ryoya Tsuruoka 130,322; and before it episode 105940728, team *Kaggriculture Agent*, seat 1,
seed 1468242428, recorded banks Mohammad Yaser Hussain 92,988 / Kaggriculture Agent 133,474.

This is **behavioural** provenance: a record of legal public play, not the other team's source
code, which we have never seen. Rule 2.11 makes every episode replay -- "including the actions
taken by your Submission" -- public and downloadable, and 2.6.a permits external data that is
"publicly available and equally accessible to use by all Participants... at no cost". The one
binding constraint is 2.12, No Ingress or Egress: the route ships baked into the file and is
never read at runtime. `tools/bake_route.py` writes that block; do not hand-edit the blob.

The market layer is therefore the part we may modify, and it is also the part that actually
separates tiers 6-9 from each other. Keep the SPDX header on any derived file.

One correction to the dataset's own framing: the manifest says tiers 6-9 share a field plan.
That is false for cleo specifically. `broker_bea`, `ledger_lena` and `slotter_silas` share
farmer-tape hash `6f7868d8`; cleo's is `728e042b`, and it issues 752 market orders against
their 1136-1208. Do not assume the market layer is the only difference.

## Measurement discipline

**This is the most important section in this file.** The project previously accumulated a
long run of benchmark numbers that meant nothing, in three separate ways. All three are now
fixed; do not reintroduce them.

**1. Never benchmark against `pass`.** A "150k vs pass" figure is the standalone proxy, and
the table above shows it inverts against head-to-head.

**1b. And do not benchmark against `closer_cleo` either.** This file used to say "the
leaderboard is full of clones of this tape, so the mirror match is the match that matters."
**That was false**, and it cost a whole phase. `closer_cleo` is a reference-*dataset* agent;
nobody near the top of the ladder runs it. The live meta is a family of 719-action routes
harvested from top players' public episode replays, wrapped in a router that switches
continuation on observable public events. Benchmark against `data/episodes/` -- the opponents we
actually faced -- with `tools/run_panel.py`. The statistics in this section were always right;
for a long time the *opponent* was wrong, which is the same failure one level up.

**2. Always play both seats of every seed.** Seating alone decides individual games — in a
cleo mirror, one seed hands seat 1 a ~3,100-coin win and another is a dead tie, regardless
of the agent. Single-seat comparisons measure seating, not quality.

**3. The seed must reach the configuration.** `run_league.py` used to build its environment
with `configuration={"episodeSteps": 720}` and never pass the seed, so `--seeds` was inert
and every episode was an independent random game (banks ranged 50k-91k run to run). The two
"seats" of a pair were different matches, so nothing was actually paired.

**5. The standing benchmark is live paired self-play against the shipped agent.** Not the
panel -- a replayed opponent cannot respond to a change, so anything that adapts to the
opponent is worthless there by construction, and several results in this file were once read
the wrong way for that reason. `run_league.py --a <candidate> --pool main.py` is the whole
harness; no seat filter is needed, because `--a` is dealt both seats of every seed and the
paired statistic requires both. One episode is about 8 CPU-seconds, so 40 paired seeds costs
under two minutes and there is no reason to screen anything on the panel that could be played
live.

The statistic that works is the **paired margin**: for each seed,
`(me - opp) at seat 0 + (me - opp) at seat 1`. Seating cancels *exactly* in that sum. A
config that changes nothing pairs to exactly 0 on every seed — which is also the harness's
self-test:

```bash
.venv/bin/python tools/run_league.py --a closer_cleo.py --pool closer_cleo.py \
    --games 40 --seeds 9000 --workers 10
# must report: fired 0/40 seeds (0%), mean +0, identical banks
```

Any non-zero paired sum there means hidden nondeterminism, and no result is trustworthy
until that is explained.

Two more controls of the same shape, both verified at 40 seeds, both exactly +0. Run the one
that covers the path a result travelled:

```bash
# the sweep plumbing: route_variant with no route swap and no overrides must be main.py
.venv/bin/python tools/run_league.py --a kaggriculture_agent/route_variant.py \
    --pool main.py --games 40 --seeds 9000

# a change claimed to be inert: the working main.py against the committed one
git show HEAD:main.py > /tmp/main_head.py
.venv/bin/python tools/run_league.py --a main.py --pool /tmp/main_head.py \
    --games 40 --seeds 9000
```

The second is how the drain and `_SUPPLY` corrections were shown to touch nothing while
`_RACE_WEIGHT` was still 0.0, and it is the check to run before believing any edit to the
dormant layer is dead code.

**Mind the structural zeros.** A seed where a variant never fires pairs to exactly 0. That
is an *absent* measurement, not evidence of no effect. Averaging those zeros in inflates `n`
without adding signal, which shrinks the standard error without shrinking the real
uncertainty — the acceptance bar gets easier the more inert seeds you add. So margin
statistics are computed **over firing seeds only**, and fire rate is reported separately. A
config that fires on 3 of 40 seeds cannot move a leaderboard however large its conditional
effect.

**4. Recorded bank does not rank agents either.** The same inversion that makes "vs pass"
useless applies to picking a route out of the panel: across ten harvested routes, bank ran
132k-167k while paired delta ran -2,525 to +50,707, and the highest-banking route placed
second. Bank is how you choose what to *test*; the panel is how you choose what to ship.

**Acceptance bar**, both at 95%: Wilson lower bound on win rate above 50% **and** the
paired-margin CI excluding 0.

### The opponent panel

Kaggle publishes a replay of every episode including each submission's actions -- the competition
rules say so in Section 2.11, and `kaggle competitions replay` serves them. Our own submissions
have played a few hundred ranked games, so our match history is a ready-made panel of real
opponents.

```bash
.venv/bin/python tools/harvest_episodes.py --out data/episodes   # ~29 MB each, reduced and discarded
.venv/bin/python tools/verify_replay.py 'data/episodes/*.json'   # the panel's self-test
.venv/bin/python tools/run_panel.py --a main.py --workers 4

# a harvested route as the candidate, rather than as the opposition
RA_RECORD=data/episodes/107046935.json RA_SEAT=0 \
    .venv/bin/python tools/run_panel.py --a kaggriculture_agent/replay_agent.py --workers 4
RV_RECORD=data/episodes/107046935.json RV_SEAT=0 \
    .venv/bin/python tools/run_panel.py --a kaggriculture_agent/route_variant.py --workers 4
```

**A second, much larger source of opponents.** `georgymamarin/kaggriculture-episodes` is a
public, daily-refreshed collection of the same public episode data -- 100,027 public episodes
with, per seat, the final bank, the **skill rating right after that game**, and prefix hashes
over the action stream. Its small CSVs are mirrored into `../ai/research/corpus/`; the
replays themselves live in monthly parquet shards that nothing here reads yet.

It matters because our own match history can only ever contain opponents at our own rating.
The corpus contains every band, so "which opponents does a candidate have to beat" stops
being capped by our current score. Its rules standing is the same as the replays above:
public episode data under 2.11, external data under 2.6.a, and nothing is read at runtime.
Mind its coverage -- crawling is priority-based, not uniform, so a given team's history may
be near-complete or nearly absent, and per-submission counts must be weighted with
`per_submission_coverage.csv` before being read as frequencies.

`--split a|b` scores only half the band, taking alternating records from the id-sorted list, so
a config chosen on one half can be confirmed on the other. Alternating rather than cutting the
band in two: a submission starts at rating 600 and climbs, so a band's two halves *in time
order* are different opposition -- sampling a band's first 24 games once showed 17W-7L against
the band's true 48.3%. Sweeping many configs against one band and shipping the best is the
selection bias this file already documents one level up.

`--sample N` scores N evenly-spaced records of whatever the other flags selected, applied
last. It exists because screening at scale runs the panel once per candidate and cannot
afford the full band every time. **`--limit` is not its cheap equivalent**: it slices
`records[:n]` after the id sort, so it takes the band's *earliest* episodes -- and a
submission enters the ladder at 600 and climbs, so those are its weakest opposition. Every
number `--limit` produces is biased upward. It is a smoke-test knob; the two flags are
mutually exclusive so a measurement cannot accidentally be run under it.

Selecting a band needs only two fields per record but `json.load` over the whole panel is
~2.3 s, paid on every invocation -- negligible for one run, an hour and a quarter across a
1,800-candidate screen. `run_panel.py` therefore caches those fields in `<panel>/.index.json`,
keyed on the exact set of record basenames, and rebuilds it whenever a record is added or the
file does not parse. Delete it freely; it is a cache, not state.

`--seat 0|1` restricts the panel to episodes where our side held that seat. A candidate that
replays a recorded stream is only that policy in the seat it was recorded in; the flag exists
so a seat-0 route is never scored on games our side played from seat 1. In practice routes
transferred across seats -- the first one tested won 10/12 in the opposite seat -- so the
default is to score on the whole band and read the seat split the panel already prints.

Each record holds both players' action streams, the episode seed, the team names, the seat each
side played, and the banks Kaggle recorded. `run_panel.py` replays the opponent **in the seat it
actually held**, at that episode's own seed, with the candidate in the other seat -- so a route
recorded in seat 0 is never transplanted into seat 1, which would be a different policy.

**A replay row pairs an action with the observation that action produced, not the one it was
chosen from.** Row 1's observation already shows row 1's purchases settled, so the action to take
at `obs.step == i` is raw row `i + 1`, and row 0 is a placeholder. That leaves 719 real actions in
a 720-row replay. `kaggriculture_agent/replay_agent.py` holds the single definition of that
offset (`_ROW_OFFSET`) and `tools/verify_replay.py` imports it, so the panel and its self-test
cannot drift apart. At the correct offset a harvested episode reproduces its recorded banks *to
the coin*; at offset 0 it does not, which is how the bug was found.

**The panel has a free control, and it belongs to one specific agent.** Each record stores what
we scored against that same opponent, seed and seat, so `run_panel.py` reports a `delta`
against it. Replaying **the agent that actually played the band** must come back at exactly
`+0 [+0, +0]` on every game -- the same structural-zero self-test that
`run_league.py --a closer_cleo.py --pool closer_cleo.py` provides. A non-zero delta there means
the harvest, the seed, or the agent is nondeterministic, and nothing downstream is trustworthy.

**The control now points at `main.py` itself.** Submission `56063196`'s 87 episodes are
harvested, and `run_panel.py --a main.py --band 56063196` returns `delta +0 [+0, +0]` on all
87 -- the current artifact reproducing its own ladder games to the coin. That is the live
control; run it before trusting any new panel number.

The three older bands were played by the pre-route-swap submission (cleo's tape plus the
front-run repair), built at 2c16da0 and unchanged through 6b7b1f9, so `git show
2c16da0:main.py` is the control file *for those bands only*. Every new submission re-points
this control at itself once its episodes are harvested.

**Sizing the run.** Memory is the constraint, not cores: one episode holds ~240 MB, and on a
box with under a gigabyte free the run does not fail, it swaps. A full band at one worker is
about eight minutes.

**Its limit, which is real.** A replayed opponent cannot react to us. It issues its recorded
orders on the recorded turns whatever we do, and prices in this game are driven by *both*
players' volume on shared curves -- so every price realised against a replayed opponent is off by
an amount whose sign is not predictable in advance. The panel is a **screen**. The ladder is the
verdict. Do not let it become the new `vs pass`.

### Screening tapes at scale

Selecting a backbone by any property we can read off metadata is now measured dead. Of 60
candidates ranked by the rating their submission carried into the game, **0 beat baseline**
and 0 had more games flipped to a win than to a loss. Correlating those 60 against their
static features (Spearman, n=60) says why:

| feature | rho vs panel win rate |
|---|---:|
| episode_id (recency) | **+0.591** |
| sell units | +0.330 |
| pre-game rating | **-0.267** |

Rating is *anti*-predictive. By era the panel win rate runs 90xxxxxx 11.2%, 91xxxxxx 11.3%,
92xxxxxx 18.7%, 93xxxxxx 20.8%. Whatever makes a tape good is not in any metadata we hold,
and the only selector known to work is a panel run -- so the answer is to stop proxying and
screen at scale, ordering the pool by the one feature that correlates.

The pool is 1,834 tapes: 600 September episodes sampled evenly per day from the on-disk
shard, both seats, plus the opponent tape from all 634 clean records of our own match
history. No rating filter, deliberately.

**It is not 1,834 independent draws.** Hashing every candidate's 719-action stream, those
tapes hold **1,556 distinct (line, seat) policies**, and the largest single line is **131
tapes -- 7.1% of the pool**, drawn from both sources across five days. The meta has
converged that far: two different players submitted byte-identical streams. Screening
without collapsing that would break the funnel and not merely slow it, because a 131-tape
family scores identically by construction and would take up to two thirds of Stage 1's 200
survivors. `../ai/analysis/dedupe_tapes.py` keeps one representative per family, the lowest
episode id, and carries `family_size` forward -- a line 131 people play is a different claim
from a line one person played.

**The family key is (hash, seat), never the hash alone.** A stream is only a policy in the
seat it was recorded in. 52 of these streams occur in *both* seats, the dominant line among
them (72 tapes at seat 0, 59 at seat 1), and those are two different candidates; keying on
the hash would collapse them and leave one seat of each never screened.

A **staged funnel** keeps that affordable -- each stage widens the panel and narrows the
field, reading the previous stage's survivors:

| stage | candidates | panel | keep |
|---|---:|---|---:|
| 0 pilot | 20 | full selection band, seat-matched | gate, not a cut |
| 1 coarse | 1,537 distinct lines | 6 records | top 200 |
| 2 medium | 200 | 40 records | top 25 |
| 3 full | 25 | all 314 selection records | top 3-4 |
| 4 holdout | 3-4 | band `56119603`, untouched until here | ship bar |

Stage 1 screens 1,537 rather than 1,556 because the pilot already scored 19 of those
families at full panel width, and re-measuring a line at six games would be a worse
measurement of something already known.

Stage 3's field was widened from 25 to 31 by adding every tape a current top-50 leaderboard
team repeat-plays. That selector is **not** the dead "selection by rating" track: that one
ranked on `rating_N` stamped on the episode -- post-episode, so it selected games the player
won -- restricted to pre-rating >= 2900, all from Aug 7-16. Leaderboard standing is a property
of the *player*, measured today, over the full range, with no per-game leakage. It earned its
place by falsifying something: five of the six top-team tapes scored *below* baseline, binghua
(#6, LB 2994) worst of all at 9.2%, which is how we learned that a reactive team's trace is
not a usable tape.

The funnel ran 1,537 -> 200 -> 25 (+6) -> 4 -> 1, with 0 self-exclusion misfires and 0 agent
errors at every stage.

Three rules make the funnel mean something.

**Two panels, and a line between them.** Every screening stage draws from band `56063196`;
nested subsets of one band are all one selection process. Band `56119603` is a **protected
holdout** and is not read until the final 3-4 candidates. Screening ~1,800 tapes and shipping
the maximum selects on noise -- the holdout with a paired McNemar test at p<0.05 is the only
thing standing between the funnel and a noise winner, and it can only be spent once. Ending
with nothing to ship is an acceptable outcome.

**A candidate's own source episode is always dropped.** That game is the candidate's own
recording played back against itself. The drop used to apply only on the corpus panel; with
our own harvested records as candidates the source episode can land in the own-band panel
too, so it is now unconditional and **fire-counted** against the baseline's record list. An
override that silently does nothing still reports a clean number -- that is exactly how a
tautological control got shipped once already, and a count that never fires is not evidence
that nothing needed dropping.

**Stage 1's ordering is a recall filter, not a strength ranking.** Six games admit seven
distinct win counts, so ties are enormous and *margin* does nearly all the ordering -- and
margin against a frozen opponent is substantially a volume-suppression proxy. Fine for
deciding what survives; not evidence about any candidate. Nothing from stage 1 or 2 belongs
in a report.

Each per-candidate run is cached under `screen_work/<tag>/` beside a `.meta.json` naming the
command that produced it, so a six-hour stage survives an interruption and a 6-record result
can never be served to a 40-record stage.

## What the live meta actually runs

Read this before assuming anything about the opposition. Decoded from public Kaggle notebooks
(`RESOURCES/notebooks_from_other_participants/`), not from their prose.

The top of the ladder replays **719-action routes harvested from other players' public episode
replays**, selected at runtime by a small router. One published artifact embeds six complete
routes and switches between them on which town shop unlocked and when:

| route | diverges from default at step | differing steps |
|---|---|---|
| `yarn_fast` | 88 | 577 |
| `farm_fast` | 120 | 262 |
| `yarn_second` | 153 | 561 |
| `yarn_third` | 216 | 498 |
| `bakery_capital` | 185 | 185 |

That is the adaptivity `closer_cleo`'s fixed tape lacks. The opening has converged -- one notebook
measures 26 of 30 top teams sharing the same 1-COW/4-SHEEP core -- so the edge lives entirely in
continuation and market execution.

Its production line beats ours everywhere:

| line | published route | `closer_cleo` |
|---|---:|---:|
| SELL STRAWBERRY | 432 | 270 |
| SELL FERTILIZER | 400 | 236 |
| SELL MILK | 335 | 230 |
| SELL WHEAT | 326 | 191 |
| SELL WOOL | 179 | 164 |
| SELL CARROT | 57 | 0 |
| SELL MELON | 72 | 132 |
| **BUY_PRODUCT WHEAT** | **105** | **275** |
| **BUY_SEED WHEAT** | **140** | **68** |
| BUY_ANIMAL COW / SHEEP | 11 / 4 | 8 / 6 |

The structural difference is feed. It **grows** wheat (140 seeds, 105 bought) and sells 326 units
net; cleo buys 275 into the sqrt/0.80 scarcity side and grows 68. That is a large cash gap before
any market-layer subtlety.

Neither route places a single `GOOSE`, which is consistent with -- not evidence against -- the
egg findings recorded below.

**Rules position.** Using these replays is contemplated by the competition rules: Section 2.11
states that a replay of each episode "which includes the actions taken by your Submission" may be
publicly available and downloadable; 2.6.a permits External Data that is "publicly available and
equally accessible to use by all Participants... at no cost"; 2.6.b permits it "unless
specifically prohibited by the Host", and no such prohibition appears. 2.5.d bans *private*
sharing and explicitly blesses public sharing. The one binding constraint is **2.12, No Ingress
or Egress** -- a submission may not pull in or send out anything at runtime, which is the same
self-containment rule this file already enforces. Section 2.8 obliges a winner to open-source
their solution, so record provenance (episode id, team, seat) for anything reused.

## What has been tested

### The route backbone

This sweep is **superseded** for the current artifact: it selected 105940728 on band 55969317,
and the route that shipped after it (105183038) was selected later out of the public corpus and scored
on band 56063196 -- see *What ships today*. The table is kept because a selection record is
worth keeping.

Ten harvested routes, chosen as the highest recorded bank per team across all 276 records,
each scored as our candidate against the full 92-game latest band. Every route replays through
`kaggriculture_agent/replay_agent.py`; the sweep is the pure route with no market layer.

| route | team | seat | bank | win rate | paired delta |
|---|---|---:|---:|---:|---|
| 105940728 | Kaggriculture Agent | 1 | 133,474 | **95.7%** | **+50,707** (with layer) / +50,639 |
| 105649651 | Hiro Nomo | 1 | 148,088 | 96.7% | +42,567 [+37,886, +47,248] |
| 104737135 | Milan Leonard | 1 | **167,489** | 91.3% | +34,777 [+29,768, +39,787] |
| 104960576 | LLE | 0 | 132,460 | 83.7% | +24,331 [+19,928, +28,734] |
| 104653437 | Kameron Green | 1 | 136,307 | 87.0% | +22,309 [+16,898, +27,721] |
| 104972731 | Pranjal Ranjan | 1 | 148,880 | 67.4% | +15,590 [+11,542, +19,637] |
| 104650099 | Kole Duncan Robertson | 1 | 131,980 | 59.8% | +14,984 [+10,159, +19,809] |
| 105512381 | Tim McGarvey | 0 | 138,050 | 33.7% | +123 [-4,445, +4,691] |
| 104968408 | Thu Nguyen | 0 | 147,375 | 41.3% | -1,020 [-6,049, +4,008] |
| 105442586 | Hawkeye | 0 | 136,915 | 23.9% | -2,525 [-8,068, +3,018] |

Read the bank column against the delta column: they are close to unrelated. That is the
finding, not the winner.

**The two things checked before baking anything.** A route replayed off its own episode must
still be executable: `align_hands` (which pads or trims the hand list to the hands the episode
actually has) fired **0 times in 719 turns** across four games with the winning route, so its
measured strength is the route itself and not a repair layer. *That check was run through
`route_variant.py`, and it does not describe the shipped artifact* -- `main.py` has no
`align_hands` at all. Re-measured on band 56063196 the shipped file mismatches its hand list
on 3 of 30 games, always as surplus commands the engine drops, never as an idle hand we own;
the one game where it runs away is the dead-farm case above. And a route must not be
seed-locked: the engine's seed drives only weed spawns and the town's shop-unlock draw, so a
route transfers, which the first probe confirmed at +21,329 in the seat opposite the one it
was recorded in.

**Why there was thought to be no event router -- and what a larger sample says.** This file
used to conclude that a continuation tree was not worth building. That conclusion was drawn
from our own 276 harvested records: they fall into lineage families sharing exact action
prefixes, the largest 26 routes identical through step 88, but the family was headed by
104972731 at +15,590 and **both leading routes had zero siblings**, so a tree would sit on a
backbone starting ~35,000 behind.

**That was a small-sample result and it does not survive.** Measured over 92,342 seat-games
in the public corpus (`georgymamarin/kaggriculture-episodes`, post-Aug-15 engine), the ladder
shares one opening across **30,255 seat-games**, and 14,032 are still byte-identical at turn
100. Families do not thin out until ~turn 300. The old reasoning was sound for 276 records;
the sibling scarcity was an artifact of the sample, not a property of the ladder.

What the corpus also shows is that the top of the ladder is **not** running a fixed tree of
719-action routes. Grouping by `submission_id` at rating >=2600, a single submission emits a
distinct action stream in **every game** by turn 719 (0 of 6 submissions frozen past turn
200), and the divergence lands in the market/purchase queue with `farmer` and `hands`
identical. The structure to copy is a frozen backbone plus a *reactive* endgame, not a router
over more tapes. See `../ai/analysis/gap-diagnosis.md`.

### Against opponents that react

The panel cannot test one thing: a replayed opponent never responds to us, so a fixed
719-action route might be collapsing against reactivity in a way no panel game can show. The
reference ladder is the wrong opposition for predicting rank -- that is this file's first
lesson -- but it *is* reactive, so a collapse there would be real evidence even though a win
there is not. `main.py`, 12 paired seeds each, both seats:

| opponent | record | paired margin | bank, us vs them |
|---|---|---|---:|
| `closer_cleo` | 24-0 | +81,624 [+74,432, +88,817] | 110,126 vs 69,313 |
| `broker_bea` | 24-0 | +75,305 [+72,771, +77,838] | 97,315 vs 59,663 |
| `ledger_lena` | 24-0 | +73,306 [+70,542, +76,070] | 96,268 vs 59,615 |
| `slotter_silas` | 24-0 | +72,365 [+69,904, +74,825] | 95,597 vs 59,415 |
| `rancher_rita` | 24-0 | +228,392 [+210,815, +245,969] | 131,056 vs 16,860 |
| `melon_mateo` | 24-0 | +285,298 [+260,572, +310,025] | 151,995 vs 9,346 |

144-0, every fire rate 12/12, every sign test p=0.000. **Do not read this as strength.** It is
one negative result: the frozen route does not fall apart when the opponent reacts. For scale,
the agent this replaced beat stock cleo by +656 on the same harness.

### Waking the dormant market layer

`main.py` inherited a price-aware sell controller that has never been live: `_RESERVE = {}`
makes `_plan_sells` return `[]` unconditionally, and `_RACE_WEIGHT = 0.0` short-circuited
`_race_factor`. Everything downstream -- `_reserve_price`, `_remaining_drain`,
`_opponent_scale`, `_count_driver`, the `_SUPPLY` blob -- was unreachable. Two bugs were
hiding in there, and both pushed the same way: they made an oversupplied product look
absorbable, which is precisely the judgement the layer exists to make.

**The drain model was wrong by about 4.7x over a season.** `_remaining_drain` ticked the town
center every 12 steps with multipliers rising to 4x by day 20. The engine ticks it every 24
steps at a flat one unit (`townCenterSellInterval` 24; there are no day multipliers). It also
deduplicated `unlocked_shops`, which the engine draws **with replacement** -- a repeated shop
is real extra demand. `tests/test_town_drain.py` now checks the function against a replay of
the engine's own consumption loop at the eight-instance cap, where nothing further unlocks and
the model has no forecast term left.

**`_SUPPLY` was calibrated to a field plan replaced twice since.** It holds realized sell
volume, not the plan's nominal quantities -- the route carries 78 SELL orders of quantity
1000, which the engine clamps to whatever the shed holds, so nominal 17,282 WHEAT is 305 units
in fact. `tools/measure_supply.py` regenerates it by counting committed units in self-play:

| item | shipped blob | measured under this route |
|---|---:|---:|
| WHEAT | 847 | 305 |
| FERTILIZER | 213 | 351 |
| CARROT | **0** | 84 |
| EGG | **0** | 78 |
| MELON | 119 | 72 |
| MILK | 227 | 245 |
| WOOL | 164 | 161 |
| STRAWBERRY | 269 | 249 |

Carrot and egg were invisible to the layer entirely. Re-run this whenever `_TRACE` changes.

**`_RESERVE` is dead, and the reserve price is not why.** `_market_agent` does not *add* the
controller's sells -- it **strips** the route's own SELL orders for any item in `_RESERVE` and
replaces them. Every single-item takeover loses, and frac 0.0 and frac 0.5 measure nearly
identically, so it is the rescheduling that costs, not the price. 12 paired seeds each:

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

**That is the most useful result in this section.** The route's sell *timing* carries most of
the agent's value, and any component that reschedules it loses catastrophically. Wheat and
wool are feed and the premium line; taking either away from the plan starves or bankrupts it.

**The live knobs, on the shipped route**, 12 paired seeds, `RV_SET` over `route_variant.py`:

| config | paired margin | reading |
|---|---:|---|
| `_RACE_WEIGHT=1.0` | +61 [+9, +114] | the only positive |
| `_PROMOTE_AFTER={"WHEAT":240}` | fired 0/12 | `_PROMOTE_IF_OPP_MONEY` is tested first |
| `_PROMOTE=[]` | fired 0/12 | empty means all, as documented |
| `_PROMOTE_IF_OPP_MONEY={}` | -462 | the wheat "trap" is load-bearing; leave it |
| `_SORT_KEY=gross` | -388 | old cleo verdict reproduces, smaller |
| `_SORT_KEY=unit` | -1,103 | same |
| `_SORT_SELLS=False` | -2,806 | |
| `_SELLS_FIRST=True` | -13,996 | same |

Two entries in "Older results" are corrected by this. `_PROMOTE_AFTER` is not merely
untested -- for WHEAT it is **unreachable**, because `promotable` tests
`_PROMOTE_IF_OPP_MONEY` first. And `_RACE_WEIGHT` was not "no effect": it was reading a glut
ratio computed from a 4.7x-inflated drain against a supply model with two products at zero,
which pins the glut term at zero whatever the weight.

**`_RACE_WEIGHT = 1.5` now ships.** Swept 0.75 to 5.0 on band 9000; the peak is at 1.5 and it
decays either side (2.0 +11, 3.0 +19, 5.0 -54). Confirmed on a fresh seed band it was not
selected on:

```
band 20000, 120 paired seeds, main.py vs the previous main.py
  winrate  77.9% [72.3, 82.7]   W 187 T 0 L 53
  paired   fired 120/120 (100%)   mean +56 [+40, +72]   sign p=0.000
```

Waking it also puts `_remaining_drain`'s 720-step loop on the live path for the first time,
which matters because a step over `actTimeout` forfeits the episode. Measured over a full
season: 0.06 ms mean, 0.23 ms p99, 0.39 ms worst call, 0.08 s of agent time for the whole
episode. Against a 1 s per-step budget there is no exposure.

Clears the acceptance bar on both statistics, out of sample, at n=120. **And it is worth
0.06% of a 92,000 bank.** The median winning margin in an elite game is 2,496 coins; +56 is
about one fortieth of that. It is free and it is real, and nobody should read it as progress
toward the top of the ladder. A 40-seed run on band 12000 gave +36 [-10, +81] -- the same
effect, simply underpowered, which is what an effect this small looks like at n=40.

### The field plan may only be added to, and adding to it does not help

`_RESERVE`'s -231,873 rules out the "shift a sell, change a quantity" mutations an offline
route search would naturally use: rescheduling is lethal. The only safe operator is additive,
and there is room for it -- the route leaves 6,201 of its 7,190 market slots empty, and 300 of
its 719 steps issue no market order at all.

`kaggriculture_agent/flush_variant.py` measures the ceiling of that operator: append a SELL
for everything the shed still holds, every step, in the free slots.

| flushed items | paired margin, 20-40 seeds |
|---|---:|
| everything | **-292,346** [-305,199, -279,494] (bank 13,098 vs 159,271) |
| all but WHEAT and FERTILIZER | -1,475 [-1,901, -1,048] |
| MILK, WOOL | -735 [-1,203, -266] |
| STRAWBERRY, MELON | -781 [-1,157, -404] |
| CARROT, TOMATO, EGG | +27 [-0, +54], sign p=0.359 |

Flushing wheat and fertilizer is suicide -- they are feed and inputs, not surplus, the same
mechanism as `_RESERVE={"WHEAT"}`. Excluding them, the best additive flush available is
indistinguishable from zero, so **there is nothing here to hill-climb**: the aggregate
direction is negative and a search would be left chasing per-step effects of tens of coins,
each needing hundreds of seeds to separate from noise.

Note what this does *not* establish. Only the maximal operator was measured -- flush
everything, every step. A flush added at one well-chosen step was never tested, and the
`CARROT, TOMATO, EGG` row is the one cell consistent with a small positive that 20 seeds
cannot resolve. The direction is ruled out in aggregate, not proven optimal point by point.

### The reference ladder scheduler is not a viable base

`policy_variant.py` drives `rancher_rita.act(obs, policy)`, the observation-driven scheduler
tiers 0-5 share, and 18 of the 47 POLICY keys it reads are set by no shipped tier. The
attraction is that it *reacts*, where a tape cannot. Measured against `main.py`, it starts
229,190 paired margin behind, and every direction that scales it up makes it worse:

| POLICY | our bank | paired margin |
|---|---:|---:|
| stock `rancher_rita` | 15,478 | -229,190 [-246,917, -211,464] |
| `land=12, hands=16` | 27 | -285,943 |
| `harvest_asap, max_sell_orders=10, max_orders=20` | 13,004 | -252,905 |
| `fertilize_crops, fert_stock=20, collect_fertilizer` | 824 | -335,969 |
| `land=12, hands=16`, strawberry/wheat, `harvest_asap` | 0 | -311,805 |

Three of the four collapse the farm to a bank near zero. The scheduler sits on a narrow ridge
its shipped POLICY was hand-tuned onto, and scaling any input starves it. Coordinate descent
over POLICY is not going to find 229,000 coins.

### Panel baseline, before the route swap

The `main.py` that shipped through Phase A -- cleo's tape plus the front-run repair -- scored
by `tools/run_panel.py` against the opponents the current submission actually faced:

```
band latest: submission 55969317  (92 records)

  candidate   38W 0T 54L   winrate  41.3% [31.8, 51.5]
  margin      mean -4,547 [-9,297, +203]
  delta       mean     +0 [+0, +0]        <- control: exact reproduction, all 92
    seat 0: 25/53 wins    seat 1: 13/39 wins
```

Roughly at equilibrium for this rating band, which is what rating-aware matchmaking produces --
so a near-50% panel result is the expected state, not an achievement. The signal is in the
spread: the worst matchups lose by 41k to 53k against opponents banking 100-130k where we bank
50-86k. Those are the meta routes, and they are what a candidate has to beat.

**Do not pool rating bands.** The panel spans four submissions, and matchmaking gave each the
opposition its score deserved. Our first submission scored 379.2 and drew opponents the current
agent beats **19-0 at +116k a game**. Pooling all 274 records moved the headline margin from
-4,547 to **+4,982** and flipped its sign:

| source submission | n | winrate | margin | delta control |
|---|---:|---:|---:|---|
| front-run repair (887.8), current | 92 | 41.3% | **-4,547** | **exact +0** |
| harvester v3 (897.9) | 102 | 45.1% | -3,098 | +22 |
| harvester v2 (940.6) | 61 | 52.5% | -1,673 | +1 |
| harvester v1 (379.2) | 19 | **100.0%** | **+115,867** | +125,042 |

`run_panel.py` therefore defaults to `--band latest` and always prints this table. Pooling bands
is the same error as averaging structural zeros: it inflates `n` with games that carry no
information about the opposition we actually face.

The `delta` control is only meaningful for episodes the candidate itself played. Against the
other bands it is not a control at all -- it measures the current agent against an older one.

### Older results, measured against the wrong opponent

Everything below was measured against `closer_cleo`, before the panel existed. The statistics are
sound; the opponent was not representative of the ladder, so treat these as facts about cleo
rather than as evidence about competitiveness. The front-run repair in particular cleared this
bar and moved the leaderboard by nothing.

Recorded so the next session does not repeat it. All figures are paired margin against a
stock `closer_cleo.py` clone, mean over firing seeds with a 95% CI.

| config | n seeds | fire rate | paired margin | verdict |
|---|---|---|---|---|
| `MV_DISPLACE=1` | 200 | 57% | **+656 [+496, +815]** | **shipped** |
| shipped `main.py` vs itself (mutual displacement) | 40 | 0% | exactly +0 | symmetric, no self-harm |
| `_SORT_KEY='unit'` | 20 | 100% | -3043 [-3846, -2240] | much worse |
| `_SELLS_FIRST=True` (tier-8 behaviour) | 20 | 100% | -1764, sign p=0.000 | worse |
| `_SORT_KEY='gross'` | 20 | 100% | -1626 [-2044, -1208] | worse |
| `_RACE_WEIGHT` 0.5 / 1.0 / 2.0 | 20 | 85-100% | -7 / +1 / -16 | no effect |
| `_FRONT_RUN_HORIZON` 2/3/5, alone | 4 | 0% | exactly +0 | inert |
| `_FRONT_RUN_HORIZON` 2/3/6, with displace | 40 | 65% | +567 / +595 / +494 | no gain over horizon 1 |
| `_SHED_PRESSURE=40` | 20 | 0% | exactly +0 | never binds |
| `_RAMP_START=480`, `_RAMP_END=700` | 40 | 0% | exactly +0 | never binds |
| goose/egg field plan, `feed_float_days=16` | 4 (probe) | — | bank 7,496 vs cleo's 138,866 | flock deadlocks at 11 |
| goose/egg field plan, `feed_float_days=4` | 4 (probe) | — | bank 0 | herd starves, reproduces rita's own lesson |
| goose/egg field plan, coop `share=1.0` | 4 (probe) | — | bank 5,675 | 25 coops carry *fewer* birds than 12 |

Three things worth keeping from that table. `_SORT_KEY='impact'` is a genuinely good default
and both alternatives are far worse. The `_SELLS_FIRST` row is the tier-8-loses-to-tier-9
lesson reproduced from scratch. Both reproduce on the current route, in sign, at a smaller
size.

The `_RACE_WEIGHT` row is **withdrawn**. It read "no effect" because the glut term it scales
was pinned at zero by a drain model inflated 4.7x and a supply model missing two products
entirely — see "Waking the dormant market layer". With both corrected it is worth +56
[+40, +72] at 1.5, and it now ships at that value. Recorded here as the cost of measuring a
knob without first checking the constants it reads: a null result from a miscalibrated model
is not a null result about the knob.

Raising the front-run horizon does not help even once displacement unblocks it, so it stays at
its default of 1.

## The egg thesis, and why it died on the feed/land tradeoff

Recorded because the market analysis behind it is sound and reusable, while the agent that was
supposed to exploit it is not.

Total revenue from selling N units into a fresh market, computed from the engine's own
`MARKET_PARAMS`:

| product | 100 units | 500 | 1200 | 2000 | avg @2000 |
|---|---|---|---|---|---|
| **EGG** | 4,371 | 20,504 | 47,399 | **77,221** | **$39** |
| **WHEAT** | 2,193 | 10,313 | 23,843 | 39,043 | $20 |
| MELON | 21,721 | 26,827 | 27,527 | 28,327 | $14 |
| FERTILIZER | 9,010 | 25,052 | 25,752 | 26,552 | $13 |
| WOOL | 7,969 | 8,369 | 9,069 | 9,869 | $5 |
| MILK | 6,205 | 6,605 | 7,305 | 8,105 | $4 |
| STRAWBERRY | 3,847 | 4,247 | 4,947 | 5,747 | $3 |

Egg and wheat are the only two products with `above_func: log` at `above_target: 0.20`. Their
revenue keeps climbing with volume; everything else saturates, and strawberry's entire lifetime
addressable market is under $6k. The tape's sell mix is strawberry 270, fertilizer 236, milk
230, wheat 191, wool 164, melon 132 — **zero eggs** — so four of its five lines are the
saturating products, and in a mirror both sides double the volume onto the same curves.

**The price half of the thesis is confirmed.** A probed goose farm sold 380-417 eggs at a
realised average of **$42.6-43.1**, matching the table's prediction at that volume.

**The production half fails.** The authored scheduler cannot bootstrap a goose flock. Three
probes, each varying a different suspected constraint, all land an order of magnitude below the
~40 birds the thesis needs:

| probe | live geese, day 20 | final bank (vs cleo) |
|---|---|---|
| rita's rails unchanged (`feed_float_days=16`, coop `share=0.5`) | 11 of a targeted 40 | 7,496 vs 138,866 |
| feed reserve cut to 4 days (plus 4 other rails loosened) | 0 — herd starved | 0 |
| coop cap lifted (`share=1.0`, 25 coops built by day 10) | 6 | 5,675 vs 135,767 |

The three rule out the easy explanations in turn. **Action budget is not the constraint** — the
scheduler builds the structures it is asked for, 40 coops against `fallow_finn` and 25 by day 10
once `share` allows it. **Wheat price is not the constraint** — the flock caps at exactly 11
against both opponents, identically, and against `fallow_finn` wheat never leaves its $25 base.
**No single rail is the constraint** — loosening the feed reserve reproduces `rancher_rita`'s own
manifest lesson verbatim (bankrupt early, herd starves, score zero), and lifting the coop cap
makes things *worse*, not better.

That last result is the informative one, and the scheduler's own comment predicts it: "Never
pave over every tile: an animal eats a wheat unit a day, and that wheat has to be grown
somewhere." Coops and wheat compete for the same tiles. More coops means less feed land, which
means a costlier flock, which means fewer geese affordable — 25 coops carried *fewer* birds than
12 did. The binding constraint is the coupled feed/land/capital economy, not any one number in
`POLICY`, so it is not reachable by the policy sweep this axis was opened to run.

Single-variable attribution beyond that was not pursued: with every probe landing at 0-11 birds
against a requirement of ~40, the authored scheduler's economy is the wrong vehicle and the
sweep was called off rather than run. A future attempt at eggs needs a financing and feed model
the ladder does not have — buying feed rather than growing it, which changes the tile arithmetic
entirely.

`kaggriculture_agent/policy_variant.py` is kept regardless. It is a verified no-op over the
ladder scheduler and it is the cheap way to test any future field plan.

The mutual-play row matters for what actually gets submitted. The leaderboard will hold patched
clones as readily as stock ones, and two agents contending for the same slot is a different game
from one taking it off a passive opponent. It comes back exactly symmetric — identical banks,
every seed pairing to zero — so the fix gains against a stock clone and costs nothing against a
copy of itself. Note that displacement is gated on `_CLONE_CONFIDENCE >= 2`, so it is live only
in mirror matches; against the tiers 4-8 ladder the gate stays shut and the agent is stock cleo.

## Layout

```
main.py                          the submission (self-contained; see "Building" below)
closer_cleo.py                   tier-9 reference agent: the tape and the market layer
kaggriculture_agent/             original heuristic agent (constants, economy, planner, ops, brain)
  market_variant.py              parameterised market layer over the cleo tape, for sweeps
  policy_variant.py              parameterised field plan over the authored ladder scheduler
  replay_agent.py                replays a harvested action stream, as opponent or candidate
  route_variant.py               a harvested route under main.py's market layer, for sweeps
  flush_variant.py               main.py plus an unconditional flush; the additive-only probe
  tape_variant.py                earlier tape-replay variant wrapper
agents/                          historical experiments (harvester v0-v4)
tools/run_league.py              paired both-seat league harness (reference agents)
tools/run_panel.py               scores an agent against the real opponents we faced
tools/harvest_episodes.py        pulls our ranked episodes, keeps both action streams
tools/verify_replay.py           panel self-test: a replay must reproduce its own banks
tools/bake_route.py              writes a harvested route into main.py's _TRACE, with provenance
tools/corpus_records.py          pulls action streams out of the public corpus's replay shards
tools/measure_supply.py          regenerates main._SUPPLY from the shipped route's realized sells
tools/build_submission.py        flattens kaggriculture_agent/ into a single-file main.py
tests/                           engine-constant parity, agent robustness, endgame liquidation
data/                            replays and model weights (gitignored, large)
  episodes/                      harvested opponent records, one json per episode
  corpus/                        public corpus replay shards (replays_*.parquet)
  corpus_routes/                 candidate backbones extracted from those shards
  corpus_sept/                   September tapes extracted for the scale screen
  corpus_new/                    later corpus shards (replays_2026-08b, replays_2026-09)
  corpus_top50/                  tapes repeat-played by current top-50 leaderboard teams
```

The screening funnel itself lives outside the repository, in `../ai/analysis/`:
`pick_september.py` builds candidate pools, `dedupe_tapes.py` collapses them to one
representative per distinct line, `screen_backbones.py` drives `run_panel.py` once per
candidate, and `promote.py` carries one stage's survivors into the next. They are
measurement scaffolding, not project source, and nothing they produce ships.

`kaggriculture_agent/` is written flatten-safe: modules may import only the standard library
and siblings by absolute name, which `build_submission.py` strips.

## Sweeping the market layer

`closer_cleo`'s market layer is already fully parameterised, and several knobs ship at
neutral or disabled values (`_RESERVE = {}`, `_PROMOTE_AFTER = {}`). `_RACE_WEIGHT` no longer
does: it ships at **1.5** since the drain model and `_SUPPLY` were corrected -- see "Waking
the dormant market layer".
`kaggriculture_agent/market_variant.py` rebinds them rather than reimplementing anything, so
the tape, clone detection and terminal handling stay byte-identical to the reference.

Config travels by environment variable because `mp.Pool` forks — mutating a module global in
the parent never reaches the workers. One league invocation per config:

```bash
.venv/bin/python tools/run_league.py --a kaggriculture_agent/market_variant.py \
    --pool closer_cleo.py --games 40 --seeds 9000 --workers 10 \
    --env MV_SET=_RACE_WEIGHT=1.0
```

`MV_SET` accepts any constant in `closer_cleo`, comma-separated, coerced to the type the
constant already holds (tuples and dicts as JSON). An unknown name raises rather than being
silently ignored. `MV_DISPLACE=1` additionally enables the front-run repair described below.

With no overrides the variant is a verified no-op: it reproduces stock cleo's banks and
win/tie/loss split exactly, which is the control every sweep should start from.

To sweep the layer as it actually ships -- on the harvested route rather than cleo's tape --
use `route_variant.py`'s `RV_SET`, which rebinds any constant in `main.py`:

```bash
RV_SET=_RACE_WEIGHT=1.5 .venv/bin/python tools/run_league.py \
    --a kaggriculture_agent/route_variant.py --pool main.py --games 40 --seeds 9000
```

`RV_RECORD` is optional, and leaving it out is the control that makes every `RV_SET` number
readable: with no route swap and no overrides the variant must pair to **exactly +0** against
`main.py` (verified, 40 seeds). Without it a broken rebind and a knob that does nothing report
the same "fired 0/40, mean +0".

**`_SUPPLY` is calibrated to `main.py`'s own route.** An `RV_RECORD` sweep replaces the route
but not the constant, so the supply model is stale for exactly that run. Regenerate it with
`tools/measure_supply.py` against the route under test, or read the result knowing which half
of the glut ratio is wrong. That is the same stale-calibration trap that kept `_RACE_WEIGHT`
reading as inert for a whole phase.

## Sweeping the field plan

A second, independent axis. Tiers 0-5 of the reference dataset share a **byte-identical**
scheduler -- md5 `9210a779009d` over all six files -- and differ only in a `POLICY` dict, whose
entry point already takes it as a parameter (`def act(obs, policy)`). So a field-plan variant is
also a rebind rather than a reimplementation, and `kaggriculture_agent/policy_variant.py` does
for `POLICY` what `market_variant.py` does for the market constants:

```bash
.venv/bin/python tools/run_league.py --a kaggriculture_agent/policy_variant.py \
    --pool closer_cleo.py --games 40 --seeds 9000 --workers 4 \
    --env PV_POLICY='{"animals": ["GOOSE"], "animal_target": {"GOOSE": 40}}'
```

`PV_POLICY` is a JSON object merged onto the loaded `POLICY`; nested dicts merge key by key,
lists and scalars replace. The 47 keys the scheduler actually reads are scraped from its source
at import, and an unknown key raises rather than being silently ignored -- a typo in a sweep
otherwise produces a whole table of meaningless rows. With no override it is a verified no-op
against `rancher_rita`: identical banks, every seed pairing to exactly 0.

Note this scheduler is cleanly MIT with an SPDX header, unlike the tape's `_TRACE`.

**Mind the worker count.** One episode is about 3s and 240 MB resident. On a 7 GB box
`--workers 12` exceeds RAM, and the run does not fail -- it swaps, and 12 episodes that should
take 13s sit at 1% CPU for a quarter of an hour. Size `--workers` against free memory, not
against `nproc`.

## Running and building

```bash
.venv/bin/python -m pytest tests/ -q                    # parity, robustness, the baked route
.venv/bin/python tools/bake_route.py \
    --record data/episodes/107046935.json --seat 0       # rewrite main.py's field plan
tar czf submission.tar.gz main.py                       # the submission is that one file
```

`tools/build_submission.py` flattens `kaggriculture_agent/` into a single file. That is the
build for the original heuristic agent and is not what ships; the submission is `main.py`
alone.

**A submission must be self-contained.** `../ai/analysis/errors/104635987.json` is a real Kaggle failure:
`FileNotFoundError: closer_cleo.py not found`, from an agent that loaded the tape at runtime.
Embed the base85 `_TRACE` inline the way `closer_cleo.py` does; never import it at inference.
Verify the built artifact from a directory containing nothing else, so no loader path can
silently rescue it:

```bash
mkdir -p /tmp/iso && tar xzf submission.tar.gz -C /tmp/iso && cd /tmp/iso
python -c "from kaggle_environments import make; \
    e=make('kaggriculture', configuration={'episodeSteps':720,'seed':9000}); \
    e.run(['main.py','main.py']); \
    print([s.reward for s in e.steps[-1]], [s.status for s in e.steps[-1]])"
# both seats DONE, first action non-PASS, and a mirror pairs to an exact tie
```
