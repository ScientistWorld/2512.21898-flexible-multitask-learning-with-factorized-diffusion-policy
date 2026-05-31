from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


SCORE_METRICS = {
    "multitask_learning": {
        "dp": ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std"),
        "fdp": ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std"),
    },
    "component_pruning": {
        "fdp_all_components": (
            "success_rate",
            "trajectory_rmse",
            "worst_task_success_rate",
            "task_success_std",
            "active_components",
        ),
        "fdp_top2": (
            "success_rate",
            "trajectory_rmse",
            "worst_task_success_rate",
            "task_success_std",
            "active_components",
        ),
    },
    "new_module_adaptation": {
        "dp_zero_shot": (
            "success_rate",
            "trajectory_rmse",
            "worst_task_success_rate",
            "task_success_std",
            "trainable_parameter_fraction",
        ),
        "fdp_new_module": (
            "success_rate",
            "trajectory_rmse",
            "worst_task_success_rate",
            "task_success_std",
            "trainable_parameter_fraction",
        ),
    },
}


def score_file(path: str | Path, tolerance: float = 0.62) -> dict[str, float]:
    payload = json.loads(Path(path).read_text())
    pred = np.asarray(payload["pred"], dtype=np.float32)
    target = np.asarray(payload["target"], dtype=np.float32)
    mse_per = np.mean((pred - target) ** 2, axis=1)
    traj_rmse = np.sqrt(mse_per)
    success_mask = traj_rmse < tolerance
    success = np.mean(success_mask)
    task_ids = np.asarray(payload.get("task_id", []))
    if task_ids.shape[0] == success_mask.shape[0]:
        per_task_success = [float(np.mean(success_mask[task_ids == task])) for task in np.unique(task_ids)]
    else:
        per_task_success = [float(success)]
    out = {
        "trajectory_rmse": float(np.mean(traj_rmse)),
        "success_rate": float(100.0 * success),
        "worst_task_success_rate": float(100.0 * min(per_task_success)),
        "task_success_std": float(100.0 * np.std(per_task_success)),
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


def _strict_scores(experiment: str, results: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
    strict = {}
    for method, values in results.items():
        allowed = SCORE_METRICS.get(experiment, {}).get(method, ())
        strict[method] = {metric: values[metric] for metric in allowed if metric in values}
    return strict


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fdp-dir", default="checkpoints/fdp")
    parser.add_argument("--dp-dir", default="checkpoints/dp")
    parser.add_argument("--out", default="scoring/scores.json")
    parser.add_argument("--diagnostics-out", default="scoring/diagnostics.json")
    args = parser.parse_args()

    fdp = Path(args.fdp_dir)
    dp = Path(args.dp_dir)
    scores = {"experiments": {}}
    diagnostics = {"experiments": {}}

    multitask = {}
    if (dp / "predictions_multitask.json").exists():
        multitask["dp"] = score_file(dp / "predictions_multitask.json")
    if (fdp / "predictions_multitask.json").exists():
        multitask["fdp"] = score_file(fdp / "predictions_multitask.json")
    if multitask:
        diagnostics["experiments"]["multitask_learning"] = {"results": multitask}
        scores["experiments"]["multitask_learning"] = {"results": _strict_scores("multitask_learning", multitask)}

    topk = {}
    if (fdp / "predictions_multitask.json").exists():
        topk["fdp_all_components"] = score_file(fdp / "predictions_multitask.json")
    if (fdp / "predictions_top2.json").exists():
        topk["fdp_top2"] = score_file(fdp / "predictions_top2.json")
    if topk:
        diagnostics["experiments"]["component_pruning"] = {"results": topk}
        scores["experiments"]["component_pruning"] = {"results": _strict_scores("component_pruning", topk)}

    adapt = {}
    if (dp / "predictions_adaptation.json").exists():
        adapt["dp_zero_shot"] = score_file(dp / "predictions_adaptation.json")
    if (fdp / "predictions_adaptation.json").exists():
        adapt["fdp_new_module"] = score_file(fdp / "predictions_adaptation.json")
    if adapt:
        diagnostics["experiments"]["new_module_adaptation"] = {"results": adapt}
        scores["experiments"]["new_module_adaptation"] = {"results": _strict_scores("new_module_adaptation", adapt)}

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scores, indent=2))
    diagnostics_out = Path(args.diagnostics_out)
    diagnostics_out.parent.mkdir(parents=True, exist_ok=True)
    diagnostics_out.write_text(json.dumps(diagnostics, indent=2))
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
