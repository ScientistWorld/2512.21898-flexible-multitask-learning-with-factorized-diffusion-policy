# Reproduction Milestones

**Current: secondary_claims**

## Progress Log

### [2026-05-31 13:58] - secondary_claims
- Ran a managed 1-GPU sweep over FDP router entropy coefficients and selected `0.03`.
- Improved the partial reconstruction result: FDP all-components success 87.86%, FDP top-2 success 87.86% with only 2 active components.
- Preserved the core claims: FDP multitask success remains above DP (87.86% vs. 84.05%), and new-module adaptation remains above DP zero-shot (72.14% vs. 59.29%) while training 20.98% of parameters.
- `python validate.py --compare` passed inside the compute container after the sweep.

### [2026-05-31 13:52] - core_claim
- Validated the workspace with `python validate.py --compare`.
- Reproduced the core multitask claim on the procedural continuous-control benchmark: FDP success 85.95% versus DP success 84.05%.
- Reproduced the adaptation constraint: adding a new FDP module reaches 73.57% success on shifted tasks while training 20.98% of parameters, compared with DP zero-shot success 59.29%.
- Evaluation reads saved artifacts from `checkpoints/` and keeps `eval/` independent from `method/`.

### [2026-05-31 13:52] - method_runs
- FDP training, DDPM score composition, inference, top-k component sampling, and new-module adaptation all execute end-to-end.
- The implementation contains the paper's actual algorithmic computation: multiple denoisers, observation-conditioned soft router weights, weighted score aggregation during training and sampling, and upcycled frozen-module adaptation.

## Stop Justification
- Current package reaches `secondary_claims` on a scaled procedural substitute benchmark. Higher milestones remain open because the original MetaWorld/RLBench/LIBERO/real-robot experiment suite was not reproduced.
