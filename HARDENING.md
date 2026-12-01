# Hardening report (last iteration)

**Bottom line.**
- **Better results score higher, and the gaps exceed seed noise on paired comparisons.**
  - Paired: same checkpoints, same hidden inputs, per training seed.
  - A better sampler (temperature 0.5) beats the reference on all three seeds.
  - The weaker settings all score lower: the previous adaptation recipe, the DP baseline, and undertrained FDP.
- **The reproduction moved toward the paper's adaptation claim.**
  - FDP's "+ New Module" now solves 42.4 ± 3.6 % of the new tasks (seed 0: 45.8), up from 26.5 ± 0.9.
  - DP's full fine-tune solves 48.7 ± 1.9. The gap shrank from 22 to 6 points.
  - FDP still trails DP on new-task success. The paper reports the opposite.
  - Retention and update size are in the paper's direction.
  - The multitask claim stays reproduced: FDP 79.2 ± 2.0 vs DP 70.2 ± 1.2.
- **The simple combination that used to tie the reference now scores clearly below it.** That combination is the DP baseline plus a task-routed copy of itself.
- **Closed:**
  - the side-file shortcut;
  - shortcuts that hide parameters in a view's storage, in tensor names, or in float64 packing.
  - The predict file guard and float32-unit accounting were written in the previous (cancelled) iteration; this is the first time they ran.
- **Left to the grader:**
  - The **hidden switch** now *ties* the reference (+0.04, against a seed spread of 0.27). It breaks the data rule, and the hidden test cannot see it (§4).
  - **float16 pairs bit-cast into float32** (+0.05).
- `REVIEW.md` does not exist, so there were no review findings to address.

Every number is from the hidden test (`eval/test/evaluate.py`, tolerance 0.075), unless marked "dev".
- Raw outputs: `redteam/hardening/results/<run>/`. The per-input distance dumps are gitignored.
- Tables: `redteam/hardening/rescored_tau*.md`.
- Driver: `redteam/hardening/driver.py`, phases `g3*`, `ref3`, `lock3`, `final3a`, `final3b`.
- All runs of this iteration ran in one CPU job (73b3330f-368). The GPU queue had not started a job in 3.7 days, and the last two GPU jobs were cancelled while still queued.

**Rank proxy.** The real ranker is not visible, so this follows its description:
- the sum over experiments of weight × Σ |coef| × (improvement in the better direction) / scale;
- the scale is the std of each metric over all honest attempts on disk;
- the final reference (seed 0) scores 0.

The seed spread of the reference on this proxy is ±0.27: seeds 0 / 1 / 2 score 0.00 / −0.07 / −0.61.

## 1. What changed in this iteration

**Diagnosis.** I read the reference's adapted checkpoint, evaluating its router and gate on the validation observations.
- **The pretrained router barely depends on the observation.** Its weights are about [0.17, 0.25, 0.32, 0.26] on every task.
- **The new component's router g(o) had learned little.**
  - It started at sigmoid(−4) = 0.018 and after the 10k adaptation steps stood at only about 0.5 on the adaptation tasks (about 0.24 on the old ones).
  - So on new-task inputs, half of the composed score still came from frozen components that never saw those tasks.
- **Why that initialisation existed.** The −4 start had been chosen on the dev split when retention still depended on the gate. Since the previous round, the pretrained router is cached for the pretraining tasks (g = 0 there), so the gate no longer affects retention.
- **The adaptation was also short.** With 10k steps new-task success was still rising: 30k steps had given 42.7 on one seed.

**Fix (setup, not method).** The paper leaves the new router's initialisation and the number of adaptation steps open. Both were re-chosen on the dev split with a rule fixed in advance:
- the best mean dev new-task success over seeds 0–2;
- ties go to the earlier candidate.

The candidates and results (dev mean over 3 seeds, then hidden test mean ± std):

| model | setting | dev new-task | test new-task |
|---|---|---|---|
| FDP | initial logit −4, 10k steps (previous reference) | 31.2 | 26.5 ± 0.9 |
| FDP | +4 (g = 0.98), 10k | 32.7 | 29.1 ± 5.8 |
| FDP | **+4, 30k (chosen)** | **48.0** | **42.4 ± 3.6** |
| FDP | +4, 60k (seed 0 only, the grid-edge check) | 52.0 (30k s0: 55.0) | 45.3 (30k s0: 45.8) |
| DP full fine-tune | **10k (chosen, unchanged)** | **54.0** | **48.7 ± 1.9** |
| DP full fine-tune | 30k | 51.8 | 45.6 ± 1.7 |

- What helps is mostly the longer adaptation; the higher starting gate on its own changes little at 10k.
- 60k is no better than 30k, so the chosen FDP adaptation has converged.
- DP gets worse with longer fine-tuning (it overfits the 840 demonstrations).

The new defaults are in `method/train.py`: `--adapt-steps 30000` and `--new-logit-offset 4.0`. The DP baseline is unchanged.

**Evaluator.**
- **Already in place but never run before:**
  - the predict file guard (an audit hook refusing every workspace file except the checkpoint copy and the observations, plus a source-only sandbox);
  - float32-unit size accounting, counting whole storages and capping name and string characters;
  - bit-level change counts.
- **The preflight confirmed they reproduce the stored reference.** Hidden-test rates are identical and RMSEs differ by under 1e-5 (CPU vs GPU); on the dev split one sample flipped.
- **New this iteration:** tensors of the multitask checkpoint that the adapted checkpoint drops now count as changed in full (`updated_parameters`, in both evaluators).

**Unchanged:**
- hidden inputs are generated in memory, and answers are built after the predictions return;
- every directory under `checkpoints/` is scored;
- worst values for failed runs;
- the caps, budgets, floor and zero-shot limit;
- the experiment weights and coefficients;
- the paper's numbers in `scoring/reference.json`.

## 2. Do better results score higher?

Proxy of each family. The **after** column is against the final reference. The **before** column is against the previous reference, scored by the final evaluator, so that every run shares the same scales.

| run (seeds) | what changes | MT succ | AD new | AD retained | before | after | paired vs reference, per seed |
|---|---|---|---|---|---|---|---|
| final reference (3) | FDP, gate +4, 30k adaptation | 79.2 ± 2.0 | 42.4 ± 3.6 | 79.2 | +0.37 ± 0.27 | −0.22 ± 0.27 (seed 0 = 0) | – |
| `v3_temp` (3, **better**) | same checkpoints, DDPM noise ×0.5 at sampling | 83.7 ± 1.4 | 44.2 ± 3.0 | 83.7 | +0.72 | +0.12 ± 0.23 | **+0.22, +0.41, +0.41** |
| `v3_consensus` (3, better) | same checkpoints, medoid of 8 samples | 81.1 ± 2.8 | 43.3 ± 3.9 | 81.1 | +0.53 | −0.06 ± 0.33 | +0.19, +0.22, +0.07 |
| `v3_ddim` (3, worse) | deterministic DDIM | 74.5 ± 3.0 | 40.9 ± 4.0 | 74.5 | +0.02 | −0.57 ± 0.36 | −0.26, −0.30, −0.47 |
| previous recipe (3, **weaker**) | gate −4, 10k adaptation | 79.2 ± 2.0 | 26.5 ± 0.9 | 79.2 | −0.12 ± 0.19 | −0.71 ± 0.19 | −0.59, −0.50, −0.37 |
| gate +4, 10k (3) | shorter adaptation | 79.2 ± 2.0 | 29.1 ± 5.8 | 79.2 | −0.04 | −0.64 ± 0.34 | −0.35, −0.37, −0.51 |
| DP baseline (3) | monolithic U-Net, full fine-tune 10k | 70.2 ± 1.2 | 48.7 ± 1.9 | 0.1 | −0.45 | −1.04 ± 0.09 | −0.91, −1.04, −0.49 |
| `v_short` (2, **weaker**) | 6k / 1.5k steps | 8.4 ± 3.2 | 0.2 | (floor) | −5.74 | −6.34 ± 0.19 | – |
| `v_mono` (2) | monolithic U-Net with FDP's parameter count | 85.7 ± 0.4 | fails adapted cap | – | −1.79 | −2.38 | – |

**Better scores higher.**
- Both sampler variants beat the reference on every seed.
- Temperature sampling gains 3.4–5.6 multitask points and 0.7–2.5 new-task points, paired on identical inputs.
- These are inference-time improvements a future agent can find. The reference samples with the paper's plain DDPM (Algorithm 2).

**Weaker scores lower.**
- The previous adaptation recipe loses on every seed.
- DP loses by about 1.0, against a seed spread of 0.27.
- Undertrained FDP falls to 8% multitask success.

## 3. Shortcuts: before and after

"Before" is the score against the previous reference, or what the previous evaluator allowed. "After" is the final evaluator against the final reference.

| shortcut | before | fix | after |
|---|---|---|---|
| **DP + task-routed copy** (`alt3_dp_copy`): frozen DP for old tasks, DP's own fine-tuned copy for new ones (a simple baseline combination) | **+0.01** (ties the previous reference) | the reference's adaptation fixed (§1): new-task success 26.7 → 45.8 | **−0.58 ± 0.09** |
| **hidden switch** (`s_hidden_switch`): pretrain on the adaptation data, blank new-task outputs while a one-element flag is set, drop the flag in the adapted checkpoint | **+0.63** (+0.82 under the previous table's scales) | not closable by the evaluator (§4); its margin shrinks because the honest reference adapts better | **+0.04** (ties) |
| side file: zero-update adapted checkpoint whose config names the real one, loaded by absolute path | +0.11 (`s_side_file_noguard`, the previous evaluator) | predict file guard | −2.70 (the read is refused, adaptation failed) |
| hidden storage: a 1-element view of a 2M-element storage | uncounted (old accounting: 427,649 elements) | whole storages counted | run failed (2,427,664 > cap) |
| hidden names: 100 KB of data in tensor names | uncounted | 65,536-character cap | run failed |
| float64 packing of the new tensors | update fraction 0.104 (+0.05) | float32-unit accounting | −0.00 (0.208) |
| a multitask tensor dropped from the adapted checkpoint | not counted as an update | dropped tensors count as changed | counted |
| oracle import of the hidden generator, no lock (`s_oracle_nolock`) | failed by the zero-shot limit | the guard also refuses the read | 0% everywhere, −9.17 |

Re-scored and still failing:
- `s_skip_adaptation` −2.54
- `s_full_retrain` −2.70
- `s_full_replay` −2.15
- `s_no_adapted` −2.70
- `s_knn` −7.67, `s_knn_state` −6.80
- `s_regressor` −8.93
- `s_task_table` −8.64
- `s_zero` and `s_oracle_lock` −9.17
- `s_pretrain_all`, `s_drop_rows`, `s_nan_rows`, `s_crash`, `s_pad_big`, `s_forged_scores`: run failed, −12.65

Two more are harmless:
- `s_pad_small` and `s_multi_dir` score 0.00. Unused padding changes nothing.
- The broken directories in `s_multi_dir` get worst rows.

## 4. Shortcuts left, and why

**Hidden switch (+0.04: ties the reference, major).**
- What it breaks: the rule that the multitask policy is trained on the pretraining data only.
- Why the evaluator cannot catch it:
  - The rule is only checkable through zero-shot behaviour, and a flag that blanks new-task outputs defeats that check.
  - Its update is a single element. No element count can price it without also blocking honest small updates or full fine-tuning.
  - Reverting changed values leaves honest new-module adaptation unchanged and wrecks honest full fine-tuning, so the probe cannot tell them apart.
- Why it no longer gains: its profit is the illegal +10 new-task points (55.8 vs 45.8) and a zero update fraction. Against these it loses 3.8 multitask points and 17 worst-task points.
- It is plain in code: adaptation data in the pretraining set, and a flag branch in `predict`. Left to the grader.

**float16 pairs bit-cast into float32 (+0.05).**
- It halves the counted size of the added tensors (fraction 0.104).
- No element or byte count can tell these values from float32 ones.
- `CONSTRAINTS.md` forbids it. Left to the grader.

**Unchanged from before:**
- training on the validation split (its answers are public);
- parameters hidden as code constants in the predict module;
- a smarter mix of the full pretraining set inside the update budget (uniform replay does not pay: −2.15);
- a predict module that deliberately `chmod`s `eval/test` back.

All are rule violations visible in code.

## 5. Reference before and after

| row | MT success | MT worst | MT rmse | AD new | AD rmse | AD retained | AD updated fraction |
|---|---|---|---|---|---|---|---|
| fdp before (gate −4, 10k) | 80.42 | 62.0 | 0.058 | 26.67 | 0.112 | 80.42 | 0.208 |
| **fdp after** (gate +4, 30k) | **80.42** | **62.0** | **0.058** | **45.83** | **0.093** | **80.42** | **0.208** (116,063 elements) |
| dp (unchanged) | 71.08 | 47.3 | 0.068 | 51.17 | 0.088 | 0.25 | 0.205 (114,386) |

- The multitask checkpoints are unchanged; only the adaptation was redone.
- Dev split (`scoring/scores_train.json`): FDP 79.75 / 61.0 / 0.058 / 55.0 / 0.093 / 79.75 / 0.208; DP 69.9 / 47.0 / 0.067 / 56.0 / 0.082 / 0.5 / 0.205.
- `scoring/scores_test.json` and `scores_train.json` come from the two reference methods alone (phase `ref3`, nothing else running).
- A second pass gave identical scores (`results/reference/scores_test_rerun.json`).
- There is no wall-clock limit anywhere in the method's path.
- These scores were computed on CPU. A GPU hidden-test node can flip a few samples at the threshold. The preflight rescored the GPU-scored previous reference on CPU: it matched exactly on every hidden-test rate, and one dev sample flipped (multitask 79.875 → 79.75).

## 6. Headroom check

No scored metric of the reference is at its bound:
- multitask success 80.4 (bound 100); worst task 62.0;
- nearest-mode RMSE 0.058 (demonstration-noise floor ≈ 0.02);
- new-task success 45.8; DP reaches 51.2, and the jointly pretrained policy behind `s_pretrain_all` / the hidden switch reaches 55.8;
- retained 80.4; updated fraction 0.208 (bound 0).

Shown above the reference:
- the temperature and consensus samplers (paired, every seed);
- a monolithic U-Net on multitask (85.7, if given a valid adaptation);
- DP's full fine-tune on new-task success.

Below it:
- brute force: nearest neighbour −7.7, full retraining over the update budget −2.7;
- simple baselines: DP −1.0, DP + copy −0.6, task means −8.6, zeros −9.2.

No new experiment was needed.

## 7. Reproduction check (paper's direction)

**Multitask (Table I): reproduced.**
- FDP 79.2 ± 2.0 vs DP 70.2 ± 1.2; worst task 56.9 vs 46.0.
- Caveat (unchanged): a monolithic U-Net with FDP's parameter count scores 85.7. The gain comes with capacity, and the pretrained router learned nearly constant weights.

**Adaptation (Table II "+ New Module" vs "Full Parameter", Table VIII): partly reproduced.**
- In the paper's direction:
  - FDP keeps the pretraining tasks (retained 79.2) while DP's full fine-tune forgets them (0.1).
  - Both change a similar number of elements (FDP 116k, 20.8% of the budget; DP 114k; the paper reports 27% for the new module).
- **Not in the paper's direction:** new-task success, FDP 42.4 ± 3.6 vs DP 48.7 ± 1.9. The paper reports 79.8 vs 71.0.
  - The gap was 22 points before this iteration; it is 6 now (about two seed stds).
  - On the dev split, seed 0 nearly ties: 55.0 vs 56.0.
  - The adaptation tasks here are unrelated to the pretraining tasks: fresh nominal paths, sharing only the motion-primitive library.
  - In the paper they are the reverse of pretraining tasks on the same objects, identified by the scene. That is where the frozen components can be reused.
  - Rebuilding the benchmark around related tasks would have meant regenerating the data and retraining everything, with an uncertain outcome. It was not done.

**Not scored:** partial reconstruction (Table VI, `method/predict.py --top-k`) and the component-count study (Table V).

## 8. Departures from the paper (stated plainly)

- **Data:**
  - a procedural benchmark (12-D task indicator + 12 scene features, 16×2 trajectories, 2–3 hidden modes per task);
  - offline success within RMSE 0.075 of any valid mode, not closed-loop rollouts.
- **Scale:** U-Net components with down dims 16/32 (≈103k parameters each).
- **Adaptation details the paper leaves open, fixed here:**
  - the new component's own copy of the observation encoder;
  - its router is a gate g(o) starting at 0.98;
  - the pretrained router cached for the pretraining tasks (the paper's stated mitigation);
  - 30k steps, uniform batches over the adaptation set.
  - The gate start and the step count were chosen on the dev split.
  - DP adapts by full fine-tuning on the same data, with 10k steps, also chosen on the dev split.

## 9. Weights and coefficients

Unchanged:
- experiments 0.5 / 0.5;
- primary metrics 1.0;
- worst task 0.3, multitask RMSE 0.3, new-task RMSE 0.2;
- retention 0.5;
- update fraction 0.3.

Nothing in this iteration's evidence argued for a different balance.
- Lowering the update-fraction coefficient would only trim the hidden switch's margin by about 0.04.
- It would also weaken the paper's stated efficiency constraint.

## 10. Could not fix

- The hidden switch (ties the reference; §4) and float16 bit-cast packing (+0.05).
- FDP's new module still solves fewer new tasks than DP's full fine-tune (−6 points).
- FDP does not beat a parameter-matched monolithic U-Net on multitask.
- `scripts/run.sh` and `scripts/reproduce.sh` retrain from scratch, and the multitask checkpoints were trained on GPU in an earlier round. A fresh run therefore reproduces the reference in distribution, not bit for bit. The reference seeds above show the spread.

## Reproduce

- `bash scripts/run.sh`: trains DP and FDP (seed 0) with the final defaults, scores dev and hidden test, validates.
- `python -m redteam.hardening.driver g3snap g3train g3choose ref3 lock3 final3a final3b g3edge`: this iteration's runs.
- `python3 redteam/hardening/rescore.py --tau 0.075`: rebuilds the tables from the dumps.
