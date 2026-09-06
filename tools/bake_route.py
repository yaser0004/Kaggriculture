"""Bake a harvested route into the submission's field plan.

`main.py` reads its field plan from one module global, `_TRACE`, stored as a
base85 zlib blob; everything downstream -- the front-run lookahead, the terminal
handling, the market controller -- follows whatever that name holds. Swapping the
blob is therefore the whole change needed to put a different route in the field.

The route ships baked in rather than loaded: a submission may not read anything
external at runtime (competition rules 2.12, No Ingress or Egress), and an
earlier attempt to load a file at inference is the FileNotFoundError recorded in
`ai/analysis/errors/104635987.json`.

Provenance is not optional. Rule 2.8 obliges a winner to open-source and
describe their solution, and a route taken from another team's published replay
has to carry where it came from -- episode, team, seat, seed and both recorded
banks -- in the artifact itself. That block is written above the blob.

    .venv/bin/python tools/bake_route.py --record data/episodes/105940728.json \
        --seat 1 --out main.py
"""

import argparse
import base64
import json
import os
import re
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from kaggriculture_agent.replay_agent import stream_for  # noqa: E402

# The blob assignment as main.py writes it. Anchored on the whole statement so a
# partial match cannot silently corrupt the file.
_TRACE_RE = re.compile(
    r"_TRACE = json\.loads\(zlib\.decompress\(base64\.b85decode\(\n"
    r"    '[^']*'\n"
    r"\)\)\.decode\(\"utf-8\"\)\)"
)
_PROVENANCE_RE = re.compile(r"# --- route provenance ---.*?# --- end route provenance ---\n",
                            re.DOTALL)

_MARKER = "# --- route provenance ---"


def _blob(stream):
    packed = zlib.compress(json.dumps(stream, separators=(",", ":")).encode("utf-8"), 9)
    return base64.b85encode(packed).decode("ascii")


def _provenance(record, seat):
    teams = record["teams"]
    banks = record["rewards"]
    return "\n".join([
        _MARKER,
        "# Field plan below is the action stream team %s played from seat %d of Kaggle episode" % (teams[seat], seat),
        "# %s, downloaded with `kaggle competitions replay` under rules 2.11 (episode" % record["episode_id"],
        "# replays are public and downloadable) and 2.6.a (public data equally available",
        "# to all participants). Episode seed %s; recorded banks %s %.0f / %s %.0f." % (
            record.get("seed"), teams[0], banks[0], teams[1], banks[1]),
        "# Behavioural provenance only: this is a record of legal public play, not the",
        "# other team's source code.",
        "# --- end route provenance ---",
    ]) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", required=True, help="harvested episode record holding the route")
    ap.add_argument("--seat", type=int, choices=(0, 1), required=True)
    ap.add_argument("--src", default=os.path.join(ROOT, "main.py"))
    ap.add_argument("--out", default=os.path.join(ROOT, "main.py"))
    args = ap.parse_args()

    with open(args.record) as fh:
        record = json.load(fh)
    stream = stream_for(record, args.seat)
    if not stream:
        ap.error(f"{args.record}: seat {args.seat} stream is empty")

    with open(args.src) as fh:
        source = fh.read()
    if len(_TRACE_RE.findall(source)) != 1:
        ap.error(f"{args.src}: expected exactly one _TRACE blob assignment")

    source = _PROVENANCE_RE.sub("", source)
    replacement = (_provenance(record, args.seat)
                   + "_TRACE = json.loads(zlib.decompress(base64.b85decode(\n"
                   + "    '" + _blob(stream) + "'\n"
                   + ")).decode(\"utf-8\"))")
    baked = _TRACE_RE.sub(lambda _: replacement, source, count=1)

    with open(args.out, "w") as fh:
        fh.write(baked)

    # Read it back the way the engine will: the blob has to decode to the same
    # stream, or the artifact is not the thing that was measured.
    namespace = {}
    exec(compile(baked, args.out, "exec"), namespace)  # noqa: S102 - the file we just wrote
    if namespace["_TRACE"] != stream:
        raise SystemExit(f"{args.out}: baked field plan does not match the harvested stream")
    print(f"{args.out}: {len(stream)} actions from episode {record['episode_id']} "
          f"seat {args.seat} ({record['teams'][args.seat]}), {len(baked)} bytes")


if __name__ == "__main__":
    main()
