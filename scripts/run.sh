#!/bin/bash
set -euo pipefail

cd /home/user

python -m data.synthetic_multitask --out data/generated
python -m baseline.dp --epochs 50 --batch-size 128 --out-dir checkpoints/dp
python -m method.train_fdp --epochs 50 --adapt-epochs 30 --batch-size 128 --out-dir checkpoints/fdp
bash scripts/evaluate.sh
python validate.py --compare
