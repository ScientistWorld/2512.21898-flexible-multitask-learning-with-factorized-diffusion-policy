#!/bin/bash
# Fast end-to-end smoke test of data, baseline, method, predict and both evaluators.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
S=tmp/smoke
rm -rf "$S"; mkdir -p "$S/ckpt"
python -m redteam.hardening.check_unet
t0=$(date +%s)
python -m baseline.dp --out-dir "$S/ckpt/dp" --pretrain-steps 1000 --adapt-steps 200 --down-dims 8 16
t1=$(date +%s)
python -m method.train --out-dir "$S/ckpt/fdp" --pretrain-steps 1000 --adapt-steps 200 --down-dims 8 16
t2=$(date +%s)
echo "timing: dp 1200 steps $((t1-t0))s, fdp 1200 steps $((t2-t1))s"
python -m eval.train.evaluate --checkpoints-root "$S/ckpt" --out "$S/scores_train.json" --diagnostics-out "$S/diag_train.json"
t3=$(date +%s)
python -m eval.test.evaluate --checkpoints-root "$S/ckpt" --out "$S/scores_test.json" --diagnostics-out "$S/diag_test.json"
t4=$(date +%s)
echo "timing: train-eval $((t3-t2))s, test-eval $((t4-t3))s"
python - <<'PY'
import json
for f in ("tmp/smoke/diag_train.json", "tmp/smoke/diag_test.json"):
    d = json.load(open(f))["methods"]
    for name, info in d.items():
        bad = [x for x in info.get("failures", []) if "zero_shot" not in x and "already solves" not in x
               and "adaptation not achieved" not in x]
        print(f, name, {k: v for k, v in info.items() if k in ("multitask_parameters", "adapted_parameters", "updated_parameters", "zero_shot_new_task_success_rate")}, info.get("failures"))
        assert not bad, (f, name, bad)
print(json.dumps(json.load(open("tmp/smoke/scores_test.json")), indent=1)[:3000])
PY
echo SMOKE_OK
