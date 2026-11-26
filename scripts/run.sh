#!/bin/bash
# Last hardening check: the cached-router variant (reference checkpoints, cached router for
# pretraining tasks) through the hidden test, then rescoring.  CPU is enough (no training).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1
python -m redteam.hardening.driver cached
for tau in 0.05 0.075 0.1 0.125 0.15; do
  python3 redteam/hardening/rescore.py --tau "$tau" --out "redteam/hardening/rescored_tau$tau.md" > /dev/null || true
done
python validate.py || true
