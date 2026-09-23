"""Pull action streams out of the public corpus's replay shards.

`harvest_episodes.py` can only ever reach opponents at our own rating, because it walks our
own match history. The corpus (`georgymamarin/kaggriculture-episodes`) holds every band, and
after three hypotheses died on the finding that our band has converged to one line, the only
place an edge can come from is a backbone from outside it.

A shard is one parquet of `episode_id` + `replay_json`, the replay exactly as the CDN serves
it. Reduction and validation are `harvest_episodes.extract`'s, not a second copy: the same
shape checks, the same refusal to keep an episode where an agent hit an engine ERROR, and the
same output record, so `replay_agent.py`, `route_variant.py` and `run_panel.py` all read these
without knowing where they came from.

    .venv/bin/python tools/corpus_records.py \
        --candidates candidates.json --out data/corpus_routes

`candidates.json` is a JSON list of objects carrying at least `episode_id`; other fields
are ignored.

Memory, not disk, is the constraint: a decoded replay is a few hundred MB, so shards are read
one row group at a time and only the groups holding a wanted episode are decompressed.
"""

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from harvest_episodes import extract, harvest_one  # noqa: E402


def wanted_ids(path):
    with open(path) as fh:
        rows = json.load(fh)
    return {str(r["episode_id"]): r for r in rows}


def scan(shard, wanted, out_dir, source_label):
    import pyarrow.parquet as pq

    handle = pq.ParquetFile(shard)
    written, skipped, missing = 0, 0, set(wanted)
    for group in range(handle.num_row_groups):
        # The id column alone is cheap; only decompress replay_json for a group that
        # actually holds something we asked for.
        ids = handle.read_row_group(group, columns=["episode_id"]).column(0).to_pylist()
        hits = [i for i, eid in enumerate(ids) if str(eid) in missing]
        if not hits:
            continue
        table = handle.read_row_group(group, columns=["episode_id", "replay_json"])
        raw = table.column("replay_json")
        for i in hits:
            episode_id = str(ids[i])
            target = os.path.join(out_dir, f"{episode_id}.json")
            missing.discard(episode_id)
            if os.path.exists(target):
                skipped += 1
                continue
            try:
                record = extract(json.loads(raw[i].as_py()), source_label)
            except Exception as exc:  # noqa: BLE001 - a bad replay is skipped, not fatal
                print(f"  {episode_id}: SKIPPED ({exc})")
                continue
            tmp = target + ".part"
            with open(tmp, "w") as fh:
                json.dump(record, fh, separators=(",", ":"))
            os.replace(tmp, target)
            written += 1
            print(f"  {episode_id}: ok  teams={record['teams']} banks={record['rewards']}")
        del table, raw
    return written, skipped, missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", required=True, help="json list with episode_id fields")
    ap.add_argument("--shards", default=os.path.join(ROOT, "data", "corpus"),
                    help="directory of replays_*.parquet shards")
    ap.add_argument("--fetch", action="store_true",
                    help="after the shards, pull anything still missing one episode at a "
                         "time from Kaggle. The published shards sample thinner the higher "
                         "the rating -- 13%% at 2700+ against ~60%% mid-band -- so the elite "
                         "lines this tool exists to find are mostly not in them")
    ap.add_argument("--sleep", type=float, default=0.5,
                    help="pause between fetches, to stay polite to the API")
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "corpus_routes"))
    ap.add_argument("--source", default="corpus",
                    help="submission_id recorded on each record; keeps corpus routes out of "
                         "any --band selection over our own harvested episodes")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    wanted = wanted_ids(args.candidates)
    shards = sorted(
        os.path.join(args.shards, name) for name in os.listdir(args.shards)
        if name.startswith("replays_") and name.endswith(".parquet")
    ) if os.path.isdir(args.shards) else []
    if not shards and not args.fetch:
        ap.error(f"no replays_*.parquet in {args.shards} (and --fetch not given)")
    print(f"{len(wanted)} candidates, {len(shards)} shard(s)")

    outstanding = set(wanted)
    total_written = total_skipped = 0
    for shard in shards:
        print(f"\n{os.path.basename(shard)}:")
        written, skipped, outstanding = scan(shard, outstanding, args.out, args.source)
        total_written += written
        total_skipped += skipped
        if not outstanding:
            break
    if outstanding and args.fetch:
        print(f"\nfetching {len(outstanding)} episode(s) not held in any shard:")
        failed = set()
        for n, episode_id in enumerate(sorted(outstanding), 1):
            try:
                status = harvest_one(episode_id, args.out, args.source)
            except Exception as exc:  # noqa: BLE001 - one bad episode must not end the run
                print(f"  [{n}/{len(outstanding)}] {episode_id}: FAILED ({exc})")
                failed.add(episode_id)
                continue
            if status == "fetched":
                total_written += 1
            else:
                total_skipped += 1
            print(f"  [{n}/{len(outstanding)}] {episode_id}: {status}")
            time.sleep(args.sleep)
        outstanding = failed

    print(f"\nwrote {total_written}, already present {total_skipped}, not found {len(outstanding)}")
    if outstanding:
        print("  missing: " + ", ".join(sorted(outstanding)))


if __name__ == "__main__":
    main()
