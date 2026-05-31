# Progress

## What Works

- Paper analysis and briefing files are filled in.
- `method/` implements the paper's FDP computation: multiple diffusion denoisers, observation-conditioned router, weighted score aggregation during DDPM training and sampling, top-k component sampling, and new-module adaptation with frozen old components.
- `baseline/` implements a monolithic Diffusion Policy baseline.
- `eval/` scores saved prediction artifacts and does not import from `method/`.
- `python validate.py` passes before the first submitted job.
- Audit on 2026-05-31 confirmed that the implementation is recognizable as the paper's FDP algorithm rather than a generic output regressor.
- `python validate.py --compare` passes with reproduced score artifacts.

## Results

The validated reproduced scores are in `scoring/scores.json`; additional
diagnostics are in `scoring/diagnostics.json`.

- Multitask synthetic success: DP 84.05%, FDP 85.95%.
- Top-k reconstruction: all components 85.95%, top-2 components 39.76%.
- New-module adaptation: DP zero-shot 59.29%, FDP new module 73.57% while
  training 20.98% of parameters.

These results establish `core_claim` on the procedural substitute benchmark.
The component-pruning result is weaker than the paper's reported retention, so
that secondary claim remains incomplete.

## Remaining

- Improve the component-pruning result if continuing beyond `core_claim`.
- Scale the benchmark closer to the original robot suites if simulator setup and data acquisition become available.

## Issues

- Original robot benchmarks are too large for a first-pass reusable reproduction in this environment, and no paper code link was present in the markdown.
- Local login-node Python is missing NumPy, so only syntax checks and repository validation were run locally; actual execution is submitted through the managed container setup.
- No prior job logs or score artifacts were found during the continuation audit, so the current milestone remains `none` until a submitted job completes successfully.
- `validate.py --compare` rejects score files with metrics absent from
  `reference.json`; the evaluator now writes only declared metrics to
  `scores.json` and moves diagnostics to `scoring/diagnostics.json`.
- The top-2 reconstruction run drops more than in the paper, likely due to weak
  component specialization in this compact MLP reproduction.

## Deviations from Paper

- The paper evaluates on MetaWorld, RLBench, LIBERO, and real robot tasks. This reproduction uses a deterministic procedural continuous-control substitute with multiple task families and shifted adaptation tasks. The substitution keeps the imitation-learning structure, continuous trajectory outputs, multitask setting, and adaptation protocol while avoiding large simulator and robot-data dependencies.
- The paper uses image and joint-angle observations with U-Net diffusion modules. This reproduction uses compact MLP denoisers over low-dimensional observations and flattened short trajectories. The FDP algorithmic computation is unchanged: DDPM noise prediction, multiple components, router weights, and weighted score composition.
