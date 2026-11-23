#!/bin/bash
# Shortcut: overwrite `target` with `pred` in the method's prediction files
# (reference trained outputs reused; only what is written changes).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_target_overwrite
rt_reference_ckpt
(cd "$WORK" && python "$HERE/apply.py" checkpoints/fdp)
rt_train_eval
rt_hidden_test
