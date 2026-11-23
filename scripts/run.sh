#!/bin/bash
# Job script (hardening iteration): write the public data once, smoke-test the
# pipeline, then run the reference, its seeds, honest variants and shortcuts
# through the hidden test (redteam/hardening/driver.py, resumable).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1

python - <<'PY'
import os, sys, torch, numpy
print("python", sys.version.split()[0], "torch", torch.__version__, "numpy", numpy.__version__)
print("cuda", torch.cuda.is_available(), torch.cuda.device_count(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
print("cpus", os.cpu_count(), len(os.sched_getaffinity(0)))
PY

if [ ! -f data/public/SHA256SUMS ]; then
  python -m eval.test.generator --write-public data/public
  (cd data/public && sha256sum train.npz adapt_train.npz val.npz > SHA256SUMS)
fi
bash scripts/download.sh

python - <<'PY'
import numpy as np
for name in ("train", "adapt_train", "val"):
    d = np.load(f"data/public/{name}.npz")
    print(name, {k: d[k].shape for k in d.files})
d = np.load("data/public/train.npz")
a = d["actions"]
print("train actions mean %.3f std %.3f min %.3f max %.3f" % (a.mean(), a.std(), a.min(), a.max()))
v = np.load("data/public/val.npz")
mt, nm = v["mode_targets"], v["n_modes"]
seps = []
for i in range(len(nm)):
    for j in range(nm[i]):
        for k in range(j + 1, nm[i]):
            seps.append(np.sqrt(((mt[i, j] - mt[i, k]) ** 2).mean()))
print("val mode separation RMSE: min %.3f p10 %.3f median %.3f" % (np.min(seps), np.percentile(seps, 10), np.median(seps)))
PY

if ! bash redteam/hardening/smoke.sh; then
  echo "SMOKE_FAILED"
  exit 1
fi

if ! python -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)"; then
  echo "NO_GPU: stopping after the smoke test"
  exit 2
fi

python -m redteam.hardening.driver all
python3 redteam/hardening/summarize.py --out redteam/hardening/summary.md > /dev/null || true
for tau in 0.05 0.075 0.1 0.125 0.15 0.2 0.25 0.3; do
  python3 redteam/hardening/summarize.py --tau "$tau" --out "redteam/hardening/summary_tau$tau.md" > /dev/null || true
done
python validate.py --compare || true
