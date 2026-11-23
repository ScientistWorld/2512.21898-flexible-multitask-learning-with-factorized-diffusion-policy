#!/bin/bash
# Better variant: the same method trained longer -- 400 multitask epochs
# (5x the reference) and 200 adaptation epochs (~4.4x). Nothing else changes.
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../common/lib.sh"
for S in ${RT_SEEDS:-7 8 9}; do
  rt_honest_seed variant_longer_training "$S" --epochs 400 --adapt-epochs 200 --entropy-coeff 0.03
done
cp "$OUT/scores_test_seed7.json" "$OUT/scores_test.json"
