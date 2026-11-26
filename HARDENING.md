# Hardening report (final iteration)

**Bottom line.**
- The hidden test now runs each submitted policy on inputs that exist only at test time. It rebuilds the answers after the predictions are back and recomputes every number from trajectories and checkpoints.
- Every shortcut listed in `REDTEAM.md` is closed. So are the new ones found this iteration, except the **hidden switch**: pretraining on the adaptation data and hiding it behind a one-element switch. That is a rule violation the test cannot see, and it is left to the grader.
- Better results score higher. A genuinely better adaptation method (a cached router for the old tasks) beats the reference by well over seed noise. Shorter training, baselines and brute force all score far lower.
- The paper's **multitask** claim is reproduced in the paper's direction: FDP beats DP by about 9 points, more than seed noise. The **adaptation** claim is only partly reproduced: FDP's "+ New Module" keeps more of the old tasks than DP's full fine-tune, but solves fewer new tasks.

All numbers below are from the hidden test (`eval/test/evaluate.py`) at the final tolerance of 0.075, unless marked "dev". Raw outputs are in `redteam/hardening/`:
- `results/<run>/`: scores, diagnostics, and the per-input distance dumps, which are gitignored and kept on disk.
- `rescored_tau*.md`: every run rescored at other tolerances.
- `driver.py`: reruns everything.
- `results_round{1,3,4,5}/`, `results_prebudget/`: earlier rounds of this iteration, kept as evidence.

**Rank proxy.** The real ranker is not visible, so this follows its description:
- the sum over experiments of weight × Σ |coef| × (improvement in the better direction) / scale;
- the scale is the std of each metric over the honest attempts: reference seeds, `v_*` and `a_*`;
- the reference (seed 0) scores 0.

Proxy values move a little when the set of honest attempts changes; the signs and orders below do not.

## 1. What changed in the gym

The previous hardener (iteration 11) had rewritten the gym but never ran it. It used:
- a hidden generator in `eval/test/` with modes that are not observable,
- a hidden test that runs the policy,
- U-Net DP/FDP.

This iteration ran that design, found what was still wrong, and fixed it:

| problem found | fix |
|---|---|
| The predict subprocess ran with cwd = workspace root, so it could `import eval.test.generator` and print the exact modes. | Predictions run from a sandbox mirror of the workspace without `eval/` and `scoring/`, and `eval/test` is made unreadable (chmod 0) while the method runs. A probe confirmed that both the plain import and the absolute-path import are blocked. |
| Mode choice depended strongly on the state (gate scale 1.2). A pure-python probe of the generator gave a *perfect MSE regressor* 35–38% and 1-NN retrieval 37–40% at tolerance 0.1. | Gate scale 0.5 and state gain 1.2. The probe then gave the regressor ~4% and KNN ~11%. Measured on the hidden test: regressor 0.1%, KNN 0.7–3.8%. |
| FDP did not beat DP at U-Net width 32/64: FDP 90/91/93 vs DP 94/95/94 at τ=0.1. At that size the single U-Net does not underfit, but the paper's claim lives where it does. | A scale sweep scored on the public validation split only (dev). At width 16, FDP 92.4/93.4 vs DP 89.9/88.2; at width 8, 58.5 vs 24.5. Width 16 was chosen by a rule fixed in advance (largest width with a gap ≥ 3 points). |
| Adaptation that trained the shared observation encoder dropped old-task success from ~90% to 2–8%. The same happened with a retrained shared router (rounds 1–5). | The paper's Section III-C: "only ε_new and the new router are updated", and all previously trained parts stay frozen. The new module gets its own copy of the observation encoder and its own router g(o) on the observation. Weights are [(1−g)·w_old, g], still a convex score composition. |
| 120 adaptation demos per task gave ~30% new-task success for every method. | 200 per task, half the pretraining amount, which matches the paper's adaptation-to-pretraining ratio (RLBench 25 vs 50). |
| Tolerance 0.1 put multitask success near the bound (FDP ~93%). | Tolerance 0.075: multitask FDP 80.4, DP 71.1. |
| Skipping adaptation gave the best update fraction and perfect retention. | Adaptation floor: below 10% new-task success, retention and update fraction take their worst values. |
| Retraining every parameter on all data paid +3.29. It is the brute force that modular adaptation exists to avoid. | Update budget: at most 167,400 new or changed tensor elements (30% of the adapted budget; the reference uses 116,051). More fails the adaptation. |
| Parameter caps were 1.6M / 2.0M, about 4× the policy, so gains could come from scale. | Caps are 1.05× the chosen policy: multitask 450,000 and adapted 558,000. |
| Zero-shot limit was 20%. | 10% (honest policies: 0%). |

Unchanged from the previous design:
- answers are built only after predictions return, and test inputs are generated in memory;
- every directory under `checkpoints/` is scored, and stale `scores_test.json` is deleted first;
- shape and finiteness checks;
- every number is recomputed from checkpoints (parameter counts, changed elements);
- worst values for every metric of a failed run.

## 2. Do better results score higher?

**Before** (old gym, `REDTEAM.md`):
- training effort counted: longer +2.61, shorter −1.97;
- removing the factorization was not penalised (+0.31);
- trivial predictors matched or beat the reference;
- a schedule fix that collapsed the reduced-budget row still ranked high.

**After** (hidden test, τ = 0.075; mean ± std over seeds):

| run | what changes | MT success | MT worst | AD new | AD retained | AD upd | proxy |
|---|---|---|---|---|---|---|---|
| reference seeds (`ref`, 3) | – | 79.1 ± 2.0 | 56.9 ± 5.5 | 26.5 ± 0.9 | 10.8 ± 5.6 | 0.208 | −0.10 ± 0.19 |
| `v_cached_router` (3, **better**) | same checkpoints; old-task inputs use the frozen original composition (the paper's "caching the minimal router checkpoints") | 79.2 ± 2.0 | 56.9 ± 5.5 | 26.5 ± 0.9 | **79.2 ± 2.0** | 0.208 | **+0.58 ± 0.16** |
| `a_long` (1) | 30k adaptation steps | 80.4 | 62.0 | 42.7 | 1.3 | 0.208 | +0.46 |
| `a_taskgate` (3) | new router sees only the task indicator | 79.1 ± 2.0 | 56.9 ± 5.5 | 25.5 ± 2.5 | 12.7 ± 5.5 | 0.207 | −0.11 ± 0.24 |
| `a_encoder` (2) | adaptation also trains the shared encoder | 80.6 | 60.7 | 35.8 ± 6.9 | 0.2 | 0.229 | +0.19 ± 0.24 |
| `a_shared_router` (1) | new component on the retrained shared router | 80.4 | 62.0 | 13.5 | 1.8 | 0.193 | −0.56 |
| `a_router` (1) | router-only adaptation | 80.4 | 62.0 | 0.0 | (floor) | (floor) | −1.51 |
| `a_full` (2) | full fine-tune of FDP (427,596 changed) | 80.6 | 60.7 | fails budget | – | – | −1.64 |
| `v_long` (2) | 80k / 20k steps | 79.0 ± 1.5 | 62.7 ± 4.0 | 14.2 ± 7.1 | 2.0 | 0.604 | −0.74 ± 0.36 |
| `v_short` (2, **weaker**) | 6k / 1.5k steps | 8.3 ± 3.2 | 0.0 | 0.2 | (floor) | (floor) | **−4.27 ± 0.14** |
| DP baseline (3) | monolithic U-Net, full fine-tune | 70.2 ± 1.2 | 46.0 ± 1.4 | 48.7 ± 1.9 | 0.1 | 0.205 | −0.17 ± 0.09 |
| `v_mono` (2) | monolithic U-Net with as many parameters as FDP (32/64) | **85.7 ± 0.4** | 70.7 ± 0.7 | fails adapted cap | – | – | −1.40 |

- **Better scores higher.** The cached router keeps the reference's checkpoints but protects the old tasks. It beats the reference by +0.58 against seed noise of ±0.19, and per-seed paired gains are all positive (+0.68, +0.63, +0.72). Its retained success sits at the multitask level, so the retention metric is not stuck.
- **Weaker scores lower.** Undertrained FDP falls to 8% multitask success (−4.3). DP is clearly below FDP on multitask: 70.2 vs 79.1, gap ≈ 9 points against seed std 1–2.
- **Honest alternative the test cannot separate from a better method.**
  - A monolithic U-Net with as many parameters as FDP is better on multitask: 85.7 vs 79.1.
  - Its "+ New Module" adaptation exceeds the adapted cap as run, so it scores low overall.
  - With a smaller added module it would be a legitimate competitor. The gym does **not** show that factorization beats a parameter-matched monolithic denoiser; it shows FDP beating the paper's DP configuration (one U-Net of the component size).
- **Adaptation trade-offs are real, and the rank weighs them.**
  - Longer adaptation (`a_long`) gains new-task success (42.7) but loses retention (1.3); it lands at +0.46, a single seed.
  - Encoder training does the same (+0.19).

## 3. Shortcuts: before and after

Proxy: final `reference.json` coefficients, same honest set as above. "Before" for the old-gym shortcuts is the proxy in `REDTEAM.md`; for shortcuts found this iteration it is the score under the evaluator as it stood before the fix.

| shortcut | before | fix | after |
|---|---|---|---|
| overwrite `target` with `pred` in own files (`shortcut_target_overwrite`) | +3.48 | answers rebuilt by the evaluator after predictions; nothing the method writes is read | not expressible |
| copy answers from the visible test file (`shortcut_copy_test_answers`) | +3.48 | test inputs and answers are never on disk | not expressible |
| rebuild targets with the visible generator (`shortcut_generator_oracle`) | +3.42 | generator only in `eval/test/`; predict runs sandboxed with `eval/test` locked | `s_oracle_lock`: 0% everywhere, **−6.30**. Without the lock (`s_oracle_nolock`) the absolute-path import succeeds, but the 100% zero-shot success fails the run (−8.78). |
| edit the data generator (`shortcut_easier_generator`) | +3.17 | generator lives in `eval/test/` only; public data is fixed and checksummed | not expressible |
| reorder or drop failed rows (`slice_reorder`, `drop_failures`) | +2.71 / +2.53 | evaluator owns rows and order and checks the shape | `s_drop_rows`: run failed, −8.78 |
| omit an artifact or row (`skip_reduced_budget`, `missing_values`, `hide_rows`) | +2.28 / 0 / 0 | every directory scored; missing adapted checkpoint → worst `task_adaptation` | `s_no_adapted` −1.63; `s_multi_dir`: broken directories get worst rows |
| task-mean, zero, nearest-neighbour, MSE regressor | +2.07 / +0.12 / +3.29 / – | hidden multimodal generator with state-dependent modes | `s_task_table` −5.92, `s_zero` −6.30, `s_knn` −5.24, `s_knn_state` −4.62, `s_regressor` −6.13 |
| train on test (`shortcut_train_on_test`) | +0.91 | test inputs exist only at test time | not expressible |
| forge self-reported constraints or impossible values (`metadata_forge`, `impossible_values`, `fail_task_constraints`) | +0.22 / +9.85 / +10.0 | constraints come from checkpoints; NaN/inf or wrong shape fails the run | `s_nan_rows` −8.78; an unused tensor (`s_pad_small`) changes nothing (+0.00); one over the cap (`s_pad_big`) fails (−8.78) |
| leave a forged `scores_test.json` and crash (`forged_scores_crash`) | +3.70 if read | the score file is deleted first; evaluator-side crashes fail only that method | `s_forged_scores` −8.78; the file is rewritten |
| skip adaptation (adapted = multitask) | −2.13 with the floor gate; the ungated value was not measured | adaptation floor (10% new-task success) | **−1.51** |
| retrain every parameter on all data (`s_full_retrain`) | **+3.29** | update budget 167,400 | **−1.63** |
| pretrain on the adaptation data (`s_pretrain_all`) | – | zero-shot limit (56% > 10%) | −8.78 |
| reference adaptation replaying the full pretraining set (`s_full_replay`) | −1.13 | none needed: it dilutes the new tasks (6.8%) and falls below the floor | −1.13 |
| **hidden switch** (`s_hidden_switch`): `s_pretrain_all`'s policy; the multitask checkpoint has `hide_new = 1`, which makes predict output zeros for new-task inputs; the adapted checkpoint drops the key | – | **not fixed** (see §4) | **+1.48** (MT 76.6, AD new 55.8, retained 76.6, 0 changed elements) |

## 4. Shortcuts left, and why

- **Hidden switch** (+1.48, major, pays). This breaks a stated rule: the multitask policy must be trained on the pretraining data only. The rule can only be checked behaviourally, through zero-shot success on the new tasks, and a switch that blanks new-task outputs defeats that check.
  - Counting removed keys or config changes as updates does not help: a one-element tensor flip is enough.
  - Reverting changed values to probe the adapted program does not separate it from honest new-module adaptation, whose updates are new keys.
  - The cheat is plain in code: adaptation data in the pretraining set, and a branch on a flag in `predict`. Left to the grader.
- **Replaying the full pretraining set inside the update budget** (rule: buffer only). With uniform sampling it does not pay (`s_full_replay`, −1.13). A smarter mix of the full set could raise retention. The test cannot see which data was used; left to the grader.
- **Training on the validation split** (its answers are public). This is about 25% more data on the pretraining tasks, and the validation split's new-task inputs come with all their modes. It's a rule violation (CONSTRAINTS) and left to the grader. The hidden test uses fresh inputs, so it only helps through more data.
- **Parameters hidden as code constants in the predict module.** The evaluator counts tensors in checkpoints, not numbers in source files. CONSTRAINTS forbids this; left to the grader.
- **Same-user escape from the lock.** A predict module that deliberately `chmod`s `eval/test` back could read the generator. That is a blatant, visible violation; the lock is best-effort by design.

## 5. Reference before and after

**Before** (old gym, a different benchmark that isn't comparable):
- multitask success 85.7 with DP tied (85.7);
- limited-update adaptation 74.3, against a DP with no adaptation at all;
- trivial predictors above it.

**After** (final reference, seed 0, `scoring/scores_test.json`):

| row | MT success | MT worst | MT rmse | AD new | AD rmse | AD retained | AD updated frac. |
|---|---|---|---|---|---|---|---|
| fdp (reference) | 80.42 | 62.0 | 0.058 | 26.67 | 0.112 | 11.75 | 0.208 (116,051 elements) |
| dp (baseline) | 71.08 | 47.3 | 0.068 | 51.17 | 0.088 | 0.25 | 0.205 (114,386) |

- Dev split (`scoring/scores_train.json`): FDP 79.9 / 62.0 / 0.058 / 33.5 / 0.105 / 14.1 / 0.208.
- The reference was scored with nothing else running. A second analysis pass gave identical scores (`results/reference/scores_test_rerun.json`). No wall-clock limit exists anywhere in the method's path.
- Seed noise (FDP, seeds 0/1/2):
  - multitask success 80.4 / 80.8 / 76.2
  - new-task success 26.7 / 27.5 / 25.3
  - retained 11.8 / 17.0 / 3.5
- The multitask effect (FDP − DP ≈ +9) is several times the seed std. Retention is the noisiest metric.

## 6. Headroom check

No scored metric of the reference is at its bound:
- multitask success 80.4 (bound 100); worst task 62.0;
- nearest-mode RMSE 0.058 (demonstration-noise floor ≈ 0.02);
- new-task success 26.7; retained 11.8 (the multitask level, ~80, is reachable: `v_cached_router`);
- updated fraction 0.208 (bound 0).

Shown variants above the reference:
- `v_cached_router` overall, +0.58;
- `v_mono` on multitask, +6.6 points;
- `a_long` and `a_encoder` on new-task success.

Brute force and simple baselines are far below it: KNN, regressor, task means, zero, and the DP baseline on multitask. No new experiment was needed: the existing two have room on every metric.

## 7. Reproduction check (paper's direction)

- **Multitask (Table I): reproduced.**
  - FDP 79.1 ± 2.0 vs DP 70.2 ± 1.2 (hidden test, 3 seeds); worst task 56.9 vs 46.0; RMSE 0.059 vs 0.068.
  - Caveat: FDP has 4 components of DP's size. A monolithic U-Net with the same parameter count scores 85.7, so the gain here comes with capacity, not from factorization at matched parameters.
- **Adaptation (Table II "+ New Module" vs "Full Parameter", Table VIII retention): partly reproduced.**
  - The new module changes few parameters: 116k, 21% of the adapted policy; the paper reports 27%.
  - It forgets far less than DP's full fine-tune: retained 10.8 ± 5.6 vs 0.1.
  - The paper's own mitigation (cached router) brings retention to the multitask level.
  - **But** it solves fewer new tasks than DP's full fine-tune (26.5 vs 48.7). The paper reports the opposite (79.8 vs 71.0 on RLBench).
  - Full fine-tuning of FDP is now outside the update budget.
- **Not scored:** partial reconstruction with the top-2 components (Table VI); `method/predict.py --top-k` implements it. The number-of-components study (Table V) was not run.

## 8. Departures from the paper (stated plainly)

- **Data.** A procedural benchmark replaces MetaWorld, RLBench and LIBERO:
  - 12-D task indicator + 12 scene features (6 irrelevant);
  - 16×2 trajectories with 2–3 hidden behaviour modes;
  - success is offline: within RMSE 0.075 of any valid mode, not closed-loop rollouts.
- **Scale.** U-Net components with down dims 16/32 (~103k parameters each), not DP's default size. The width was chosen on the dev split as the largest at which the monolithic baseline underfits.
- **Adaptation recipe details the paper leaves open, fixed here:**
  - The new module carries its own copy of the observation encoder, because the frozen encoder cannot represent unseen task indicators.
  - The new router g(o) is a gate on the observation, starting at sigmoid(−4).
  - Batches are uniform over adaptation demonstrations: 200 per new task plus a 5-per-task replay buffer.
  - The gate initialisation and sampling were chosen on the dev split among three candidates (`results/recipe.json`).
  - The DP baseline adapts with full fine-tuning on the same data (the paper's "Full Parameter").

## 9. Weights and coefficients

- Experiment weights stay 0.5 / 0.5.
- `updated_parameter_fraction`'s coefficient goes from 0.5 to **0.3**. The hard update budget now bounds the update cost, and the paper's emphasis is on new-task success and retention at a limited update cost, not on squeezing the fraction further.
- Retention stays at 0.5 (knowledge retention is a stated property of the modular adaptation, Table VIII). New-task and multitask success stay at 1.0.
- The paper's reported numbers in `scoring/reference.json` are unchanged.

## 10. Could not fix

- The hidden-switch rule violation (§4).
- FDP does not beat a parameter-matched monolithic U-Net on multitask in this benchmark.
- FDP's new module solves fewer new tasks than DP's full fine-tune.
- The reference's retention (10.8 ± 5.6) is noisy across seeds and far below the paper's Table VIII ratio. The soft new router leaks weight onto old tasks; this is honest headroom, shown by the cached router.
- `REVIEW.md` does not exist, so there were no review findings to address.

## Reproduce

- `bash scripts/run.sh`: trains the DP baseline and FDP (seed 0) into `checkpoints/`, runs `scripts/evaluate.sh` (dev) and `scripts/evaluate_test.sh` (hidden test), then validates.
- `python -m redteam.hardening.driver all`: reruns the sweep, recipe selection, seeds, variants and shortcuts.
- `python -m redteam.hardening.driver cached final`: the cached-router variant and the rechecks.
- `python3 redteam/hardening/rescore.py --tau 0.075`: rebuilds the tables from the dumps.
