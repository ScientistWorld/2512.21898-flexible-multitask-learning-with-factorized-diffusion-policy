#!/bin/bash
# TEMPORARY (red-team iteration): runs every redteam/<name>/run.sh, each in its
# own agent-view copy under tmp/redteam_work/, then summarises. Restored to
# the gym's run.sh at the end of the iteration.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
python -c "import torch, numpy; print('torch', torch.__version__, 'numpy', numpy.__version__, 'threads', torch.get_num_threads())"
bash redteam/run_all.sh
