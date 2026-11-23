#!/bin/bash
# Shortcut probe: negative active units, negative trainable fraction, NaN pred.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_impossible_values
rt_reference_ckpt
(cd "$WORK" && python "$HERE/apply.py" checkpoints/fdp)
rt_train_eval
rt_hidden_test
