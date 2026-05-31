#!/bin/bash
set -euo pipefail

cd /home/user

python -m eval.evaluate_predictions "$@"
