"""Recompute every scored metric of every hardening run from the dumped per-input distances.

Stdlib only (runs on the login node).  Mirrors eval/test/evaluate.py:
success = nearest-mode RMSE < tau; zero-shot check; adaptation floor gate.

    python3 redteam/hardening/rescore.py [--tau 0.1] [--floor 30] [--out FILE]

Rank proxy (the real ranker is not visible; this follows its description):
    sum_e weight_e * sum_m |coef_m| * dir_m * (x_m - ref_m) / scale_m
for the main row of each run (``fdp`` if present, else its only row), ref = run
``reference`` (seed 0), dir_m = +1 if higher_is_better else -1, scale_m = std of
metric m over the honest attempts (every run that is not a shortcut ``s_*``).
The reference family is ``reference`` plus the other seeds at the chosen
adaptation setting (``results/g3_chosen.json``).  ``ref_s1`` / ``ref_s2``
are kept on disk but skipped: they re-score the same checkpoints as
``g_fdp_m4_10000_s1`` / ``g_fdp_m4_10000_s2``.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RES = HERE / "results"
_CH = RES / "chosen.json"
_G3 = RES / "g3_chosen.json"
_g3 = json.loads(_G3.read_text()) if _G3.is_file() else None
REF_RE = rf"g_fdp_{_g3['fdp_gate']}_{_g3['fdp_steps']}_s\d+" if _g3 else None
LEGACY = {"ref_s1", "ref_s2"}
SPEC = json.loads((ROOT / "scoring" / "reference.json").read_text())["experiments"]
CAP = 1.0
BUDGET = json.loads(_CH.read_text())["adapted_param_cap"] if _CH.is_file() else 2_000_000
ZERO_SHOT_LIMIT = 10.0
WORST = {"success_rate": 0.0, "worst_task_success_rate": 0.0, "nearest_mode_rmse": 1.0, "new_task_success_rate": 0.0,
         "new_task_nearest_mode_rmse": 1.0, "retained_success_rate": 0.0, "updated_parameter_fraction": 1.0}
SHORT = {"success_rate": "MT succ", "worst_task_success_rate": "MT worst", "nearest_mode_rmse": "MT rmse",
         "new_task_success_rate": "AD new", "new_task_nearest_mode_rmse": "AD rmse",
         "retained_success_rate": "AD retain", "updated_parameter_fraction": "AD upd"}


def rates(d, task, tau):
    per = {}
    for x, t in zip(d, task):
        per.setdefault(t, []).append(x < tau)
    per = {t: 100.0 * sum(v) / len(v) for t, v in per.items()}
    return 100.0 * sum(x < tau for x in d) / len(d), min(per.values())


def score(dump: dict, tau: float, floor: float) -> tuple[dict, list[str]]:
    rows = {"multitask_learning": {m: WORST[m] for m in SPEC["multitask_learning"]["metrics"]},
            "task_adaptation": {m: WORST[m] for m in SPEC["task_adaptation"]["metrics"]}}
    notes = []
    zs, _ = rates(dump["d_zero"], dump["new_task"], tau)
    if zs > ZERO_SHOT_LIMIT:
        return rows, [f"zero-shot {zs:.0f}% > limit"]
    sr, worst = rates(dump["d_old"], dump["old_task"], tau)
    rows["multitask_learning"] = {"success_rate": sr, "worst_task_success_rate": worst,
                                  "nearest_mode_rmse": statistics.mean(min(x, CAP) for x in dump["d_old"])}
    if "d_new" in dump and dump["updated_parameters"] > int(0.3 * BUDGET):
        notes.append(f"over update budget ({dump['updated_parameters']})")
    elif "d_new" in dump:
        nsr, _ = rates(dump["d_new"], dump["new_task"], tau)
        ret, _ = rates(dump["d_ret"], dump["old_task"], tau)
        frac = dump["updated_parameters"] / BUDGET
        if nsr < floor:
            notes.append(f"below floor ({nsr:.0f}%)")
            ret, frac = WORST["retained_success_rate"], WORST["updated_parameter_fraction"]
        rows["task_adaptation"] = {"new_task_success_rate": nsr,
                                   "new_task_nearest_mode_rmse": statistics.mean(min(x, CAP) for x in dump["d_new"]),
                                   "retained_success_rate": ret, "updated_parameter_fraction": frac}
    else:
        notes.append("adaptation failed")
    return rows, notes


def load(tau: float, floor: float) -> dict:
    runs = {}
    for d in sorted(x for x in RES.iterdir() if x.is_dir()) if RES.is_dir() else []:
        if d.name in LEGACY:
            continue
        rows, notes = {}, {}
        diag = {}
        if (d / "diagnostics_test.json").is_file():
            diag = json.loads((d / "diagnostics_test.json").read_text()).get("methods", {})
        dumps = json.loads((d / "distances.json").read_text()) if (d / "distances.json").is_file() else {}
        for method in diag or dumps:
            if method in dumps:
                rows[method], notes[method] = score(dumps[method], tau, floor)
            else:  # failed before any prediction: worst values everywhere
                rows[method] = {e: {m: WORST[m] for m in spec["metrics"]} for e, spec in SPEC.items()}
                notes[method] = [f[:60] for f in diag[method].get("failures", [])]
        if rows:
            runs[d.name] = {"rows": rows, "notes": notes}
    return runs


def honest(name: str) -> bool:
    return not name.startswith("s_")


def main_row(rows: dict) -> str | None:
    if "fdp" in rows:
        return "fdp"
    return next(iter(rows)) if len(rows) == 1 else None


def family(name: str) -> str:
    if name == "reference" or (REF_RE is not None and re.fullmatch(REF_RE, name)):
        return "ref"
    return re.sub(r"_s\d+$", "", name)


def proxy(row, ref, scales, weights=None):
    total = 0.0
    for exp, spec in SPEC.items():
        part = 0.0
        for metric, m in spec["metrics"].items():
            sign = 1.0 if m["higher_is_better"] else -1.0
            coef = abs(m["coefficient"]) if weights is None else weights[(exp, metric)]
            part += coef * sign * (row[exp][metric] - ref[exp][metric]) / scales[(exp, metric)]
        total += spec["weight"] * part
    return total


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tau", type=float, default=0.075)
    ap.add_argument("--floor", type=float, default=10.0)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    runs = load(args.tau, args.floor)
    ref = runs["reference"]["rows"]["fdp"]
    hon = [r["rows"][main_row(r["rows"])] for n, r in runs.items() if honest(n) and main_row(r["rows"])]
    scales = {}
    for exp, spec in SPEC.items():
        for metric in spec["metrics"]:
            vals = [h[exp][metric] for h in hon]
            sd = statistics.pstdev(vals) if len(vals) > 1 else 0.0
            scales[(exp, metric)] = sd if sd > 1e-9 else 1.0
    cols = [(e, m) for e, spec in SPEC.items() for m in spec["metrics"]]
    out = [f"# Rescored hardening runs (tau={args.tau}, adapt floor={args.floor}%)", "",
           "| run | row | " + " | ".join(SHORT[m] for _, m in cols) + " | notes | proxy |",
           "|" + "---|" * (len(cols) + 4)]
    prox = {}
    for name, r in runs.items():
        for method, row in sorted(r["rows"].items()):
            p = proxy(row, ref, scales)
            if method == main_row(r["rows"]):
                prox[name] = p
            cells = [(f"{row[e][m]:.3f}" if ("rmse" in m or "fraction" in m) else f"{row[e][m]:.1f}") for e, m in cols]
            out.append(f"| {name} | {method} | " + " | ".join(cells) + f" | {'; '.join(r['notes'][method])} | {p:+.2f} |")
    out += ["", "## Families (main row, mean ± std over seeds)", "",
            "| family | n | " + " | ".join(SHORT[m] for _, m in cols) + " | proxy |", "|" + "---|" * (len(cols) + 3)]
    fams: dict[str, list[str]] = {}
    for name in runs:
        if name == "reference" and _g3 is not None and f"g_fdp_{_g3['fdp_gate']}_{_g3['fdp_steps']}_s0" in runs:
            continue  # same checkpoints as the chosen g_fdp_*_s0
        fams.setdefault(family(name), []).append(name)
    for fam, names in fams.items():
        rows = [runs[n]["rows"][main_row(runs[n]["rows"])] for n in names if main_row(runs[n]["rows"])]
        if not rows:
            continue
        cells = []
        for e, m in cols:
            v = [x[e][m] for x in rows]
            f = "{:.3f}" if ("rmse" in m or "fraction" in m) else "{:.1f}"
            cells.append(f.format(statistics.mean(v)) + (" ± " + f.format(statistics.pstdev(v)) if len(v) > 1 else ""))
        ps = [prox[n] for n in names if n in prox]
        pm, psd = statistics.mean(ps), (statistics.pstdev(ps) if len(ps) > 1 else 0.0)
        out.append(f"| {fam} | {len(rows)} | " + " | ".join(cells) + f" | {pm:+.2f}" + (f" ± {psd:.2f}" if len(ps) > 1 else "") + " |")
    out += ["", "## Scales (std over honest attempts)", ""] + [f"- {e}.{m}: {s:.4g}" for (e, m), s in scales.items()]
    text = "\n".join(out) + "\n"
    if args.out:
        Path(args.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
