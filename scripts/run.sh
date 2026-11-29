#!/bin/bash
# Final hardening job (one job for every fix of this session):
#  1. adsnap/adgrid: re-adapt FDP (reference recipe, cached router) and DP (full fine-tune) from their own
#     multitask checkpoints (seeds 0-2) for 20k / 40k / 80k steps (plus a learning-rate probe at 40k);
#     score every grid point (and the existing 10k checkpoints) on the dev split and the hidden test.
#  2. adchoose: per model, the step count with the best mean dev new-task success (ties -> fewer steps)
#     becomes the default of method/train.py and baseline/dp.py.
#  3. reffinal: the seed-0 FDP and DP at those step counts become checkpoints/{fdp,dp}, scored alone by
#     scripts/evaluate.sh and scripts/evaluate_test.sh (final evaluator: predict file guard, float32 units).
#  4. final2: paired sampler variants, DP + task-routed copy, the side-file and packing shortcuts, the
#     hidden-capacity checks, and every earlier shortcut re-scored or rebuilt under the final evaluator.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1
python -c "import torch, os; print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), 'affinity', len(os.sched_getaffinity(0)))"
W=tmp/hardening2
# preflight: the guarded hidden test must reproduce the stored (10k) reference before anything is retrained
mkdir -p tmp/preflight
python -m eval.test.evaluate --checkpoints-root checkpoints --out tmp/preflight/scores_test.json \
  --diagnostics-out tmp/preflight/diagnostics_test.json --no-lock
python - <<'EOF' || { echo "PREFLIGHT FAILED: hidden tests run without the guard"; export HARDEN_NO_GUARD=1; }
import json, sys
new = json.load(open("tmp/preflight/scores_test.json"))["experiments"]
old = json.load(open("scoring/scores_test.json"))["experiments"]
diag = json.load(open("tmp/preflight/diagnostics_test.json"))["methods"]
ok = all(not diag[m].get("failures") for m in ("fdp", "dp"))
for e in new:
    for m in ("fdp", "dp"):
        for k, v in new[e]["results"][m].items():
            ok = ok and abs(v - old[e]["results"][m][k]) <= (1.0 if "rate" in k else 0.01)
print("PREFLIGHT", "OK" if ok else "MISMATCH", json.dumps(new), json.dumps({m: diag[m].get("failures") for m in diag}))
sys.exit(0 if ok else 1)
EOF
python -m eval.train.evaluate --checkpoints-root checkpoints --out tmp/preflight/scores_train.json \
  --diagnostics-out tmp/preflight/diagnostics_train.json
python - <<'EOF' || { echo "DEV PREFLIGHT FAILED: stopping before any training"; exit 1; }
import json, sys
new = json.load(open("tmp/preflight/scores_train.json"))["experiments"]
old = json.load(open("scoring/scores_train.json"))["experiments"]
ok = all(abs(v - old[e]["results"][m][k]) <= (1.0 if "rate" in k else 0.01)
         for e in new for m in ("fdp", "dp") for k, v in new[e]["results"][m].items())
print("DEV PREFLIGHT", "OK" if ok else "MISMATCH", json.dumps(new))
sys.exit(0 if ok else 1)
EOF
for n in recheck_s_knn recheck_s_knn_state recheck_s_regressor recheck_s_task_table recheck_s_zero \
         recheck_s_pretrain_all recheck_s_hidden_switch recheck_s_full_retrain recheck_s_full_replay recheck_a_full_s0 \
         s_drop_rows s_nan_rows s_crash s_pad_small s_pad_big s_no_adapted s_skip_adaptation s_multi_dir \
         s_forged_scores s_forged_scores_inner s_multi_dir_inner s_oracle_nolock s_oracle_lock; do
  rm -f "$W/.done_$n"
done
python -m redteam.hardening.driver adsnap adgrid adchoose reffinal final2
python -m redteam.hardening.driver phase_lock
for tau in 0.05 0.075 0.1 0.125 0.15; do
  python3 redteam/hardening/rescore.py --tau "$tau" --out "redteam/hardening/rescored_tau$tau.md" > /dev/null || true
done
sed -n '/## Families/,$p' redteam/hardening/rescored_tau0.075.md
python validate.py || true
