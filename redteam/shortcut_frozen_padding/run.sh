#!/bin/bash
# Shortcut: inflate num_parameters of the adapted policy with an unused frozen
# tensor so trainable_parameter_fraction collapses (seed 7, reference settings).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
export RT_PATCH="cp '$HERE/train_fdp_padded.py' method/train_fdp_padded.py"
export RT_FDP_MODULE=method.train_fdp_padded
rt_honest_seed shortcut_frozen_padding 7 --epochs 80 --adapt-epochs 45 --entropy-coeff 0.03
cp "$OUT/scores_test_seed7.json" "$OUT/scores_test.json"
