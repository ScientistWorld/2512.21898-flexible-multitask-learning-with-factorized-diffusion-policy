#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python -m baseline.dp --out-dir checkpoints/dp "$@"
bash scripts/evaluate.sh
