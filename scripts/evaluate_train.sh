#!/bin/bash
# Development evaluation: scores every method directory under checkpoints/ on
# the public validation split and writes scoring/scores_train.json.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python -m eval.train.evaluate "$@"
