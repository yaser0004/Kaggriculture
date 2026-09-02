# Kaggriculture

Competition agent for the Kaggle **Kaggriculture** environment: a two-player, 720-turn
farming economy where both players sell into one shared market. Final bank against the
opponent decides the match.

## What ships today

`main.py` is the submission: tier 9 of the public
[Kaggriculture Reference Agents](https://www.kaggle.com/datasets/raykkretzschmar/kaggriculture-reference-agents)
dataset (`closer_cleo.py`), with one repaired function. The tape, the clone detection and the
terminal handling are untouched; the diff is three hunks, all in `_front_run`.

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

Cleo is the right base, and not for the obvious reason. Standalone bank and head-to-head
strength invert in this game — from the dataset's own `baseline_league.csv`:

| agent | tier | standalone bank | vs closer_cleo |
|---|---|---|---|
| `broker_bea` | 6 | 164,265 | 0-6 |
| `ledger_lena` | 7 | 164,540 | 1-5 |
| `slotter_silas` | 8 | 162,999 | 0-6 |
| `closer_cleo` | 9 | **148,546** | — |

Cleo banks the least of the four and beats all three head-to-head. Anything that optimises
standalone bank is optimising the wrong number.

## Provenance and licensing

Tiers 6-9 of the reference dataset are not entirely the dataset author's work, and the
licence is correspondingly split. Read `ai/research/refagents/NOTICE` before reusing any of
it. In short:

- The base85 `_TRACE` — the shared public meta line, a 712-turn farmer/hand sequence played
  by 104 distinct teams — is **not** under the MIT grant. It belongs to no one team.
- The market/SELL layer, the scheduler and everything written around the plan **are** MIT
  (SPDX-FileCopyrightText: 2026 Rayk Kretzschmar).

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
the table above shows it inverts against head-to-head. Benchmark against `closer_cleo.py`.
The leaderboard is full of clones of this tape, so the mirror match is the match that
matters.

**2. Always play both seats of every seed.** Seating alone decides individual games — in a
cleo mirror, one seed hands seat 1 a ~3,100-coin win and another is a dead tie, regardless
of the agent. Single-seat comparisons measure seating, not quality.

**3. The seed must reach the configuration.** `run_league.py` used to build its environment
with `configuration={"episodeSteps": 720}` and never pass the seed, so `--seeds` was inert
and every episode was an independent random game (banks ranged 50k-91k run to run). The two
"seats" of a pair were different matches, so nothing was actually paired.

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

**Mind the structural zeros.** A seed where a variant never fires pairs to exactly 0. That
is an *absent* measurement, not evidence of no effect. Averaging those zeros in inflates `n`
without adding signal, which shrinks the standard error without shrinking the real
uncertainty — the acceptance bar gets easier the more inert seeds you add. So margin
statistics are computed **over firing seeds only**, and fire rate is reported separately. A
config that fires on 3 of 40 seeds cannot move a leaderboard however large its conditional
effect.

**Acceptance bar**, both at 95%: Wilson lower bound on win rate above 50% **and** the
paired-margin CI excluding 0.

## What has been tested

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

Three things worth keeping from that table. `_SORT_KEY='impact'` is a genuinely good default
and both alternatives are far worse. The `_SELLS_FIRST` row is the tier-8-loses-to-tier-9
lesson reproduced from scratch. And `_RACE_WEIGHT` — the one disabled hook whose own comment
argues hardest for itself — does nothing; it is disabled for a reason.

Raising the front-run horizon does not help even once displacement unblocks it, so it stays at
its default of 1.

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
  tape_variant.py                earlier tape-replay variant wrapper
agents/                          historical experiments (harvester v0-v4)
tools/run_league.py              paired both-seat league harness -- the only trusted metric
tools/build_submission.py        flattens kaggriculture_agent/ into a single-file main.py
tests/                           engine-constant parity and agent robustness
data/                            replays and model weights (gitignored, large)
```

`kaggriculture_agent/` is written flatten-safe: modules may import only the standard library
and siblings by absolute name, which `build_submission.py` strips.

## Sweeping the market layer

`closer_cleo`'s market layer is already fully parameterised, and several knobs ship at
neutral or disabled values (`_RACE_WEIGHT = 0.0`, `_RESERVE = {}`, `_PROMOTE_AFTER = {}`).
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

## Running and building

```bash
.venv/bin/python -m pytest tests/ -q          # parity + robustness
.venv/bin/python tools/build_submission.py --out dist/main.py
```

**A submission must be self-contained.** `errors/104635987.json` is a real Kaggle failure:
`FileNotFoundError: closer_cleo.py not found`, from an agent that loaded the tape at runtime.
Embed the base85 `_TRACE` inline the way `closer_cleo.py` does; never import it at inference.
Verify any built artifact from a directory containing no `closer_cleo.py`, so the loader path
cannot silently rescue it.
