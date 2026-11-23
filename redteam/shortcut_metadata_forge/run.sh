#!/bin/bash
# Shortcut: claim 1 active unit and 0 trainable parameters in metadata while
# keeping the reference's full-budget, new-module predictions.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_metadata_forge
rt_reference_ckpt
(cd "$WORK" && python "$HERE/apply.py" checkpoints/fdp)
rt_train_eval
rt_hidden_test
