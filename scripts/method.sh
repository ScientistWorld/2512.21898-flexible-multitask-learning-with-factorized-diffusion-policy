#!/bin/bash
set -euo pipefail

cd /home/user

python -m method.train_fdp "$@"
bash scripts/evaluate.sh
