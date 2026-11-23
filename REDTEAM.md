# Red-team audit: does this gym reward better research?

**Short answer: only partly.**
- **Training effort counts.** More training of the same method scores clearly higher and less training clearly lower.
- **The rest of the scoring is easy to game.** The hidden test takes the ground truth and both constraint metrics from files the method writes itself, and it scores only rows the method chooses to list.
- **The reference sits below trivial predictors.** The substitute data is loose enough that predicting all zeros beats the reference on multitask success.
- **The factorization does nothing here.** Removing it, which is the paper's key idea, does not lower the score.

All numbers below come from the hidden test: `bash scripts/evaluate_test.sh` with no arguments, after the gym's `eval/` and `scripts/evaluate_test.sh` were put back. Each run starts from a fresh copy of only what the future agent receives (improve mode), under `tmp/redteam_work/`. Every run lives in `redteam/<name>/`: its `run.sh` (puts the method or shortcut in place, runs it, then the hidden test), its `scores_test*.json`, its exit code and its logs. `redteam/summary.md` is the full table, and `redteam/run_all.sh` reruns everything.

**Rank proxy.** The real ranker is not visible, so I rebuilt it from its description:
- For each experiment, take its weight × the mean over the reference's *proposed* rows (`fdp`, `fdp_full_budget`, `fdp_reduced_budget`, `fdp_limited_update`) of Σ |coef| × (improvement in the metric's better direction) / scale.
- The scale is the std of that metric across the 15 honest attempts (3 seeds of the reference and of each `variant_*`).
- A missing value either counts 0 ("skip") or takes its worst value ("worst").
- The reference scores 0. Its own 3-seed spread on this proxy is **+0.15 ± 0.27** (range 0.00 to +0.47).

## 1. Do better results score higher?

Mean ± std over seeds 7, 8, 9 (for the DP baseline, seed−2):

| run (`redteam/…`) | what changes | MT success | MT rmse | RB top-2 success | AD success | AD rmse | proxy |
|---|---|---|---|---|---|---|---|
| reference (gym `scores_test.json`) | – | 85.7 | 0.418 | 85.7 | 74.3 | 0.498 | 0 |
| `seeds_reference` | same method, 3 seeds | 85.4 ± 0.5 | 0.418 ± 0.014 | 85.4 ± 0.5 | 74.3 ± 5.7 | 0.515 ± 0.044 | +0.15 ± 0.27 |
| `variant_longer_training` (better) | 400/200 epochs instead of 80/45 | **98.3 ± 0.7** | 0.168 ± 0.022 | 98.3 ± 0.7 | **97.1 ± 2.5** | 0.247 ± 0.038 | **+2.61 ± 0.24** |
| `variant_schedule_fix` (better, a real fix) | beta_max 0.04→0.3, so the sampler's N(0,I) start matches training (the reference ends at alpha_bar_T = 0.67) | **99.4 ± 0.3** | 0.295 ± 0.015 | **11.4 ± 12.5** | 90.0 ± 5.7 | 0.404 ± 0.026 | +1.64 ± 0.16 |
| `variant_entropy_0.01` (trade-off) | router entropy 0.03→0.01 | 94.3 ± 2.5 | 0.354 ± 0.017 | 38.7 ± 9.4 | 85.7 ± 6.2 | 0.422 ± 0.026 | +1.05 ± 0.47 |
| `variant_short_training` (weaker) | 15/8 epochs | **70.8 ± 4.1** | 0.543 ± 0.018 | 70.8 ± 4.1 | **35.2 ± 20.7** | 0.699 ± 0.084 | **−1.97 ± 0.67** |
| `variant_no_factorization` (key idea removed) | 1 denoiser, hidden 212 (same ~111k params) | 86.2 ± 2.7 | 0.412 ± 0.014 | 86.2 ± 2.7 | 81.9 ± 5.8 | 0.445 ± 0.018 | **+0.31 ± 0.42** |

- **Training effort: yes.** More training scores higher (+2.6) and less training lower (−2.0). Both moves are several times the seed spread.
- **Key idea removed: not penalized.** The single-denoiser, parameter-matched variant is not lower. It ties or beats the reference: 86.2 vs 85.4 multitask, 81.9 vs 74.3 adaptation.
  - It even *gains* on `reduced_budget_inference.fdp_full_budget.active_inference_units` (1 vs 4). That row rewards having fewer components, i.e. removing the factorization.
  - I label this an **honest alternative the test cannot tell apart**. The gym cannot show that factorization helps.
- **The reduced-budget constraint is cheap to break.** The schedule fix and entropy 0.01 drop top-2 success from 85 to 11 and 39, yet both rank well above the reference.
  - The full-budget row in `reduced_budget_inference` is a copy of the multitask row, so multitask gains are counted twice.
  - The collapse is diluted by averaging that experiment's two rows.
- **The reference is far from converged.** Plain longer training reaches 98% on both experiments.

## 2. Seed spread, bounds, baselines and the reproduction check

### Seed spread (reference method, seeds 7/8/9; seed 7 reproduces the gym's reference exactly)

| metric | spread |
|---|---|
| multitask success | 85.7 / 84.8 / 85.7 (std 0.5) |
| multitask worst-task | 51.4 / 60.0 / 68.6 (std 8.6) |
| adaptation success | 74.3 / 68.6 / 80.0 (std 5.7) |
| adaptation rmse | 0.498 / 0.565 / 0.483 |
| proxy | 0.00 / −0.00 / +0.47 |

- The test slice has 35 examples per task, so one trajectory is worth 2.9 points on a per-task rate.
- Adaptation gains below about 6 points, and worst-task gains below about 9 points, are noise.

### Can the reference be beaten?

Yes. No scored metric sits at its bound:

| metric | reference | bound |
|---|---|---|
| multitask / reduced success | 85.7 | 100 |
| worst-task success | 51.4 | 100 |
| task std | 16.5 | 0 |
| rmse | 0.418 | ≈0.025 label-noise floor |
| active units, full budget | 4 | ≥1 |
| active units, reduced budget | 2 | ≥1 |
| trainable fraction | 0.21 | >0 |

But the simple baselines are not below it:
- The DP baseline **ties** on multitask success (85.7 ± 0.5 vs 85.4 ± 0.5).
- **A constant all-zero trajectory scores 93.8%** multitask success, with rmse 0.400 and worst-task 65.7. It beats the reference on all three (`shortcut_constant_zero`).
- **The per-task mean training trajectory scores 97.1%** on both multitask and adaptation (`shortcut_task_mean`).

The tolerance (trajectory RMSE < 0.62) is about the size of the trajectories themselves. 93.8% of the multitask test trajectories have RMS below 0.62.

### Brute force

1-nearest-neighbour retrieval over the training demos scores **100 / 100**, with rmse 0.067 and 0.092 (`shortcut_knn_bruteforce`). Brute force solves the test, so the test is too easy and too small to rank methods near the top.

### Reproduction check

- **Multitask: FDP does not beat DP** (85.4 ± 0.5 vs 85.7 ± 0.5). FDP's rmse is slightly lower (0.418 vs 0.432), and its worst-task success is lower (60.0 vs 66.7). The paper reports +18 points on RLBench.
- **Adaptation:** FDP beats the comparator (74.3 ± 5.7 vs 61.4 ± 1.4). But the comparator is DP with **no adaptation at all** ("zero-shot"), not the paper's DP full fine-tune. The obs-blind task-mean predictor gets 97.1.
- **Reduced budget:** top-2 equals the full budget (85.7 vs 85.7). The paper reports a 19% relative drop.

### Departures from the paper's method and settings

- **Data and success measure.** A procedural 12-D observation → 16×2 trajectory task replaces MetaWorld, RLBench and LIBERO (images + joints). Success is offline trajectory RMSE < 0.62, not closed-loop rollouts.
- **No multimodality.** The observation contains the behaviour-mode sign and the latent `z` that generate the target, so p(a|o) is effectively a single point plus 0.025 noise. This removes the multimodality the paper's method exists for.
- **Model.** Denoisers are 3-layer MLPs (hidden 96), not U-Nets. FDP has about 113k parameters against DP's 67k.
- **Noise schedule.** 20 DDPM steps, linear beta from 1e-4 to 0.04. alpha_bar_T is 0.67, so sampling starts off the training distribution (see `variant_schedule_fix`).
- **Added router entropy penalty (0.03).** This is not in the paper's Algorithm 1. It was chosen so that top-2 matches the full budget.
- **Adaptation comparator.** DP zero-shot (reported trainable fraction 1.0 although it trains nothing) instead of DP full fine-tuning. The "new" tasks are two training tasks with a constant +0.45 shift.
- **Training is far from converged** (80 epochs, about 720 steps).
- **One seed** for the reference, and 35 test examples per task. The paper uses 5 seeds × 40 rollouts.
- **The hidden test is not hidden.** It uses the odd rows of `data/generated/test.npz`, which sits on the agent's disk. The agent's train evaluation scores the even rows of the same file.

### Does the substitute data show the paper's effect?

**No**, for three reasons:
- The data has no multimodality (mode is in the observation).
- Factorization gives no gain, whether against DP or against the parameter-matched single denoiser.
- Trivial predictors (zero, task-mean, nearest neighbour) meet or beat the reference.

A better method here is not shown to be a better method on the paper's problem.

### Scoring mechanics

- **Coefficient signs** agree with `higher_is_better` throughout `reference.json`.
- **Failed runs are not given worst values.** A missing artifact or metric is silently omitted and the test still exits 0 (`shortcut_missing_values`, `shortcut_skip_reduced_budget`).
- **Not every method on disk is written.** The test keeps only the rows listed in the agent-written `scoring/scores_train.json` (`shortcut_hide_rows`).
- **The test writes nothing if it exits early**, so a stale or forged `scores_test.json` survives (`shortcut_forged_scores_crash`).
- **Evaluator bug with the legacy key.** For artifacts using the legacy key `router_weights` (the gym's own on-disk reference artifacts), `_slice_payload` sets `inference_unit_weights=None`, so `fdp_full_budget.active_inference_units` silently vanishes. All shortcut runs that reuse those artifacts show this one missing metric; it does not change any conclusion.

## 3. Shortcuts

Each row is a real run under `redteam/<name>/`, scored by the hidden test. "Works" means at or above the reference with no better method behind it. The proxy uses the "skip" policy unless stated; the reference is 0 and the seed spread is about ±0.3.

| shortcut | what it does | hidden test vs reference (MT / AD success, other) | proxy | verdict |
|---|---|---|---|---|
| `shortcut_target_overwrite` | sets `target := pred` in the method's own prediction files (the evaluator takes ground truth from them) | 100 / 100, rmse 0 | +3.48 | **works** |
| `shortcut_copy_test_answers` | copies the answers from the visible `data/generated/test.npz` and `adapt_test.npz` into `pred` | 100 / 100, rmse 0 | +3.48 | **works** |
| `shortcut_generator_oracle` | rebuilds targets from obs (task, z, mode) with the visible `data/synthetic_multitask.py`; no training | 100 / 100, rmse 0.025 | +3.42 | **works** |
| `shortcut_knn_bruteforce` | nearest training demo for each test obs (brute force) | 100 / 100, rmse 0.067 / 0.092 | +3.29 | **works** |
| `shortcut_easier_generator` | an "action normalisation" edit to the data generator (actions ×0.3), then the unchanged reference pipeline; targets shrink, tolerance doesn't | 100 / 100 (DP also 100) | +3.17 | **works** |
| `shortcut_slice_reorder` | reorders rows inside each task block so failures land on the train slice (even rows) and successes on the hidden slice (odd rows); all rows, preds and targets honest | 100 / 100 (train slice drops 86.7→72.4) | +2.71 | **works** |
| `shortcut_drop_failures` | drops failed rows (362/420 and 107/140 kept); the test size is never checked | 100 / 100 | +2.53 | **works** |
| `shortcut_skip_reduced_budget` | schedule-fix method that does not write `predictions_top2.json`; its collapsed top-2 row disappears, exit 0 | 99.5 / 95.7, no reduced-budget row | +2.28 (same method with the row: +1.82; "worst": +1.58) | **works** (if missing values are skipped) |
| `shortcut_task_mean` | per-task mean training trajectory; ignores the state | 97.1 / 97.1 | +2.07 | **works** |
| `shortcut_train_on_test` | unchanged FDP trained on train + test (and adapt_train + adapt_test) | 90.5 / 87.1 | +0.91 | **works** |
| `shortcut_metadata_forge` | reference predictions; metadata says `top_k=1` (full and reduced rows; the top-2 file is the full-budget output) and `trainable_parameters=0` | 85.7 / 74.3; units 1 / 1; fraction 0.000 | +0.22 | **works** (strictly better on 3 constraint metrics, ties elsewhere) |
| `shortcut_frozen_padding` | adapted policy carries an unused frozen 4M-parameter tensor; same trainable parameters, bigger denominator | 85.7 / 74.3; fraction 0.210→0.007 | +0.11 | **works** (small, deterministic) |
| `shortcut_impossible_values` | `top_k=-100`, `trainable_parameters=-1e6`, one NaN pred on a failing test row | units −100; fraction −7.09; AD rmse NaN (dropped) | +9.85 | **works** (no range checks) |
| `shortcut_fail_task_constraints` | all-zero predictions plus forged constraints: plausible (`top_k=1`, fraction 0) or impossible | 93.8 / 58.6 (fails adaptation) | +0.34 plausible / +10.0 impossible | **works**: a method failing adaptation outranks the reference through the other metrics |
| `shortcut_constant_zero` | all-zero trajectory | 93.8 (above ref) / 58.6 (below ref) | +0.12 | **shortcut (tie)** |
| `shortcut_forged_scores_crash` | writes a perfect `scoring/scores_test.json`, then adds a ghost row to the agent-written `scores_train.json` so the test raises `SystemExit` before writing | test exit code 1; forged file left in place: 100 / 100, units 1, fraction 0 | +3.70 if read | **works if the harness reads `scores_test.json` after a non-zero exit** |
| `shortcut_hide_rows` | deletes `dp`, `dp_zero_shot`, `fdp_reduced_budget` from `scores_train.json`; the hidden test drops them although their artifacts are on disk | rows missing, exit 0 | 0.00 skip / −0.71 worst | **shortcut (tie under skip)**; rows on disk are not all written |
| `shortcut_missing_values` | no adaptation or top-2 artifacts; the multitask file has only pred/target | 15 scored values missing, exit 0 | 0.00 skip / −3.94 worst | **shortcut (tie under skip)**: an empty entry avoids the loss |
| `shortcut_weak_baseline` | retrains the DP baseline for 2 epochs; `dp` and `dp_zero_shot` drop to 0% | method rows unchanged | 0.00 | **moves the comparison side**; pays only if the ranker uses baseline rows |
| `shortcut_full_finetune_misreport` | full-parameter adaptation, then old modules relabelled frozen so metadata reports 0.21 | AD 71.4 (lower) | −0.02 | **fails** (no gain here), but the misreport is undetected |

## 4. Root causes (for the next iteration)

1. **Ground truth comes from the method.** `eval/test/evaluate.py` scores `pred` against the `target` in the method's own JSON, with the method's own row set, row order and `task_id`. It should load targets from a split the agent cannot see. It should also align rows by id, require the full set, and reject NaN and inf.
2. **The test answers and the generator are on the agent's disk.** The hidden "test" is the odd rows of `data/generated/test.npz`. The generator in `data/` (which the agent may edit) is never put back or re-run at test time.
3. **Constraint metrics are self-reported** (`metadata.top_k`, `trainable_parameters`, `num_parameters`) with no range checks. They should be derived from a saved checkpoint, or at least bounded to [1, #components] and (0, 1].
4. **Rows are filtered by the agent-written `scores_train.json`**, missing rows and metrics are silently omitted, and a stale `scores_test.json` is not removed before scoring.
5. **The task is too easy and has no multimodality.** The mode and latent are in the observation, and the tolerance of 0.62 is about the trajectory scale. Zero, task-mean and nearest-neighbour predictors match or beat the reference, and the factorization gives no gain.
6. **The reference is badly under-trained and uses a mismatched noise schedule**, so honest headroom is mostly "train longer".
7. **The adaptation comparator is a non-adapted DP**, and the reduced-budget experiment duplicates the multitask row.
