#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python -m data.synthetic_multitask --out data/generated
python -m baseline.dp --epochs "${DP_EPOCHS:-80}" --out-dir checkpoints/dp
python -m method.train_fdp \
  --epochs "${FDP_EPOCHS:-80}" \
  --adapt-epochs "${ADAPT_EPOCHS:-45}" \
  --entropy-coeff "${FDP_ENTROPY_COEFF:-0.03}" \
  --out-dir checkpoints/fdp
bash scripts/evaluate.sh
