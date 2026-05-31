# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-05-31 13:30] - none
- Read the paper markdown and extracted the FDP algorithm, tasks, metrics, baselines, and reported numbers.
- Implemented the reproduction scaffold for a procedural multitask imitation benchmark, including FDP, a monolithic DP baseline, artifact-based evaluation, scoring targets, and container setup.
- Submitted first compute job to install dependencies and verify the method runs end-to-end.

### [2026-05-31 13:55] - method_runs
- CPU job trained the monolithic DP baseline, FDP, top-2 FDP reconstruction, and new-module FDP adaptation on the procedural benchmark.
- The paper's actual FDP computation executed end-to-end and wrote prediction artifacts.
- Validation failed only because `scores.json` contained extra diagnostic metrics not declared in `reference.json`; evaluator has been patched to keep diagnostics in `scoring/diagnostics.json`.

### [2026-05-31 14:00] - core_claim
- Patched evaluator rerun completed successfully and `python validate.py --compare` passed.
- FDP outperformed monolithic DP on the multitask procedural benchmark.
- FDP new-module adaptation outperformed the DP zero-shot baseline while training a much smaller parameter fraction, supporting the paper's central modular adaptation claim.

## Stop Justification
- Completed at milestone `core_claim`.
