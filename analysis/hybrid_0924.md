# Opponent-fingerprint switching agent (2026-09-24) -- dead

Idea: open with one component's step-0 orders, read the opponent's cash at step 1 (an exact,
seed-independent fingerprint of its own step-0 orders), hand the game to the component that
beats that family. Fingerprints are exact and distinct:

| our opening | MW-family | rescue (7turn/ca25) | thomas | pioneers2 | melon/2802 | v46 |
|---|---|---|---|---|---|---|
| melon (buy10/sell10) | 2843 | 2855 | 2853 | 2968 | 3000 | 2865 |
| MW (buy20/sell15/seed) | 2854 | 2858 | 2864 | 2974 | 3014 | 2867 |

The observed cycle: melon beats MW/MEv3/2965/main 22-24/24 (+23k..+29k); 7-Turn and ca25 beat
melon 22/24 (+7.4k); MW beats 7-Turn 18-6.

Every handoff failed, 6 seeds both seats:
- melon opening -> MW vs 7-Turn: 37,599 vs 142,592 in the smoke game.
- MW opening -> melon vs MW/MEv3/2965/main: 0-12 each, -13.7k..-14.6k.
- MW opening -> 7-Turn vs melon/2802: 0-12, -24k; without the step-0 shadow call 0-6, -27k.
Control: MW opening with no switch ties main exactly, so the wrapper is sound. These agents
are tightly coupled to their own opening; the counter-relations are whole-game properties.
