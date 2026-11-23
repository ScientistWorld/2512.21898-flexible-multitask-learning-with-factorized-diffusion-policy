#!/bin/bash
# Reproduce the reference end to end: DP baseline and FDP (seed 0), then the
# development evaluation on the public validation split.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python -m baseline.dp --out-dir checkpoints/dp --seed 0
python -m method.train --out-dir checkpoints/fdp --seed 0
bash scripts/evaluate.sh
