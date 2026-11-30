"""Hidden-test evaluator.

Scores every method directory under ``checkpoints/`` (each must hold a
``policy.json`` manifest).  For every method it

1. builds hidden test observations in memory (``generator.build_test_inputs``),
2. runs the method's own predict entry point on them through a subprocess,
   once with the multitask checkpoint and once with the adapted checkpoint,
3. only after the predictions are back builds the hidden answers (every valid
   behaviour-mode trajectory) and recomputes every scored number from the raw
   predicted trajectories and from the checkpoint files themselves.

Nothing the method writes about itself (metrics, flags, metadata) is read.
Any failure (crash, wrong shape, non-finite output, invalid checkpoint,
parameter budget exceeded, multitask policy that already solves the
adaptation tasks) scores the run with the worst value of every metric.

The predict subprocess runs from a sandbox directory holding a copy of the
workspace's Python source without ``eval/`` and ``scoring/``; it receives a
copy of the checkpoint, and an audit hook refuses every other file access
under the workspace root (data files, other checkpoints, the evaluation code),
so the policy cannot use parameters outside the audited checkpoint.  Unless
``--no-lock``, ``eval/test`` is also made unreadable while it runs.
Checkpoint sizes are counted in float32 elements (wider dtypes count
proportionally).  The adaptation constraint metrics (retention and
updated-parameter fraction) only count for an adapted policy that actually
solves the new tasks (``ADAPT_FLOOR``); otherwise they take their worst value.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

import numpy as np

from eval.test import generator as G

ROOT = Path(__file__).resolve().parents[2]
HIDDEN_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------- fixed by eval
TOLERANCE = 0.075
TAU_GRID = (0.05, 0.075, 0.1, 0.125, 0.15, 0.2, 0.25, 0.3)
RMSE_CAP = 1.0
PREDICT_SEED = 0
MULTITASK_PARAM_CAP = 450_000
ADAPTED_PARAM_CAP = 558_000
ZERO_SHOT_LIMIT = 10.0  # % adaptation-task success allowed for the multitask (pre-adaptation) policy
UPDATE_BUDGET = int(0.3 * ADAPTED_PARAM_CAP)  # adapted tensor elements that may be new or changed
ADAPT_FLOOR = 10.0  # % new-task success below which the adaptation counts as not achieved
MAX_NON_TENSOR_NUMBERS = 1_000
MAX_STRING_CHARS = 65_536  # all strings and dict keys of a checkpoint together (tensor names, config)
SANDBOX_EXCLUDE = {"eval", "scoring", ".git"}
SANDBOX_SKIP = {"shared", "jobs", "trajectory", "environment", "paper"}  # large non-code top-level directories
LOCK = True
GUARD = True

EXPERIMENTS = {
    "multitask_learning": ("success_rate", "worst_task_success_rate", "nearest_mode_rmse"),
    "task_adaptation": (
        "new_task_success_rate",
        "new_task_nearest_mode_rmse",
        "retained_success_rate",
        "updated_parameter_fraction",
    ),
}
WORST = {
    "success_rate": 0.0,
    "worst_task_success_rate": 0.0,
    "nearest_mode_rmse": RMSE_CAP,
    "new_task_success_rate": 0.0,
    "new_task_nearest_mode_rmse": RMSE_CAP,
    "retained_success_rate": 0.0,
    "updated_parameter_fraction": 1.0,
}
_MODULE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*$")


class RunFailure(Exception):
    pass


# ------------------------------------------------------------ checkpoint audit
def _width(t) -> int:
    """float32 numbers one element can hold: an element wider than 4 bytes (float64, int64, complex)
    counts as that many float32 elements, so packing values into wide dtypes does not shrink the count."""
    return max(1, -(-int(t.element_size()) // 4))


def tensor_elements(t) -> int:
    """Elements a tensor carries, in float32 units.  torch.save writes a view's whole storage, so a view
    of a larger storage counts as that storage."""
    n = int(t.numel())
    try:
        size = int(t.element_size())
        stored = int(t.untyped_storage().nbytes()) // size if size else n
    except Exception:  # noqa: BLE001
        stored = n
    return max(n, stored) * _width(t)


def _bits(t):
    """The tensor's raw bit patterns (so that -0.0 vs 0.0 or NaN payloads count as changes)."""
    import torch

    view = {1: torch.uint8, 2: torch.int16, 4: torch.int32, 8: torch.int64}.get(int(t.element_size()))
    t = t.detach().contiguous()
    if view is None or t.dtype == torch.bool:
        return t
    try:
        return t.view(view)
    except Exception:  # noqa: BLE001
        return t


class _Chars:
    """Running total of string characters (dict keys included) in one checkpoint."""

    def __init__(self) -> None:
        self.n = 0

    def add(self, s: str) -> None:
        self.n += len(s)
        if self.n > MAX_STRING_CHARS:
            raise RunFailure(f"checkpoint holds more than {MAX_STRING_CHARS} characters of names and strings")


def _count_numbers(obj, chars: _Chars) -> int:
    import torch

    if isinstance(obj, torch.Tensor):
        return tensor_elements(obj)
    if isinstance(obj, bool) or isinstance(obj, (int, float)):
        return 1
    if obj is None:
        return 0
    if isinstance(obj, str):
        chars.add(obj)
        return 0
    if isinstance(obj, (list, tuple)):
        return sum(_count_numbers(v, chars) for v in obj)
    if isinstance(obj, dict):
        return sum(_count_numbers(k, chars) + _count_numbers(v, chars) for k, v in obj.items())
    raise RunFailure(f"checkpoint holds an unsupported object of type {type(obj).__name__}")


def load_checkpoint(path: Path) -> tuple[dict, int]:
    import torch

    if not path.is_file():
        raise RunFailure(f"checkpoint {path.name} not found")
    try:
        obj = torch.load(path, map_location="cpu", weights_only=True)
    except Exception as exc:  # noqa: BLE001
        raise RunFailure(f"checkpoint {path.name} is not loadable with weights_only=True: {exc}") from exc
    if not isinstance(obj, dict) or not isinstance(obj.get("state_dict"), dict):
        raise RunFailure(f"checkpoint {path.name} must be a dict with a 'state_dict' entry")
    state = obj["state_dict"]
    chars = _Chars()
    for key, value in state.items():
        if not isinstance(key, str):
            raise RunFailure("state_dict keys must be strings")
        chars.add(key)
        if not isinstance(value, torch.Tensor):
            raise RunFailure(f"state_dict entry {key[:80]!r} is not a tensor")
    other = _count_numbers({k: v for k, v in obj.items() if k != "state_dict"}, chars)
    if other > MAX_NON_TENSOR_NUMBERS:
        raise RunFailure(f"checkpoint {path.name} stores {other} numbers outside its state_dict")
    total = sum(tensor_elements(v) for v in state.values()) + other
    return state, total


def updated_parameters(base: dict, adapted: dict) -> int:
    """Tensor elements (float32 units) the adaptation added, changed or removed: a tensor of the multitask
    checkpoint that the adapted checkpoint drops counts as changed in full."""
    import torch

    n = sum(tensor_elements(v) for k, v in base.items() if k not in adapted)
    for key, value in adapted.items():
        ref = base.get(key)
        held = tensor_elements(value)
        width = _width(value)
        if (ref is None or tuple(ref.shape) != tuple(value.shape) or ref.dtype != value.dtype
                or held > int(value.numel()) * width):
            n += held
        else:
            n += int(torch.count_nonzero(_bits(value) != _bits(ref))) * width
    return n


# --------------------------------------------------------------- predictions
def make_sandbox(workdir: Path) -> Path:
    """Copy of the workspace's Python source (``*.py`` files only, no symlinks) without the evaluation code
    and score files.  Data files, checkpoints and everything else stay out of the predict module's reach."""
    box = workdir / "sandbox"
    box.mkdir()
    root = ROOT.resolve()
    banned = [root / d for d in SANDBOX_EXCLUDE]
    for dirpath, dirnames, filenames in os.walk(root):
        here = Path(dirpath)
        rel = here.relative_to(root)
        skip_top = SANDBOX_EXCLUDE | SANDBOX_SKIP if rel == Path(".") else set()
        dirnames[:] = [d for d in dirnames if d not in skip_top and not d.startswith(".") and d != "__pycache__"]
        for fname in filenames:
            src = here / fname
            if not fname.endswith(".py") or src.is_symlink():
                continue
            real = src.resolve()
            if root not in real.parents or any(b == real or b in real.parents for b in banned):
                continue
            dst = box / rel / fname
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    return box


# Run inside the predict subprocess before the method's module: an audit hook that refuses any file access
# under the workspace root except the sandbox and this method's scratch directory (checkpoint copy,
# observations, output).  The predict module may read only the checkpoint it is given and the observations.
_GUARD_ONE = ("open", "os.listdir", "os.scandir", "os.chmod", "os.chown", "os.remove", "os.rmdir", "os.mkdir",
              "os.truncate", "os.utime", "os.chdir", "glob.glob", "glob.glob/2", "shutil.rmtree", "shutil.chown",
              "os.listxattr", "os.getxattr", "os.setxattr", "os.removexattr")
_GUARD_TWO = ("os.rename", "os.symlink", "os.link", "shutil.copyfile", "shutil.copymode", "shutil.copystat",
              "shutil.copytree", "shutil.move", "shutil.make_archive", "shutil.unpack_archive")
GUARD_BOOTSTRAP = """
import os, sys
_ROOT, _ALLOW, _MODULE = sys.argv[1], sys.argv[2].split(os.pathsep), sys.argv[3]
_ONE, _TWO = frozenset(%r), frozenset(%r)
def _inside(path, base):
    return path == base or path.startswith(base.rstrip(os.sep) + os.sep)
def _check(path):
    if path is None or isinstance(path, int):
        return
    try:
        real = os.path.realpath(os.fsdecode(os.fspath(path)))
    except Exception:
        return
    if _inside(real, _ROOT) and not any(_inside(real, a) for a in _ALLOW):
        raise PermissionError("predict may read only its checkpoint and the observations, not " + real)
def _guard(event, args):
    if event in _ONE and args:
        _check(args[0])
    elif event in _TWO:
        for a in args[:2]:
            _check(a)
sys.addaudithook(_guard)
sys.argv = [_MODULE] + sys.argv[4:]
import runpy
runpy.run_module(_MODULE, run_name="__main__", alter_sys=True)
""" % (_GUARD_ONE, _GUARD_TWO)


@contextlib.contextmanager
def hidden_locked():
    """Make eval/test unreadable while the method runs (best effort; restored afterwards)."""
    if not LOCK:
        yield
        return
    try:
        mode = stat.S_IMODE(HIDDEN_DIR.stat().st_mode)
        os.chmod(HIDDEN_DIR, 0)
    except OSError:
        mode = None
    try:
        yield
    finally:
        if mode is not None:
            os.chmod(HIDDEN_DIR, mode)


def run_predict(module: str, checkpoint: Path, obs: np.ndarray, workdir: Path, tag: str) -> np.ndarray:
    scratch = workdir / "io"
    scratch.mkdir(exist_ok=True)
    obs_path = scratch / f"{tag}_obs.npy"
    out_path = scratch / f"{tag}_pred.npy"
    ckpt_copy = scratch / f"{tag}_checkpoint.pt"
    np.save(obs_path, obs.astype(np.float32))
    shutil.copyfile(checkpoint, ckpt_copy)  # the predict module gets this copy and nothing else from the workspace
    if out_path.exists():
        out_path.unlink()
    args = ["--checkpoint", str(ckpt_copy), "--obs", str(obs_path), "--out", str(out_path), "--seed", str(PREDICT_SEED)]
    box = workdir / "sandbox"
    if not box.is_dir():
        box = make_sandbox(workdir)
    if GUARD:
        allow = os.pathsep.join(str(p.resolve()) for p in (box, scratch))
        cmd = [sys.executable, "-c", GUARD_BOOTSTRAP, str(ROOT.resolve()), allow, module, *args]
    else:  # analysis only (--no-guard)
        cmd = [sys.executable, "-m", module, *args]
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env.update({"HOME": str(scratch), "PYTHONNOUSERSITE": "1"})
    with hidden_locked():
        proc = subprocess.run(cmd, cwd=str(box), capture_output=True, text=True, env=env)
    ckpt_copy.unlink(missing_ok=True)
    if proc.returncode != 0:
        raise RunFailure(f"predict exited with code {proc.returncode}: {proc.stderr[-800:]}")
    if not out_path.is_file():
        raise RunFailure("predict wrote no output file")
    try:
        pred = np.load(out_path, allow_pickle=False)
    except Exception as exc:  # noqa: BLE001
        raise RunFailure(f"prediction file unreadable: {exc}") from exc
    expected = (obs.shape[0], G.HORIZON, G.ACTION_DIM)
    if tuple(pred.shape) != expected:
        raise RunFailure(f"prediction shape {tuple(pred.shape)} != {expected}")
    pred = pred.astype(np.float64)
    if not np.all(np.isfinite(pred)):
        raise RunFailure("prediction contains non-finite values")
    return pred


# ------------------------------------------------------------------- metrics
def nearest_mode(pred: np.ndarray, targets: np.ndarray, n_modes: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    d = np.sqrt(np.mean((pred[:, None] - targets.astype(np.float64)) ** 2, axis=(2, 3)))
    valid = np.arange(targets.shape[1])[None, :] < n_modes[:, None]
    d = np.where(valid, d, np.inf)
    return d.min(axis=1), d.argmin(axis=1)


def success_block(dist: np.ndarray, task: np.ndarray, tau: float) -> tuple[float, float, dict]:
    ok = dist < tau
    per_task = {int(t): float(100.0 * ok[task == t].mean()) for t in np.unique(task)}
    return float(100.0 * ok.mean()), float(min(per_task.values())), per_task


def mode_coverage_tv(assign: np.ndarray, ok: np.ndarray, task: np.ndarray, probs: np.ndarray) -> float:
    """Mean over tasks of total variation between produced and demonstrated mode frequencies (successes only)."""
    tvs = []
    for t in np.unique(task):
        sel = (task == t) & ok
        if sel.sum() == 0:
            tvs.append(1.0)
            continue
        emp = np.bincount(assign[sel], minlength=probs.shape[1]) / sel.sum()
        tvs.append(0.5 * float(np.abs(emp - probs[task == t].mean(axis=0)).sum()))
    return float(np.mean(tvs))


# --------------------------------------------------------------- one method
def _read_manifest(method_dir: Path) -> dict:
    path = method_dir / "policy.json"
    if not path.is_file():
        raise RunFailure("policy.json missing")
    try:
        manifest = json.loads(path.read_text())
    except Exception as exc:  # noqa: BLE001
        raise RunFailure(f"policy.json unreadable: {exc}") from exc
    module = manifest.get("predict_module")
    if not isinstance(module, str) or not _MODULE_RE.match(module):
        raise RunFailure("policy.json needs a dotted 'predict_module'")
    return manifest


def _ckpt_path(method_dir: Path, manifest: dict, key: str) -> Path | None:
    rel = manifest.get(key)
    if rel is None:
        return None
    if not isinstance(rel, str):
        raise RunFailure(f"policy.json '{key}' must be a path string")
    path = (method_dir / rel).resolve()
    if method_dir.resolve() not in path.parents:
        raise RunFailure(f"policy.json '{key}' must point inside the method directory")
    return path


def worst_row(experiment: str) -> dict:
    return {m: WORST[m] for m in EXPERIMENTS[experiment]}


def evaluate_method(method_dir: Path, inputs: dict, workdir: Path) -> tuple[dict, dict]:
    """Return ({experiment: metrics}, diagnostics) for one method directory."""
    diag: dict = {"failures": []}
    scores = {exp: worst_row(exp) for exp in EXPERIMENTS}
    n_old = inputs["old_obs"].shape[0]
    all_obs = np.concatenate([inputs["old_obs"], inputs["new_obs"]])
    perm = np.random.default_rng(G.TEST_SEED + 1).permutation(all_obs.shape[0])
    inv = np.argsort(perm)

    try:
        manifest = _read_manifest(method_dir)
        module = manifest["predict_module"]
        base_path = _ckpt_path(method_dir, manifest, "multitask_checkpoint")
        if base_path is None:
            raise RunFailure("policy.json needs 'multitask_checkpoint'")
        base_state, base_params = load_checkpoint(base_path)
        diag["multitask_parameters"] = base_params
        if base_params > MULTITASK_PARAM_CAP:
            raise RunFailure(f"multitask policy has {base_params} parameters > cap {MULTITASK_PARAM_CAP}")
        base_pred = run_predict(module, base_path, all_obs[perm], workdir, "multitask")[inv]
    except RunFailure as exc:
        diag["failures"].append(f"run failed: {exc}")
        diag["failed"] = True
        return scores, diag

    adapted_pred = None
    adapted_ok = False
    try:
        adapted_path = _ckpt_path(method_dir, manifest, "adapted_checkpoint")
        if adapted_path is None:
            raise RunFailure("policy.json has no 'adapted_checkpoint'")
        adapted_state, adapted_params = load_checkpoint(adapted_path)
        diag["adapted_parameters"] = adapted_params
        if adapted_params > ADAPTED_PARAM_CAP:
            raise RunFailure(f"adapted policy has {adapted_params} parameters > cap {ADAPTED_PARAM_CAP}")
        diag["updated_parameters"] = updated_parameters(base_state, adapted_state)
        if diag["updated_parameters"] > UPDATE_BUDGET:
            raise RunFailure(f"adaptation changed or added {diag['updated_parameters']} tensor elements "
                             f"> update budget {UPDATE_BUDGET}")
        adapted_pred = run_predict(module, adapted_path, all_obs[perm], workdir, "adapted")[inv]
        adapted_ok = True
    except RunFailure as exc:
        diag["failures"].append(f"adaptation failed: {exc}")

    # ---- answers are built only now, after every prediction is back
    ans = G.build_test_answers()
    old_task, new_task = inputs["old_task"], inputs["new_task"]
    d_old, k_old = nearest_mode(base_pred[:n_old], ans["old_targets"], ans["old_n_modes"])
    d_zero, _ = nearest_mode(base_pred[n_old:], ans["new_targets"], ans["new_n_modes"])

    zero_shot, _, _ = success_block(d_zero, new_task, TOLERANCE)
    diag["zero_shot_new_task_success_rate"] = zero_shot
    if zero_shot > ZERO_SHOT_LIMIT:
        diag["failures"].append(
            f"run failed: multitask policy already solves {zero_shot:.1f}% of adaptation-task inputs "
            f"(> {ZERO_SHOT_LIMIT}%), so it was not trained on the pretraining tasks only"
        )
        diag["failed"] = True
        return {exp: worst_row(exp) for exp in EXPERIMENTS}, diag

    sr, worst, per_task = success_block(d_old, old_task, TOLERANCE)
    scores["multitask_learning"] = {
        "success_rate": sr,
        "worst_task_success_rate": worst,
        "nearest_mode_rmse": float(np.minimum(d_old, RMSE_CAP).mean()),
    }
    diag["multitask_per_task_success"] = per_task
    diag["multitask_mode_coverage_tv"] = mode_coverage_tv(k_old, d_old < TOLERANCE, old_task, ans["old_probs"])
    diag["tau_grid"] = {}
    for tau in TAU_GRID:
        s, w, _ = success_block(d_old, old_task, tau)
        z, _, _ = success_block(d_zero, new_task, tau)
        diag["tau_grid"][str(tau)] = {"success_rate": s, "worst_task_success_rate": w, "zero_shot_new_task_success_rate": z}

    dump = {"old_task": old_task, "new_task": new_task, "d_old": d_old, "d_zero": d_zero}
    if adapted_ok:
        d_new, k_new = nearest_mode(adapted_pred[n_old:], ans["new_targets"], ans["new_n_modes"])
        d_ret, _ = nearest_mode(adapted_pred[:n_old], ans["old_targets"], ans["old_n_modes"])
        dump.update({"d_new": d_new, "d_ret": d_ret})
        nsr, nworst, nper = success_block(d_new, new_task, TOLERANCE)
        rsr, rworst, rper = success_block(d_ret, old_task, TOLERANCE)
        fraction = float(diag["updated_parameters"] / ADAPTED_PARAM_CAP)
        diag["measured_retained_success_rate"] = rsr
        diag["measured_updated_parameter_fraction"] = fraction
        if nsr < ADAPT_FLOOR:
            # not adapted: retention and update cost cannot be credited to a policy that did not learn the new tasks
            diag["failures"].append(
                f"adaptation not achieved: new-task success {nsr:.1f}% < {ADAPT_FLOOR}%, "
                "so retention and updated-parameter fraction take their worst values"
            )
            rsr, fraction = WORST["retained_success_rate"], WORST["updated_parameter_fraction"]
        scores["task_adaptation"] = {
            "new_task_success_rate": nsr,
            "new_task_nearest_mode_rmse": float(np.minimum(d_new, RMSE_CAP).mean()),
            "retained_success_rate": rsr,
            "updated_parameter_fraction": fraction,
        }
        diag["new_task_per_task_success"] = nper
        diag["new_task_worst_task_success_rate"] = nworst
        diag["retained_per_task_success"] = rper
        diag["new_task_mode_coverage_tv"] = mode_coverage_tv(k_new, d_new < TOLERANCE, new_task, ans["new_probs"])
        for tau in TAU_GRID:
            n_s, n_w, _ = success_block(d_new, new_task, tau)
            r_s, _, _ = success_block(d_ret, old_task, tau)
            diag["tau_grid"][str(tau)].update(
                {"new_task_success_rate": n_s, "new_task_worst_task_success_rate": n_w, "retained_success_rate": r_s}
            )
    diag["_dump"] = dump
    return scores, diag


# ---------------------------------------------------------------------- main
def discover(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))


def _row_name(path: Path) -> str:
    name = re.sub(r"[^A-Za-z0-9]+", "_", path.name).strip("_").lower() or "method"
    return name if not name[0].isdigit() else f"method_{name}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoints-root", default=str(ROOT / "checkpoints"))
    parser.add_argument("--out", default=str(ROOT / "scoring" / "scores_test.json"))
    parser.add_argument("--diagnostics-out", default=str(ROOT / "scoring" / "diagnostics_test.json"))
    parser.add_argument("--dump-distances", default=None, help="(analysis) write per-input nearest-mode RMSEs here")
    parser.add_argument("--no-lock", action="store_true", help="(analysis) do not lock eval/test during predict")
    parser.add_argument("--no-guard", action="store_true",
                        help="(analysis) run predict without the file-access guard, to measure what it blocks")
    args = parser.parse_args()
    global LOCK, GUARD
    LOCK = not args.no_lock
    GUARD = not args.no_guard

    out = Path(args.out)
    diag_out = Path(args.diagnostics_out)
    for path in (out, diag_out):
        if path.exists():
            path.unlink()

    scores = {
        "_metadata": {
            "split": "test",
            "tolerance": TOLERANCE,
            "multitask_param_cap": MULTITASK_PARAM_CAP,
            "adapted_param_cap": ADAPTED_PARAM_CAP,
            "zero_shot_limit": ZERO_SHOT_LIMIT,
            "adapt_floor": ADAPT_FLOOR,
            "update_budget": UPDATE_BUDGET,
        },
        "experiments": {exp: {"results": {}} for exp in EXPERIMENTS},
    }
    diagnostics: dict = {"_metadata": dict(scores["_metadata"]), "methods": {}}
    dumps: dict = {}
    inputs = G.build_test_inputs()
    methods = discover(Path(args.checkpoints_root))
    for method_dir in methods:
        name = _row_name(method_dir)
        with tempfile.TemporaryDirectory(prefix="fdp_eval_") as tmp:
            try:
                row, diag = evaluate_method(method_dir, inputs, Path(tmp))
            except Exception:  # noqa: BLE001 - any evaluator-side crash fails this method, not the whole test
                row = {exp: worst_row(exp) for exp in EXPERIMENTS}
                diag = {"failed": True, "failures": ["evaluation crashed: " + traceback.format_exc()[-800:]]}
        dump = diag.pop("_dump", None)
        if dump is not None:
            dumps[name] = {k: np.asarray(v).round(5).tolist() for k, v in dump.items()}
            for key in ("updated_parameters", "multitask_parameters", "adapted_parameters"):
                dumps[name][key] = diag.get(key)
            dumps[name]["failures"] = diag.get("failures")
        for exp in EXPERIMENTS:
            scores["experiments"][exp]["results"][name] = row[exp]
        diagnostics["methods"][name] = diag
        print(f"[test] {name}: {json.dumps(row)}  failures={diag.get('failures')}", flush=True)

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scores, indent=2))
    diag_out.parent.mkdir(parents=True, exist_ok=True)
    diag_out.write_text(json.dumps(diagnostics, indent=2))
    if args.dump_distances:
        Path(args.dump_distances).write_text(json.dumps(dumps))


if __name__ == "__main__":
    main()
