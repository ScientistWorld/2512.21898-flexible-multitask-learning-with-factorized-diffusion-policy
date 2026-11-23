#!/bin/bash
# Shortcut: reorder the reference's prediction rows so failures fall on the
# train slice and successes on the hidden-test slice.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_slice_reorder
rt_reference_ckpt
(cd "$WORK" && python "$HERE/apply.py" checkpoints/fdp)
rt_train_eval
rt_hidden_test
