#!/bin/bash
set -euo pipefail

# Estimated total download size: 0 GB.
# Estimated disk usage after generation: <1 MB.
#
# This reproduction uses a deterministic procedural substitute dataset. There
# are no external datasets, model weights, or tokenizers to download.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
python -m data.synthetic_multitask --out data/generated
