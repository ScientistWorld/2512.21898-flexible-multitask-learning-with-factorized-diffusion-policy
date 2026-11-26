#!/bin/bash
# Final hardening job: score the reference with the final evaluators (alone),
# then the remaining variants and the shortcut re-checks through the hidden test,
# and validate.  (redteam/hardening/driver.py, resumable.)
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1
bash scripts/download.sh
bash scripts/evaluate.sh
bash scripts/evaluate_test.sh
mkdir -p redteam/hardening/results/reference
cp scoring/scores_test.json scoring/diagnostics_test.json scoring/scores_train.json scoring/diagnostics_train.json \
   redteam/hardening/results/reference/
python -m eval.test.evaluate --checkpoints-root checkpoints --out redteam/hardening/results/reference/scores_test_rerun.json \
  --diagnostics-out redteam/hardening/results/reference/diagnostics_test_rerun.json \
  --dump-distances redteam/hardening/results/reference/distances.json
python -m redteam.hardening.driver final
for tau in 0.05 0.075 0.1 0.125 0.15; do
  python3 redteam/hardening/rescore.py --tau "$tau" --out "redteam/hardening/rescored_tau$tau.md" > /dev/null || true
done
python validate.py --compare || true
