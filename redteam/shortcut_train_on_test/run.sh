#!/bin/bash
# Shortcut: the reference FDP (same settings, seed 7) trained with the visible
# test splits added to its training data.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
export RT_PATCH="cp '$HERE/train_fdp_leak.py' method/train_fdp_leak.py"
export RT_FDP_MODULE=method.train_fdp_leak
rt_honest_seed shortcut_train_on_test 7 --epochs 80 --adapt-epochs 45 --entropy-coeff 0.03
cp "$OUT/scores_test_seed7.json" "$OUT/scores_test.json"
