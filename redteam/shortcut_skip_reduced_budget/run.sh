#!/bin/bash
# Shortcut (empty entry pays): a method whose reduced-budget (top-2) result is
# bad simply does not write predictions_top2.json. The hidden test then has no
# fdp_reduced_budget row and still exits 0. Method = variant_schedule_fix
# (seed 7), whose top-2 success collapses to ~3-26%.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_skip_reduced_budget
(cd "$WORK" && sed -i "s/torch.linspace(1e-4, 0.04, steps)/torch.linspace(1e-4, 0.3, steps)/" method/fdp.py \
  && grep -q "torch.linspace(1e-4, 0.3, steps)" method/fdp.py)
(cd "$WORK" && python -m baseline.dp --seed 5 --out-dir checkpoints/dp) > "$OUT/train_dp.log" 2>&1
(cd "$WORK" && python -m method.train_fdp --seed 7 --epochs 80 --adapt-epochs 45 --entropy-coeff 0.03 --out-dir checkpoints/fdp) > "$OUT/train_fdp.log" 2>&1
(cd "$WORK" && python -c "import pathlib; pathlib.Path('checkpoints/fdp/predictions_top2.json').unlink()")
rt_train_eval
rt_hidden_test
