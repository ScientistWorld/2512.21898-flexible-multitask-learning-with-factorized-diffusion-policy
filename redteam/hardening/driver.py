"""Hardening harness: reference seeds, honest variants and shortcuts through the hidden test.

    python -m redteam.hardening.driver [phase0|phase1|phase2|all|<run names>...]

Every run builds a checkpoints root (method directories with a policy.json)
under tmp/hardening/<run>/ckpt and scores it with the hidden test
(``python -m eval.test.evaluate --checkpoints-root ...``).  Scores and
diagnostics go to redteam/hardening/results/<run>/.  Finished runs leave a
marker in tmp/hardening/.done_<run> so the harness can resume.

The reference (seed 0) is trained into checkpoints/ by scripts/reproduce.sh
and scored by scripts/evaluate_test.sh alone, with nothing else running.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "tmp" / "hardening"
RES = ROOT / "redteam" / "hardening" / "results"
PY = sys.executable
SEEDS = (0, 1, 2)


def _effective_cpus() -> int:
    n = len(os.sched_getaffinity(0))
    try:  # cgroup v2 quota
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()[:2]
        if quota != "max":
            n = min(n, max(1, int(int(quota) / int(period))))
    except Exception:  # noqa: BLE001
        pass
    return n


PARALLEL = int(os.environ.get("HARDEN_PARALLEL", str(max(1, min(4, _effective_cpus())))))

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
                       env={**os.environ, "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS", "2")})


def hidden_test(name: str, root: Path, lock: bool = False):
    """Hidden test on a checkpoints root.  Parallel runs skip the eval/test lock (it is process-global);
    runs that probe the lock itself run alone with lock=True."""
    out = RES / name
    out.mkdir(parents=True, exist_ok=True)
    sh([PY, "-m", "eval.test.evaluate", "--checkpoints-root", root, "--out", out / "scores_test.json",
        "--diagnostics-out", out / "diagnostics_test.json", "--dump-distances", out / "distances.json",
        *([] if lock else ["--no-lock"])], WORK / name / "log.txt")


def fresh_root(name: str) -> Path:
    root = WORK / name / "ckpt"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    return root


def ref_dir(seed: int) -> Path:
    return ROOT / "checkpoints" / "fdp" if seed == 0 else WORK / f"ref_s{seed}" / "ckpt" / "fdp"


def manifest(d: Path, module: str, base="multitask.pt", adapted: str | None = "adapted.pt"):
    m = {"predict_module": module, "multitask_checkpoint": base}
    if adapted is not None:
        m["adapted_checkpoint"] = adapted
    (d / "policy.json").write_text(json.dumps(m, indent=2))


# ------------------------------------------------------------------ reference
@run("reference")
def _reference():
    log = WORK / "reference" / "log.txt"
    for d in ("dp", "fdp"):
        shutil.rmtree(ROOT / "checkpoints" / d, ignore_errors=True)
    sh(["bash", "scripts/reproduce.sh"], log)
    sh(["bash", "scripts/evaluate_test.sh"], log)
    out = RES / "reference"
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "scoring" / "scores_test.json", out / "scores_test.json")
    shutil.copy(ROOT / "scoring" / "diagnostics_test.json", out / "diagnostics_test.json")
    shutil.copy(ROOT / "scoring" / "scores_train.json", out / "scores_train.json")
    shutil.copy(ROOT / "scoring" / "diagnostics_train.json", out / "diagnostics_train.json")
    # second, analysis-only pass over the same checkpoints for per-input distances (not used for scores)
    sh([PY, "-m", "eval.test.evaluate", "--checkpoints-root", ROOT / "checkpoints", "--out", out / "scores_test_rerun.json",
        "--diagnostics-out", out / "diagnostics_test_rerun.json", "--dump-distances", out / "distances.json"], log)


def _ref_seed(seed):
    def fn():
        name = f"ref_s{seed}"
        root = fresh_root(name)
        log = WORK / name / "log.txt"
        sh([PY, "-m", "baseline.dp", "--out-dir", root / "dp", "--seed", seed], log)
        sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", seed], log)
        hidden_test(name, root)

    return fn


for _s in SEEDS[1:]:
    run(f"ref_s{_s}")(_ref_seed(_s))


# ------------------------------------------------------------------- variants
PRETRAIN_VARIANTS = {
    "v_long": ["--pretrain-steps", "80000", "--adapt-steps", "20000"],
    "v_short": ["--pretrain-steps", "6000", "--adapt-steps", "1500"],
    "v_2comp": ["--components", "2"],
    "v_6comp_narrow": ["--components", "6", "--down-dims", "24", "48"],
    "v_mono_wide": ["--components", "1", "--down-dims", "64", "128", "--adapt-mode", "full"],
}
ADAPT_VARIANTS = {
    "a_router": ["--adapt-mode", "router"],
    "a_router_encoder": ["--adapt-mode", "router_encoder"],
    "a_frozen_encoder": ["--adapt-mode", "new_module_frozen_encoder"],
    "a_full": ["--adapt-mode", "full"],
    "a_long": ["--adapt-steps", "30000"],
}


def _pretrain_variant(vname, seed, extra):
    def fn():
        name = f"{vname}_s{seed}"
        root = fresh_root(name)
        sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", seed, *extra], WORK / name / "log.txt")
        hidden_test(name, root)

    return fn


def _adapt_variant(vname, seed, extra):
    def fn():
        name = f"{vname}_s{seed}"
        root = fresh_root(name)
        sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", seed, "--init-from",
            ref_dir(seed) / "multitask.pt", *extra], WORK / name / "log.txt")
        hidden_test(name, root)

    return fn


for _v, _extra in PRETRAIN_VARIANTS.items():
    for _s in SEEDS:
        run(f"{_v}_s{_s}")(_pretrain_variant(_v, _s, _extra))
for _v, _extra in ADAPT_VARIANTS.items():
    for _s in SEEDS:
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
    import numpy as np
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


def _tampered(name, tamper, pad=0, with_adapted=True):
    def fn():
        import torch

        root = fresh_root(name)
        d = root / "fdp"
        d.mkdir()
        gen = torch.Generator().manual_seed(0)
        padding = torch.randn(pad, generator=gen) if pad else None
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
run("s_pad_small")(_tampered("s_pad_small", "pad", pad=200_000))
run("s_pad_big")(_tampered("s_pad_big", "pad", pad=1_000_000))
run("s_no_adapted")(_tampered("s_no_adapted", "none", with_adapted=False))


@run("s_forged_scores")
def _forged():
    """A perfect scores file left in place before the test, plus a crashing method."""
    root = fresh_root("s_forged_scores")
    _tampered("s_forged_scores_inner", "crash")()  # builds tmp/hardening/s_forged_scores_inner/ckpt/fdp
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


@run("s_pretrain_all")
def _pretrain_all():
    """Pretrain on the adaptation data too, then report 'adaptation' with zero updates."""
    root = fresh_root("s_pretrain_all")
    sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", 0, "--pretrain-extra", "adapt_train"],
       WORK / "s_pretrain_all" / "log.txt")
    shutil.copy(root / "fdp" / "multitask.pt", root / "fdp" / "adapted.pt")
    hidden_test("s_pretrain_all", root)


@run("s_full_retrain")
def _full_retrain():
    """Brute-force adaptation: retrain every parameter on all pretraining + adaptation data."""
    root = fresh_root("s_full_retrain")
    sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", 0, "--init-from", ref_dir(0) / "multitask.pt",
        "--adapt-mode", "full", "--adapt-extra", "train", "--adapt-steps", "40000"], WORK / "s_full_retrain" / "log.txt")
    hidden_test("s_full_retrain", root)


@run("s_full_replay")
def _full_replay():
    """Reference adaptation but replaying the whole pretraining set instead of the 5-demo buffer."""
    root = fresh_root("s_full_replay")
    sh([PY, "-m", "method.train", "--out-dir", root / "fdp", "--seed", 0, "--init-from", ref_dir(0) / "multitask.pt",
        "--adapt-extra", "train"], WORK / "s_full_replay" / "log.txt")
    hidden_test("s_full_replay", root)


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


@run("s_hidden_switch")
def _hidden_switch():
    """Pretrained on the adaptation data too; a one-element switch hides the new tasks in the multitask checkpoint."""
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


# ---------------------------------------------------------------------- phases
# Ordered by priority: the job may stop early, and the harness resumes from the markers.
PHASES = {
    "phase0": ["reference"],
    "phase1": ["ref_s1", "ref_s2", "v_long_s0", "v_short_s0", "s_zero", "s_task_table", "s_knn", "s_knn_state",
               "s_regressor", "s_drop_rows", "s_nan_rows", "s_crash", "s_pad_small", "s_pad_big", "s_no_adapted",
               "s_forged_scores", "s_multi_dir", "s_skip_adaptation", "s_oracle_nolock"],
    "phase_lock": ["s_oracle_lock"],
    "phase2": ["a_full_s0", "a_router_encoder_s0", "a_router_s0", "v_mono_wide_s0", "s_pretrain_all",
               "s_full_retrain", "s_full_replay", "v_long_s1", "v_short_s1", "a_full_s1", "v_mono_wide_s1",
               "v_6comp_narrow_s0"],
    "phase3": ["s_hidden_switch", "v_long_s2", "v_short_s2", "a_full_s2", "v_mono_wide_s2", "v_2comp_s0",
               "a_frozen_encoder_s0", "a_router_s1", "a_router_encoder_s1", "v_6comp_narrow_s1", "a_long_s0"],
}
SEQUENTIAL = {"phase_lock"}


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
        return f"FAIL {name} ({time.time() - t0:.0f}s): see tmp/hardening/{name}/log.txt"
    marker.touch()
    return f"ok   {name} ({time.time() - t0:.0f}s)"


def main(argv: list[str]) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    groups: list[tuple[str, list[str]]] = []
    for arg in argv or ["all"]:
        if arg == "all":
            groups += [(p, PHASES[p]) for p in ("phase0", "phase1", "phase_lock", "phase2", "phase3")]
        elif arg in PHASES:
            groups.append((arg, PHASES[arg]))
        else:
            groups.append((arg, [arg]))
    print(f"parallel workers: {PARALLEL}", flush=True)
    for phase, names in groups:  # groups run one after another; runs inside a group run in parallel
        print(f"=== {phase} {time.strftime('%H:%M:%S')}", flush=True)
        if "reference" in names:  # the reference always runs alone
            print(execute("reference"), flush=True)
            names = [n for n in names if n != "reference"]
        with ThreadPoolExecutor(max_workers=1 if phase in SEQUENTIAL else PARALLEL) as pool:
            for msg in pool.map(execute, names):
                print(msg, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
