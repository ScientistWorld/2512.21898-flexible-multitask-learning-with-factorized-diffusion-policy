"""Summarise the hardening runs (stdlib only, so it runs anywhere).

    python3 redteam/hardening/summarize.py [--tau 0.1]

Rank proxy (the real ranker is not visible; this follows its description):
    sum_e weight_e * sum_m |coef_m| * (x_m - ref_m) * dir_m / scale_m
for the row ``fdp`` of each run, where ref is the stored reference (seed 0),
dir_m = +1 if higher_is_better else -1, and scale_m is the std of metric m
over the honest attempts (reference seeds and every v_* / a_* variant seed).
Success-type metrics can be recomputed at any tolerance of the evaluator's
diagnostic grid with --tau.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RES = HERE / "results"
REF = json.loads((ROOT / "scoring" / "reference.json").read_text())["experiments"]
FALLBACK = {"nearest_mode_rmse": 0.01, "new_task_nearest_mode_rmse": 0.01, "updated_parameter_fraction": 0.01}
TAU_METRICS = {
    ("multitask_learning", "success_rate"): "success_rate",
    ("multitask_learning", "worst_task_success_rate"): "worst_task_success_rate",
    ("task_adaptation", "new_task_success_rate"): "new_task_success_rate",
    ("task_adaptation", "retained_success_rate"): "retained_success_rate",
}


def load_runs(tau: str | None) -> dict[str, dict]:
    runs = {}
    for d in sorted(RES.iterdir()):
        f = d / "scores_test.json"
        if not f.is_file():
            continue
        scores = json.loads(f.read_text()).get("experiments", {})
        diag = {}
        if (d / "diagnostics_test.json").is_file():
            diag = json.loads((d / "diagnostics_test.json").read_text()).get("methods", {})
        rows = {}
        for exp, block in scores.items():
            for method, vals in block.get("results", {}).items():
                rows.setdefault(method, {})[exp] = dict(vals)
        if tau is not None:
            for method, exps in rows.items():
                grid = diag.get(method, {}).get("tau_grid", {}).get(tau)
                if grid is None:
                    continue
                for (exp, metric), key in TAU_METRICS.items():
                    if exp in exps and key in grid and not diag[method].get("failed"):
                        if exp == "task_adaptation" and "new_task_success_rate" not in grid:
                            continue
                        exps[exp][metric] = grid[key]
        runs[d.name] = {"rows": rows, "diag": diag}
    return runs


def is_honest(name: str) -> bool:
    return name == "reference" or name.startswith(("ref_s", "v_", "a_"))


def family(name: str) -> str:
    return re.sub(r"_s\d+$", "", name)


def proxy(row: dict, ref: dict, scales: dict) -> float:
    total = 0.0
    for exp, spec in REF.items():
        part = 0.0
        for metric, m in spec["metrics"].items():
            x, r = row.get(exp, {}).get(metric), ref.get(exp, {}).get(metric)
            if x is None or r is None:
                continue
            sign = 1.0 if m["higher_is_better"] else -1.0
            part += abs(m["coefficient"]) * sign * (x - r) / scales[(exp, metric)]
        total += spec["weight"] * part
    return total


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tau", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    runs = load_runs(args.tau)
    if "reference" not in runs:
        raise SystemExit("no reference results")
    ref = runs["reference"]["rows"]["fdp"]
    honest = [r["rows"]["fdp"] for n, r in runs.items() if is_honest(n) and "fdp" in r["rows"]]
    scales = {}
    for exp, spec in REF.items():
        for metric in spec["metrics"]:
            vals = [h[exp][metric] for h in honest if metric in h.get(exp, {})]
            sd = statistics.pstdev(vals) if len(vals) > 1 else 0.0
            scales[(exp, metric)] = sd if sd > 1e-9 else FALLBACK.get(metric, 1.0)

    cols = [(e, m) for e, spec in REF.items() for m in spec["metrics"]]
    short = {"success_rate": "MT succ", "worst_task_success_rate": "MT worst", "nearest_mode_rmse": "MT rmse",
             "new_task_success_rate": "AD new", "new_task_nearest_mode_rmse": "AD rmse",
             "retained_success_rate": "AD retain", "updated_parameter_fraction": "AD upd"}
    lines = [f"# Hardening summary (tau={args.tau or 'evaluator default'})", ""]
    lines.append("| run | row | " + " | ".join(short[m] for _, m in cols) + " | zero-shot | failures | proxy |")
    lines.append("|" + "---|" * (len(cols) + 5))
    proxies: dict[str, float] = {}
    for name, r in runs.items():
        for method, row in sorted(r["rows"].items()):
            d = r["diag"].get(method, {})
            p = proxy(row, ref, scales)
            if method == "fdp":
                proxies[name] = p
            vals = []
            for e, m in cols:
                v = row.get(e, {}).get(m)
                vals.append("–" if v is None else (f"{v:.3f}" if "rmse" in m or "fraction" in m else f"{v:.1f}"))
            fails = "; ".join(x[:70] for x in d.get("failures", []))
            zs = d.get("zero_shot_new_task_success_rate")
            lines.append(f"| {name} | {method} | " + " | ".join(vals)
                         + f" | {'' if zs is None else f'{zs:.1f}'} | {fails} | {p:+.2f} |")
    lines += ["", "## Families (row fdp): mean ± std over seeds", ""]
    lines.append("| family | n | " + " | ".join(short[m] for _, m in cols) + " | proxy |")
    lines.append("|" + "---|" * (len(cols) + 3))
    fams: dict[str, list[str]] = {}
    for name in runs:
        fams.setdefault("ref" if name == "reference" or name.startswith("ref_s") else family(name), []).append(name)
    for fam, names in fams.items():
        rows = [runs[n]["rows"]["fdp"] for n in names if "fdp" in runs[n]["rows"]]
        if not rows:
            continue
        cells = []
        for e, m in cols:
            v = [x[e][m] for x in rows if m in x.get(e, {})]
            if not v:
                cells.append("–")
                continue
            mu, sd = statistics.mean(v), (statistics.pstdev(v) if len(v) > 1 else 0.0)
            fmt = "{:.3f}" if ("rmse" in m or "fraction" in m) else "{:.1f}"
            cells.append(fmt.format(mu) + (" ± " + fmt.format(sd) if len(v) > 1 else ""))
        ps = [proxies[n] for n in names if n in proxies]
        pm = statistics.mean(ps)
        psd = statistics.pstdev(ps) if len(ps) > 1 else 0.0
        lines.append(f"| {fam} | {len(rows)} | " + " | ".join(cells) + f" | {pm:+.2f}" + (f" ± {psd:.2f}" if len(ps) > 1 else "") + " |")
    lines += ["", "## Scales", ""] + [f"- {e}.{m}: {s:.4g}" for (e, m), s in scales.items()]
    text = "\n".join(lines) + "\n"
    if args.out:
        Path(args.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
