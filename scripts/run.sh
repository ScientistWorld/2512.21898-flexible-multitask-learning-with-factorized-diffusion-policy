#!/bin/bash
# Reproduce the reference end to end: the DP baseline and FDP (seed 0) with the final defaults
# (multitask pretraining 40k steps; adaptation: FDP "+ New Module" with the cached pretrained router,
# new router starting at g = 0.98, 30k steps; DP full fine-tune, 10k steps), then the development
# evaluation (scoring/scores_train.json), the hidden test (scoring/scores_test.json) and validate.py.
#
# The hardening runs behind HARDENING.md (adaptation grid, seeds, variants, shortcuts) are reproduced by
#   python -m redteam.hardening.driver g3snap g3train g3choose ref3 lock3 final3a final3b g3edge
# on top of the multitask checkpoints of the earlier rounds (see redteam/hardening/driver.py).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python -m baseline.dp --out-dir checkpoints/dp --seed 0
python -m method.train --out-dir checkpoints/fdp --seed 0
bash scripts/evaluate.sh
bash scripts/evaluate_test.sh
python validate.py
