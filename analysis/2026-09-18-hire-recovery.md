# 2026-09-18 -- hire recovery: unreached, reverted

`_fund_labour` in `main.py` is prevention only: it reorders a queue that already
contains a HIRE. The open item from `gap-diagnosis.md` was recovery -- a farm at
zero hands with no HIRE queued. A recovery branch was built and unit-probed
(phantom hands + funded -> HIRE inserted behind sells; solo rows and broke
purse untouched), then measured:

| panel | games | identical banks | record |
|---|---|---|---|
| 56212576 (current meta) | 348 | 348/348 | 188W-160L unchanged |
| 56063196 (old band, held the dead games) | 314 | 314/314 | 204W-110L unchanged |

662 games, zero firings. Gate analysis says why: hands persist all day and the
trace is replayed verbatim, so "row commands hands the farm lacks with no HIRE
queued" is nearly unreachable -- hire mornings always carry HIREs (prevention
handles them) and genuinely handless days command no hands. The dead spiral
fails at affordability, which queue order cannot fix; it needs cash (a route
property) or emergency sales (a reactive seller), not another guard.

Reverted per the dead-code rule (`_modulate_sells` precedent). Two panel runs
spent of the three-run stopping budget; the third is reserved. Do not rebuild
this without a panel that first demonstrates a reachable, affordable
phantom-hands state.
