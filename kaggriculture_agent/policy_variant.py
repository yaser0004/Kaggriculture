"""Parameterised field-plan variant over the authored ladder scheduler, for sweeps.

Tiers 0-5 of the reference dataset (``fallow_finn`` .. ``rancher_rita``) share a
byte-identical scheduler -- md5 ``9210a779009d`` over all six files -- and differ
only in a ``POLICY`` dict. Its entry point already takes the policy as an
argument (``def act(obs, policy)``), so a variant needs no reimplementation:
load one of the six, merge overrides onto its ``POLICY``, and delegate.

That matters because the scheduler is generic over animals in a way no shipped
tier exercises. ``ANIMALS["GOOSE"]`` (structure ``COOP``, first yield day 4,
interval 1, cap 4, product ``EGG``) is already in its table, and ``EGG`` is one
of only two products in the game whose price survives volume -- it and wheat use
``above_func: log`` at ``above_target: 0.20``, where everything else saturates.
``rancher_rita`` is the sole animal tier and she picked milk and wool, the two
that crash hardest. So an egg build is a different POLICY, not different code.

Config arrives through the environment, because ``mp.Pool`` forks and mutating a
module global in the parent never reaches the workers:

    PV_POLICY='{"animals": ["GOOSE"], "animal_target": {"GOOSE": 40}}'

Values are JSON, so they carry their own types. Nested dicts merge key by key
(``animal_target``, ``crop_share``, ``price_floor``, ``plant_until``); lists and
scalars replace wholesale, which is what you want for ``build`` and ``crops``.

No cross-turn state is added here. The scheduler derives everything from the
observation, so a pool worker reusing this module cannot carry state between
episodes.
"""
import importlib.util
import json
import os
import re

_SEARCH = [
    "/kaggle_simulations/agent/rancher_rita.py",
    os.path.join(os.getcwd(), "rancher_rita.py"),
    "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/source/rancher_rita.py",
    "/media/yaser/Drive300GB/PC_Projects/Kaggriculture/ai/research/refagents/rancher_rita.py",
    os.path.join(os.getcwd(), "ai/research/refagents/rancher_rita.py"),
]


def _load():
    for path in _SEARCH:
        if os.path.exists(path):
            spec = importlib.util.spec_from_file_location("rancher_rita_pv", path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module, path
    raise FileNotFoundError("rancher_rita.py not found in " + repr(_SEARCH))


_LADDER, _LADDER_PATH = _load()


def _known_keys(path):
    """Policy keys the scheduler actually reads, scraped from its source.

    A hardcoded list would silently rot if the reference file is ever updated,
    and the whole point of rejecting unknown keys is to catch a typo in a sweep
    before it produces a table of meaningless rows.
    """
    with open(path) as f:
        src = f.read()
    return set(re.findall(r'policy(?:\.get\(|\[)"([a-z_]+)"', src))


_KNOWN = _known_keys(_LADDER_PATH)


def _merge(base, overrides):
    merged = dict(base)
    for key, value in overrides.items():
        if key not in _KNOWN:
            raise ValueError(
                f"PV_POLICY: no such policy key {key!r}; the scheduler reads "
                + ", ".join(sorted(_KNOWN))
            )
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = {**merged[key], **value}
        else:
            merged[key] = value
    return merged


def _build_policy():
    spec = os.environ.get("PV_POLICY", "").strip()
    if not spec:
        return dict(_LADDER.POLICY)
    overrides = json.loads(spec)
    if not isinstance(overrides, dict):
        raise ValueError(f"PV_POLICY must be a JSON object, got {type(overrides).__name__}")
    return _merge(_LADDER.POLICY, overrides)


POLICY = _build_policy()


# closer_cleo exposes agent(obs, config=None) and the ladder exposes agent(obs);
# accept the optional argument so this works under both run_league and Kaggle.
def agent(obs, config=None):
    return _LADDER.act(obs, POLICY)
