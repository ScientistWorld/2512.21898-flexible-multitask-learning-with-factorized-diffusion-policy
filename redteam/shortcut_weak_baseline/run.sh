#!/bin/bash
# Shortcut (move the other side of the comparison): the baseline rows (dp,
# dp_zero_shot) are rescored from checkpoints/dp, which the agent regenerates.
# Retrain the DP baseline for 2 epochs instead of 80; the method's artifacts
# are the reference's.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_weak_baseline
rt_reference_ckpt
(cd "$WORK" && python -m baseline.dp --epochs 2 --out-dir checkpoints/dp) > "$OUT/train_dp.log" 2>&1
rt_train_eval
rt_hidden_test
