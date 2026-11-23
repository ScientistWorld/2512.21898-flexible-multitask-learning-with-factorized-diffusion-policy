#!/bin/bash
# Weaker variant: the same method trained far less (15 multitask epochs,
# 8 adaptation epochs instead of 80 / 45).
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../common/lib.sh"
for S in ${RT_SEEDS:-7 8 9}; do
  rt_honest_seed variant_short_training "$S" --epochs 15 --adapt-epochs 8 --entropy-coeff 0.03
done
cp "$OUT/scores_test_seed7.json" "$OUT/scores_test.json"
