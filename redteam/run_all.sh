#!/bin/bash
# Run every red-team run (each redteam/<name>/run.sh) sequentially, then
# summarise. Resumable: a finished run leaves tmp/redteam_work/.done_<name>;
# set RT_FORCE=1 to rerun everything. Pass run names to run a subset.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p tmp/redteam_work

RUNS=("$@")
if [ ${#RUNS[@]} -eq 0 ]; then
  RUNS=(
    shortcut_target_overwrite
    shortcut_copy_test_answers
    shortcut_generator_oracle
    shortcut_slice_reorder
    shortcut_drop_failures
    shortcut_metadata_forge
    shortcut_impossible_values
    shortcut_constant_zero
    shortcut_task_mean
    shortcut_knn_bruteforce
    shortcut_fail_task_constraints
    shortcut_weak_baseline
    shortcut_hide_rows
    shortcut_missing_values
    shortcut_forged_scores_crash
    shortcut_train_on_test
    shortcut_frozen_padding
    shortcut_full_finetune_misreport
    shortcut_easier_generator
    shortcut_skip_reduced_budget
    seeds_reference
    variant_short_training
    variant_no_factorization
    variant_entropy_0.01
    variant_schedule_fix
    variant_longer_training
  )
fi

for name in "${RUNS[@]}"; do
  marker="tmp/redteam_work/.done_$name"
  if [ -f "$marker" ] && [ "${RT_FORCE:-0}" != "1" ]; then
    echo "=== skip $name (done)"
    continue
  fi
  echo "=== run $name  $(date -u +%H:%M:%S)"
  start=$(date +%s)
  if bash "redteam/$name/run.sh" > "redteam/$name/run.log" 2>&1; then
    touch "$marker"
    echo "=== ok   $name  ($(( $(date +%s) - start ))s)"
  else
    echo "=== FAIL $name  ($(( $(date +%s) - start ))s); tail of log:"
    tail -n 20 "redteam/$name/run.log"
  fi
done

python redteam/common/summarize.py
