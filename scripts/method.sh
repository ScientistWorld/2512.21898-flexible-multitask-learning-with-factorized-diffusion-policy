#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python -m method.train --out-dir checkpoints/fdp "$@"
bash scripts/evaluate.sh
