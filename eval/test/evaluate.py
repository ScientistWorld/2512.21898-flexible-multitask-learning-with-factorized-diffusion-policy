from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np


SLICE = "test"
TOLERANCE = 0.62

SCORE_METRICS = {
    "multitask_learning": {
        "dp": ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std"),
        "fdp": ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std"),
    },
    "reduced_budget_inference": {
        "fdp_full_budget": ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std", "active_inference_units"),
        "fdp_reduced_budget": ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std", "active_inference_units"),
    },
    "limited_update_adaptation": {
        "dp_zero_shot": ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std", "trainable_parameter_fraction"),
        "fdp_limited_update": ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std", "trainable_parameter_fraction"),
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


def _slice_mask(task_id: np.ndarray | None, n: int) -> np.ndarray:
    mask = np.zeros(n, dtype=bool)
    if task_id is None:
        mask[np.arange(n) % 2 == 1] = True
        return mask
    task_id = np.asarray(task_id)
    for task in np.unique(task_id):
        positions = np.flatnonzero(task_id == task)
        mask[positions[1::2]] = True
    return mask


def _slice_payload(payload: dict) -> dict:
    pred = np.asarray(payload["pred"], dtype=np.float32)
    n = pred.shape[0]
    task_id = payload.get("task_id")
    mask = _slice_mask(np.asarray(task_id) if task_id is not None else None, n)

    sliced = dict(payload)
    for key in ("pred", "target", "task_id", "inference_unit_weights", "router_weights"):
        value = payload.get(key)
        if value is None:
            sliced[key] = value
            continue
        arr = np.asarray(value)
        if arr.shape[0] == n:
            sliced[key] = arr[mask].tolist()
    metadata = dict(payload.get("metadata", {}))
    metadata.update(
        {
            "slice": SLICE,
            "slice_rule": "alternating examples within each task_id group",
            "slice_num_examples": int(mask.sum()),
            "source_num_examples": int(n),
        }
    )
    sliced["metadata"] = metadata
    return sliced


def score_file(path: str | Path, tolerance: float = TOLERANCE) -> dict[str, float]:
    payload = _slice_payload(json.loads(Path(path).read_text()))
    pred = np.asarray(payload["pred"], dtype=np.float32)
    target = np.asarray(payload["target"], dtype=np.float32)
    mse_per = np.mean((pred - target) ** 2, axis=1)
    traj_rmse = np.sqrt(mse_per)
    success_mask = traj_rmse < tolerance
    success = np.mean(success_mask)
    out = {
        "trajectory_rmse": float(np.mean(traj_rmse)),
        "success_rate": float(100.0 * success),
        "num_eval_examples": float(pred.shape[0]),
        "num_parameters": float(payload.get("metadata", {}).get("num_parameters", 0)),
        "trainable_parameters": float(payload.get("metadata", {}).get("trainable_parameters", 0)),
    }
    task_id = payload.get("task_id")
    if task_id is not None:
        task_id_array = np.asarray(task_id)
        per_task_success = [
            float(100.0 * np.mean(success_mask[task_id_array == task]))
            for task in np.unique(task_id_array)
        ]
        if per_task_success:
            out["worst_task_success_rate"] = float(np.min(per_task_success))
            out["task_success_std"] = float(np.std(per_task_success))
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


def _allowed_metrics(experiment: str, method: str) -> tuple[str, ...]:
    direct = SCORE_METRICS.get(experiment, {}).get(method)
    if direct is not None:
        return direct
    if experiment == "multitask_learning":
        return ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std")
    if experiment == "reduced_budget_inference":
        return ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std", "active_inference_units")
    if experiment == "limited_update_adaptation":
        return ("success_rate", "trajectory_rmse", "worst_task_success_rate", "task_success_std", "trainable_parameter_fraction")
    return ()


def _strict_scores(experiment: str, results: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
    strict = {}
    for method, values in results.items():
        allowed = _allowed_metrics(experiment, method)
        strict[method] = {metric: values[metric] for metric in allowed if metric in values}
    return strict


def _add_experiment(scores: dict, diagnostics: dict, name: str, results: dict[str, dict[str, float]]) -> None:
    if not results:
        return
    diagnostics["experiments"][name] = {"slice": SLICE, "results": results}
    scores["experiments"][name] = {"results": _strict_scores(name, results)}


def _requested_methods(train_scores_path: Path) -> dict[str, list[str]] | None:
    if not train_scores_path.exists():
        return None
    train_scores = json.loads(train_scores_path.read_text())
    experiments = train_scores.get("experiments", train_scores)
    requested: dict[str, list[str]] = {}
    for exp_name, exp_data in experiments.items():
        if exp_name.startswith("_") or not isinstance(exp_data, dict):
            continue
        results = exp_data.get("results", exp_data)
        if isinstance(results, dict):
            requested[exp_name] = [name for name in results if not name.startswith("_")]
    return requested


def _filter_to_requested(scores: dict, diagnostics: dict, requested: dict[str, list[str]] | None) -> None:
    if requested is None:
        return
    missing: list[str] = []
    filtered_scores = {"_metadata": scores.get("_metadata", {}), "experiments": {}}
    filtered_diagnostics = {"_metadata": diagnostics.get("_metadata", {}), "experiments": {}}

    for exp_name, methods in requested.items():
        scored_results = scores.get("experiments", {}).get(exp_name, {}).get("results", {})
        diagnostic_results = diagnostics.get("experiments", {}).get(exp_name, {}).get("results", {})
        if not scored_results:
            missing.extend(f"{exp_name}.{method}" for method in methods)
            continue
        kept_scores = {}
        kept_diagnostics = {}
        for method in methods:
            if method not in scored_results:
                missing.append(f"{exp_name}.{method}")
                continue
            kept_scores[method] = scored_results[method]
            kept_diagnostics[method] = diagnostic_results.get(method, scored_results[method])
        filtered_scores["experiments"][exp_name] = {"results": kept_scores}
        filtered_diagnostics["experiments"][exp_name] = {"slice": SLICE, "results": kept_diagnostics}

    if missing:
        formatted = ", ".join(missing)
        raise SystemExit(f"test slice could not score train methods: {formatted}")

    scores.clear()
    scores.update(filtered_scores)
    diagnostics.clear()
    diagnostics.update(filtered_diagnostics)


def evaluate(candidates: list[Candidate]) -> tuple[dict, dict]:
    scores = {"_metadata": {"slice": SLICE}, "experiments": {}}
    diagnostics = {"_metadata": {"slice": SLICE}, "experiments": {}}

    multitask: dict[str, dict[str, float]] = {}
    pruning: dict[str, dict[str, float]] = {}
    adaptation: dict[str, dict[str, float]] = {}

    for candidate in candidates:
        multitask_path = candidate.path / "predictions_multitask.json"
        if multitask_path.exists():
            multitask[candidate.name] = score_file(multitask_path)

        adaptation_path = candidate.path / "predictions_adaptation.json"
        if adaptation_path.exists():
            if candidate.name == "dp":
                adaptation_name = "dp_zero_shot"
            elif candidate.name == "fdp":
                adaptation_name = "fdp_limited_update"
            else:
                adaptation_name = f"{candidate.name}_limited_update"
            adaptation[adaptation_name] = score_file(adaptation_path)

        if candidate.family == "fdp":
            if multitask_path.exists():
                all_name = "fdp_full_budget" if candidate.name == "fdp" else f"{candidate.name}_full_budget"
                pruning[all_name] = score_file(multitask_path)
            top2_path = candidate.path / "predictions_top2.json"
            if top2_path.exists():
                top2_name = "fdp_reduced_budget" if candidate.name == "fdp" else f"{candidate.name}_reduced_budget"
                pruning[top2_name] = score_file(top2_path)

    _add_experiment(scores, diagnostics, "multitask_learning", multitask)
    _add_experiment(scores, diagnostics, "reduced_budget_inference", pruning)
    _add_experiment(scores, diagnostics, "limited_update_adaptation", adaptation)
    return scores, diagnostics


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("checkpoints_root_positional", nargs="?")
    parser.add_argument("--fdp-dir", default=None)
    parser.add_argument("--dp-dir", default=None)
    parser.add_argument("--checkpoints-root", default="checkpoints")
    parser.add_argument("--train-scores", default="scoring/scores_train.json")
    parser.add_argument("--out", default="scoring/scores_test.json")
    parser.add_argument("--diagnostics-out", default="scoring/diagnostics_test.json")
    args = parser.parse_args()

    checkpoints_root = Path(args.checkpoints_root_positional or args.checkpoints_root)
    dp_dir = Path(args.dp_dir) if args.dp_dir else checkpoints_root / "dp"
    fdp_dir = Path(args.fdp_dir) if args.fdp_dir else checkpoints_root / "fdp"
    candidates = discover_candidates(dp_dir, fdp_dir, checkpoints_root)
    scores, diagnostics = evaluate(candidates)
    _filter_to_requested(scores, diagnostics, _requested_methods(Path(args.train_scores)))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scores, indent=2))
    diagnostics_out = Path(args.diagnostics_out)
    diagnostics_out.parent.mkdir(parents=True, exist_ok=True)
    diagnostics_out.write_text(json.dumps(diagnostics, indent=2))
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
