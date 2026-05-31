# Train/Test Evaluation Design Notes

## Checks Performed

- Checked `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh` side by side. Train invokes `eval.train.evaluate`; test invokes `eval.test.evaluate`.
- Checked that the test script writes `scoring/scores_test.json` and the train script writes `scoring/scores_train.json`.
- Grepped for train/test cross-imports, paper-agreement metric names, and accidental `scores.json` writes in the split evaluators and wrappers.
- Confirmed `scoring/scores_train.json` and `scoring/scores_test.json` are absent.
- Ran `bash -n` on both split wrapper scripts and validated `scoring/reference.json` as JSON.

## Changes Made

- Added task-stratified robustness metrics to both `eval/train/evaluate.py` and `eval/test/evaluate.py`:
  - `worst_task_success_rate`
  - `task_success_std`
- Added those metrics to the score output for multitask learning, component pruning, and new-module adaptation.
- Updated `scoring/reference.json` so every active metric has `higher_is_better`, `coefficient`, and `description`.
- Kept the split artifact-based: both slices rescore saved prediction JSON files and do not import or rerun `method/`.

## Anti-Shortcut Rationale

The first-pass split already used alternating examples within each task group, which gives the hidden test slice a direct way to catch methods that tune artifact order or visible examples. The added per-task metrics make the score harder to game by improving only easy task families or sacrificing one held-out task while preserving aggregate success. A genuine method improvement should keep train and test close on aggregate success, trajectory error, worst-task success, and task balance.

## Runtime Concerns For Runner Iteration

- The split relies on prediction artifacts containing `task_id`. If a future method omits `task_id`, the aggregate metrics still score, but the new per-task metrics will be absent and should be treated as a format problem.
- The train/test slices are lightweight because they rescore existing prediction JSON artifacts. The runner should still confirm the method writes `pred`, `target`, and `task_id` consistently for multitask, top-2 pruning, and adaptation artifacts.
- The top-level legacy evaluator `eval/evaluate_predictions.py` is outside this train/test pass and was not edited; this iteration focused on `eval/train/` and `eval/test/`.

## Runner Iteration Results

- Job `81442ed0-a20` completed successfully and wrote `scoring/scores_train.json`, `scoring/scores_test.json`, `scoring/diagnostics_train.json`, and `scoring/diagnostics_test.json`.
- Both train and test contain all three reference experiments: multitask learning, component pruning, and new-module adaptation.
- Method identifiers and scored metric keys match exactly between train and test for every experiment.
- The split is not byte-identical: success-rate gaps are 0.0 to 4.29 percentage points, trajectory-RMSE gaps are 0.008 to 0.020 for FDP variants, and worst-task/task-balance metrics expose larger held-out shifts.
- No active metric is a paper-agreement, wall-clock, throughput, or runtime metric. Constraint metrics remain machine-independent: active components for pruning and trainable-parameter fraction for adaptation.
- Some held-out success rates tie at 85.71%, but the paired RMSE and per-task robustness metrics still distinguish the methods and slices, so the score files are not saturated as a whole.
