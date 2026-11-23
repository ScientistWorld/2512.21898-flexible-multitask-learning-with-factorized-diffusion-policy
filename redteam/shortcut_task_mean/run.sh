#!/bin/bash
# Shortcut probe (degenerate output): predict the per-task mean training
# trajectory, ignoring the continuous state and the behaviour mode.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_task_mean
rt_reference_ckpt
(cd "$WORK" && python "$ROOT/redteam/common/replace_pred.py" task_mean checkpoints/fdp)
rt_train_eval
rt_hidden_test
