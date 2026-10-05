# Submissions from the 2026-09-23 pivot

| ref | agent | source | sha256 (tarball / upstream main.py) |
|---|---|---|---|
| 56498321 | More Wheat, Smarter Sales + shipped_agent wrapper | source/ commit 30feffd | upstream main.py 7ac1a254...8a35 |
| (next) | Master Engine v3, verbatim notebook tarball | guruprasaathas111/kaggriculture-master-engine-v3 output | 0f7b1404...5f0a |

A/B purpose: MW wins the round robin (0.735) but loses head-to-head to ME v3 10-14.
Harness determinism verified: leak_w1 vs leak_w4 identical to rr_3/rr_4 coin for coin.
| (next, 2026-09-24) | Melon Threshold Squeeze, verbatim notebook tarball | goodpjw2008/kaggriculture-melon-threshold-squeeze-2749 output | a0887c05...894b |

Rotation: this upload drops 56498876 (Master Engine v3, 2267) and keeps 56503654 (MW + _SR_MARGIN 12) as the safety slot.
Why an A/B and not a replacement: 12 seeds vs the full pool shows a cycle -- melon beats MW, ME v3, 2965 and our main
(22-24/24, +23k..+29k a seed) but loses 2-22 to 7-Turn Rescue and Herd-Safe ca25 (-7.4k). Its author sits at 2660.8 (rank 165).

## 2026-09-24 ~09:20 UTC -- live tests chosen by author ladder score, not local pool
Local pool proved misleading: melon (56515131) crushed MW locally (+28k) but settled ~1570 live,
winning ~8/14 at its band. Authors' live scores point the other way: aurax7 2840 (rank 34),
alperen5252525 2712 (rank 91), whose public agents LOSE locally to MW by ~11k.
| ref | agent | sha256 (tarball, prefix) |
|---|---|---|
| (a) | aurax7/kaggriculture-shop-router-reactive-v5 verbatim | 8ef418071fc70fe8 |
| (b) | alperen5252525/kaggriculture-market-rhythm-sale-policy verbatim | 015d1a895533c262 |
CORRECTION (16:45 IST): rotated-out bots STOP playing -- 56503654 and 56498876 froze at their last scores and the
team row fell to 1768.2 (rank 2107). Only the latest two are tracked, as CLAUDE.md says. Every upload is a slot decision.

## 2026-09-24 ~11:15 UTC -- restore the proven pair
Market Rhythm plateaued ~1768 at 38 games, Reactive V5 ~1555 at 35; melon ~1615 at 25. All below MW-SR12.
Resubmitted Master Engine v3 (0f7b1404...) and MW + _SR_MARGIN 12 (source/ 9589eca, tarball == HEAD) as the tracked pair.
Plan: no further uploads unless a candidate has a live-valid mechanism; final pair confirmed 09-29.
