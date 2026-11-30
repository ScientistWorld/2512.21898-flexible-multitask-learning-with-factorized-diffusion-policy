#!/bin/bash
# Last hardening job (CPU; resumable: finished runs leave tmp/hardening2/.done_<run>).
#  0. preflight: the final evaluators (predict file guard, float32-unit accounting, dropped tensors counted)
#     re-score the stored reference alone; the result is compared with scoring/scores_{test,train}.json.
#  1. g3train: re-adapt FDP from its multitask checkpoints (seeds 0-2) with the new router starting at
#     logit +4 (10k and 30k steps) and DP's full fine-tune for 30k steps; re-score the existing 10k runs
#     (FDP at logit -4, DP).  Dev split and hidden test for every run.
#  2. g3choose: per model, the setting with the best mean dev new-task success becomes the default of
#     method/train.py / baseline/dp.py.
#  3. ref3: the seed-0 FDP and DP at those settings become checkpoints/{fdp,dp}, scored alone by
#     scripts/evaluate.sh and scripts/evaluate_test.sh.
#  4. final3a/final3b: paired sampler variants, the DP task-routed copy, every shortcut rebuilt from the final
#     reference or re-scored by the final evaluator; then the rescored tables and validate.py.
#  5. g3edge (last, may be cut by the time limit): twice the chosen FDP step count if it is the grid's largest.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1
W=tmp/hardening2
mkdir -p "$W" tmp/preflight
python -c "import torch, os; print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), 'threads', torch.get_num_threads(), 'affinity', len(os.sched_getaffinity(0)))"
cat /sys/fs/cgroup/cpu.max 2>/dev/null || echo "no cgroup v2 cpu.max"
date

if [ ! -f "$W/.preflight_done" ]; then
  python -m eval.test.evaluate --checkpoints-root checkpoints --out tmp/preflight/scores_test.json \
    --diagnostics-out tmp/preflight/diagnostics_test.json
  python -m eval.train.evaluate --checkpoints-root checkpoints --out tmp/preflight/scores_train.json \
    --diagnostics-out tmp/preflight/diagnostics_train.json
  python - <<'EOF'
import json
for split in ("test", "train"):
    new = json.load(open(f"tmp/preflight/scores_{split}.json"))["experiments"]
    old = json.load(open(f"scoring/scores_{split}.json"))["experiments"]
    diag = json.load(open(f"tmp/preflight/diagnostics_{split}.json"))["methods"]
    bad = [(e, m, k, v, old[e]["results"][m][k]) for e in new for m in ("fdp", "dp")
           for k, v in new[e]["results"][m].items() if abs(v - old[e]["results"][m][k]) > (1.0 if "rate" in k else 0.01)]
    print("PREFLIGHT", split, "OK" if not bad else "MISMATCH", bad,
          {m: diag[m].get("failures") for m in diag}, flush=True)
EOF
  date
  touch "$W/.preflight_done"
fi

python -m redteam.hardening.driver g3clear g3snap g3train g3choose ref3 lock3 final3a final3b
date
for tau in 0.05 0.075 0.1 0.125 0.15; do
  python3 redteam/hardening/rescore.py --tau "$tau" --out "redteam/hardening/rescored_tau$tau.md" > /dev/null || true
done
sed -n '/## Families/,$p' redteam/hardening/rescored_tau0.075.md
python validate.py || true
date
python -m redteam.hardening.driver g3edge
python3 redteam/hardening/rescore.py --tau 0.075 --out redteam/hardening/rescored_tau0.075.md > /dev/null || true
date
