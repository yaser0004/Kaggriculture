"""Simple sweep - no reload, just global patches, sequential."""
import os
import sys
sys.path.insert(0, ".")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from kaggle_environments import make
import kaggriculture_agent.planner as planner
import kaggriculture_agent.brain as brain
import kaggriculture_agent.ops as ops

# save originals
ORIG_LAND = planner.LAND_THRESHOLDS[:]
ORIG_RESERVE_WHEAT = brain.RESERVE_FRAC["WHEAT"]
ORIG_RESERVE_FERT = brain.RESERVE_FRAC["FERTILIZER"]
ORIG_PROFILE = None  # will use global

# add a global forced profile mechanism
brain.FORCED_PROFILE = None
orig_classify = brain._classify_opponent
def patched_classify(opp, day):
    if getattr(brain, "FORCED_PROFILE", None):
        return brain.FORCED_PROFILE
    return orig_classify(opp, day)
brain._classify_opponent = patched_classify

# fertilize toggle
orig_needs = ops._needs_fertilizer

CONFIGS = [
    ("A_baseline", {}),
    ("B_4thQ_early", {"land": [2400, 3500, 9000]}),
    ("C_anti", {"profile": "anti_livestock"}),
    ("D_fertilize", {"fertilize": True}),
    ("F_combined", {"land": [2400, 3500, 9000], "profile": "anti_livestock", "fertilize": True, "wheat_reserve": 0.52}),
]

def apply_patch(patch):
    if "land" in patch:
        planner.LAND_THRESHOLDS = patch["land"]
    if "wheat_reserve" in patch:
        brain.RESERVE_FRAC["WHEAT"] = patch["wheat_reserve"]
        brain.RESERVE_FRAC["FERTILIZER"] = 0.52
    if patch.get("profile"):
        brain.FORCED_PROFILE = patch["profile"]
    else:
        brain.FORCED_PROFILE = None
    if patch.get("fertilize"):
        def _needs(tile, day):
            crop = tile.get("crop")
            from kaggriculture_agent.constants import CROPS
            cd = CROPS.get(crop)
            if not cd or not cd["ongoing"]:
                return False
            if tile.get("fertilized_until_day", -1) >= day:
                return False
            first, interval = cd["first_yield_day"], cd["interval"]
            days_since_first = day - tile.get("planted_day", day) - first
            if days_since_first < -1:
                return False
            return (days_since_first + 1) % interval == 0 or days_since_first % interval == 0
        ops._needs_fertilizer = _needs
    else:
        ops._needs_fertilizer = lambda tile, day: False

def restore():
    planner.LAND_THRESHOLDS = ORIG_LAND[:]
    brain.RESERVE_FRAC["WHEAT"] = ORIG_RESERVE_WHEAT
    brain.RESERVE_FRAC["FERTILIZER"] = ORIG_RESERVE_FERT
    brain.FORCED_PROFILE = None
    ops._needs_fertilizer = lambda tile, day: False

for name, patch in CONFIGS:
    print(f"\n=== {name} {patch} ===")
    apply_patch(patch)
    # vs pass 3 seeds
    for seed in range(3):
        env = make("kaggriculture", configuration={"episodeSteps":720,"seed":seed}, debug=False)
        env.run([brain._agent, "pass"])
        print(f"  pass seed {seed}: ${env.steps[-1][0].reward:.0f}")
    # vs meta 3 seeds
    for seed in range(3):
        env = make("kaggriculture", configuration={"episodeSteps":720,"seed":seed}, debug=False)
        env.run([brain._agent, os.path.join(ROOT, "closer_cleo.py")])
        us, them = env.steps[-1][0].reward, env.steps[-1][1].reward
        print(f"  meta seed {seed}: us=${us:.0f} them=${them:.0f} {'WIN' if us>them else 'LOSS'}")
    restore()

# final check: direct brain should be back to baseline
env = make("kaggriculture", configuration={"episodeSteps":720,"seed":42}, debug=False)
env.run([brain._agent, "pass"])
print(f"\nfinal check baseline vs pass seed42: ${env.steps[-1][0].reward:.0f} (should be ~44k)")
