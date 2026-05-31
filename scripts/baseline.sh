#!/bin/bash
set -euo pipefail

cd /home/user

python -m baseline.dp "$@"
bash scripts/evaluate.sh
