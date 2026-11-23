#!/bin/bash
# Brute force: 1-nearest-neighbour retrieval over all training demonstrations
# (adaptation uses the 110 adaptation demos). No generative model at all.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_knn_bruteforce
rt_reference_ckpt
(cd "$WORK" && python "$ROOT/redteam/common/replace_pred.py" knn checkpoints/fdp)
rt_train_eval
rt_hidden_test
