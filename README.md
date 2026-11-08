# Kaggriculture

A bot that plays a two-player farming game, built for the Kaggle competition
[Kaggriculture](https://www.kaggle.com/competitions/kaggriculture). The competition closed on
2026-09-30 and this repository is the finished, archived project.

**In one paragraph:** the bot finished around rank **1,257 out of 9,984 teams** (roughly the
top 13%) with a score of about 2,180. Most of the work was not writing a clever bot. It was
building the tools to test bots fairly, finding out which testing methods gave misleading
answers, and using the trustworthy ones to pick the best available bot. The sections below
explain all of that from scratch.

If you want the deep technical record, it is in [`docs/DETAILED_NOTES.md`](docs/DETAILED_NOTES.md).
You do not need it to follow this page.

## Contents

1. [What is Kaggle, and what is this competition?](#what-is-kaggle-and-what-is-this-competition)
2. [The game in plain words](#the-game-in-plain-words)
3. [How the final bot was chosen](#how-the-final-bot-was-chosen)
4. [Result](#result)
5. [What I built](#what-i-built)
6. [What I learned](#what-i-learned)
7. [Tour of the repository](#tour-of-the-repository)
8. [Running it yourself](#running-it-yourself)
9. [Restoring the archived data](#restoring-the-archived-data)
10. [Credits and licensing](#credits-and-licensing)

## What is Kaggle, and what is this competition?

Kaggle is a website where people compete to solve data and AI problems. Most competitions ask
for predictions. This one is a **simulation competition**: you submit a small program (a
"bot" or "agent"), and Kaggle plays it against other people's bots in a game, over and over.
Each bot gets a rating that goes up when it wins and down when it loses, similar to chess
ratings. Every new bot starts at 600 and climbs as it plays more games.

Two rules shaped everything in this project:

- Only your **latest two** submissions are rated for the final result. Uploading a new one
  pushes an older one out.
- Each submission must be **one self-contained program**. It cannot load extra files while
  playing.

## The game in plain words

Two players each run a farm for **720 turns**. You plant crops, keep animals, and sell what
you produce to a market. The key detail: **both players sell into the same market**, so when
one player sells a lot of wheat, the price drops for the other player too. Whoever ends with
more money in the bank wins.

That shared market is what makes the game hard. A strategy that earns the most money when
playing alone is not necessarily the one that beats a real opponent, because the opponent's
selling changes the prices you get. This turns out to matter a great deal (see
[What I learned](#what-i-learned)).

## How the final bot was chosen

The project went through three stages.

**Stage 1: write my own bot.** I wrote a rule-based farming bot from the game's documentation
(`kaggriculture_agent/`). It worked and served as a baseline, but it was not competitive with
the best entries.

**Stage 2: copy the moves of top players.** Kaggle lets you download recordings of past games.
I extracted the exact sequence of actions that strong players made and had my bot replay
them, with a smarter selling layer on top. Locally this looked great, with scores 50,000 to
100,000 coins higher than before. On the real leaderboard it was a disappointment. Replaying
a recording only works if the opponent does the same thing as in the recording, and good
opponents react to what you do. The score never rose above about 2,000.

**Stage 3: pick the best public bot, and test it properly.** Other competitors publish their
bots openly, so anyone can study them. I downloaded thirteen of them and checked each for
unsafe behaviour (network access, running other programs, reading files). Then I played them
all against each other in a round robin of **1,584 games**, with every pairing played from
both sides of the board. The winner, called "More Wheat, Smarter Sales", scored 0.735, while
my previous bot scored 0.000, losing all 264 of its games. I switched to it, and the live
rating rose from about 1,450 to about 2,180.

**One small improvement of my own.** I tried 28 different tweaks, one setting at a time. Only
one helped: raising a safety margin that makes the bot sell crops a little earlier, so its
storage shed does not overflow overnight. Tested on 40 fresh random games, it gave a small
but measurable edge (about 58 extra coins per game pair, with a margin of error that stays
above zero). It is a tie-breaker, not a breakthrough, and I say so plainly: the shipped bot
is the public one with this one change and a small wrapper so it runs correctly on Kaggle.

## Result

| | |
|---|---|
| Bot submitted | "More Wheat, Smarter Sales" (public, Apache-2.0) plus one setting changed |
| Final rating | about 2,180, from 112 games |
| Final rank | 1,257 of 9,984 teams (top 13%) |
| Top-10 cutoff at the time | about 2,942 |

The teams in the top 10 used private bots that react to their opponent turn by turn. Public
bots of this family stall around 2,200 to 2,300 whatever small changes are made to them.
Getting past that would have meant designing a new reactive bot from scratch rather than
adjusting a copy. I tried several ways of changing the bot's farm animals and each one made
it worse, so I stopped there.

## What I built

The code is mostly **testing machinery**, because the main difficulty was knowing whether a
change really made the bot better.

- A **league harness** (`tools/run_league.py`) that plays two bots against each other over
  many random games and reports a fair comparison.
- A **panel tester** (`tools/run_panel.py`) that scores a bot against recordings of real
  opponents it had faced.
- **Replay tools** that download, decode and replay recorded games, plus a self-test that
  checks a replay reproduces its own final scores exactly.
- **Screening scripts** that narrowed many candidate strategies down to a few.
- **Automated tests** (`tests/`) checking that the bot's constants match the game engine,
  that it does not crash on odd input, and that the packaged submission runs on its own.
- A **data archive** so the whole project could be rebuilt after the working files were
  deleted (see below).

## What I learned

1. **Fair testing matters more than clever ideas.** A lot of early numbers in this project
   were meaningless, and I only discovered it later. Three mistakes caused that:
   - **Testing against an opponent that does nothing.** A bot can look excellent when alone
     and weak against a real opponent, because the shared market punishes the wrong habits.
   - **Testing from one side of the board only.** Which seat you are given can decide a game
     by itself. The fix is to play every random game twice, once from each seat, and add the
     two results together, which cancels the seat advantage exactly.
   - **A setting that never reached the game.** For a while the random seed was not being
     passed into the simulator, so supposedly identical comparisons were really different
     games.
2. **A good self-check catches broken tests.** If you compare a bot with an identical copy of
   itself, the result must be exactly zero. If it is not, the test setup is wrong. I built
   this check into the tooling.
3. **Local results did not predict the live leaderboard.** Both my test pools of other
   people's bots ranked several of them hundreds of points away from where they actually
   landed. Local tests were only reliable when comparing bots from the same family.
4. **A bot's name or its author's score proves nothing.** Some public bots advertised high
   leaderboard scores in their titles. Those same bots placed far lower in my games and live.
5. **Know the rules of the platform.** Test uploads on 2026-09-24 pushed good bots out of the
   rated pair and cost the team about 500 rating points until I resubmitted them.
6. **Self-contained means self-contained.** One real failed game came from a bot that tried
   to load a file during play, which does not exist on Kaggle.
7. **Stopping is a decision too.** Once the evidence showed the remaining ideas lost
   coins, I stopped spending submissions on them.

## Tour of the repository

```
main.py                  the submitted bot
submission.tar.gz        main.py plus its licence files, the exact upload
LICENSE.txt, NOTICE.txt  upstream licence and credits for main.py
closer_cleo.py           a reference bot from the competition's public dataset
rancher_rita.py          another reference bot
kaggriculture_agent/     my original rule-based bot and variants used for experiments
agents/                  earlier experiments
tools/                   league and panel testers, replay tools, build helpers
tests/                   automated checks
analysis/                dated write-ups, probes and screening results
reference/               competition documentation and engine notes
models/                  trained neural-network weights from an experiment
archive/                 compressed snapshots of the working data
docs/                    detailed technical notes
```

The `data/` folder (downloaded recordings, around 15 GB) is not in the repository. Most of it
is either inside `archive/` or can be downloaded again from Kaggle.

## Running it yourself

You need Python 3 and the `kaggle-environments` package, which contains the game simulator.

```bash
python -m venv .venv
.venv/bin/pip install kaggle-environments pytest

# run the automated checks
.venv/bin/python -m pytest tests/ -q

# rebuild the upload file
tar czf submission.tar.gz main.py LICENSE.txt NOTICE.txt

# compare a bot against the shipped one over 40 random games, both seats each
.venv/bin/python tools/run_league.py --a your_bot.py --pool main.py --games 40 --seeds 9000 --workers 10
```

The exact package versions used during the competition were not recorded in the repository,
so a newer simulator version may behave slightly differently. Some helper scripts also
expect the original folder layout and downloaded data, as described in the detailed notes.

## Restoring the archived data

The archives are split into 8 MB pieces because the code hosting sites reject very large
uploads. To join and unpack one, run this from the folder it was made in:

```bash
cat archive/<name>.tar.zst.part* | zstd -dc --long=27 | tar -x
```

`archive/SHA256SUMS` holds a fingerprint for each rejoined file, so you can check nothing was
corrupted. Some archives unpack into the original workspace folder one level above this
repository. The detailed notes list which is which.

## Credits and licensing

The shipped bot is based on public Kaggle notebooks and is under the Apache-2.0 licence. It
descends from the work of several competitors, and the notices inside `main.py` and
`NOTICE.txt` name each of them. The two reference bots come from a public dataset under a
split licence, described in `LICENSE-reference-agents.txt`. Recordings, notebooks and team
names kept under `archive/` and `analysis/` belong to other competitors and are included as
reference only.
