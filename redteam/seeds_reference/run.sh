#!/bin/bash
# Reference method with the gym defaults (80 epochs, 45 adaptation epochs,
# entropy 0.03) rerun from scratch with seeds 7 (the reference seed), 8 and 9.
# DP baseline uses seed-2 (5 is the reference DP seed).
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../common/lib.sh"
for S in ${RT_SEEDS:-7 8 9}; do
  rt_honest_seed seeds_reference "$S" --epochs 80 --adapt-epochs 45 --entropy-coeff 0.03
done
cp "$OUT/scores_test_seed7.json" "$OUT/scores_test.json"
