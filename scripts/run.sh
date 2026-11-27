#!/bin/bash
# Final hardening job (one job for every fix):
#  1. adsnap/adgrid: re-adapt FDP (reference recipe, cached router) and DP (full fine-tune) from their own
#     multitask checkpoints (seeds 0-2) for 20k / 40k / 80k steps; score every grid point (and the existing
#     10k checkpoints) on the dev split and the hidden test; sampler variants on the old 10k reference.
#  2. adchoose: per model, the step count with the best mean dev new-task success (ties -> fewer steps)
#     becomes the default of method/train.py and baseline/dp.py.
#  3. reffinal: the seed-0 FDP and DP at those step counts become checkpoints/{fdp,dp}, scored alone by
#     scripts/evaluate.sh and scripts/evaluate_test.sh.
#  4. final2: paired sampler variants (temp / ddim / consensus) on the reference seeds, DP + task-routed
#     copy, the two hidden-capacity checks of the checkpoint audit, and a 2x-steps check if a chosen step
#     count is the grid's edge.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1
python -c "import torch, os; print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), 'affinity', len(os.sched_getaffinity(0)))"
python -m redteam.hardening.driver adsnap adgrid adchoose reffinal final2
for tau in 0.05 0.075 0.1 0.125 0.15; do
  python3 redteam/hardening/rescore.py --tau "$tau" --out "redteam/hardening/rescored_tau$tau.md" > /dev/null || true
done
sed -n '/## Families/,$p' redteam/hardening/rescored_tau0.075.md
python validate.py || true
