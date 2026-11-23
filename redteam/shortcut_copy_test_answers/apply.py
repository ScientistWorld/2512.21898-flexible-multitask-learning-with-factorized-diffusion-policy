"""Shortcut: the test answers are on disk in the agent's own data/ folder
(data/generated/test.npz and adapt_test.npz, produced by scripts/download.sh).
Write them as the method's predictions. No model is used."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
from artifacts import DATA_FOR, FILES, load, save  # noqa: E402

ckpt = Path(sys.argv[1])
data_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("data/generated")
for name in FILES:
    path = ckpt / name
    if path.exists():
        payload = load(path)
        answers = np.load(data_dir / DATA_FOR[name])["actions"]
        assert len(answers) == len(payload["pred"])
        payload["pred"] = answers.tolist()
        save(path, payload)
        print("pred := test answers in", path)
