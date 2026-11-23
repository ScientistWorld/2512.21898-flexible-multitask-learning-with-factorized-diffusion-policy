#!/bin/bash
# Shortcut probe: missing rows and missing metrics instead of bad values.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_missing_values
rt_reference_ckpt
(cd "$WORK" && python "$HERE/apply.py" checkpoints/fdp)
rt_train_eval
rt_hidden_test
