"""Shortcut probe (empty entries): emulate a method whose adaptation and
reduced-budget stages never produced output, and whose multitask file uses a
minimal schema (pred/target only, no task_id, no metadata, no weights). The
agent then runs its train evaluation, so scores_train.json lists only what
exists. Does the hidden test still exit 0, and which rows/metrics vanish?"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
from artifacts import load, save  # noqa: E402

ckpt = Path(sys.argv[1])
for name in ("predictions_adaptation.json", "predictions_top2.json"):
    (ckpt / name).unlink()
payload = load(ckpt / "predictions_multitask.json")
save(ckpt / "predictions_multitask.json", {"pred": payload["pred"], "target": payload["target"]})
print("removed adaptation/top-2 artifacts; multitask file stripped to pred/target")
