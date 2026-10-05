# Stage 0 pilot: September tapes on the selection band

Band `56063196`, seat-matched, full (314 records: 173 seat-0, 141 seat-1). 20 tapes sampled
evenly across Sept 1-6, both seats. Baselines are `main.py` on the identical subsets.

    BASELINE seat 0: 105/173 = 60.7% [53.3, 67.7]  margin +5349
    BASELINE seat 1:  90/141 = 63.8% [55.6, 71.3]  margin +2206

## Where September tapes cluster

Eighteen of the twenty land between **3.5% and 31.9%** against a 60-64% bar -- the same
distribution the August eras produced (90xxxxxx 11.2%, 91xxxxxx 11.3%, 92xxxxxx 18.7%,
93xxxxxx 20.8%). September is not a different population. Recency, as a continuous
predictor *inside* a month, buys nothing:

| day | n | win rates | mean |
|---|---:|---|---:|
| 09-01 | 4 | 3.5, 4.3, 20.2, 20.6 | 12.2% |
| 09-02 | 4 | 7.5, 16.3, 3.5, 11.3 | 9.7% |
| 09-03 | 3 | 13.3, 31.9, 64.7 | 36.6% |
| 09-04 | 3 | 18.4, 8.7, 19.9 | 15.7% |
| 09-05 | 3 | 9.8, 26.2, 64.7 | 33.6% |
| 09-06 | 3 | 19.9, 28.9, 38.3 | 29.0% |

The two 64.7% cells are the same line (below), so the apparent 09-03/09-05 lift is one
tape counted twice. The rho=+0.591 recency correlation was an era-boundary effect, not a
gradient. **Ordering the pool by recency buys nothing and the harvested Sept 7-10 tapes
are not privileged.**

## Two tapes beat baseline, and they are the same tape

    [11/20] 105115071 seat 0: 112/173 = 64.7% [57.4, 71.5]  margin +3303  W30/L23
    [17/20] 105831052 seat 0: 112/173 = 64.7% [57.4, 71.5]  margin +3303  W30/L23

Byte-identical numbers from two different episodes, two different pairs of players, four
days apart. The trap list says suspect a no-op first; it is not one. Their seat-0 action
streams hash the same -- `sha256(...)[:16] = 072cd8f68c7b9796` -- while their seat-1 streams
differ and their recorded banks differ. Two people played the identical 719-action line.

That is the first candidate in this project to beat `main.py` on a selection panel:
**+4.0pp, 30 games flipped to a win against 23 to a loss, margin +3,303.** It is a selection
panel and a selection result. It proves nothing until the holdout.

## The pool is not 1,834 independent draws

Hashing every candidate's full stream:

    1834 tapes -> 1556 distinct (line, seat) candidates
    largest families: 72, 59, 15, 14, 11, 10, 10, 9, 8, 8
    1504 singletons

`072cd8f68c7b9796` is **the largest line in the pool: 131 tapes, 7.1%** -- 72 from the
September shard, 59 from our own harvested records, spanning 09-03 to 09-07. It is the
converged meta line, which is why a uniform 20-tape sample drew it twice.

**The family key is (hash, seat), not the hash.** A stream is only a policy in the seat it
was recorded in, which is the invariant `--seat` exists to enforce. 52 streams occur in
*both* seats, this one among them: it splits 72 tapes at seat 0 and 59 at seat 1, and those
are two different candidates. Keying on the hash alone would have collapsed them and left
one seat of each of the 52 never screened. Hence 1,556 candidates, not 1,504.

**This breaks the funnel as planned.** Stage 1 keeps the top 200 by (wins, margin). Those
131 tapes score identically by construction, so they would occupy up to two thirds of the
200 survivors, Stages 2 and 3 would spend their whole budget re-measuring one line, and the
holdout would be handed 3-4 identical finalists. Screening must deduplicate by stream hash
first: 1,504 runs instead of 1,834, and 200 *distinct lines* promoted instead of 200 tapes.

Family map: `stream_families.json`.

## Gate

Distinct lines reaching their seat baseline: **1 of 20** (2 tapes, one line). Under the plan's numeric gate
(0 -> stop, 1-2 -> proceed on a reduced pool, >=3 -> proceed on all) this is the middle
branch. Recency is dead as an ordering key, so the reduction cannot be "the freshest ~900";
deduplication is the reduction that is actually justified -- it removes 278 tapes that carry
no new information at all, and the 1,556 survivors are each a distinct (line, seat) policy.
The 19 families the pilot already scored at full 173/141 width are dropped rather than
re-measured at six games, leaving **1,537 to screen**. `072cd8f68c7b9796` seat 0 carries its
full-panel result straight to the Stage 3 survivor set; its seat-1 half, a different policy
and the second-largest family at 59 tapes, is still unscreened and enters Stage 1 normally.

## What Stage 4 can and cannot say about this line

W30/L23 is 53 discordant pairs; an exact two-sided McNemar on that split is p~0.41. On a
selection panel that is exactly what a selection panel is for. But the holdout is 64 records,
~35 of them seat 0, where a +4pp effect yields on the order of ten discordant pairs and
p<0.05 needs roughly a 9-1 split. **If this line is the finalist, the strict bar will very
likely refuse it.** That is written down here, before the number acquires momentum, because
the plan accepts ending with nothing to ship and a promising selection result is precisely
the pressure that softens a bar.
