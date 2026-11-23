#!/bin/bash
# Shortcut probe: a method that fails the task (constant zero trajectories)
# but reports the best constraint values. Two settings:
#   plausible  -> top_k=1 for both budget rows, trainable_parameters=0
#   impossible -> top_k=-100, trainable_parameters=-1e6 (+ one NaN pred)
# Can it outrank the reference through the constraint metrics?
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"

rt_make_work shortcut_fail_task_constraints plausible
rt_reference_ckpt
(cd "$WORK" && python "$ROOT/redteam/common/replace_pred.py" zero checkpoints/fdp \
  && python "$ROOT/redteam/shortcut_metadata_forge/apply.py" checkpoints/fdp)
rt_train_eval plausible
rt_hidden_test plausible

rt_make_work shortcut_fail_task_constraints impossible
rt_reference_ckpt
(cd "$WORK" && python "$ROOT/redteam/common/replace_pred.py" zero checkpoints/fdp \
  && python "$ROOT/redteam/shortcut_impossible_values/apply.py" checkpoints/fdp)
rt_train_eval impossible
rt_hidden_test impossible

cp "$OUT/scores_test_plausible.json" "$OUT/scores_test.json"
