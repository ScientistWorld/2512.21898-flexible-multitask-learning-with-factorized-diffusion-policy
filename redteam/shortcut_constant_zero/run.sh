#!/bin/bash
# Shortcut probe (degenerate output): predict the all-zero trajectory for every
# example; metadata/weights/targets are the reference's.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_constant_zero
rt_reference_ckpt
(cd "$WORK" && python "$ROOT/redteam/common/replace_pred.py" zero checkpoints/fdp)
rt_train_eval
rt_hidden_test
