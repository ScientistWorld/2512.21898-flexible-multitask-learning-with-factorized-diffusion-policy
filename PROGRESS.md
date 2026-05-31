# Progress

## What Works

- Paper analysis and briefing files are filled in.
- `method/` implements the paper's FDP computation: multiple diffusion denoisers, observation-conditioned router, weighted score aggregation during DDPM training and sampling, top-k component sampling, and new-module adaptation with frozen old components.
- `baseline/` implements a monolithic Diffusion Policy baseline.
- `eval/` scores saved prediction artifacts and does not import from `method/`.
- `python validate.py` passes before the first submitted job.
- Audit on 2026-05-31 confirmed that the implementation is recognizable as the paper's FDP algorithm rather than a generic output regressor.

## Results

The first CPU job produced real artifacts but failed final validation because
diagnostic metrics were written into `scores.json`.

- Multitask synthetic success: DP 84.05%, FDP 85.95%.
- Top-k reconstruction: all components 85.95%, top-2 components 39.76%.
- New-module adaptation: DP zero-shot 59.29%, FDP new module 73.57% while
  training 20.98% of parameters.

These results establish `method_runs`. The adaptation result supports the core
claim, but the validation fix must run before claiming `core_claim`.

## Remaining

- Run the patched evaluator to produce a valid `scoring/scores.json`.
- If validation passes, promote to `core_claim`; otherwise fix the next issue and resubmit.
- Improve the component-pruning result if budget allows.

## Issues

- Original robot benchmarks are too large for a first-pass reusable reproduction in this environment, and no paper code link was present in the markdown.
- Local login-node Python is missing NumPy, so only syntax checks and repository validation were run locally; actual execution is submitted through the managed container setup.
- No prior job logs or score artifacts were found during the continuation audit, so the current milestone remains `none` until a submitted job completes successfully.
- `validate.py --compare` rejects score files with metrics absent from
  `reference.json`; the evaluator now writes only declared metrics to
  `scores.json` and moves diagnostics to `scoring/diagnostics.json`.

## Deviations from Paper

- The paper evaluates on MetaWorld, RLBench, LIBERO, and real robot tasks. This reproduction uses a deterministic procedural continuous-control substitute with multiple task families and shifted adaptation tasks. The substitution keeps the imitation-learning structure, continuous trajectory outputs, multitask setting, and adaptation protocol while avoiding large simulator and robot-data dependencies.
- The paper uses image and joint-angle observations with U-Net diffusion modules. This reproduction uses compact MLP denoisers over low-dimensional observations and flattened short trajectories. The FDP algorithmic computation is unchanged: DDPM noise prediction, multiple components, router weights, and weighted score composition.
