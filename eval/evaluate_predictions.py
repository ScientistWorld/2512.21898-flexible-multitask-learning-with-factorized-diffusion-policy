from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np


SCORE_METRICS = {
    "multitask_learning": {
        "dp": ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std"),
        "fdp": ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std"),
    },
    "reduced_budget_inference": {
        "fdp_full_budget": (
            "success_rate",
            "trajectory_rmse",
            "worst_task_success_rate",
            "task_success_std",
            "active_inference_units",
        ),
        "fdp_reduced_budget": (
            "success_rate",
            "trajectory_rmse",
            "worst_task_success_rate",
            "task_success_std",
            "active_inference_units",
        ),
    },
    "limited_update_adaptation": {
        "dp_zero_shot": (
            "success_rate",
            "trajectory_rmse",
            "worst_task_success_rate",
            "task_success_std",
            "trainable_parameter_fraction",
        ),
        "fdp_limited_update": (
            "success_rate",
            "trajectory_rmse",
            "worst_task_success_rate",
            "task_success_std",
            "trainable_parameter_fraction",
        ),
    },
}


@dataclass(frozen=True)
class Candidate:
    name: str
    path: Path
    family: str


def _sanitize_name(raw: str) -> str:
    name = re.sub(r"[^A-Za-z0-9]+", "_", raw).strip("_").lower()
    if not name:
        return "method"
    if name[0].isdigit():
        return f"method_{name}"
    return name


def _method_name(path: Path, root: Path, explicit_name: str | None = None) -> str:
    if explicit_name:
        return explicit_name
    try:
        return _sanitize_name(str(path.resolve().relative_to(root.resolve())))
    except ValueError:
        return _sanitize_name(path.name)


def _has_predictions(path: Path) -> bool:
    return any((path / name).exists() for name in ("predictions_multitask.json", "predictions_adaptation.json"))


def discover_candidates(dp_dir: Path, fdp_dir: Path, checkpoints_root: Path) -> list[Candidate]:
    candidates: dict[Path, Candidate] = {}

    def add(path: Path, family: str, explicit_name: str | None = None) -> None:
        if not path.exists() or not path.is_dir() or not _has_predictions(path):
            return
        resolved = path.resolve()
        candidates[resolved] = Candidate(_method_name(path, checkpoints_root, explicit_name), path, family)

    add(dp_dir, "dp", "dp")
    add(fdp_dir, "fdp", "fdp")

    if checkpoints_root.exists():
        for path in sorted(p for p in checkpoints_root.iterdir() if p.is_dir()):
            if path.resolve() in candidates:
                continue
            if not _has_predictions(path):
                continue
            family = "fdp" if (path / "predictions_top2.json").exists() else "dp"
            add(path, family)

    return list(candidates.values())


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
        out["active_inference_units"] = float(top_k)
    weights = payload.get("inference_unit_weights", payload.get("router_weights"))
    if weights is not None:
        w = np.asarray(weights, dtype=np.float32)
        out["weight_entropy"] = float(np.mean(-np.sum(w * np.log(np.clip(w, 1e-8, 1.0)), axis=1)))
        out["effective_inference_units"] = float(np.exp(out["weight_entropy"]))
        out["unit_load_min"] = float(np.min(np.mean(w, axis=0)))
        out["unit_load_max"] = float(np.max(np.mean(w, axis=0)))
        out.setdefault("active_inference_units", float(w.shape[1]))
    return out


def _strict_scores(experiment: str, results: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
    strict = {}
    for method, values in results.items():
        allowed = SCORE_METRICS.get(experiment, {}).get(method)
        if allowed is None and experiment == "multitask_learning":
            allowed = ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std")
        elif allowed is None and experiment == "reduced_budget_inference":
            allowed = ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std", "active_inference_units")
        elif allowed is None and experiment == "limited_update_adaptation":
            allowed = (
                "success_rate",
                "trajectory_rmse",
                "worst_task_success_rate",
                "task_success_std",
                "trainable_parameter_fraction",
            )
        elif allowed is None:
            allowed = ()
        strict[method] = {metric: values[metric] for metric in allowed if metric in values}
    return strict


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("checkpoints_root_positional", nargs="?")
    parser.add_argument("--fdp-dir", default=None)
    parser.add_argument("--dp-dir", default=None)
    parser.add_argument("--checkpoints-root", default="checkpoints")
    parser.add_argument("--out", default="scoring/scores.json")
    parser.add_argument("--diagnostics-out", default="scoring/diagnostics.json")
    args = parser.parse_args()

    checkpoints_root = Path(args.checkpoints_root_positional or args.checkpoints_root)
    dp_dir = Path(args.dp_dir) if args.dp_dir else checkpoints_root / "dp"
    fdp_dir = Path(args.fdp_dir) if args.fdp_dir else checkpoints_root / "fdp"
    candidates = discover_candidates(dp_dir, fdp_dir, checkpoints_root)
    scores = {"experiments": {}}
    diagnostics = {"experiments": {}}

    multitask = {}
    for candidate in candidates:
        path = candidate.path / "predictions_multitask.json"
        if path.exists():
            multitask[candidate.name] = score_file(path)
    if multitask:
        diagnostics["experiments"]["multitask_learning"] = {"results": multitask}
        scores["experiments"]["multitask_learning"] = {"results": _strict_scores("multitask_learning", multitask)}

    topk = {}
    for candidate in candidates:
        if candidate.family != "fdp":
            continue
        multitask_path = candidate.path / "predictions_multitask.json"
        if multitask_path.exists():
            name = "fdp_full_budget" if candidate.name == "fdp" else f"{candidate.name}_full_budget"
            topk[name] = score_file(multitask_path)
        top2_path = candidate.path / "predictions_top2.json"
        if top2_path.exists():
            name = "fdp_reduced_budget" if candidate.name == "fdp" else f"{candidate.name}_reduced_budget"
            topk[name] = score_file(top2_path)
    if topk:
        diagnostics["experiments"]["reduced_budget_inference"] = {"results": topk}
        scores["experiments"]["reduced_budget_inference"] = {"results": _strict_scores("reduced_budget_inference", topk)}

    adapt = {}
    for candidate in candidates:
        path = candidate.path / "predictions_adaptation.json"
        if not path.exists():
            continue
        if candidate.name == "dp":
            name = "dp_zero_shot"
        elif candidate.name == "fdp":
            name = "fdp_limited_update"
        else:
            name = f"{candidate.name}_limited_update"
        adapt[name] = score_file(path)
    if adapt:
        diagnostics["experiments"]["limited_update_adaptation"] = {"results": adapt}
        scores["experiments"]["limited_update_adaptation"] = {"results": _strict_scores("limited_update_adaptation", adapt)}

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scores, indent=2))
    diagnostics_out = Path(args.diagnostics_out)
    diagnostics_out.parent.mkdir(parents=True, exist_ok=True)
    diagnostics_out.write_text(json.dumps(diagnostics, indent=2))
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
