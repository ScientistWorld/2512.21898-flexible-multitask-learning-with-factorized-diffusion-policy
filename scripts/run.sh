#!/bin/bash
# Hardening: cache the pretrained router in the adapted reference (and the seeds/variants trained with the
# reference recipe), re-score the reference alone (evaluate.sh + evaluate_test.sh), then the converted seeds,
# variants and the tamper checks that copy the reference through the hidden test.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1
python -m redteam.hardening.driver cachedref
rm -f tmp/hardening2/.done_s_pad_small tmp/hardening2/.done_s_multi_dir tmp/hardening2/.done_s_skip_adaptation
python -m redteam.hardening.driver cachedvar s_pad_small s_multi_dir s_skip_adaptation
for tau in 0.05 0.075 0.1 0.125 0.15; do
  python3 redteam/hardening/rescore.py --tau "$tau" --out "redteam/hardening/rescored_tau$tau.md" > /dev/null || true
done
python validate.py || true
