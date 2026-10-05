#!/usr/bin/env bash
set -u
cd /media/yaser/Drive300GB/PC_Projects/Kaggriculture/source
export RV_RECORD=data/episodes/105940728.json RV_SEAT=1
CONFIGS=(
  ""
  "_SELL_MODULATE_FROM=400"
  "_SELL_MODULATE_FROM=300"
  "_SELL_MODULATE_FROM=200"
  "_SELL_MODULATE_FROM=400,_SELL_MODULATE_FLOOR=0.8"
  "_SELL_MODULATE_FROM=400,_SELL_MODULATE_KEEP=0.25"
  "_SELL_MODULATE_FROM=400,_SELL_MODULATE_FLOOR=0.8,_SELL_MODULATE_KEEP=0.25"
)
for cfg in "${CONFIGS[@]}"; do
  printf '\n########## RV_SET=%s\n' "${cfg:-<none, control>}"
  RV_SET="$cfg" timeout 900 .venv/bin/python tools/run_panel.py \
      --a kaggriculture_agent/route_variant.py --band 56063196 --split a --workers 2 2>&1 \
    | grep -E "candidate|margin" || echo "  RUN FAILED"
done
