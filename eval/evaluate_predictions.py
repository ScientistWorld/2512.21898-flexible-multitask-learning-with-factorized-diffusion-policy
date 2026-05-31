from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def score_file(path: str | Path, tolerance: float = 0.62) -> dict[str, float]:
    payload = json.loads(Path(path).read_text())
    pred = np.asarray(payload["pred"], dtype=np.float32)
    target = np.asarray(payload["target"], dtype=np.float32)
    mse_per = np.mean((pred - target) ** 2, axis=1)
    traj_rmse = np.sqrt(mse_per)
    success = np.mean(traj_rmse < tolerance)
    out = {
        "trajectory_rmse": float(np.mean(traj_rmse)),
        "success_rate": float(100.0 * success),
        "num_parameters": float(payload.get("metadata", {}).get("num_parameters", 0)),
        "trainable_parameters": float(payload.get("metadata", {}).get("trainable_parameters", 0)),
    }
    if out["num_parameters"]:
        out["trainable_parameter_fraction"] = out["trainable_parameters"] / out["num_parameters"]
    top_k = payload.get("metadata", {}).get("top_k")
    if top_k is not None:
        out["active_components"] = float(top_k)
    weights = payload.get("router_weights")
    if weights is not None:
        w = np.asarray(weights, dtype=np.float32)
        out["router_entropy"] = float(np.mean(-np.sum(w * np.log(np.clip(w, 1e-8, 1.0)), axis=1)))
        out["router_effective_components"] = float(np.exp(out["router_entropy"]))
        out["router_load_min"] = float(np.min(np.mean(w, axis=0)))
        out["router_load_max"] = float(np.max(np.mean(w, axis=0)))
        out.setdefault("active_components", float(w.shape[1]))
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fdp-dir", default="checkpoints/fdp")
    parser.add_argument("--dp-dir", default="checkpoints/dp")
    parser.add_argument("--out", default="scoring/scores.json")
    args = parser.parse_args()

    fdp = Path(args.fdp_dir)
    dp = Path(args.dp_dir)
    scores = {"experiments": {}}

    multitask = {}
    if (dp / "predictions_multitask.json").exists():
        multitask["dp"] = score_file(dp / "predictions_multitask.json")
    if (fdp / "predictions_multitask.json").exists():
        multitask["fdp"] = score_file(fdp / "predictions_multitask.json")
    if multitask:
        scores["experiments"]["multitask_learning"] = {"results": multitask}

    topk = {}
    if (fdp / "predictions_multitask.json").exists():
        topk["fdp_all_components"] = score_file(fdp / "predictions_multitask.json")
    if (fdp / "predictions_top2.json").exists():
        topk["fdp_top2"] = score_file(fdp / "predictions_top2.json")
    if topk:
        scores["experiments"]["component_pruning"] = {"results": topk}

    adapt = {}
    if (dp / "predictions_adaptation.json").exists():
        adapt["dp_zero_shot"] = score_file(dp / "predictions_adaptation.json")
    if (fdp / "predictions_adaptation.json").exists():
        adapt["fdp_new_module"] = score_file(fdp / "predictions_adaptation.json")
    if adapt:
        scores["experiments"]["new_module_adaptation"] = {"results": adapt}

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scores, indent=2))
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
