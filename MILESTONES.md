# Reproduction Milestones

**Current: secondary_claims**

## Progress Log

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and limited-update adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated reduced-budget inference evaluation.
- Final reproduced scores cover multitask learning, reduced-budget inference, and limited-update adaptation.
- `python validate.py --compare` passes with the final score artifacts.

### [2026-05-31 14:02] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus`.
- Found and fixed a reproducibility issue where `scripts/reproduce.sh` did not pass the entropy coefficient used for the final validated FDP artifacts.
- Submitted a fresh reproduction job to verify the fixed end-to-end script before restoring `secondary_claims`.

### [2026-05-31 14:05] - secondary_claims
- Fresh CPU test job `a4a22e28-498` ran `scripts/reproduce.sh` end to end and exited successfully.
- Regenerated scores support multitask learning, reduced-budget inference, and limited-update adaptation.
- `python validate.py --compare` passed inside the managed container after regeneration.

### [2026-05-31 14:24] - secondary_claims
- Audited the reusable score contract and expanded `scoring/scores.json` to include declared trajectory RMSE, worst-task success, and task-balance metrics.
- Prepared a CPU validation submission to regenerate scores through `scripts/evaluate.sh` and run `python validate.py --compare` in the managed container.

### [2026-05-31 14:31] - secondary_claims
- Completed final verification of folder structure, method-agnostic documentation, scoring contract, and reusable evaluator behavior.
- Applied cleanup for generated logs and clarified documentation without changing the validated milestone.

### [2026-05-31 14:34] - secondary_claims
- Re-read the paper summary and sub-agent extraction against the implementation.
- Confirmed `python validate.py --compare` still passes and the managed-container-only NumPy dependency is already declared in `environment/setup.sh`.
- Left the workspace at the completed `secondary_claims` milestone.

### [2026-05-31 14:40] - secondary_claims
- Final verifier pass renamed method-specific score surfaces to method-neutral experiment and metric names.
- Confirmed `python validate.py --compare`, Python byte-compilation, and method-agnostic documentation leak checks pass.
- Left the workspace at the completed `secondary_claims` milestone.

### [2026-12-01] - secondary_claims (last hardening iteration)
- Adaptation setup re-chosen on the dev split under the cached router: the new router starts at g = 0.98 and adapts for 30k steps (60k is no better). FDP new-task success on the hidden test rose from 26.5 ± 0.9 to 42.4 ± 3.6 (seed 0: 45.8), against DP's full fine-tune at 48.7 ± 1.9; retention 79.2 vs 0.1; multitask 79.2 ± 2.0 vs 70.2 ± 1.2.
- The final evaluators ran for the first time: the predict file guard, float32-unit accounting, and dropped tensors counted as updates. They closed the side-file, hidden-storage, hidden-names and float64-packing shortcuts; the DP + task-routed copy now scores below the reference.
- Left to the grader: the hidden switch (now ties the reference) and float16 bit-cast packing. See HARDENING.md.

## Stop Justification
- Completed at milestone `secondary_claims`.
