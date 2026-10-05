# 2026-09-18 -- endgame probe: the leak is late and narrow

`lead_trace.py --band 56212576 --games 24` (tail, 11W-13L ~ the band's 54%),
current almond `main.py` vs replayed opponents:

| turn | ahead | median lead |
|---|---|---|
| 300 | 15/24 | +2,990 |
| 400 | 12/24 | +76 |
| 500 | 13/24 | +776 |
| 600 | 13/24 | +1,684 |
| 700 | 11/24 | -2,844 |
| final | 11/24 | -2,902 |

Different shape from the old route (which collapsed 20/24 -> 8/24 by t500).
Almond holds parity through t600 and drops ~2 games at the buzzer. Built
capital is level (no early-cash-out signature), so the mid-game is peer play
and the margin is execution -- consistent with the minimax/RPS findings.

## What this bounds

A reactive terminal seller (observation-driven liquidation over the last
~20 turns, selling standing yield + shed by value instead of the tape's fixed
schedule) can at most flip the late close games: ~2-3 of 24 here. That is
4-8 points of win rate on a coin-flip band -- small, but it is the only
reactive lever left with a measured address. Everything else reactive is
measured dead: reserve prices, quantity modulation (monotone blanket delay),
investment timing (identical profiles), routers (+3k oracle headroom twice),
market-knob retuning (tens of coins), BC (PASS collapse).

## Build constraints (from past failures)

- Accelerate/select, never delay: holding stock back loses monotonically.
  The gate `price < FLOOR * base` is structurally always open past t400.
- Never reschedule feed (WHEAT/WOOL takeovers: -231k/-117k) and never strip
  the route's sells for a controller schedule (`_RESERVE`: -50k).
- Frozen panels cannot validate it: a replayed opponent cannot react to
  re-timed sells. Measure on live round-robin vs 3+ distinct routes
  (`ai/generated/roundrobin/` + `/tmp/opencode/rr/` baked set), paired per
  seed, acceptance bar both clauses. Anything reading our `_TRACE` to model
  the opponent is a mirror artifact until proven off-mirror.
- Ship bar: flip coin-flips with no regressions on the 62-game holdouts
  (56063196 + 56119603) and the 348-game advance band.
