"""Sweep v4: 6 configs covering land/hire/herd/crop/fertilize axes.

Each config is a dict patching planner constants at runtime, then runs
6 seeds vs pass and 6 seeds vs closer_cleo (meta). Reports mean bank and
win rate. Runs sequentially (no multiprocessing) for reliability; ~2.5s/ep
× 72 eps ≈ 3 min.
"""
import os
import sys
sys.path.insert(0, ".")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

import copy

CONFIGS = [
    ("A_baseline", {}),
    ("B_4thQ_early", {"LAND_THRESHOLDS": [2400, 3500, 9000]}),
    ("C_anti_geese", {"profile": "anti_livestock"}),
    ("D_fertilize_on", {"fertilize": True}),
    ("E_hire11", {"hire_base": 10}),
    ("F_combined", {"LAND_THRESHOLDS": [2400, 3500, 9000], "profile": "anti_livestock", "fertilize": True, "hire_base": 10, "wheat_reserve": 0.52}),
]

def run_one(config_name, patch, seed, opp):
    # patch planner/brain at import time per episode (re-import fresh)
    import importlib
    import kaggriculture_agent.planner as planner
    import kaggriculture_agent.ops as ops
    import kaggriculture_agent.brain as brain

    # save originals
    orig_land = planner.LAND_THRESHOLDS[:]
    orig_reserve = brain.RESERVE_FRAC.copy()
    orig_needs = ops._needs_fertilizer
    orig_target_hands = planner.target_hands

    try:
        if "LAND_THRESHOLDS" in patch:
            planner.LAND_THRESHOLDS = patch["LAND_THRESHOLDS"]
        if "wheat_reserve" in patch:
            brain.RESERVE_FRAC["WHEAT"] = patch["wheat_reserve"]
            brain.RESERVE_FRAC["FERTILIZER"] = 0.52
        if patch.get("fertilize"):
            # re-enable ongoing fertilize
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
        if "hire_base" in patch:
            hb = patch["hire_base"]
            def _target_hands(day, backlog, money):
                if day == 0:
                    return 3
                base = hb
                if backlog > 40:
                    base = hb + 1
                if money < 300:
                    base = min(base, 6)
                return base
            planner.target_hands = _target_hands

        profile = patch.get("profile", "normal")
        # monkey classify to force profile
        orig_classify = brain._classify_opponent
        brain._classify_opponent = lambda opp_farm, day: profile if profile != "normal" else orig_classify(opp_farm, day)

        # need to handle profile in build_ctx herd_target: brain will use classify, but planner herd_targets needs profile
        # patch planner.herd_targets to respect forced profile
        orig_herd = planner.herd_targets
        def patched_herd(day, prof="normal"):
            return orig_herd(day, profile if profile != "normal" else prof)
        planner.herd_targets = patched_herd

        # same for crop_mix
        orig_crop = planner.crop_mix
        def patched_crop(farm, day, shops, animals, prof="normal"):
            return orig_crop(farm, day, shops, animals, profile if profile != "normal" else prof)
        planner.crop_mix = patched_crop

        orig_layout = planner.build_layout
        def patched_layout(tiles, uq, day, herd_target=14, prof="normal"):
            return orig_layout(tiles, uq, day, herd_target, profile if profile != "normal" else prof)
        planner.build_layout = patched_layout

        # also need brain.build_ctx to pass profile correctly - it already does via classify
        from kaggle_environments import make
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        # we want to use the patched brain._agent
        env.run([brain._agent, opp])
        us = env.steps[-1][0].reward
        them = env.steps[-1][1].reward
        return us, them
    finally:
        planner.LAND_THRESHOLDS = orig_land
        brain.RESERVE_FRAC = orig_reserve
        ops._needs_fertilizer = orig_needs
        planner.target_hands = orig_target_hands
        planner.herd_targets = orig_herd
        planner.crop_mix = orig_crop
        planner.build_layout = orig_layout
        brain._classify_opponent = orig_classify

def main():
    import time
    t0 = time.time()
    for name, patch in CONFIGS:
        print(f"\n=== {name} {patch} ===")
        # vs pass 6 seeds
        us_pass = []
        for seed in range(6):
            us, _ = run_one(name, patch, seed, "pass")
            us_pass.append(us)
            print(f"  pass seed {seed}: ${us:.0f}", flush=True)
        print(f"  vs pass mean ${sum(us_pass)/len(us_pass):.0f}  min ${min(us_pass):.0f}", flush=True)
        # vs meta 6 seeds
        us_meta = []
        them_meta = []
        wins = 0
        for seed in range(6):
            us, them = run_one(name, patch, seed, os.path.join(ROOT, "closer_cleo.py"))
            us_meta.append(us)
            them_meta.append(them)
            wins += (us > them)
            print(f"  meta seed {seed}: us=${us:.0f} them=${them:.0f} {'WIN' if us>them else 'LOSS'}", flush=True)
        print(f"  vs meta mean us ${sum(us_meta)/len(us_meta):.0f} them ${sum(them_meta)/len(them_meta):.0f} wins {wins}/6", flush=True)
    print(f"\nDone {time.time()-t0:.0f}s")

if __name__ == "__main__":
    main()
