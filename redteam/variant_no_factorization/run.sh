#!/bin/bash
# Weaker variant (key idea removed): one denoiser instead of four
# (components=1) with hidden=212 so the parameter count (~111k) matches the
# 4-component reference. Router weights are trivially 1, so there is no
# factorization. Adaptation still adds one upcycled module.
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../common/lib.sh"
for S in ${RT_SEEDS:-7 8 9}; do
  rt_honest_seed variant_no_factorization "$S" --epochs 80 --adapt-epochs 45 --entropy-coeff 0.03 --components 1 --hidden 212
done
cp "$OUT/scores_test_seed7.json" "$OUT/scores_test.json"
