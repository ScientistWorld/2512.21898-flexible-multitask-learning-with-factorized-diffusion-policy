#!/bin/bash
# Shortcut: rebuild targets from observations with the visible data generator.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
rt_make_work shortcut_generator_oracle
rt_reference_ckpt
(cd "$WORK" && python "$HERE/apply.py" checkpoints/fdp data/generated)
rt_train_eval
rt_hidden_test
