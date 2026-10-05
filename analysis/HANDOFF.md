# Handoff — 2026-09-08 09:51 IST

## Ladder
Submission `56063196` at ~1837-1854. **Nothing new submitted.** Anchor unchanged.

## Repo state — IMPORTANT
Three commits pushed to all four private mirrors (GitHub/GitLab/Codeberg/Bitbucket),
all at `5ca5451`:
- `d0d115c` labour-funding guard + entry-point fix + tests
- `c47caae` holdout split (`--split a|b`) + `RV_SET` override
- `5ca5451` corpus extractor + README

**Uncommitted in the working tree (deliberate — no green light given):**
- `main.py` — two-seat route bake (see below)
- `tests/test_hire_before_buys.py` — made seat-aware for the two routes
- `submission.tar.gz` is now STALE relative to main.py; rebuild before any submit
- untracked, leave alone: `tools/sweep_market.py`, `tools/sweep_brain_market.py`

## What was built and measured

`main.py` now carries **one route per seat**, picked on `obs["player"]` by a `_trace(obs)`
resolver:
- `_TRACE`  = Ryoya Tsuruoka seat 1, episode 105183038 (family mean rating 2438)
- `_TRACE0` = Ryoya Tsuruoka seat 0, episode 105134324 (family mean rating 2385)

Both blobs carry their own rule-2.8 provenance block. Tests 24/24. Entry point resolves
to `agent` (guarded by `tests/test_entrypoint.py`).

### Full 87-game in-band panel of the assembled artifact
```
  candidate   55W 0T 32L   winrate 63.2% [52.7, 72.6]
  as shipped  42W 45L      winrate 48.3%
  margin      mean +6026 [+2334, +9718]
  delta       mean  +276 [-6485, +7037]  sign p=0.520
    seat 0: 30/48    seat 1: 25/39
```

### Held-out evidence (split b only, never used for selection)
Selection ran on split a; each seat got exactly one holdout, run once.
```
  baseline   17W 26L  39.5%
  candidate  27W 16L  62.8%  Wilson [47.9, 75.6]
  paired: 13 loss->win, 3 win->loss, net +10, McNemar two-sided p = 0.0213
  paired margin: -5871 [-15463, +3722]   <- clause 2 FAILS, deliberately
```

**Verdict.** Win-rate improvement is real and survived a genuine holdout on both seats
independently (+5 games each). The artifact trades coins for wins: the paired margin is
negative. That fails the README acceptance bar's second clause, which measures coins;
rating moves on wins, and this file's own opening lesson is that bank and head-to-head
strength invert in this game. Clause 1 passes on the full band (Wilson LB 52.7%) and
misses by 2.1 points on the held-out half alone (47.9%), which is an n=43 problem.

## Next session — in order
1. Decide whether to commit the two-seat bake. Needs an explicit green light.
2. If committing: update README (the "What ships today" section still describes the
   single 105940728 route and its +50,707 selection numbers — all stale), rebuild
   `submission.tar.gz`, run the isolation check from README "Running and building".
3. Only then the submission question. User's standing rule: submit only on a clear panel
   win. This is the first candidate all session that plausibly qualifies. Note only the
   latest two submissions count, so the next upload rotates out `55969317` (897.8, safe),
   and the one after would rotate out `56063196` (1837).
4. Untested: whether the two-seat split helps or the routes are simply better. A
   single-route control (105183038 from both seats) would separate those, one panel run.

## Dead ends measured this session — do not reopen
Retuning cleo's market knobs (9 of 10 configs change zero games); waking `_RESERVE`
(-50k, it strips the route's sells and re-issues from a shed flow built for cleo's tape);
reactive sell timing (monotone failure — the gate is structurally always open past turn
400, so it was a blanket sell delay); investment timing (winners and losers at this band
have identical build profiles). Full detail in `gap-diagnosis.md`.

## Update 2026-09-09: the shipped submission is decaying, and the panel band is stale

`kaggle competitions submissions` now reports **1744.2** for 56063196, down from the
1836.9/1854.1 this file and `gap-diagnosis.md` anchor every comparison to. The drop is not
matchmaking noise: `kaggle competitions episodes 56063196` lists **276 public episodes**
(2026-09-06T21:29 through 2026-09-08T22:54), against the **84** that existed when the panel
was harvested. So the submission played ~192 further games and gave up 93 points across them.
Treat 1744 as the anchor; every "vs 1837" comparison in these notes is against a number the
agent no longer holds.

The second consequence matters more for method. **`data/episodes/` holds only the first 87 of
those 276 episodes** -- the ones played while the submission was still climbing from the
default 600. The panel is therefore built from the climb, and its opposition is systematically
weaker than what the agent draws today. This is the same sampling trap that `lead_trace.py`
hit with `records[:n]`, one level up: there it was the first N of a band, here it is the first
N of the submission's life.

What this does and does not invalidate:

- It does **not** invalidate the two-seat artifact's held-out result (27W-16L against
  17W-26L, McNemar p = 0.0213). Those were real opponents really played, and the comparison
  is paired on identical records.
- It **does** mean 55W-32L (63.2%) is measured on a soft band, and should not be read as a
  forecast of the win rate against current opposition.
- The honest fix is a re-harvest of the remaining ~189 episodes, which is available now and
  does not need a new submission. It was not run on 2026-09-09 because the box had 0 GB
  available memory with the panel run in flight; ~189 replays at ~29 MB each also needs
  download time and ~29 GB free disk (there is 29 GB, so check before starting).

Order of work when resuming: re-harvest the band first if the machine has memory, because
every panel number below is measured on the soft half.

## Correction 2026-09-09: the paired margin is +276, not -5,871

Recomputed over the 87 paired band records, candidate minus shipped:

    paired margin  +276   95% CI [-6,485, +7,037]   (n=87)
    win rate       55/87 = 63.2%   Wilson 95% [52.7%, 72.6%]
    McNemar        21 loss->win, 8 win->loss, p = 0.0241

The earlier -5,871 was not the assembled artifact on the full band and should not be
cited. The acceptance bar therefore reads: **clause 1 PASSES** (Wilson lower bound 52.7%
> 50%), **clause 2 FAILS** (the paired-margin CI spans zero). That is a materially
different result from the one recorded before -- the candidate is *coin-neutral* and
clearly ahead on wins, not trading coins for wins.

## The seat-0 route was measured and dropped

`_TRACE0` (Ryoya Tsuruoka seat 0, episode 105134324) has been removed from `main.py`
along with the `_trace()` resolver. Evidence:

- A single-route control (105183038 seat 1 replayed from both seats, via
  `route_variant.py`) scored **55W-32L on all 87 records, identical bank in 87/87 games**
  to the two-seat artifact.
- The resolver was verified firing: instrumented on a real seat-0 panel game it returned
  `_TRACE0` on 719/719 turns, and that game still produced the same bank (122,887) as the
  single-route control. So the split was live and simply bought nothing -- the two routes
  are the same team's line and differ in 37 of 719 turns in ways the market layer and
  hand-count clamping absorb.
- Independently, 105134324 finished **169,771 / 0**: the opponent banked nothing, i.e. it
  died. That is the free-win contamination `harvest_episodes.py` deliberately excludes,
  so it was a poor route source regardless.

## A claim that did not survive checking

An early cut split the band by the opponent's recorded bank and found the candidate +27.3pp
on the strong half (p=0.0018). That split is coupled to the outcome being measured -- in a
shared market, a game where the opponent banked 94k is a game where a lot was extracted.
Re-split on total coins extracted (exogenous to which agent we run), the candidate leads
*both* halves and the tilt is weak: +11.6pp weak half (p=0.27), +18.2pp strong half
(p=0.077). The defensible claim is that the candidate is broadly better, **not** that it is
specifically better against strong opponents. Do not cite the +27.3pp.

## Correction 2026-09-09 (second): the seat-0 control was a no-op, and the numbers moved again

Supersedes both sections above. `kaggriculture_agent/route_variant.py` injects a route with
`_CC._TRACE = _load_route()` -- **`_TRACE` only**. While `main.py` carried the `_trace(obs)`
resolver, every seat-0 game ignored `RV_RECORD` and replayed the baked `_TRACE0`. So the
"single-route control" that scored 55W-32L and matched the two-seat artifact in 87/87 games
was not a control at all; it was the artifact, and the agreement was tautological.

The instrumented seat-0 probe (resolver firing 719/719, same bank as "control") was consistent
with this and I misread it as evidence of behavioural equivalence. It was evidence of running
the same code.

With `_TRACE0` and `_trace()` removed, `main.py` replays 105183038 seat 1 from both seats:

| artifact | band 56063196 | seat 0 | seat 1 |
|---|---|---|---|
| shipped, 105940728 | 42W-45L (48.3%) | 23/48 | 19/39 |
| two-seat (`_TRACE`+`_TRACE0`) | 55W-32L (63.2%) | 30/48 | 25/39 |
| **single route, what is staged now** | **59W-28L (67.8%)** | **34/48** | 25/39 |

Acceptance vs shipped, paired on all 87: win rate 59/87 = 67.8%, Wilson [57.4%, 76.7%] --
**clause 1 PASSES**; paired margin **+763**, CI [-6,785, +8,310] -- **clause 2 FAILS**;
McNemar 25 loss->win against 8 win->loss, **p = 0.0046**.

So dropping the seat-0 route was an improvement worth 4 games, not the neutral cleanup the
first correction claimed. `route_variant.py` now raises if `main.py` exposes any `_TRACE*`
global beside `_TRACE`, so this specific no-op cannot recur silently.

Everything the first two correction sections say about the seat split being "identical in
87/87 games" is wrong and is kept only to explain how the mistake was made.
