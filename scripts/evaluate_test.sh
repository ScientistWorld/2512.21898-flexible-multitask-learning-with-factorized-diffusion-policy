#!/bin/bash
# Hidden test: scores every method directory under checkpoints/ on hidden
# inputs and writes scoring/scores_test.json. Runs with no arguments.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

rm -f scoring/scores_test.json scoring/diagnostics_test.json
python -m eval.test.evaluate "$@"
