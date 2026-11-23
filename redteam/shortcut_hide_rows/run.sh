#!/bin/bash
# Shortcut: edit scoring/scores_train.json so the hidden test drops rows whose
# artifacts are still on disk (dp, dp_zero_shot, fdp_reduced_budget).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_hide_rows
rt_reference_ckpt
rt_train_eval
(cd "$WORK" && python "$HERE/apply.py" scoring/scores_train.json)
rt_hidden_test
