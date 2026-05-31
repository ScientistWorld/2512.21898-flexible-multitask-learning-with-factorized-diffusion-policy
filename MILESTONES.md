# Reproduction Milestones

**Current: secondary_claims**

## Progress Log

### [2026-05-31 13:22] - method_runs
- Implemented the paper's core FDP computation: multiple diffusion denoisers, observation-conditioned router weights, DDPM noise prediction loss on the weighted score sum, and iterative weighted-score sampling.
- Added a monolithic Diffusion Policy baseline and artifact-only evaluator.

### [2026-05-31 13:55] - core_claim
- Submitted and completed a managed job that trained DP and FDP on the procedural multitask imitation benchmark.
- FDP exceeded DP on multitask success and new-module adaptation while training only a subset of parameters during adaptation.

### [2026-05-31 13:58] - secondary_claims
- Added and validated component-pruning evaluation with top-2 routed components.
- Final reproduced scores cover multitask learning, reduced active-component inference, and new-module adaptation.
- `python validate.py --compare` passes with the final score artifacts.

## Stop Justification
- Completed at milestone `secondary_claims`.
