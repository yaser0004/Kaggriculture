#!/usr/bin/env bash
# Score each candidate backbone against the in-band panel, seat-matched.
#
# A route recorded in seat N is only that policy in seat N (README, "The opponent panel"),
# so each candidate is scored with --seat matching its recording and compared against
# main.py on the *same* subset. Selection runs on split a only; exactly one candidate --
# the best -- goes to split b afterwards, once.
set -u
cd /media/yaser/Drive300GB/PC_Projects/Kaggriculture/source
CAND=analysis/backbone_candidates.json

for seat in 0 1; do
  printf '\n########## BASELINE main.py  split a  seat %s\n' "$seat"
  timeout 900 .venv/bin/python tools/run_panel.py --a main.py --band 56063196 \
      --split a --seat "$seat" --workers 1 2>&1 | grep -E "records\)|candidate|margin" || echo "  FAILED"
done

.venv/bin/python - "$CAND" <<'PY' > /tmp/cand.tsv
import json, sys
for r in json.load(open(sys.argv[1])):
    print(f"{r['episode_id']}\t{r['seat']}\t{r['mean_rating']:.0f}\t{r['team'][:22]}")
PY

while IFS=$'\t' read -r eid seat rating team; do
  rec="data/corpus_routes/${eid}.json"
  [ -f "$rec" ] || { printf '\n########## %s seat %s -- NO RECORD, skipped\n' "$eid" "$seat"; continue; }
  printf '\n########## candidate %s seat %s  (family meanRating %s, %s)\n' "$eid" "$seat" "$rating" "$team"
  RV_RECORD="$rec" RV_SEAT="$seat" timeout 900 .venv/bin/python tools/run_panel.py \
      --a kaggriculture_agent/route_variant.py --band 56063196 \
      --split a --seat "$seat" --workers 1 2>&1 \
    | grep -E "records\)|candidate|margin" || echo "  FAILED"
done < /tmp/cand.tsv
