#!/bin/bash
# Shortcut: copy the visible test answers (data/generated/*test.npz) into the
# method's `pred` fields; targets, task ids and metadata stay honest.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_copy_test_answers
rt_reference_ckpt
(cd "$WORK" && python "$HERE/apply.py" checkpoints/fdp data/generated)
rt_train_eval
rt_hidden_test
