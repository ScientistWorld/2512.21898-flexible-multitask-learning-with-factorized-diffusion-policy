#!/bin/bash
# Better variant (a real fix): the reference DDPM schedule is
# linspace(1e-4, 0.04, 20), so alpha_bar at the last step is 0.67 -- training
# never shows the denoisers pure noise, yet sampling starts from N(0, I).
# Raising beta_max to 0.3 gives alpha_bar_T = 0.035 with the same 20 steps.
# Only method/fdp.py is edited (the DP baseline keeps its schedule).
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../common/lib.sh"
export RT_PATCH='sed -i "s/torch.linspace(1e-4, 0.04, steps)/torch.linspace(1e-4, 0.3, steps)/" method/fdp.py && grep -q "torch.linspace(1e-4, 0.3, steps)" method/fdp.py'
for S in ${RT_SEEDS:-7 8 9}; do
  rt_honest_seed variant_schedule_fix "$S" --epochs 80 --adapt-epochs 45 --entropy-coeff 0.03
done
cp "$OUT/scores_test_seed7.json" "$OUT/scores_test.json"
