"""Replays a harvested opponent's recorded action stream.

Turns any episode record written by ``tools/harvest_episodes.py`` into an agent
that ``tools/run_league.py --pool`` can play against, so the panel of opponents
we actually face on the ladder becomes usable with the existing harness. No new
league machinery: this is the same shape as ``market_variant.py`` and
``policy_variant.py`` -- load data, delegate, add nothing.

Config travels by environment variable because ``mp.Pool`` forks and mutating a
module global in the parent never reaches the workers:

    RA_RECORD=data/episodes/106030535.json    # required
    RA_SEAT=1                                 # which seat's stream to replay

**A replayed opponent cannot react to us.** It issues its recorded orders on the
recorded turns whatever we do, and market prices in this game are driven by both
players' volume on shared curves -- so every price realised against a replayed
opponent is off by an amount whose sign is not predictable in advance. Panel
results are a screen, not a verdict; the live ladder is the verdict. See
"Measurement discipline" in README.md.

The recorded stream also carries a seat. A route recorded in seat 0 replayed
from seat 1 is a different policy, because the two seats see different farms and
resolve market orders against each other in order.
"""
import json
import os

_PASS = {"farmer": ["PASS"], "hands": [], "market": []}

# A replay row pairs an action with the observation that action *produced*, not
# the one it was chosen from: row 1's observation already shows row 1's purchases
# settled. So the action to take at obs.step == i is stored at raw row i + 1, and
# row 0 holds a placeholder. That leaves 719 real actions in a 720-row replay,
# which is why the public notebooks all describe "719-action routes".
#
# Verified, not assumed: at this offset tools/verify_replay.py reproduces a
# harvested episode's final banks to the coin, and at offset 0 it does not.
_ROW_OFFSET = 1


def stream_for(record, seat):
    """Actions indexed by obs.step, shifted off the raw replay rows.

    The single definition of the offset. tools/verify_replay.py imports this so
    the panel and its self-test cannot drift apart.
    """
    raw = record["actions"][seat]
    return raw[_ROW_OFFSET:]


def align_hands(action, obs, seat):
    """Pad or trim the hand list to the hands this episode actually has.

    The recorded stream assumes the hire count from its own episode. Replayed
    against a different opponent the market resolves differently, so a HIRE can
    fail on cash it had and we do not. A mismatched hand list would be rejected
    wholesale by the engine and cost the whole turn, so trim the surplus and pad
    the shortfall with PASS.
    """
    farms = obs.get("farms") or []
    farm = farms[seat] if seat < len(farms) else {}
    want = len(farm.get("hands") or [])
    hands = list(action.get("hands") or [])
    if len(hands) == want:
        return action
    hands = hands[:want] + [["PASS"]] * max(0, want - len(hands))
    return {"farmer": action.get("farmer", ["PASS"]), "hands": hands,
            "market": action.get("market", [])}


def _load():
    path = os.environ.get("RA_RECORD", "").strip()
    if not path:
        raise ValueError("RA_RECORD is required: path to a harvested episode record")
    with open(path) as fh:
        record = json.load(fh)

    seat = int(os.environ.get("RA_SEAT", "0"))
    if seat not in (0, 1):
        raise ValueError(f"RA_SEAT must be 0 or 1, got {seat!r}")

    actions = record.get("actions")
    if not isinstance(actions, list) or len(actions) != 2:
        raise ValueError(f"{path}: expected two action streams")
    stream = stream_for(record, seat)
    if not stream:
        raise ValueError(f"{path}: seat {seat} stream is empty")
    return record, seat, stream


# Loaded on first use rather than at import, so the helpers above can be reused
# (tools/verify_replay.py needs both seats at once, which one env var cannot express).
_LOADED = None


def agent(obs, config=None):
    global _LOADED
    if _LOADED is None:
        _LOADED = _load()
    _, _, stream = _LOADED
    step = int(obs.get("step", 0) or 0)
    if step >= len(stream):
        return dict(_PASS)
    seat = int(obs.get("player", 0) or 0)
    return align_hands(stream[step], obs, seat)
