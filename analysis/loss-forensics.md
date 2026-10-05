# Loss forensics, submission 56119603

Source: seven full raw replays in `RESOURCES/losses/` (31 MB each, complete observation
state -- richer than the reduced records in `source/data/episodes/`).

## The losses are narrow and clean

| episode | seat | our bank | opp bank | margin | opponent |
|---|---|---:|---:|---:|---|
| 107108506 | 0 | 60,499 | 60,571 | **-72** | Captainuknow |
| 107105722 | 0 | 125,659 | 128,366 | -2,707 | liujieyou |
| 107097722 | 0 | 80,528 | 83,313 | -2,785 | wzyxp_123 |
| 107104648 | 0 | 87,663 | 97,153 | -9,490 | htnhtn |
| 107096767 | 1 | 38,448 | 51,075 | -12,627 | Howon Kang |
| 107109643 | 1 | 77,412 | 91,992 | -14,580 | faye |
| 107100726 | 1 | 91,294 | 106,217 | -14,923 | Dear Shark |

All seven finished `DONE`/`DONE`. No crashes, no farm-death. Terminal liquidation works:
in 107108506 our shed is **empty** at t719 while the opponent left 6 MILK unsold. We are not
losing to leftover inventory.

## The headline finding: our sell volume is invariant

Total units sold, all 13 ranked games of this submission:

    our volume       1,805 - 1,809 units      spread 4
    opponent volume    529 - 3,911 units      spread 3,382   (36,582 in a later game)

We sell the same quantity in every game regardless of opponent, prices, seat or game state.
That is the 719-turn frozen tape, measured directly rather than inferred. It is the most
concrete evidence yet for what `gap-diagnosis.md` argued from stream hashes: the ladder above
us runs a frozen backbone plus a reactive endgame, and we run only the backbone.

## Where the narrow losses are decided

Money lead against turn number (positive = we lead):

| episode | t400 | t500 | t600 | t700 | t719 | led last at |
|---|---:|---:|---:|---:|---:|---|
| 107108506 | +2,538 | +2,540 | +1,604 | +1,346 | **-72** | t717 |
| 107105722 | +510 | -2,034 | -2,625 | -1,668 | -2,707 | t679 |
| 107097722 | +1,944 | -671 | -1,500 | -1,083 | -2,785 | t693 |

In 107108506 we led by +1,227 at t716 and lost by 72. The decisive turn is t717:

    t717  US   SELL FERTILIZER x1                 ->  +1 coin
    t717  OPP  SELL CARROT x15, WHEAT x6          ->  +1,049 coins
    t718  US   (no market orders)                 ->  +0
    t718  OPP  SELL CARROT x6, FERTILIZER x1
    t719  US   SELL WHEAT x4, FERTILIZER x2       ->  +166

Across t717-t719 we banked +167 and the opponent banked +1,466. Our hands run `PASS` x5 in
both of the last two turns while the opponent is still running CARE and COLLECT_FERTILIZER.
Our standing animal yield reaches 0 at t715; theirs is still 3 at t719.

The tape simply has nothing left to sell at the buzzer because it sold on its own fixed
schedule, not in response to what the market and the opponent were doing.

## Two measurements that did not survive checking

Recorded so they are not repeated.

1. **Gross sell revenue by commodity.** Estimated as units x pre-sale price, which ignores
   the price sliding down during a sale. For 107109643 it reported the opponent grossing
   879,686 against an actual final bank of 91,992 -- off by roughly 10x. Any per-commodity
   gap computed this way inherits the distortion. Discarded.
2. **"Opponents move ~3.8x our volume."** True only because 107109643's opponent dumped
   36,582 units, about 20x a normal game. Excluding it, per-game ratios run 0.69-1.15, i.e.
   comparable throughput. Discarded; the *invariance* of our own volume is the real finding,
   not its level.

## What this points at

Not the route's quality and not the terminal controller -- both are doing their job. The
ceiling is that the artifact cannot respond. A reactive endgame that decides what to sell in
the last ~20 turns from the observation (standing yield, shed contents, current prices, the
opponent's visible bank) is the change this evidence supports, and it is the option
`gap-diagnosis.md` left open after route re-selection.
