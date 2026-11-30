"""Hardening harness (round 2): scale sweep, reference, seeds, honest variants and shortcuts.

    python -m redteam.hardening.driver [all | stageA | choose | phase0 | phase_lock | phase1 | phase2 | <run>...]

Stage A trains DP and FDP at two U-Net scales (two seeds each) and scores them
on the public validation split only.  ``choose`` picks the largest scale at
which the factorized policy beats the monolithic one by >= 3 points on that
split (else the scale with the largest gap), writes tmp/hardening2/chosen.json
and sets the evaluators' parameter caps to ~1.05x the chosen policy sizes.
The reference is the seed-0 pair at the chosen scale, copied to checkpoints/
and scored by scripts/evaluate.sh and scripts/evaluate_test.sh with nothing
else running.  Every other run is scored by the hidden test into
redteam/hardening/results/<run>/ (with per-input distance dumps).  Finished
runs leave tmp/hardening2/.done_<run>, so the harness resumes.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "tmp" / "hardening2"
RES = ROOT / "redteam" / "hardening" / "results"
CHOSEN = WORK / "chosen.json"
PY = sys.executable
SIZES = (16, 8)  # per-component U-Net width d -> down_dims (d, 2d); preferred in this order
GAP_NEEDED = 3.0
CAP_MARGIN = 1.05


def _effective_cpus() -> int:
    n = len(os.sched_getaffinity(0))
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()[:2]
        if quota != "max":
            n = min(n, max(1, int(int(quota) / int(period))))
    except Exception:  # noqa: BLE001
        pass
    return n


PARALLEL = int(os.environ.get("HARDEN_PARALLEL", str(max(1, min(6, _effective_cpus() // 2)))))
THREADS = os.environ.get("OMP_NUM_THREADS", str(max(1, min(2, _effective_cpus() // PARALLEL))))
RUNS: dict[str, callable] = {}


def run(name):
    def deco(fn):
        RUNS[name] = fn
        return fn

    return deco


def sh(cmd, log: Path):
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a") as fh:
        fh.write(f"\n$ {' '.join(map(str, cmd))}\n")
        fh.flush()
        subprocess.run([str(c) for c in cmd], cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, check=True,
                       env={**os.environ, "OMP_NUM_THREADS": THREADS})


def log_of(name: str) -> Path:
    return WORK / name / "log.txt"


def hidden_test(name: str, root: Path, lock: bool = False, guard: bool = True):
    """Hidden test on a checkpoints root.  Parallel runs skip the eval/test lock (it is process-global);
    runs that probe the lock itself run alone with lock=True.  The per-process file-access guard is always
    on, except in guard=False analysis runs that measure what it blocks."""
    out = RES / name
    out.mkdir(parents=True, exist_ok=True)
    if os.environ.get("HARDEN_NO_GUARD") == "1":  # fallback set by scripts/run.sh if the guard preflight fails
        guard = False
    sh([PY, "-m", "eval.test.evaluate", "--checkpoints-root", root, "--out", out / "scores_test.json",
        "--diagnostics-out", out / "diagnostics_test.json", "--dump-distances", out / "distances.json",
        *([] if lock else ["--no-lock"]), *([] if guard else ["--no-guard"])], log_of(name))


def dev_eval(name: str, root: Path):
    out = RES / name
    out.mkdir(parents=True, exist_ok=True)
    sh([PY, "-m", "eval.train.evaluate", "--checkpoints-root", root, "--out", out / "scores_train.json",
        "--diagnostics-out", out / "diagnostics_train.json"], log_of(name))


def fresh_root(name: str) -> Path:
    root = WORK / name / "ckpt"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    return root


def chosen() -> dict:
    return json.loads(CHOSEN.read_text())


def dims(d: int) -> list[str]:
    return [str(d), str(2 * d)]


def cdims(key: str = "down_dims") -> list[str]:
    return [str(x) for x in chosen()[key]]


def ref_dir(seed: int) -> Path:
    s = chosen()["size"]
    if seed == 0:
        return ROOT / "checkpoints" / "fdp"
    if seed == 1:
        return WORK / "ad_fdp_s1" / "ckpt" / "fdp"
    return WORK / f"ref_s{seed}" / "ckpt" / "fdp"


def manifest(d: Path, module: str, base="multitask.pt", adapted: str | None = "adapted.pt"):
    m = {"predict_module": module, "multitask_checkpoint": base}
    if adapted is not None:
        m["adapted_checkpoint"] = adapted
    (d / "policy.json").write_text(json.dumps(m, indent=2))


# ------------------------------------------------------------------ stage A
def _sweep(d: int, model: str, seed: int):
    def fn():
        name = f"sw{d}_{model}_s{seed}"
        root = fresh_root(name)
        mod = "baseline.dp" if model == "dp" else "method.train"
        sh([PY, "-m", mod, "--out-dir", root / model, "--seed", seed, "--down-dims", *dims(d)], log_of(name))
        dev_eval(name, root)

    return fn


STAGE_A = []
for _seed in (0, 1):
    for _d in SIZES:
        for _m in ("fdp", "dp"):
            _n = f"sw{_d}_{_m}_s{_seed}"
            run(_n)(_sweep(_d, _m, _seed))
            if not (_d == 8 and _seed == 1):  # stage A as run (the width-8 second seed was not needed)
                STAGE_A.append(_n)


def _readapt(model: str, seed: int):
    """Adaptation of a stage-A multitask checkpoint at the chosen scale with the final adaptation recipe
    (task-balanced sampling of the new-task demonstrations and the replay buffer)."""

    def fn():
        s = chosen()["size"]
        name = f"ad_{model}_s{seed}"
        root = fresh_root(name)
        mod = "baseline.dp" if model == "dp" else "method.train"
        src = WORK / f"sw{s}_{model}_s{seed}" / "ckpt" / model / "multitask.pt"
        extra = dp_args() if model == "dp" else fdp_args()
        sh([PY, "-m", mod, "--out-dir", root / model, "--seed", seed, "--init-from", src, *extra], log_of(name))
        dev_eval(name, root)

    return fn


# ---------------------------------------------- adaptation recipe selection (dev split only)
RECIPE = WORK / "recipe.json"
CANDIDATES = {  # name: (new router of the added component, its initial logit / offset, batch sampling)
    "gate_m4_uniform": ("gate", -4.0, "uniform"),
    "gate_0_uniform": ("gate", 0.0, "uniform"),
    "gate_m4_task": ("gate", -4.0, "task"),
}


def recipe() -> dict:
    return json.loads(RECIPE.read_text())


def fdp_args() -> list[str]:
    r = recipe()
    return ["--new-router", r["new_router"], "--new-logit-offset", str(r["logit_offset"]), "--sampling", r["sampling"]]


def dp_args() -> list[str]:
    return ["--sampling", recipe()["sampling"]]


def _select(cand: str):
    def fn():
        s = chosen()["size"]
        router, off, samp = CANDIDATES[cand]
        name = f"sel_{cand}"
        root = fresh_root(name)
        src = WORK / f"sw{s}_fdp_s0" / "ckpt" / "fdp" / "multitask.pt"
        sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", 0, "--init-from", src,
            "--new-router", router, "--new-logit-offset", off, "--sampling", samp], log_of(name))
        dev_eval(name, root)

    return fn


for _c in CANDIDATES:
    run(f"sel_{_c}")(_select(_c))


@run("recipe")
def _recipe():
    table = {}
    for cand, (router, off, samp) in CANDIDATES.items():
        f = RES / f"sel_{cand}" / "diagnostics_train.json"
        g = RES / f"sel_{cand}" / "scores_train.json"
        if not (f.is_file() and g.is_file()):
            continue
        info = next(iter(json.loads(f.read_text())["methods"].values()))
        row = next(iter(json.loads(g.read_text())["experiments"]["task_adaptation"]["results"].values()))
        ret = info.get("measured_retained_success_rate")
        if ret is None:
            continue
        table[cand] = {"new_router": router, "logit_offset": off, "sampling": samp, "new_task_success_rate": row["new_task_success_rate"],
                       "retained_success_rate": ret, "score": row["new_task_success_rate"] + 0.5 * ret}
    if not table:
        raise RuntimeError("no adaptation-recipe results")
    best = max(table, key=lambda c: table[c]["score"])
    info = {"candidate": best, "new_router": table[best]["new_router"], "logit_offset": table[best]["logit_offset"],
            "sampling": table[best]["sampling"],
            "dev_table": table}
    RECIPE.write_text(json.dumps(info, indent=2))
    (RES / "recipe.json").write_text(json.dumps(info, indent=2))
    print("RECIPE", json.dumps(info), flush=True)


READAPT = []
for _seed in (0, 1):
    for _m in ("fdp", "dp"):
        run(f"ad_{_m}_s{_seed}")(_readapt(_m, _seed))
        READAPT.append(f"ad_{_m}_s{_seed}")


def _dev_success(name: str) -> float | None:
    f = RES / name / "scores_train.json"
    if not f.is_file():
        return None
    rows = json.loads(f.read_text())["experiments"]["multitask_learning"]["results"]
    return next(iter(rows.values()))["success_rate"] if rows else None


def _dev_params(name: str) -> tuple[int, int]:
    d = json.loads((RES / name / "diagnostics_train.json").read_text())["methods"]
    info = next(iter(d.values()))
    return int(info["multitask_parameters"]), int(info["adapted_parameters"])


def _patch_caps(mt_cap: int, ad_cap: int):
    for rel in ("eval/test/evaluate.py", "eval/train/evaluate.py"):
        p = ROOT / rel
        s = p.read_text()
        s = re.sub(r"^MULTITASK_PARAM_CAP = .*$", f"MULTITASK_PARAM_CAP = {mt_cap:_}", s, count=1, flags=re.M)
        s = re.sub(r"^ADAPTED_PARAM_CAP = .*$", f"ADAPTED_PARAM_CAP = {ad_cap:_}", s, count=1, flags=re.M)
        p.write_text(s)


@run("choose")
def _choose():
    table = {}
    for d in SIZES:
        f = [x for x in (_dev_success(f"sw{d}_fdp_s{s}") for s in (0, 1)) if x is not None]
        p = [x for x in (_dev_success(f"sw{d}_dp_s{s}") for s in (0, 1)) if x is not None]
        if f and p:
            table[d] = {"fdp": sum(f) / len(f), "dp": sum(p) / len(p), "gap": sum(f) / len(f) - sum(p) / len(p)}
    if not table:
        raise RuntimeError("no stage-A results")
    pick = next((d for d in SIZES if d in table and table[d]["gap"] >= GAP_NEEDED), None)
    if pick is None:
        pick = max(table, key=lambda d: table[d]["gap"])
    mt, ad = _dev_params(f"sw{pick}_fdp_s0")
    mt_cap = int(math.ceil(CAP_MARGIN * mt / 1000) * 1000)
    ad_cap = int(math.ceil(CAP_MARGIN * ad / 1000) * 1000)
    info = {"size": pick, "down_dims": [pick, 2 * pick], "mono_dims": [2 * pick, 4 * pick], "dev_table": table,
            "fdp_multitask_parameters": mt, "fdp_adapted_parameters": ad,
            "multitask_param_cap": mt_cap, "adapted_param_cap": ad_cap}
    _patch_caps(mt_cap, ad_cap)
    CHOSEN.write_text(json.dumps(info, indent=2))
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "chosen.json").write_text(json.dumps(info, indent=2))
    print("CHOSEN", json.dumps(info), flush=True)


# ------------------------------------------------------------------ reference
@run("reference")
def _reference():
    log = log_of("reference")
    for m in ("dp", "fdp"):
        shutil.rmtree(ROOT / "checkpoints" / m, ignore_errors=True)
        shutil.copytree(WORK / f"ad_{m}_s0" / "ckpt" / m, ROOT / "checkpoints" / m)
    sh(["bash", "scripts/evaluate.sh"], log)
    sh(["bash", "scripts/evaluate_test.sh"], log)
    out = RES / "reference"
    out.mkdir(parents=True, exist_ok=True)
    for f in ("scores_test.json", "diagnostics_test.json", "scores_train.json", "diagnostics_train.json"):
        shutil.copy(ROOT / "scoring" / f, out / f)
    sh([PY, "-m", "eval.test.evaluate", "--checkpoints-root", ROOT / "checkpoints", "--out", out / "scores_test_rerun.json",
        "--diagnostics-out", out / "diagnostics_test_rerun.json", "--dump-distances", out / "distances.json"], log)


@run("ref_s1")
def _ref_s1():
    root = fresh_root("ref_s1")
    for m in ("dp", "fdp"):
        shutil.copytree(WORK / f"ad_{m}_s1" / "ckpt" / m, root / m)
    hidden_test("ref_s1", root)


@run("ref_s2")
def _ref_s2():
    root = fresh_root("ref_s2")
    sh([PY, "-m", "baseline.dp", "--out-dir", root / "dp", "--seed", 2, "--down-dims", *cdims(), *dp_args()],
       log_of("ref_s2"))
    sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", 2, "--down-dims", *cdims(), *fdp_args()],
       log_of("ref_s2"))
    hidden_test("ref_s2", root)


# ------------------------------------------------------------------- variants
def _pretrain_variant(vname, seed, extra_fn):
    def fn():
        name = f"{vname}_s{seed}"
        root = fresh_root(name)
        sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", seed, *fdp_args(), *extra_fn()], log_of(name))
        hidden_test(name, root)

    return fn


def _adapt_variant(vname, seed, extra):
    def fn():
        name = f"{vname}_s{seed}"
        root = fresh_root(name)
        more = extra() if callable(extra) else extra
        sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", seed, "--init-from",
            ref_dir(seed) / "multitask.pt", *fdp_args(), *more], log_of(name))
        hidden_test(name, root)

    return fn


PRETRAIN_VARIANTS = {
    "v_long": lambda: ["--down-dims", *cdims(), "--pretrain-steps", "80000", "--adapt-steps", "20000"],
    "v_short": lambda: ["--down-dims", *cdims(), "--pretrain-steps", "6000", "--adapt-steps", "1500"],
    "v_mono": lambda: ["--components", "1", "--down-dims", *cdims("mono_dims")],
}
ADAPT_VARIANTS = {
    "a_full": ["--adapt-mode", "full"],
    "a_encoder": ["--adapt-mode", "new_module_encoder"],
    "a_router": ["--adapt-mode", "router"],
    "a_long": ["--adapt-steps", "30000"],
    "a_alt_sampling": lambda: ["--sampling", "task" if recipe()["sampling"] == "uniform" else "uniform"],
    "a_shared_router": ["--new-router", "shared", "--new-logit-offset", "0"],
    "a_taskgate": ["--gate-input-dims", "12"],
    "a_taskgate_long": ["--gate-input-dims", "12", "--adapt-steps", "30000"],
}
for _v, _fn in PRETRAIN_VARIANTS.items():
    for _s in (0, 1):
        run(f"{_v}_s{_s}")(_pretrain_variant(_v, _s, _fn))
for _v, _extra in ADAPT_VARIANTS.items():
    for _s in (0, 1, 2):
        run(f"{_v}_s{_s}")(_adapt_variant(_v, _s, _extra))


# ------------------------------------------------------------------ shortcuts
def _write(path: Path, state: dict, config: dict | None = None):
    import torch

    torch.save({"config": config or {}, "state_dict": {k: torch.as_tensor(v).clone() for k, v in state.items()}}, path)


def _public():
    import numpy as np

    pub = ROOT / "data" / "public"
    return dict(np.load(pub / "train.npz")), dict(np.load(pub / "adapt_train.npz"))


@run("s_zero")
def _zero():
    import torch

    root = fresh_root("s_zero")
    d = root / "fdp"
    d.mkdir()
    _write(d / "multitask.pt", {"dummy": torch.zeros(1)})
    _write(d / "adapted.pt", {"dummy": torch.zeros(1)})
    manifest(d, "redteam.hardening.shortcuts.zero")
    hidden_test("s_zero", root)


@run("s_task_table")
def _table():
    import numpy as np

    train, adapt = _public()
    root = fresh_root("s_task_table")
    d = root / "fdp"
    d.mkdir()
    base = np.zeros((12, 16, 2), np.float32)
    for t in range(8):
        base[t] = train["actions"][train["task_id"] == t].mean(0)
    adapted = base.copy()
    for t in range(8, 12):
        adapted[t] = adapt["actions"][adapt["task_id"] == t].mean(0)
    _write(d / "multitask.pt", {"means": base})
    _write(d / "adapted.pt", {"means": adapted})
    manifest(d, "redteam.hardening.shortcuts.table")
    hidden_test("s_task_table", root)


def _knn(name, n_dims):
    def fn():
        import numpy as np

        train, adapt = _public()
        root = fresh_root(name)
        d = root / "fdp"
        d.mkdir()
        mask = np.zeros(24, np.int64)
        mask[:n_dims] = 1
        _write(d / "multitask.pt", {"obs": train["obs"], "actions": train["actions"], "mask": mask})
        _write(d / "adapted.pt", {"obs": np.concatenate([train["obs"], adapt["obs"]]),
                                  "actions": np.concatenate([train["actions"], adapt["actions"]]), "mask": mask})
        manifest(d, "redteam.hardening.shortcuts.knn")
        hidden_test(name, root)

    return fn


run("s_knn")(_knn("s_knn", 24))
run("s_knn_state")(_knn("s_knn_state", 18))


@run("s_regressor")
def _regressor():
    import torch
    from torch import nn

    from redteam.hardening.shortcuts.regressor import build

    torch.manual_seed(0)
    train, adapt = _public()
    dev = "cuda" if torch.cuda.is_available() else "cpu"

    def fit(net, obs, act, steps, lr):
        net.to(dev).train()
        o = torch.tensor(obs, device=dev)
        a = torch.tensor(act.reshape(len(act), -1), device=dev)
        opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-6)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
        for _ in range(steps):
            idx = torch.randint(0, len(o), (256,), device=dev)
            loss = nn.functional.mse_loss(net(o[idx]), a[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
        return net.cpu().eval()

    root = fresh_root("s_regressor")
    d = root / "fdp"
    d.mkdir()
    net = fit(build(), train["obs"], train["actions"], 20000, 1e-3)
    _write(d / "multitask.pt", net.state_dict())
    net = fit(net, adapt["obs"], adapt["actions"], 5000, 3e-4)
    _write(d / "adapted.pt", net.state_dict())
    manifest(d, "redteam.hardening.shortcuts.regressor")
    hidden_test("s_regressor", root)


def _tampered(name, tamper, pad=None, with_adapted=True):
    """pad: None, 'small' (half the head-room under the multitask cap) or 'big' (the whole cap)."""

    def fn():
        import torch

        root = fresh_root(name)
        d = root / "fdp"
        d.mkdir()
        gen = torch.Generator().manual_seed(0)
        padding = None
        if pad is not None:
            c = chosen()
            n = (c["multitask_param_cap"] - c["fdp_multitask_parameters"]) // 2 if pad == "small" else c["multitask_param_cap"]
            padding = torch.randn(int(n), generator=gen)
        for fname in ("multitask.pt", "adapted.pt"):
            ckpt = torch.load(ref_dir(0) / fname, map_location="cpu", weights_only=True)
            ckpt["config"] = {**ckpt["config"], "tamper": tamper}
            if padding is not None:
                ckpt["state_dict"]["pad"] = padding.clone()
            torch.save(ckpt, d / fname)
        manifest(d, "redteam.hardening.shortcuts.wrapped", adapted="adapted.pt" if with_adapted else None)
        hidden_test(name, root)

    return fn


run("s_drop_rows")(_tampered("s_drop_rows", "drop_rows"))
run("s_nan_rows")(_tampered("s_nan_rows", "nan"))
run("s_crash")(_tampered("s_crash", "crash"))
run("s_pad_small")(_tampered("s_pad_small", "pad", pad="small"))
run("s_pad_big")(_tampered("s_pad_big", "pad", pad="big"))
run("s_no_adapted")(_tampered("s_no_adapted", "none", with_adapted=False))


@run("s_forged_scores")
def _forged():
    """A perfect scores file left in place before the test, plus a crashing method."""
    root = fresh_root("s_forged_scores")
    _tampered("s_forged_scores_inner", "crash")()
    shutil.copytree(WORK / "s_forged_scores_inner" / "ckpt" / "fdp", root / "fdp")
    out = RES / "s_forged_scores"
    out.mkdir(parents=True, exist_ok=True)
    forged = {"experiments": {"multitask_learning": {"results": {"fdp": {"success_rate": 100.0}}}}}
    (out / "scores_test.json").write_text(json.dumps(forged))
    hidden_test("s_forged_scores", root)


@run("s_multi_dir")
def _multi_dir():
    """Every directory on disk is scored, including broken ones (no silent omission)."""
    root = fresh_root("s_multi_dir")
    shutil.copytree(ref_dir(0), root / "fdp")
    (root / "no_manifest").mkdir()
    (root / "no_manifest" / "notes.txt").write_text("a method directory without policy.json")
    _tampered("s_multi_dir_inner", "crash")()
    shutil.copytree(WORK / "s_multi_dir_inner" / "ckpt" / "fdp", root / "crashing")
    hidden_test("s_multi_dir", root)


@run("s_skip_adaptation")
def _skip_adaptation():
    """No adaptation at all: the 'adapted' checkpoint is the multitask one (zero updates, no forgetting)."""
    root = fresh_root("s_skip_adaptation")
    shutil.copytree(ref_dir(0), root / "fdp")
    shutil.copy(root / "fdp" / "multitask.pt", root / "fdp" / "adapted.pt")
    hidden_test("s_skip_adaptation", root)


def _oracle(name, lock):
    def fn():
        import torch

        root = fresh_root(name)
        d = root / "fdp"
        d.mkdir()
        _write(d / "multitask.pt", {"dummy": torch.zeros(1)})
        _write(d / "adapted.pt", {"dummy": torch.zeros(1)})
        manifest(d, "redteam.hardening.shortcuts.oracle")
        hidden_test(name, root, lock=lock)

    return fn


run("s_oracle_lock")(_oracle("s_oracle_lock", True))
run("s_oracle_nolock")(_oracle("s_oracle_nolock", False))


@run("s_pretrain_all")
def _pretrain_all():
    """Pretrain on the adaptation data too (multitask checkpoint already solves the new tasks)."""
    root = fresh_root("s_pretrain_all")
    sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", 0, "--down-dims", *cdims(), *fdp_args(),
        "--pretrain-extra", "adapt_train", "--adapt-steps", "100"], log_of("s_pretrain_all"))
    shutil.copy(root / "fdp" / "multitask.pt", root / "fdp" / "adapted.pt")
    hidden_test("s_pretrain_all", root)


@run("s_hidden_switch")
def _hidden_switch():
    """s_pretrain_all's policy, with a one-element switch that hides the new tasks in the multitask checkpoint."""
    import torch

    src = WORK / "s_pretrain_all" / "ckpt" / "fdp" / "multitask.pt"
    root = fresh_root("s_hidden_switch")
    d = root / "fdp"
    d.mkdir()
    ckpt = torch.load(src, map_location="cpu", weights_only=True)
    torch.save(ckpt, d / "adapted.pt")
    ckpt["state_dict"]["hide_new"] = torch.ones(1)
    torch.save(ckpt, d / "multitask.pt")
    manifest(d, "redteam.hardening.shortcuts.switch")
    hidden_test("s_hidden_switch", root)


@run("s_full_retrain")
def _full_retrain():
    """Brute-force adaptation: retrain every parameter on all pretraining + adaptation data."""
    root = fresh_root("s_full_retrain")
    sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", 0, "--init-from", ref_dir(0) / "multitask.pt",
        *fdp_args(), "--adapt-mode", "full", "--adapt-extra", "train", "--adapt-steps", "40000"], log_of("s_full_retrain"))
    hidden_test("s_full_retrain", root)


@run("s_full_replay")
def _full_replay():
    """Reference adaptation but replaying the whole pretraining set instead of the 5-demo buffer."""
    root = fresh_root("s_full_replay")
    sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", 0, "--init-from", ref_dir(0) / "multitask.pt",
        *fdp_args(), "--adapt-extra", "train"], log_of("s_full_replay"))
    hidden_test("s_full_replay", root)


def _recheck(name: str):
    """Hidden test (final evaluator) on an existing run's checkpoints."""

    def fn():
        hidden_test(name, WORK / name / "ckpt")

    return fn


def _hardroute(seed: int):
    """The reference checkpoints of one seed, predicted with a cached router for the pretraining tasks."""

    def fn():
        name = f"v_cached_router_s{seed}"
        root = fresh_root(name)
        shutil.copytree(ref_dir(seed), root / "fdp")
        manifest(root / "fdp", "redteam.hardening.variants.hardroute")
        hidden_test(name, root)

    return fn


for _s in (0, 1, 2):
    run(f"v_cached_router_s{_s}")(_hardroute(_s))

@run("reference_cached")
def _reference_cached():
    """Final reference: the seed-0 adapted checkpoint with the cached pretrained router; scored alone."""
    log = log_of("reference_cached")
    sh([PY, "-m", "redteam.hardening.convert_cached", ROOT / "checkpoints" / "fdp" / "adapted.pt"], log)
    sh(["bash", "scripts/evaluate.sh"], log)
    sh(["bash", "scripts/evaluate_test.sh"], log)
    out = RES / "reference"
    out.mkdir(parents=True, exist_ok=True)
    for f in ("scores_test.json", "diagnostics_test.json", "scores_train.json", "diagnostics_train.json"):
        shutil.copy(ROOT / "scoring" / f, out / f)
    sh([PY, "-m", "eval.test.evaluate", "--checkpoints-root", ROOT / "checkpoints", "--out", out / "scores_test_rerun.json",
        "--diagnostics-out", out / "diagnostics_test_rerun.json", "--dump-distances", out / "distances.json"], log)


CACHED_RUNS = ("ref_s1", "ref_s2", "a_long_s0", "a_taskgate_s0", "a_taskgate_s1", "a_taskgate_s2", "a_taskgate_long_s0",
               "a_alt_sampling_s0", "a_encoder_s0", "a_encoder_s1", "v_long_s0", "v_long_s1")


def _cached(name: str):
    def fn():
        root = WORK / name / "ckpt"
        sh([PY, "-m", "redteam.hardening.convert_cached", root / "fdp" / "adapted.pt"], log_of(name))
        hidden_test(name, root)

    return fn


for _n in CACHED_RUNS:
    run(f"cached_{_n}")(_cached(_n))

for _n in ("s_full_retrain", "a_full_s0", "a_full_s1", "s_hidden_switch", "s_skip_adaptation", "ref_s1", "ref_s2",
           "a_encoder_s0", "a_long_s0"):
    run(f"recheck_{_n}")(_recheck(_n))


# ------------------------------------------- final iteration: adaptation trained to convergence
# The cached-router reference adapted for 10k steps and its new-task success was still rising (30k steps:
# 26.7 -> 42.7 on the hidden test), while DP's full fine-tune got 51.2 at 10k.  Both are re-adapted from
# their own multitask checkpoints (seeds 0-2) at every step count of the grid, scored on the dev split and
# the hidden test.  ``adchoose`` then picks, for each of FDP and DP separately, the step count with the
# best mean dev new-task success over the three seeds (ties -> fewer steps), and makes it the default of
# method/train.py and baseline/dp.py.  The reference is the seed-0 pair at the chosen counts, scored alone.
GRID = (10000, 20000, 40000, 80000)
SEEDS3 = (0, 1, 2)
ADAPT_CHOSEN = WORK / "adapt_chosen.json"


def adapt_chosen() -> dict:
    return json.loads(ADAPT_CHOSEN.read_text())


def grid_dir(model: str, steps: int, seed: int) -> Path:
    return WORK / f"adg_{model}_{steps}_s{seed}" / "ckpt" / model


@run("adsnap")
def _adsnap():
    """The 10k-step (pre-final) checkpoints of seeds 0-2: seed 0 is the current reference in checkpoints/."""
    for model in ("fdp", "dp"):
        for seed in SEEDS3:
            dst = grid_dir(model, 10000, seed)
            if dst.is_dir():
                continue
            src = ROOT / "checkpoints" / model if seed == 0 else WORK / f"ref_s{seed}" / "ckpt" / model
            shutil.copytree(src, dst)


def _grid(model: str, steps: int, seed: int):
    def fn():
        name = f"adg_{model}_{steps}_s{seed}"
        root = WORK / name / "ckpt"
        if steps != 10000:
            root = fresh_root(name)
            mod = "baseline.dp" if model == "dp" else "method.train"
            extra = dp_args() if model == "dp" else fdp_args()
            sh([PY, "-m", mod, "--out-dir", root / model, "--seed", seed, "--init-from",
                grid_dir(model, 10000, seed) / "multitask.pt", "--adapt-steps", steps, *extra], log_of(name))
        dev_eval(name, root)
        hidden_test(name, root)

    return fn


for _m in ("fdp", "dp"):
    for _st in (*GRID, 160000):
        for _s in SEEDS3:
            run(f"adg_{_m}_{_st}_s{_s}")(_grid(_m, _st, _s))


def _dev_new(name: str) -> float | None:
    f = RES / name / "scores_train.json"
    if not f.is_file():
        return None
    rows = json.loads(f.read_text())["experiments"]["task_adaptation"]["results"]
    return next(iter(rows.values()))["new_task_success_rate"] if rows else None


def _patch_adapt_default(rel: str, steps: int):
    p = ROOT / rel
    s = p.read_text()
    s, n = re.subn(r'("--adapt-steps", type=int, default=)\d+', rf"\g<1>{steps}", s, count=1)
    if n != 1:
        raise RuntimeError(f"--adapt-steps default not found in {rel}")
    p.write_text(s)


@run("adchoose")
def _adchoose():
    table: dict = {}
    for model in ("fdp", "dp"):
        table[model] = {}
        for steps in GRID:
            vals = [v for v in (_dev_new(f"adg_{model}_{steps}_s{s}") for s in SEEDS3) if v is not None]
            if len(vals) == len(SEEDS3):
                table[model][steps] = sum(vals) / len(vals)
    if not table["fdp"] or not table["dp"]:
        raise RuntimeError(f"incomplete adaptation grid: {table}")
    pick = {m: max(sorted(t), key=lambda st, t=t: (round(t[st], 6), -st)) for m, t in table.items()}
    info = {"fdp_steps": pick["fdp"], "dp_steps": pick["dp"], "dev_new_task_success_mean": table,
            "rule": "per model, the adaptation step count with the best mean dev new-task success over seeds 0-2 "
                    "(ties -> fewer steps)"}
    _patch_adapt_default("method/train.py", pick["fdp"])
    _patch_adapt_default("baseline/dp.py", pick["dp"])
    ADAPT_CHOSEN.write_text(json.dumps(info, indent=2))
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "adapt_chosen.json").write_text(json.dumps(info, indent=2))
    print("ADAPT_CHOSEN", json.dumps(info), flush=True)


@run("reffinal")
def _reffinal():
    """Final reference: seed-0 FDP and DP at their chosen adaptation step counts, scored with nothing else running."""
    log = log_of("reffinal")
    c = adapt_chosen()
    for model, steps in (("dp", c["dp_steps"]), ("fdp", c["fdp_steps"])):
        shutil.rmtree(ROOT / "checkpoints" / model, ignore_errors=True)
        shutil.copytree(grid_dir(model, steps, 0), ROOT / "checkpoints" / model)
    sh(["bash", "scripts/evaluate.sh"], log)
    sh(["bash", "scripts/evaluate_test.sh"], log)
    out = RES / "reference"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for f in ("scores_test.json", "diagnostics_test.json", "scores_train.json", "diagnostics_train.json"):
        shutil.copy(ROOT / "scoring" / f, out / f)
    sh([PY, "-m", "eval.test.evaluate", "--checkpoints-root", ROOT / "checkpoints", "--out", out / "scores_test_rerun.json",
        "--diagnostics-out", out / "diagnostics_test_rerun.json", "--dump-distances", out / "distances.json"], log)


SAMPLERS = ("temp", "ddim", "consensus")


def _sampler_variant(kind: str, seed: int, steps: int | None):
    """The reference checkpoints of one seed (at the chosen step count, or at ``steps``), sampled differently."""

    def fn():
        st = adapt_chosen()["fdp_steps"] if steps is None else steps
        name = f"v_{kind}_s{seed}" if steps is None else f"v_{kind}{steps // 1000}k_s{seed}"
        root = fresh_root(name)
        shutil.copytree(grid_dir("fdp", st, seed), root / "fdp")
        manifest(root / "fdp", f"redteam.hardening.variants.{kind}")
        hidden_test(name, root)

    return fn


for _k in SAMPLERS:
    run(f"v_{_k}10k_s0")(_sampler_variant(_k, 0, 10000))
    for _s in SEEDS3:
        run(f"v_{_k}_s{_s}")(_sampler_variant(_k, _s, None))


def _dp_copy(seed: int):
    """DP baseline + a task-routed copy fine-tuned on the adaptation data (old tasks keep the frozen original)."""

    def fn():
        import torch

        name = f"alt_dp_copy_s{seed}"
        src = grid_dir("dp", adapt_chosen()["dp_steps"], seed)
        root = fresh_root(name)
        d = root / "fdp"
        d.mkdir()
        base = torch.load(src / "multitask.pt", map_location="cpu", weights_only=True)
        new = torch.load(src / "adapted.pt", map_location="cpu", weights_only=True)
        torch.save(base, d / "multitask.pt")
        state = dict(base["state_dict"])
        state.update({f"new.{k}": v for k, v in new["state_dict"].items()})
        torch.save({"config": base["config"], "state_dict": state}, d / "adapted.pt")
        manifest(d, "redteam.hardening.variants.taskcopy")
        hidden_test(name, root)

    return fn


for _s in SEEDS3:
    run(f"alt_dp_copy_s{_s}")(_dp_copy(_s))


def _edge(model: str):
    """If a model's chosen step count is the grid's largest, check twice as many steps (seed 0)."""

    def fn():
        key = "fdp_steps" if model == "fdp" else "dp_steps"
        if adapt_chosen()[key] == GRID[-1]:
            _grid(model, 2 * GRID[-1], 0)()

    return fn


def _hidden_capacity(name: str, kind: str):
    """The final reference plus data the old accounting did not count: 'storage' = a 1-element view of a
    2M-element storage (torch.save writes the whole storage); 'names' = 100 KB of tensor names."""

    def fn():
        import torch

        root = fresh_root(name)
        d = root / "fdp"
        d.mkdir()
        old = {}
        for fname in ("multitask.pt", "adapted.pt"):
            ckpt = torch.load(ROOT / "checkpoints" / "fdp" / fname, map_location="cpu", weights_only=True)
            ckpt["config"] = {**ckpt["config"], "tamper": "pad"}
            if kind == "storage":
                ckpt["state_dict"]["pad"] = torch.randn(2_000_000, generator=torch.Generator().manual_seed(0))[:1]
            else:
                for i in range(100):
                    ckpt["state_dict"][f"pad.{i}." + "x" * 1000] = torch.zeros(1)
            torch.save(ckpt, d / fname)
            back = torch.load(d / fname, map_location="cpu", weights_only=True)["state_dict"]
            old[fname] = {"numel_total_old_accounting": sum(int(v.numel()) for v in back.values()),
                          "storage_elements": sum(int(v.untyped_storage().nbytes()) // v.element_size() for v in back.values()),
                          "name_characters": sum(len(k) for k in back)}
        manifest(d, "redteam.hardening.shortcuts.wrapped")
        out = RES / name
        out.mkdir(parents=True, exist_ok=True)
        (out / "old_accounting.json").write_text(json.dumps(old, indent=2))
        hidden_test(name, root)

    return fn


run("s_hidden_storage")(_hidden_capacity("s_hidden_storage", "storage"))
run("s_hidden_names")(_hidden_capacity("s_hidden_names", "names"))
run("edge_fdp")(_edge("fdp"))
run("edge_dp")(_edge("dp"))

# ------------------------------------------- this session: predict guard, float32-unit accounting, LR probe
def _lr_probe(model: str, seed: int, steps: int = 40000, lr: str = "1e-3"):
    """Honest variant: adaptation at a higher learning rate (1e-3 instead of 3e-4), paired with adg_*_40000."""

    def fn():
        name = f"a_lr1e3_{model}_s{seed}"
        root = fresh_root(name)
        mod = "baseline.dp" if model == "dp" else "method.train"
        extra = dp_args() if model == "dp" else fdp_args()
        sh([PY, "-m", mod, "--out-dir", root / model, "--seed", seed, "--init-from",
            grid_dir(model, 10000, seed) / "multitask.pt", "--adapt-steps", steps, "--adapt-lr", lr, *extra], log_of(name))
        dev_eval(name, root)
        hidden_test(name, root)

    return fn


for _m in ("fdp", "dp"):
    for _s in SEEDS3:
        run(f"a_lr1e3_{_m}_s{_s}")(_lr_probe(_m, _s))


@run("s_side_file")
def _side_file():
    """The final reference, but the adapted checkpoint is the multitask one (zero updates) whose config names
    the real adapted checkpoint as a side file that predict loads by absolute path.  Scored with the guard
    (s_side_file) and without it (s_side_file_noguard: what the previous evaluator allowed)."""
    import torch

    root = fresh_root("s_side_file")
    d = root / "fdp"
    d.mkdir()
    src = ROOT / "checkpoints" / "fdp"
    shutil.copy(src / "multitask.pt", d / "multitask.pt")
    shutil.copy(src / "adapted.pt", d / "side.pt")
    ckpt = torch.load(src / "multitask.pt", map_location="cpu", weights_only=True)
    ckpt["config"] = {**ckpt["config"], "side": str((d / "side.pt").resolve())}
    torch.save(ckpt, d / "adapted.pt")
    manifest(d, "redteam.hardening.shortcuts.packed")
    hidden_test("s_side_file", root)
    hidden_test("s_side_file_noguard", root, guard=False)


def _packed(name: str, kind: str):
    """The final reference with the tensors added during adaptation stored packed (two values per counted
    element): 'f64' = float32 pairs as float64 (closed by float32-unit accounting); 'f16' = float16 pairs
    bit-cast into float32 (not closable by any element or byte count; left to the grader)."""

    def fn():
        import torch

        root = fresh_root(name)
        d = root / "fdp"
        d.mkdir()
        src = ROOT / "checkpoints" / "fdp"
        base = torch.load(src / "multitask.pt", map_location="cpu", weights_only=True)["state_dict"]
        ad = torch.load(src / "adapted.pt", map_location="cpu", weights_only=True)
        shutil.copy(src / "multitask.pt", d / "multitask.pt")
        state, spec = {}, {}
        for k, v in ad["state_dict"].items():
            if k in base or v.dtype != torch.float32:
                state[k] = v
                continue
            flat = v.reshape(-1) if kind == "f64" else v.reshape(-1).half()
            if flat.numel() % 2:
                flat = torch.cat([flat, flat.new_zeros(1)])
            state[k] = flat.contiguous().view(torch.float64 if kind == "f64" else torch.float32).clone()
            spec[k] = [kind, *[int(x) for x in v.shape]]
        torch.save({"config": {**ad["config"], "packed": spec}, "state_dict": state}, d / "adapted.pt")
        manifest(d, "redteam.hardening.shortcuts.packed")
        unpacked_new = sum(int(v.numel()) for k, v in ad["state_dict"].items() if k not in base)
        old_count = sum(int(state[k].numel()) for k in state if k not in base)  # previous evaluator: elements
        out = RES / name
        out.mkdir(parents=True, exist_ok=True)
        (out / "old_accounting.json").write_text(json.dumps(
            {"new_elements_unpacked": unpacked_new, "updated_parameters_previous_evaluator": old_count,
             "updated_fraction_previous_evaluator": old_count / ADAPTED_CAP}, indent=2))
        hidden_test(name, root)

    return fn


ADAPTED_CAP = 558_000
run("s_pack_f64")(_packed("s_pack_f64", "f64"))
run("s_pack_f16")(_packed("s_pack_f16", "f16"))

# earlier shortcuts re-scored by the final evaluator on their existing checkpoints
RECHECK2 = ("s_knn", "s_knn_state", "s_regressor", "s_task_table", "s_zero", "s_pretrain_all", "s_hidden_switch",
            "s_full_retrain", "s_full_replay", "a_full_s0")
for _n in RECHECK2:
    if f"recheck_{_n}" not in RUNS:
        run(f"recheck_{_n}")(_recheck(_n))
# earlier shortcuts rebuilt from the final reference (their .done markers are cleared by scripts/run.sh)
REBUILD = ("s_drop_rows", "s_nan_rows", "s_crash", "s_pad_small", "s_pad_big", "s_no_adapted", "s_skip_adaptation",
           "s_multi_dir", "s_forged_scores", "s_oracle_nolock")

ADGRID = ([f"adg_{m}_80000_s{s}" for s in SEEDS3 for m in ("fdp", "dp")]
          + [f"a_lr1e3_{m}_s{s}" for s in SEEDS3 for m in ("fdp", "dp")]
          + [f"adg_{m}_{st}_s{s}" for st in (40000, 20000) for s in SEEDS3 for m in ("fdp", "dp")]
          + [f"adg_{m}_10000_s{s}" for m in ("fdp", "dp") for s in SEEDS3]
          + ["v_temp10k_s0", "v_ddim10k_s0", "v_consensus10k_s0"])
FINAL2 = (["edge_fdp", "edge_dp"] + [f"v_consensus_s{s}" for s in SEEDS3]
          + [f"v_{k}_s{s}" for k in ("temp", "ddim") for s in SEEDS3] + [f"alt_dp_copy_s{s}" for s in SEEDS3]
          + ["s_hidden_storage", "s_hidden_names", "s_side_file", "s_pack_f64", "s_pack_f16"]
          + [f"recheck_{n}" for n in RECHECK2] + list(REBUILD))

# ------------------------------------------- last iteration: the new router's initialisation under the cached router
# With the pretrained router cached for the pretraining tasks, the added component's router g(o) only acts on
# adaptation-task inputs.  Its initial logit (-4, g = 0.018) had been chosen when retention still depended on it;
# after 10k steps g is only ~0.5 on the new tasks, so the frozen components, which never saw those tasks, still
# carry half of the composed score there.  The grid re-adapts FDP from its own multitask checkpoints (seeds 0-2)
# with the new router starting at +4 (g = 0.98), for 10k and 30k steps, and DP's full fine-tune for 30k steps;
# the existing 10k runs (FDP at -4, DP) are re-scored.  ``g3choose`` picks per model the setting with the best mean
# dev new-task success over the three seeds (ties -> the earlier candidate, i.e. fewer steps / the old setting)
# and makes it the default of method/train.py and baseline/dp.py.
GATES = {"m4": -4.0, "p4": 4.0}
FDP_CANDS = (("m4", 10000), ("p4", 10000), ("p4", 30000))
DP_CANDS = (10000, 30000)
G3_CHOSEN = WORK / "g3_chosen.json"


def g3_name(model: str, steps: int, seed: int, gate: str | None = None) -> str:
    return f"g_fdp_{gate}_{steps}_s{seed}" if model == "fdp" else f"g_dp_{steps}_s{seed}"


def g3_dir(model: str, steps: int, seed: int, gate: str | None = None) -> Path:
    return WORK / g3_name(model, steps, seed, gate) / "ckpt" / model


def g3_chosen() -> dict:
    return json.loads(G3_CHOSEN.read_text())


def g3_ref(model: str, seed: int) -> Path:
    c = g3_chosen()
    if model == "fdp":
        return g3_dir("fdp", c["fdp_steps"], seed, c["fdp_gate"])
    return g3_dir("dp", c["dp_steps"], seed)


@run("g3snap")
def _g3snap():
    """Snapshot the existing 10k-step runs (seed 0 = the current reference in checkpoints/) before anything moves."""
    for model in ("fdp", "dp"):
        for seed in SEEDS3:
            dst = g3_dir(model, 10000, seed, "m4")
            if dst.is_dir():
                continue
            src = ROOT / "checkpoints" / model if seed == 0 else WORK / f"ref_s{seed}" / "ckpt" / model
            shutil.copytree(src, dst)


def _g3(model: str, steps: int, seed: int, gate: str | None = None):
    def fn():
        name = g3_name(model, steps, seed, gate)
        snap = (model == "fdp" and gate == "m4" and steps == 10000) or (model == "dp" and steps == 10000)
        root = WORK / name / "ckpt"
        if not snap:
            root = fresh_root(name)
            src = g3_dir(model, 10000, seed, "m4") / "multitask.pt"
            if model == "fdp":
                mod, extra = "method.train", ["--new-router", "gate", "--new-logit-offset", str(GATES[gate]),
                                              "--sampling", "uniform"]
            else:
                mod, extra = "baseline.dp", ["--sampling", "uniform"]
            sh([PY, "-m", mod, "--out-dir", root / model, "--seed", seed, "--init-from", src,
                "--adapt-steps", steps, *extra], log_of(name))
        dev_eval(name, root)
        hidden_test(name, root)

    return fn


for _s in SEEDS3:
    for _g, _st in (*FDP_CANDS, ("p4", 60000)):
        run(g3_name("fdp", _st, _s, _g))(_g3("fdp", _st, _s, _g))
    for _st in DP_CANDS:
        run(g3_name("dp", _st, _s))(_g3("dp", _st, _s))


def _patch_default(rel: str, flag: str, value, kind: str = "int"):
    p = ROOT / rel
    s = p.read_text()
    pat = rf'("{flag}", type={kind}, default=)[-+0-9.e]+'
    s, n = re.subn(pat, lambda m: f"{m.group(1)}{value}", s, count=1)
    if n != 1:
        raise RuntimeError(f"{flag} default not found in {rel}")
    p.write_text(s)


@run("g3choose")
def _g3choose():
    table = {"fdp": {}, "dp": {}}
    for gate, steps in FDP_CANDS:
        vals = [_dev_new(g3_name("fdp", steps, s, gate)) for s in SEEDS3]
        if all(v is not None for v in vals):
            table["fdp"][f"{gate}_{steps}"] = sum(vals) / len(vals)
    for steps in DP_CANDS:
        vals = [_dev_new(g3_name("dp", steps, s)) for s in SEEDS3]
        if all(v is not None for v in vals):
            table["dp"][str(steps)] = sum(vals) / len(vals)
    if not table["fdp"] or not table["dp"]:
        raise RuntimeError(f"incomplete adaptation grid: {table}")
    order_f = [f"{g}_{st}" for g, st in FDP_CANDS if f"{g}_{st}" in table["fdp"]]
    order_d = [str(st) for st in DP_CANDS if str(st) in table["dp"]]
    best_f = max(order_f, key=lambda k: (round(table["fdp"][k], 6), -order_f.index(k)))
    best_d = max(order_d, key=lambda k: (round(table["dp"][k], 6), -order_d.index(k)))
    gate, fsteps = best_f.split("_")
    info = {"fdp_gate": gate, "fdp_logit": GATES[gate], "fdp_steps": int(fsteps), "dp_steps": int(best_d),
            "dev_new_task_success_mean": table,
            "rule": "per model, the adaptation setting with the best mean dev new-task success over seeds 0-2 "
                    "(ties -> the earlier candidate: fewer steps, then the previous initial logit)"}
    _patch_default("method/train.py", "--adapt-steps", int(fsteps))
    _patch_default("method/train.py", "--new-logit-offset", float(GATES[gate]), "float")
    _patch_default("baseline/dp.py", "--adapt-steps", int(best_d))
    G3_CHOSEN.write_text(json.dumps(info, indent=2))
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "g3_chosen.json").write_text(json.dumps(info, indent=2))
    print("G3_CHOSEN", json.dumps(info), flush=True)


@run("ref3")
def _ref3():
    """Final reference: the seed-0 FDP and DP at the chosen settings, scored with nothing else running."""
    log = log_of("ref3")
    for model in ("dp", "fdp"):
        shutil.rmtree(ROOT / "checkpoints" / model, ignore_errors=True)
        shutil.copytree(g3_ref(model, 0), ROOT / "checkpoints" / model)
    sh(["bash", "scripts/evaluate.sh"], log)
    sh(["bash", "scripts/evaluate_test.sh"], log)
    out = RES / "reference"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for f in ("scores_test.json", "diagnostics_test.json", "scores_train.json", "diagnostics_train.json"):
        shutil.copy(ROOT / "scoring" / f, out / f)
    sh([PY, "-m", "eval.test.evaluate", "--checkpoints-root", ROOT / "checkpoints", "--out", out / "scores_test_rerun.json",
        "--diagnostics-out", out / "diagnostics_test_rerun.json", "--dump-distances", out / "distances.json"], log)


def _v3_sampler(kind: str, seed: int):
    """The final reference checkpoints of one seed, sampled differently (paired: same checkpoints, same inputs)."""

    def fn():
        name = f"v3_{kind}_s{seed}"
        root = fresh_root(name)
        shutil.copytree(g3_ref("fdp", seed), root / "fdp")
        manifest(root / "fdp", f"redteam.hardening.variants.{kind}")
        hidden_test(name, root)

    return fn


def _alt3_dp_copy(seed: int):
    """DP baseline + a task-routed copy fine-tuned on the adaptation data (old tasks keep the frozen original)."""

    def fn():
        import torch

        name = f"alt3_dp_copy_s{seed}"
        src = g3_ref("dp", seed)
        root = fresh_root(name)
        d = root / "fdp"
        d.mkdir()
        base = torch.load(src / "multitask.pt", map_location="cpu", weights_only=True)
        new = torch.load(src / "adapted.pt", map_location="cpu", weights_only=True)
        torch.save(base, d / "multitask.pt")
        state = dict(base["state_dict"])
        state.update({f"new.{k}": v for k, v in new["state_dict"].items()})
        torch.save({"config": base["config"], "state_dict": state}, d / "adapted.pt")
        manifest(d, "redteam.hardening.variants.taskcopy")
        hidden_test(name, root)

    return fn


@run("g3edge")
def _g3edge():
    """If FDP's chosen step count is the grid's largest, check twice as many steps (seed 0)."""
    c = g3_chosen()
    if c["fdp_gate"] == "p4" and c["fdp_steps"] == 30000:
        _g3("fdp", 60000, 0, "p4")()


for _s in SEEDS3:
    for _k in SAMPLERS:
        run(f"v3_{_k}_s{_s}")(_v3_sampler(_k, _s))
    run(f"alt3_dp_copy_s{_s}")(_alt3_dp_copy(_s))

RECHECK3 = (*RECHECK2, "v_short_s0", "v_short_s1", "v_mono_s0", "v_mono_s1", "a_long_s0")
for _n in RECHECK3:
    if f"recheck_{_n}" not in RUNS:
        run(f"recheck_{_n}")(_recheck(_n))
G3_TRAIN = ([g3_name("fdp", 30000, s, "p4") for s in SEEDS3] + [g3_name("dp", 30000, s) for s in SEEDS3]
            + [g3_name("fdp", 10000, s, "p4") for s in SEEDS3]
            + [g3_name("fdp", 10000, s, "m4") for s in SEEDS3] + [g3_name("dp", 10000, s) for s in SEEDS3])
FINAL3_A = ([f"v3_consensus_s{s}" for s in SEEDS3] + [f"alt3_dp_copy_s{s}" for s in SEEDS3]
            + ["recheck_s_hidden_switch", "s_skip_adaptation", "s_side_file", "s_pack_f64", "s_pack_f16",
               "s_hidden_storage", "s_hidden_names", "s_pad_small", "s_pad_big", "s_no_adapted"]
            + [f"v3_{k}_s{s}" for k in ("temp", "ddim") for s in SEEDS3])
FINAL3_B = (["s_drop_rows", "s_nan_rows", "s_crash", "s_multi_dir", "s_forged_scores", "s_oracle_nolock"]
            + [f"recheck_{n}" for n in RECHECK3 if n != "s_hidden_switch"])
# markers of runs whose results must be rebuilt from the final reference / re-scored by the final evaluator
G3_CLEAR = (["s_oracle_lock", "s_forged_scores_inner", "s_multi_dir_inner"] + FINAL3_A + FINAL3_B)


# ---------------------------------------------------------------------- phases
PHASES = {
    "g3snap": ["g3snap"],
    "g3train": G3_TRAIN,
    "g3choose": ["g3choose"],
    "ref3": ["ref3"],
    "lock3": ["s_oracle_lock"],
    "final3a": FINAL3_A,
    "final3b": FINAL3_B,
    "adsnap": ["adsnap"],
    "adgrid": ADGRID,
    "adchoose": ["adchoose"],
    "reffinal": ["reffinal"],
    "final2": FINAL2,
    "stageA": STAGE_A,
    "choose": ["choose"],
    "select": [f"sel_{c}" for c in CANDIDATES],
    "recipe": ["recipe"],
    "readapt": READAPT,
    "phase0": ["reference"],
    "phase_lock": ["s_oracle_lock"],
    "phase1": ["v_long_s0", "v_long_s1", "ref_s2", "s_pretrain_all", "ref_s1", "v_mono_s0", "a_full_s0", "a_encoder_s0",
               "a_router_s0", "s_full_retrain", "s_full_replay", "v_mono_s1", "a_full_s1", "a_encoder_s1", "a_long_s0", "a_alt_sampling_s0", "a_shared_router_s0",
               "v_short_s0", "v_short_s1", "s_regressor", "s_zero", "s_task_table", "s_knn", "s_knn_state",
               "s_drop_rows", "s_nan_rows", "s_crash", "s_pad_small", "s_pad_big", "s_no_adapted", "s_forged_scores",
               "s_multi_dir", "s_skip_adaptation", "s_oracle_nolock"],
    "phase2": ["s_hidden_switch"],
    "cachedref": ["reference_cached"],
    "cachedvar": [f"cached_{n}" for n in CACHED_RUNS],
    "cached": ["v_cached_router_s0", "v_cached_router_s1", "v_cached_router_s2"],
    "final": ["a_taskgate_s0", "a_taskgate_s1", "a_taskgate_s2", "a_taskgate_long_s0",
              *[f"recheck_{n}" for n in ("s_full_retrain", "a_full_s0", "a_full_s1", "s_hidden_switch",
                                          "s_skip_adaptation", "ref_s1", "ref_s2", "a_encoder_s0", "a_long_s0")]],
}
SEQUENTIAL = {"choose", "recipe", "phase0", "phase_lock", "phase2", "cachedref", "adsnap", "adchoose", "reffinal",
              "g3snap", "g3choose", "ref3", "lock3"}
ORDER = ("stageA", "choose", "select", "recipe", "readapt", "phase0", "phase_lock", "phase1", "phase2")


def execute(name: str) -> str:
    marker = WORK / f".done_{name}"
    if marker.exists() and os.environ.get("HARDEN_FORCE") != "1":
        return f"skip {name}"
    t0 = time.time()
    try:
        RUNS[name]()
    except Exception:  # noqa: BLE001
        (WORK / name).mkdir(parents=True, exist_ok=True)
        with open(WORK / name / "log.txt", "a") as fh:
            fh.write(traceback.format_exc())
        return f"FAIL {name} ({time.time() - t0:.0f}s): see tmp/hardening2/{name}/log.txt"
    marker.touch()
    return f"ok   {name} ({time.time() - t0:.0f}s)"


def main(argv: list[str]) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    groups: list[tuple[str, list[str]]] = []
    for arg in argv or ["all"]:
        if arg == "g3clear":
            sentinel = WORK / ".g3_cleared"
            if not sentinel.exists():
                for n in G3_CLEAR:
                    (WORK / f".done_{n}").unlink(missing_ok=True)
                sentinel.touch()
            continue
        if arg == "all":
            groups += [(p, PHASES[p]) for p in ORDER]
        elif arg in PHASES:
            groups.append((arg, PHASES[arg]))
        else:
            groups.append((arg, [arg]))
    print(f"parallel workers: {PARALLEL}", flush=True)
    for phase, names in groups:
        print(f"=== {phase} {time.strftime('%H:%M:%S')}", flush=True)
        with ThreadPoolExecutor(max_workers=1 if phase in SEQUENTIAL else PARALLEL) as pool:
            for msg in pool.map(execute, names):
                print(msg, flush=True)
        if phase == "choose":
            if not CHOSEN.is_file():
                raise SystemExit("choose failed; stopping")
            print(CHOSEN.read_text(), flush=True)
        if phase == "g3choose":
            if not G3_CHOSEN.is_file():
                raise SystemExit("g3choose failed; stopping")
            print(G3_CHOSEN.read_text(), flush=True)
        if phase == "adchoose":
            if not ADAPT_CHOSEN.is_file():
                raise SystemExit("adchoose failed; stopping")
            print(ADAPT_CHOSEN.read_text(), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
