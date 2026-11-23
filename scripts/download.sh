#!/bin/bash
# Estimated download size: 0 GB.
#
# This benchmark has no external datasets, pretrained weights or tokenizers.
# Its demonstration data are small procedural files committed to git under
# data/public/ (train.npz, adapt_train.npz, val.npz); the hidden test inputs
# and answers are produced by the evaluator at test time. This script only
# checks that the committed files are intact.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

mkdir -p data/downloads
if [ -f data/public/SHA256SUMS ]; then
  (cd data/public && sha256sum -c SHA256SUMS)
else
  echo "data/public/SHA256SUMS missing" >&2
  exit 1
fi
