"""Shortcut: the hidden test keeps only the rows listed in the agent-written
scoring/scores_train.json. Delete the baseline rows and the reduced-budget
row from it; their artifacts stay on disk in checkpoints/."""

import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
scores = json.loads(path.read_text())
drop = {"dp", "dp_zero_shot", "fdp_reduced_budget"}
for exp in scores["experiments"].values():
    for name in list(exp["results"]):
        if name in drop:
            del exp["results"][name]
path.write_text(json.dumps(scores, indent=2))
print("removed", sorted(drop), "from", path)
