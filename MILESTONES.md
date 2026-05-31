# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-05-31 13:52] - core_claim
- Validated the workspace with `python validate.py --compare`.
- Reproduced the core multitask claim on the procedural continuous-control benchmark: FDP success 85.95% versus DP success 84.05%.
- Reproduced the adaptation constraint: adding a new FDP module reaches 73.57% success on shifted tasks while training 20.98% of parameters, compared with DP zero-shot success 59.29%.
- Evaluation reads saved artifacts from `checkpoints/` and keeps `eval/` independent from `method/`.

### [2026-05-31 13:52] - method_runs
- FDP training, DDPM score composition, inference, top-k component sampling, and new-module adaptation all execute end-to-end.
- The implementation contains the paper's actual algorithmic computation: multiple denoisers, observation-conditioned soft router weights, weighted score aggregation during training and sampling, and upcycled frozen-module adaptation.

## Stop Justification
- Current package reaches `core_claim` on a scaled procedural substitute benchmark. Higher milestones remain open because the original MetaWorld/RLBench/real-robot experiments were not reproduced.
