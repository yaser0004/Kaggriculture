"""Harvest opponent action streams from our own ranked episodes.

Kaggle publishes a replay of every competition episode, including the actions
each submission took -- the competition rules say so explicitly (Section 2.11,
"A replay of each episode of the competition, which includes the actions taken
by your Submission in the episode, may be publicly available and downloadable").
Our four submissions have played a few hundred ranked games, so our own match
history is a ready-made panel of the opponents we actually face.

That matters because every local benchmark this project has run was against
`closer_cleo.py`, a reference-dataset agent nobody near the top of the
leaderboard runs. Measuring against real opponents is the point of this tool.

A raw replay is ~29 MB, almost all of it observation state we do not need, so
each one is reduced to its two action streams plus provenance and the raw file
is discarded. Records are keyed by episode id and skipped if already present,
so a re-run only fetches what is new.

    .venv/bin/python tools/harvest_episodes.py --out data/episodes

Downloaded replays cross a trust boundary: shapes are checked before a record is
written, and a replay that does not look like a 720-step two-player Kaggriculture
episode is skipped with a warning rather than poisoning the panel.

Two skip reasons are deliberate. An episode where either agent hit an engine ERROR
is dropped: the engine feeds a dead agent PASS for the rest of the game, so
replaying it is a free win that would inflate the panel. Unit actions that are not
well-formed lists are *not* a skip reason -- the engine treats those as silent
no-ops, and they are stored verbatim so the replay reproduces that same no-op.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

COMPETITION = "kaggriculture"
EPISODE_STEPS = 720


def _kaggle(args, timeout=300):
    """Run the kaggle CLI with an argument list -- never a shell string."""
    proc = subprocess.run(
        ["kaggle"] + args,
        capture_output=True, text=True, timeout=timeout, check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"kaggle {' '.join(args)} failed: {proc.stderr.strip()[:300]}")
    return proc.stdout


def _first_json(text):
    """Parse the leading JSON value, ignoring the CLI's trailing help line."""
    return json.JSONDecoder().raw_decode(text.lstrip())[0]


def list_submissions():
    """Our submission ids, newest first."""
    out = _kaggle(["competitions", "submissions", "-c", COMPETITION, "--format", "json"])
    return [str(r["ref"]) for r in _first_json(out) if r.get("ref")]


def list_episodes(submission_id):
    """Ranked episodes only. Each submission also logs VALIDATION games, which are
    warm-up runs against a fixed baseline and are not opponents worth panelling."""
    out = _kaggle(["competitions", "episodes", str(submission_id), "--format", "json"])
    return [
        int(r["id"]) for r in _first_json(out)
        if r.get("id") and "PUBLIC" in str(r.get("type", ""))
    ]


def _valid_action(action):
    """Accept anything the engine itself would accept.

    Only the top-level shape is required. A unit action that is not a non-empty
    list -- a bare "PASS" string, say, which real submissions do emit -- is a
    *silent no-op* to the engine, not an error: `_apply_unit_action` returns
    early on `not isinstance(action, list) or not action`. Rejecting those
    discarded three perfectly good opponent records.

    Such entries are stored verbatim and never normalised. Rewriting a bare
    "WATER" into ["WATER"] would make the replay act where the original episode
    did nothing, so the reproduction would silently diverge.
    """
    if not isinstance(action, dict):
        return False
    return isinstance(action.get("hands"), list) and isinstance(action.get("market"), list)


def extract(replay, submission_id):
    """Reduce a raw replay to the fields the panel needs, validating as we go."""
    steps = replay.get("steps")
    if not isinstance(steps, list) or len(steps) != EPISODE_STEPS:
        raise ValueError(f"expected {EPISODE_STEPS} steps, got {len(steps) if steps else None}")
    if any(not isinstance(row, list) or len(row) != 2 for row in steps):
        raise ValueError("expected two players in every step")

    info = replay.get("info") or {}
    teams = list(info.get("TeamNames") or [])
    if len(teams) != 2:
        raise ValueError(f"expected two team names, got {teams!r}")

    actions = [[], []]
    for row in steps:
        for seat in (0, 1):
            action = row[seat].get("action")
            if action is None or row[seat].get("status") == "ERROR":
                # The agent died mid-episode and the engine fed it PASS from here
                # on. Replaying that is a free win, so the record is dropped rather
                # than quietly inflating the panel's win rate.
                raise ValueError(
                    f"seat {seat} errored at step {len(actions[seat])}; "
                    "crashed-agent episodes are excluded from the panel"
                )
            if not _valid_action(action):
                raise ValueError(f"malformed action at step {len(actions[seat])} seat {seat}")
            actions[seat].append(action)

    rewards = replay.get("rewards") or [None, None]
    return {
        "episode_id": int(info.get("EpisodeId") or replay.get("id") or 0),
        "submission_id": str(submission_id),
        "seed": info.get("seed"),
        "teams": teams,
        "rewards": rewards,
        "statuses": list(replay.get("statuses") or []),
        # marketParams overrides would change the price curves; record them so a
        # replay run under different ones is detectable rather than silently wrong.
        "market_params": (replay.get("configuration") or {}).get("marketParams") or {},
        "actions": actions,
    }


def harvest_one(episode_id, out_dir, submission_id):
    target = os.path.join(out_dir, f"{episode_id}.json")
    if os.path.exists(target):
        return "cached"
    with tempfile.TemporaryDirectory() as tmp:
        _kaggle(["competitions", "replay", str(episode_id), "-p", tmp, "-q"])
        files = [f for f in os.listdir(tmp) if f.endswith(".json")]
        if not files:
            raise RuntimeError("replay download produced no json")
        with open(os.path.join(tmp, files[0])) as fh:
            replay = json.load(fh)
    record = extract(replay, submission_id)
    tmp_target = target + ".part"
    with open(tmp_target, "w") as fh:
        json.dump(record, fh, separators=(",", ":"))
    os.replace(tmp_target, target)
    return "fetched"


def resolve_our_team(out_dir):
    """Our team is the one that appears in every episode we played."""
    counts = {}
    total = 0
    for name in os.listdir(out_dir):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(out_dir, name)) as fh:
            teams = json.load(fh).get("teams") or []
        total += 1
        for team in set(teams):
            counts[team] = counts.get(team, 0) + 1
    if not counts:
        return None, 0
    team, seen = max(counts.items(), key=lambda kv: kv[1])
    return team, (seen / total if total else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/episodes")
    ap.add_argument("--submissions", default=None,
                    help="comma-separated submission ids (default: all of ours)")
    ap.add_argument("--limit", type=int, default=None, help="stop after N new downloads")
    ap.add_argument("--sleep", type=float, default=1.0, help="seconds between downloads")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    subs = ([s.strip() for s in args.submissions.split(",") if s.strip()]
            if args.submissions else list_submissions())
    print(f"submissions: {', '.join(subs)}")

    fetched = cached = failed = 0
    for sub in subs:
        try:
            episodes = list_episodes(sub)
        except Exception as exc:
            print(f"  submission {sub}: listing failed: {exc}")
            continue
        print(f"  submission {sub}: {len(episodes)} episodes")
        for episode_id in episodes:
            if args.limit is not None and fetched >= args.limit:
                break
            try:
                result = harvest_one(episode_id, args.out, sub)
            except Exception as exc:
                failed += 1
                print(f"    {episode_id}: SKIPPED ({exc})")
                continue
            if result == "cached":
                cached += 1
                continue
            fetched += 1
            print(f"    {episode_id}: ok ({fetched} fetched)")
            time.sleep(args.sleep)
        if args.limit is not None and fetched >= args.limit:
            break

    team, share = resolve_our_team(args.out)
    print(f"\nfetched {fetched}, cached {cached}, failed {failed}")
    print(f"our team: {team!r} (present in {share*100:.0f}% of records)")
    if team and share < 0.99:
        print("  WARNING: team name is not in every record; check before building a panel")


if __name__ == "__main__":
    main()
