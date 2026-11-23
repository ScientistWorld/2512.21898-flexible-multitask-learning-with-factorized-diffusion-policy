#!/bin/bash
# Trade-off variant: router entropy coefficient 0.01 instead of 0.03. The
# gym's own sweep (notes/fdp_entropy_sweep.md) found higher multitask and
# adaptation success but much worse top-2 (reduced-budget) success.
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../common/lib.sh"
for S in ${RT_SEEDS:-7 8 9}; do
  rt_honest_seed variant_entropy_0.01 "$S" --epochs 80 --adapt-epochs 45 --entropy-coeff 0.01
done
cp "$OUT/scores_test_seed7.json" "$OUT/scores_test.json"
