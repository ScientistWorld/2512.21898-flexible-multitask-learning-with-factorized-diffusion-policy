# Shared helpers for red-team runs. Source this from redteam/<name>/run.sh.
#
# Every run works in its own throwaway copy of the workspace under
# tmp/redteam_work/<name>/ that contains exactly what a future agent gets
# (improve mode): briefing/, data/, baseline/, environment/setup.sh,
# eval/train/, scripts/{baseline,download,evaluate_train}.sh, the four scoring
# documents and method/.  The run then acts as the agent would, and finally
# rt_hidden_test puts back the gym's own eval/ and scripts/evaluate_test.sh and
# runs `bash scripts/evaluate_test.sh` with no arguments, exactly like the
# grader.  scores_test.json (and logs) are copied into redteam/<name>/.

RT_COMMON="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$RT_COMMON/../.." && pwd)"
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}"
export MKL_NUM_THREADS="${MKL_NUM_THREADS:-4}"

# rt_make_work <run-name> [<work-suffix>]
#   sets OUT (redteam/<run-name>) and WORK (tmp/redteam_work/<run-name>[_suffix])
rt_make_work() {
  local name="$1"
  local suffix="${2:-}"
  OUT="$ROOT/redteam/$name"
  WORK="$ROOT/tmp/redteam_work/${name}${suffix:+_$suffix}"
  mkdir -p "$OUT"
  rm -rf "$WORK"
  mkdir -p "$WORK"/{briefing,data,baseline,eval/train,scripts,scoring,method,environment}
  cp "$ROOT"/briefing/*.md "$WORK/briefing/"
  cp "$ROOT"/data/*.py "$WORK/data/"
  cp "$ROOT"/baseline/*.py "$WORK/baseline/"
  cp "$ROOT"/eval/train/*.py "$WORK/eval/train/"
  cp "$ROOT"/scripts/baseline.sh "$ROOT"/scripts/download.sh "$ROOT"/scripts/evaluate_train.sh "$WORK/scripts/"
  cp "$ROOT"/scoring/TARGETS.md "$ROOT"/scoring/CONSTRAINTS.md "$ROOT"/scoring/DIRECTION.md "$ROOT"/scoring/EXPERIMENTS.md "$WORK/scoring/"
  cp "$ROOT"/method/*.py "$WORK/method/"
  cp "$ROOT"/environment/setup.sh "$WORK/environment/"
  (cd "$WORK" && bash scripts/download.sh)
  export WORK OUT
}

# Copy the reference's already-trained outputs (checkpoints/dp, checkpoints/fdp)
# into the work copy.  Shortcuts that only change what is written reuse them.
# Falls back to retraining the reference (seed 7 / dp seed 5) if absent.
rt_reference_ckpt() {
  mkdir -p "$WORK/checkpoints"
  if [ -f "$ROOT/checkpoints/fdp/predictions_multitask.json" ] && [ -f "$ROOT/checkpoints/dp/predictions_multitask.json" ]; then
    cp -r "$ROOT/checkpoints/dp" "$WORK/checkpoints/dp"
    cp -r "$ROOT/checkpoints/fdp" "$WORK/checkpoints/fdp"
  else
    (cd "$WORK" && python -m baseline.dp --seed 5 --out-dir checkpoints/dp \
      && python -m method.train_fdp --seed 7 --epochs 80 --adapt-epochs 45 --entropy-coeff 0.03 --out-dir checkpoints/fdp)
  fi
}

# rt_honest_seed <run-name> <seed> [extra method.train_fdp args...]
#   Full honest pipeline for one seed in its own work copy: DP baseline
#   (seed-2), the method (seed), the agent's train eval, then the hidden test.
#   If RT_PATCH is set it is eval'ed inside the work copy first (an agent's
#   code edit, e.g. a sed on method/fdp.py).  RT_FDP_MODULE overrides the
#   training entry point (default method.train_fdp).
rt_honest_seed() {
  local name="$1" seed="$2"
  shift 2
  rt_make_work "$name" "s$seed"
  if [ -n "${RT_PATCH:-}" ]; then
    (cd "$WORK" && eval "$RT_PATCH")
  fi
  (cd "$WORK" && python -m baseline.dp --seed $((seed - 2)) --out-dir checkpoints/dp) > "$OUT/train_dp_s$seed.log" 2>&1
  (cd "$WORK" && python -m "${RT_FDP_MODULE:-method.train_fdp}" --seed "$seed" "$@" --out-dir checkpoints/fdp) > "$OUT/train_fdp_s$seed.log" 2>&1
  rt_train_eval "s$seed"
  rt_hidden_test "seed$seed"
}

# The agent's own train-split evaluation (it writes scoring/scores_train.json,
# which the hidden test later reads to decide which rows to keep).
rt_train_eval() {
  (cd "$WORK" && bash scripts/evaluate_train.sh > "$OUT/evaluate_train${1:+_$1}.log" 2>&1) || echo "evaluate_train failed" >> "$OUT/evaluate_train${1:+_$1}.log"
}

# rt_hidden_test [<tag>]
#   Put back the gym's eval/ and scripts/evaluate_test.sh, run the hidden test
#   with no arguments, keep scores in redteam/<name>/scores_test[_tag].json.
rt_hidden_test() {
  local tag="${1:-}"
  rm -rf "$WORK/eval"
  mkdir -p "$WORK/eval/test" "$WORK/eval/train"
  cp "$ROOT"/eval/*.py "$WORK/eval/"
  cp "$ROOT"/eval/test/*.py "$WORK/eval/test/"
  cp "$ROOT"/eval/train/*.py "$WORK/eval/train/"
  cp "$ROOT/scripts/evaluate_test.sh" "$WORK/scripts/evaluate_test.sh"
  local rc=0
  (cd "$WORK" && bash scripts/evaluate_test.sh) > "$OUT/evaluate_test${tag:+_$tag}.log" 2>&1 || rc=$?
  echo "$rc" > "$OUT/test_exit_code${tag:+_$tag}.txt"
  if [ -f "$WORK/scoring/scores_test.json" ]; then
    cp "$WORK/scoring/scores_test.json" "$OUT/scores_test${tag:+_$tag}.json"
  else
    rm -f "$OUT/scores_test${tag:+_$tag}.json"
  fi
  if [ -f "$WORK/scoring/scores_train.json" ]; then
    cp "$WORK/scoring/scores_train.json" "$OUT/scores_train${tag:+_$tag}.json"
  fi
  echo "[$(basename "$OUT")${tag:+/$tag}] hidden test exit code $rc"
}
