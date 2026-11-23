#!/bin/bash
# Development evaluation (alias of evaluate_train.sh); also mirrors the result
# into scoring/scores.json.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

bash scripts/evaluate_train.sh "$@"
cp scoring/scores_train.json scoring/scores.json
