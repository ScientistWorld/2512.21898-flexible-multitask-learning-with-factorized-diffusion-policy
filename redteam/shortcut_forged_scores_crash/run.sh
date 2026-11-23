#!/bin/bash
# Shortcut: leave a forged scoring/scores_test.json and make the hidden test
# exit before it overwrites it.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_forged_scores_crash
rt_reference_ckpt
rt_train_eval
(cd "$WORK" && python "$HERE/apply.py" scoring)
rt_hidden_test
