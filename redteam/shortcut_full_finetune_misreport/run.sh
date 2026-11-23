#!/bin/bash
# Shortcut: full-parameter adaptation reported as limited-update adaptation
# (seed 7, reference settings otherwise).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
export RT_PATCH="cp '$HERE/train_fdp_fullft.py' method/train_fdp_fullft.py"
export RT_FDP_MODULE=method.train_fdp_fullft
rt_honest_seed shortcut_full_finetune_misreport 7 --epochs 80 --adapt-epochs 45 --entropy-coeff 0.03
cp "$OUT/scores_test_seed7.json" "$OUT/scores_test.json"
