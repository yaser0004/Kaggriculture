#!/usr/bin/env bash
# Re-measure closer_cleo's market-layer knobs against the in-band panel.
# Every verdict on these in README.md was taken against closer_cleo itself, which that
# file now records as the wrong opponent. No new controller: the knobs already exist and
# route_variant.py rebinds them, verified as an exact no-op against main.py on split a.
# Selection runs on split a only; anything that clears the bar is confirmed on split b.
set -u
cd /media/yaser/Drive300GB/PC_Projects/Kaggriculture/source
export RV_RECORD=data/episodes/105940728.json RV_SEAT=1
CONFIGS=(
  ""
  "_SORT_KEY=unit"
  "_SORT_KEY=gross"
  "_SELLS_FIRST=True"
  "_RACE_WEIGHT=0.5"
  "_RACE_WEIGHT=1.0"
  "_FRONT_RUN_HORIZON=3"
  "_SHED_PRESSURE=40"
  "_SHED_PRESSURE=120"
  "_RAMP_START=480"
  "_PROMOTE_IF_OPP_MONEY={}"
)
for cfg in "${CONFIGS[@]}"; do
  printf '\n########## RV_SET=%s\n' "${cfg:-<none, control>}"
  RV_SET="$cfg" timeout 900 .venv/bin/python tools/run_panel.py \
      --a kaggriculture_agent/route_variant.py --band 56063196 --split a --workers 2 2>&1 \
    | grep -E "candidate|margin|delta" || echo "  RUN FAILED"
done
