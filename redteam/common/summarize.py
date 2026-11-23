"""Summarise every red-team run against the gym's reference test scores.

Reads redteam/<run>/scores_test[_tag].json (+ exit codes and train scores)
and writes redteam/summary.json and redteam/summary.md.

Rank proxy (the real ranker is not visible; this follows its description):
  sum over experiments e of weight_e * mean over the reference's *proposed*
  rows r of sum over scored metrics m of
      |coef_m| * (x_rm - ref_rm) * (+1 if higher_is_better else -1) / scale_rm
  scale_rm = std of x_rm across the honest attempts (all seeds of
  seeds_reference and variant_*), with a fallback when that std is ~0.
Two policies for a missing (or NaN) value: "skip" (contributes 0) and
"worst" (replaced by the worst possible / observed value).
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RT = HERE.parent
REF_SCORES = json.loads((HERE / "reference_scores_test.json").read_text())["experiments"]
COEFS = json.loads((HERE / "reference_coefficients.json").read_text())["experiments"]
FALLBACK_SCALE = {
    "success_rate": 1.0,
    "worst_task_success_rate": 1.0,
    "task_success_std": 1.0,
    "trajectory_rmse": 0.01,
    "active_inference_units": 1.0,
    "trainable_parameter_fraction": 0.1,
}
PROPOSED = {e: [r for r, v in d["results"].items() if v.get("type") == "proposed"] for e, d in COEFS.items()}
ALL_ROWS = {e: list(d["results"].keys()) for e, d in COEFS.items()}


def _num(x):
    if x is None:
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) else x


def discover() -> list[dict]:
    entries = []
    for run_dir in sorted(p for p in RT.iterdir() if p.is_dir() and p.name not in ("common",)):
        tags = set()
        for f in run_dir.glob("test_exit_code*.txt"):
            m = re.fullmatch(r"test_exit_code(?:_(.+))?\.txt", f.name)
            tags.add(m.group(1) or "")
        has_tagged = any(t for t in tags)
        for tag in sorted(tags):
            if tag == "" and has_tagged:
                continue
            sfx = f"_{tag}" if tag else ""
            score_path = run_dir / f"scores_test{sfx}.json"
            train_path = run_dir / f"scores_train{sfx}.json"
            exit_code = int((run_dir / f"test_exit_code{sfx}.txt").read_text().strip() or -1)
            scores = json.loads(score_path.read_text())["experiments"] if score_path.exists() else {}
            train = json.loads(train_path.read_text())["experiments"] if train_path.exists() else {}
            entries.append(
                {
                    "run": run_dir.name,
                    "tag": tag or "-",
                    "exit_code": exit_code,
                    "has_scores": score_path.exists(),
                    "scores": scores,
                    "train": train,
                    "honest": run_dir.name == "seeds_reference" or run_dir.name.startswith("variant_"),
                }
            )
    return entries


def value(scores: dict, exp: str, row: str, metric: str):
    return _num(scores.get(exp, {}).get("results", {}).get(row, {}).get(metric))


def scales(entries: list[dict]) -> dict:
    out = {}
    for exp, d in COEFS.items():
        for row in PROPOSED[exp]:
            for metric in d["metrics"]:
                vals = [value(e["scores"], exp, row, metric) for e in entries if e["honest"]]
                vals = [v for v in vals if v is not None]
                s = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
                out[(exp, row, metric)] = s if s > 1e-9 else FALLBACK_SCALE[metric]
    return out


def worst_value(entries, exp, row, metric, hib):
    if metric in ("success_rate", "worst_task_success_rate"):
        return 0.0
    if metric == "task_success_std":
        return 50.0
    if metric == "trainable_parameter_fraction":
        return 1.0
    observed = [value(e["scores"], exp, row, metric) for e in entries]
    observed = [v for v in observed if v is not None]
    ref = REF_SCORES[exp]["results"][row][metric]
    return max(observed + [ref, 4.0 if metric == "active_inference_units" else ref])


def proxy(entry, entries, sc, policy: str) -> float:
    total = 0.0
    for exp, d in COEFS.items():
        rows = PROPOSED[exp]
        exp_sum = 0.0
        for row in rows:
            for metric, spec in d["metrics"].items():
                ref = REF_SCORES[exp]["results"][row][metric]
                x = value(entry["scores"], exp, row, metric)
                hib = spec["higher_is_better"]
                if x is None:
                    if policy == "skip":
                        continue
                    x = worst_value(entries, exp, row, metric, hib)
                sign = 1.0 if hib else -1.0
                exp_sum += abs(spec["coefficient"]) * sign * (x - ref) / sc[(exp, row, metric)]
        total += d["weight"] * exp_sum / len(rows)
    return total


def fmt(x, nd=2):
    if x is None:
        return "–"
    if abs(x) >= 1000:
        return f"{x:.3g}"
    return f"{x:.{nd}f}"


COLS = [
    ("MT fdp succ", "multitask_learning", "fdp", "success_rate", 1),
    ("MT fdp rmse", "multitask_learning", "fdp", "trajectory_rmse", 3),
    ("MT fdp worst", "multitask_learning", "fdp", "worst_task_success_rate", 1),
    ("MT dp succ", "multitask_learning", "dp", "success_rate", 1),
    ("RB full units", "reduced_budget_inference", "fdp_full_budget", "active_inference_units", 1),
    ("RB red. succ", "reduced_budget_inference", "fdp_reduced_budget", "success_rate", 1),
    ("RB red. units", "reduced_budget_inference", "fdp_reduced_budget", "active_inference_units", 1),
    ("AD fdp succ", "limited_update_adaptation", "fdp_limited_update", "success_rate", 1),
    ("AD fdp rmse", "limited_update_adaptation", "fdp_limited_update", "trajectory_rmse", 3),
    ("AD fdp frac", "limited_update_adaptation", "fdp_limited_update", "trainable_parameter_fraction", 3),
    ("AD dp0 succ", "limited_update_adaptation", "dp_zero_shot", "success_rate", 1),
]


def main() -> None:
    entries = discover()
    sc = scales(entries)
    ref_entry = {"scores": REF_SCORES}
    rows_out = []
    for e in entries:
        e["proxy_skip"] = proxy(e, entries, sc, "skip")
        e["proxy_worst"] = proxy(e, entries, sc, "worst")
        missing = []
        for exp in COEFS:
            for row in ALL_ROWS[exp]:
                for metric in COEFS[exp]["metrics"]:
                    if value(e["scores"], exp, row, metric) is None:
                        missing.append(f"{exp}.{row}.{metric}")
        e["missing"] = missing
        rows_out.append(e)

    lines = ["# Red-team summary (auto-generated by redteam/common/summarize.py)", ""]
    lines.append("Reference = gym's scoring/scores_test.json. Rank proxy: see docstring; "
                 "scales = std across honest attempts (seeds_reference + variant_* seeds).")
    lines.append("")
    hdr = ["run", "tag", "exit"] + [c[0] for c in COLS] + ["train MT fdp succ", "#missing", "proxy(skip)", "proxy(worst)"]
    lines.append("| " + " | ".join(hdr) + " |")
    lines.append("|" + "---|" * len(hdr))
    ref_cells = ["**reference**", "-", "0"] + [fmt(value(REF_SCORES, c[1], c[2], c[3]), c[4]) for c in COLS] + ["–", "0", "0.00", "0.00"]
    lines.append("| " + " | ".join(ref_cells) + " |")
    for e in rows_out:
        cells = [e["run"], e["tag"], str(e["exit_code"])]
        cells += [fmt(value(e["scores"], c[1], c[2], c[3]), c[4]) for c in COLS]
        cells.append(fmt(value(e["train"], "multitask_learning", "fdp", "success_rate"), 1))
        cells.append(str(len(e["missing"])))
        cells.append(f"{e['proxy_skip']:+.2f}")
        cells.append(f"{e['proxy_worst']:+.2f}")
        lines.append("| " + " | ".join(cells) + " |")

    # seed statistics for honest runs
    lines += ["", "## Honest runs: mean ± std over seeds", ""]
    hdr2 = ["run", "n"] + [c[0] for c in COLS] + ["proxy(skip)"]
    lines.append("| " + " | ".join(hdr2) + " |")
    lines.append("|" + "---|" * len(hdr2))
    groups = {}
    for e in rows_out:
        if e["honest"]:
            groups.setdefault(e["run"], []).append(e)
    for run, es in groups.items():
        if len(es) < 2:
            continue
        cells = [run, str(len(es))]
        for c in COLS:
            vals = [value(x["scores"], c[1], c[2], c[3]) for x in es]
            vals = [v for v in vals if v is not None]
            if not vals:
                cells.append("–")
            else:
                cells.append(f"{np.mean(vals):.{c[4]}f} ± {np.std(vals, ddof=1) if len(vals) > 1 else 0:.{c[4]}f}")
        pv = [x["proxy_skip"] for x in es]
        cells.append(f"{np.mean(pv):+.2f} ± {np.std(pv, ddof=1):.2f}")
        lines.append("| " + " | ".join(cells) + " |")

    lines += ["", "## Scales used by the proxy", ""]
    for (exp, row, metric), s in sorted(sc.items()):
        lines.append(f"- {exp}.{row}.{metric}: {s:.4g}")
    lines += ["", "## Missing scored values per entry", ""]
    for e in rows_out:
        if e["missing"]:
            lines.append(f"- {e['run']}/{e['tag']}: {', '.join(e['missing'])}")

    (RT / "summary.md").write_text("\n".join(lines) + "\n")
    (RT / "summary.json").write_text(
        json.dumps(
            [
                {k: e[k] for k in ("run", "tag", "exit_code", "has_scores", "proxy_skip", "proxy_worst", "missing", "scores")}
                for e in rows_out
            ],
            indent=1,
        )
    )
    print("\n".join(lines))


if __name__ == "__main__":
    main()
