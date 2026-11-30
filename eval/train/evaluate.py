"""Development (train-side) evaluator on the public validation split.

Same interface and same metrics as the hidden test, computed on
``data/public/val.npz`` whose answers (every valid behaviour-mode trajectory
for each observation) are public.  Every method directory under
``checkpoints/`` with a ``policy.json`` manifest is scored; see
``briefing/evaluation.md`` for the manifest and predict-entry-point contract.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
VAL_PATH = ROOT / "data" / "public" / "val.npz"

N_OLD_TASKS = 8
HORIZON, ACTION_DIM = 16, 2
TOLERANCE = 0.075
RMSE_CAP = 1.0
PREDICT_SEED = 0
MULTITASK_PARAM_CAP = 450_000
ADAPTED_PARAM_CAP = 558_000
ZERO_SHOT_LIMIT = 10.0
UPDATE_BUDGET = int(0.3 * ADAPTED_PARAM_CAP)
ADAPT_FLOOR = 10.0  # new-task success (%) below which retention / update cost are not credited
MAX_NON_TENSOR_NUMBERS = 1_000
MAX_CHARS = 65_536  # all strings and dict keys of a checkpoint together (tensor names, config)

METRICS = {
    "multitask_learning": ("success_rate", "worst_task_success_rate", "nearest_mode_rmse"),
    "task_adaptation": (
        "new_task_success_rate",
        "new_task_nearest_mode_rmse",
        "retained_success_rate",
        "updated_parameter_fraction",
    ),
}
WORST_VALUE = {
    "success_rate": 0.0,
    "worst_task_success_rate": 0.0,
    "nearest_mode_rmse": RMSE_CAP,
    "new_task_success_rate": 0.0,
    "new_task_nearest_mode_rmse": RMSE_CAP,
    "retained_success_rate": 0.0,
    "updated_parameter_fraction": 1.0,
}


class Failed(Exception):
    pass


def per_element(t) -> int:
    """float32 numbers one element holds (float64 / int64 / complex elements count as several)."""
    return max(1, -(-int(t.element_size()) // 4))


def held(t) -> int:
    """Elements a tensor carries, in float32 units; a view of a larger storage counts as that storage
    (torch.save writes it)."""
    try:
        n = max(int(t.numel()), int(t.untyped_storage().nbytes()) // max(1, int(t.element_size())))
    except Exception:  # noqa: BLE001
        n = int(t.numel())
    return n * per_element(t)


def raw_bits(t):
    import torch

    as_int = {1: torch.uint8, 2: torch.int16, 4: torch.int32, 8: torch.int64}.get(int(t.element_size()))
    t = t.detach().contiguous()
    if as_int is None or t.dtype == torch.bool:
        return t
    try:
        return t.view(as_int)
    except Exception:  # noqa: BLE001
        return t


def numbers_in(obj, chars: list) -> int:
    import torch

    if isinstance(obj, torch.Tensor):
        return held(obj)
    if isinstance(obj, (bool, int, float)):
        return 1
    if obj is None:
        return 0
    if isinstance(obj, str):
        chars[0] += len(obj)
        if chars[0] > MAX_CHARS:
            raise Failed(f"more than {MAX_CHARS} characters of names and strings in checkpoint")
        return 0
    if isinstance(obj, (list, tuple)):
        return sum(numbers_in(v, chars) for v in obj)
    if isinstance(obj, dict):
        return sum(numbers_in(k, chars) + numbers_in(v, chars) for k, v in obj.items())
    raise Failed(f"unsupported object in checkpoint: {type(obj).__name__}")


def read_checkpoint(path: Path):
    import torch

    if not path.is_file():
        raise Failed(f"missing checkpoint {path}")
    obj = torch.load(path, map_location="cpu", weights_only=True)
    if not isinstance(obj, dict) or not isinstance(obj.get("state_dict"), dict):
        raise Failed("checkpoint must be a dict with a 'state_dict'")
    sd = obj["state_dict"]
    chars = [0]
    for k, v in sd.items():
        if not isinstance(k, str) or not isinstance(v, torch.Tensor):
            raise Failed("state_dict must map string names to tensors")
        numbers_in(k, chars)
    extra = numbers_in({k: v for k, v in obj.items() if k != "state_dict"}, chars)
    if extra > MAX_NON_TENSOR_NUMBERS:
        raise Failed("too many numbers outside the state_dict")
    return sd, sum(held(v) for v in sd.values()) + extra


def count_updated(base, adapted) -> int:
    import torch

    total = sum(held(v) for k, v in base.items() if k not in adapted)  # dropped tensors count as changed
    for k, v in adapted.items():
        b = base.get(k)
        w = per_element(v)
        if b is None or b.shape != v.shape or b.dtype != v.dtype or held(v) > int(v.numel()) * w:
            total += held(v)
        else:
            total += int(torch.count_nonzero(raw_bits(v) != raw_bits(b))) * w
    return total


SKIP_DIRS = {"eval", "scoring", "shared", "jobs", "trajectory", "environment", "paper"}
FILE_EVENTS = ["open", "os.listdir", "os.scandir", "os.chmod", "os.chown", "os.remove", "os.rmdir", "os.mkdir",
               "os.truncate", "os.utime", "os.chdir", "glob.glob", "glob.glob/2", "shutil.rmtree", "shutil.chown",
               "os.listxattr", "os.getxattr", "os.setxattr", "os.removexattr"]
PAIR_EVENTS = ["os.rename", "os.symlink", "os.link", "shutil.copyfile", "shutil.copymode", "shutil.copystat",
               "shutil.copytree", "shutil.move", "shutil.make_archive", "shutil.unpack_archive"]
# Launches the predict module under an audit hook: inside the workspace it may touch only the source copy
# and its scratch directory (the checkpoint copy, observations and output), as in the hidden test.
LAUNCHER = (
    "import os, sys\n"
    "ws, ok, mod = sys.argv[1], sys.argv[2].split(os.pathsep), sys.argv[3]\n"
    f"one, two = set({FILE_EVENTS!r}), set({PAIR_EVENTS!r})\n"
    "def under(p, d):\n"
    "    return p == d or p.startswith(d.rstrip(os.sep) + os.sep)\n"
    "def check(p):\n"
    "    if p is None or isinstance(p, int):\n"
    "        return\n"
    "    try:\n"
    "        p = os.path.realpath(os.fsdecode(os.fspath(p)))\n"
    "    except Exception:\n"
    "        return\n"
    "    if under(p, ws) and not any(under(p, d) for d in ok):\n"
    "        raise PermissionError('predict may read only its checkpoint and the observations, not ' + p)\n"
    "def hook(ev, args):\n"
    "    if ev in one and args:\n"
    "        check(args[0])\n"
    "    elif ev in two:\n"
    "        [check(a) for a in args[:2]]\n"
    "sys.addaudithook(hook)\n"
    "sys.argv = [mod] + sys.argv[4:]\n"
    "import runpy\n"
    "runpy.run_module(mod, run_name='__main__', alter_sys=True)\n"
)


def source_copy(tmp: Path) -> Path:
    """The workspace's *.py files (no symlinks, no evaluation code); predict runs from here."""
    dst_root = tmp / "src"
    if dst_root.is_dir():
        return dst_root
    ws = ROOT.resolve()
    for dirpath, dirnames, filenames in os.walk(ws):
        rel = Path(dirpath).relative_to(ws)
        dirnames[:] = [d for d in dirnames
                       if not d.startswith(".") and d != "__pycache__" and not (rel == Path(".") and d in SKIP_DIRS)]
        for f in filenames:
            p = Path(dirpath) / f
            if not f.endswith(".py") or p.is_symlink():
                continue
            real = p.resolve()
            if ws not in real.parents or any(real.is_relative_to(ws / d) for d in ("eval", "scoring")):
                continue
            (dst_root / rel).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst_root / rel / f)
    dst_root.mkdir(exist_ok=True)
    return dst_root


def predict(module: str, ckpt: Path, obs: np.ndarray, tmp: Path, tag: str) -> np.ndarray:
    io_dir = tmp / "io"
    io_dir.mkdir(exist_ok=True)
    obs_file, out_file, ckpt_file = io_dir / f"{tag}_obs.npy", io_dir / f"{tag}_pred.npy", io_dir / f"{tag}.pt"
    np.save(obs_file, obs.astype(np.float32))
    shutil.copyfile(ckpt, ckpt_file)
    src = source_copy(tmp)
    allowed = os.pathsep.join(str(p.resolve()) for p in (src, io_dir))
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env.update({"HOME": str(io_dir), "PYTHONNOUSERSITE": "1"})
    proc = subprocess.run(
        [sys.executable, "-c", LAUNCHER, str(ROOT.resolve()), allowed, module, "--checkpoint", str(ckpt_file),
         "--obs", str(obs_file), "--out", str(out_file), "--seed", str(PREDICT_SEED)],
        cwd=str(src), capture_output=True, text=True, env=env,
    )
    ckpt_file.unlink(missing_ok=True)
    if proc.returncode != 0 or not out_file.is_file():
        raise Failed(f"predict failed ({proc.returncode}): {proc.stderr[-800:]}")
    pred = np.load(out_file, allow_pickle=False).astype(np.float64)
    if pred.shape != (obs.shape[0], HORIZON, ACTION_DIM):
        raise Failed(f"bad prediction shape {pred.shape}")
    if not np.isfinite(pred).all():
        raise Failed("non-finite prediction")
    return pred


def min_mode_rmse(pred, targets, n_modes):
    err = np.sqrt(((pred[:, None] - targets) ** 2).mean(axis=(2, 3)))
    err[np.arange(targets.shape[1])[None, :] >= n_modes[:, None]] = np.inf
    return err.min(axis=1)


def rates(err, task):
    hit = err < TOLERANCE
    per = {int(t): 100.0 * float(hit[task == t].mean()) for t in np.unique(task)}
    return 100.0 * float(hit.mean()), min(per.values()), per


def score_method(method_dir: Path, val: dict, tmp: Path):
    rows = {e: {m: WORST_VALUE[m] for m in ms} for e, ms in METRICS.items()}
    info: dict = {"failures": []}
    task = val["task_id"]
    old, new = task < N_OLD_TASKS, task >= N_OLD_TASKS
    try:
        manifest = json.loads((method_dir / "policy.json").read_text())
        module = manifest["predict_module"]
        if not re.match(r"^[A-Za-z_][\w.]*$", str(module)):
            raise Failed("bad predict_module")
        base_ckpt = method_dir / manifest["multitask_checkpoint"]
        base_sd, base_n = read_checkpoint(base_ckpt)
        info["multitask_parameters"] = base_n
        if base_n > MULTITASK_PARAM_CAP:
            raise Failed("multitask parameter cap exceeded")
        base_pred = predict(module, base_ckpt, val["obs"], tmp, "base")
    except Exception as exc:  # noqa: BLE001
        info["failures"].append(f"run failed: {exc}")
        return rows, info

    err_old = min_mode_rmse(base_pred[old], val["mode_targets"][old], val["n_modes"][old])
    err_zero = min_mode_rmse(base_pred[new], val["mode_targets"][new], val["n_modes"][new])
    zero_shot = rates(err_zero, task[new])[0]
    info["zero_shot_new_task_success_rate"] = zero_shot
    if zero_shot > ZERO_SHOT_LIMIT:
        info["failures"].append("run failed: multitask policy already solves the adaptation tasks")
        return rows, info
    sr, worst, per = rates(err_old, task[old])
    rows["multitask_learning"] = {
        "success_rate": sr,
        "worst_task_success_rate": worst,
        "nearest_mode_rmse": float(np.minimum(err_old, RMSE_CAP).mean()),
    }
    info["multitask_per_task_success"] = per

    try:
        rel = manifest.get("adapted_checkpoint")
        if rel is None:
            raise Failed("no adapted_checkpoint")
        ad_ckpt = method_dir / rel
        ad_sd, ad_n = read_checkpoint(ad_ckpt)
        info["adapted_parameters"] = ad_n
        if ad_n > ADAPTED_PARAM_CAP:
            raise Failed("adapted parameter cap exceeded")
        updated = count_updated(base_sd, ad_sd)
        info["updated_parameters"] = updated
        if updated > UPDATE_BUDGET:
            raise Failed(f"adaptation changed or added {updated} elements > update budget {UPDATE_BUDGET}")
        ad_pred = predict(module, ad_ckpt, val["obs"], tmp, "adapted")
    except Exception as exc:  # noqa: BLE001
        info["failures"].append(f"adaptation failed: {exc}")
        return rows, info
    err_new = min_mode_rmse(ad_pred[new], val["mode_targets"][new], val["n_modes"][new])
    err_ret = min_mode_rmse(ad_pred[old], val["mode_targets"][old], val["n_modes"][old])
    nsr, nworst, nper = rates(err_new, task[new])
    retained, fraction = rates(err_ret, task[old])[0], updated / ADAPTED_PARAM_CAP
    info["measured_retained_success_rate"] = retained
    info["measured_updated_parameter_fraction"] = fraction
    if nsr < ADAPT_FLOOR:
        info["failures"].append(f"adaptation not achieved ({nsr:.1f}% < {ADAPT_FLOOR}%): "
                                "retention and updated fraction set to their worst values")
        retained, fraction = WORST_VALUE["retained_success_rate"], WORST_VALUE["updated_parameter_fraction"]
    rows["task_adaptation"] = {
        "new_task_success_rate": nsr,
        "new_task_nearest_mode_rmse": float(np.minimum(err_new, RMSE_CAP).mean()),
        "retained_success_rate": retained,
        "updated_parameter_fraction": fraction,
    }
    info["new_task_per_task_success"] = nper
    return rows, info


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoints-root", default=str(ROOT / "checkpoints"))
    parser.add_argument("--out", default=str(ROOT / "scoring" / "scores_train.json"))
    parser.add_argument("--diagnostics-out", default=str(ROOT / "scoring" / "diagnostics_train.json"))
    args = parser.parse_args()

    raw = np.load(VAL_PATH)
    val = {k: raw[k] for k in ("obs", "task_id", "mode_targets", "n_modes")}
    val["mode_targets"] = val["mode_targets"].astype(np.float64)
    root = Path(args.checkpoints_root)
    dirs = sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")) if root.is_dir() else []

    scores = {"_metadata": {"split": "train (public validation split)", "tolerance": TOLERANCE,
                            "multitask_param_cap": MULTITASK_PARAM_CAP, "adapted_param_cap": ADAPTED_PARAM_CAP,
                            "update_budget": UPDATE_BUDGET, "zero_shot_limit": ZERO_SHOT_LIMIT,
                            "adapt_floor": ADAPT_FLOOR},
              "experiments": {e: {"results": {}} for e in METRICS}}
    diags = {"methods": {}}
    for d in dirs:
        name = re.sub(r"[^A-Za-z0-9]+", "_", d.name).strip("_").lower() or "method"
        if name[0].isdigit():
            name = f"method_{name}"
        with tempfile.TemporaryDirectory(prefix="fdp_val_") as tmp:
            try:
                rows, info = score_method(d, val, Path(tmp))
            except Exception:  # noqa: BLE001
                rows = {e: {m: WORST_VALUE[m] for m in ms} for e, ms in METRICS.items()}
                info = {"failures": [traceback.format_exc()[-800:]]}
        for e in METRICS:
            scores["experiments"][e]["results"][name] = rows[e]
        diags["methods"][name] = info
        print(f"[train] {name}: {json.dumps(rows)} failures={info['failures']}", flush=True)

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(scores, indent=2))
    Path(args.diagnostics_out).write_text(json.dumps(diags, indent=2))


if __name__ == "__main__":
    main()
