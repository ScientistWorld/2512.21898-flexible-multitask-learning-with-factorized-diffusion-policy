# Progress

## What Works

- Paper analysis and briefing files are filled in.
- `method/` implements the paper's FDP computation: multiple diffusion denoisers, observation-conditioned router, weighted score aggregation during DDPM training and sampling, top-k component sampling, and new-module adaptation with frozen old components.
- `baseline/` implements a monolithic Diffusion Policy baseline.
- `eval/` scores saved prediction artifacts and does not import from `method/`.
- `python validate.py` passes before the first submitted job.
- Audit on 2026-05-31 confirmed that the implementation is recognizable as the paper's FDP algorithm rather than a generic output regressor.

## Results

No reproduced scores yet. No checkpoint or score artifacts were present at the
start of this continuation, so the next submitted job will run baseline
training, FDP training, adaptation, evaluation, and `validate.py --compare`.

## Remaining

- Inspect the first job results and fix any runtime issues.
- If the method runs but the claim is not supported, adjust training scale or synthetic task difficulty and resubmit.
- After scores support the core claim, update `scoring/scores.json`, milestone status, and final documentation.

## Issues

- Original robot benchmarks are too large for a first-pass reusable reproduction in this environment, and no paper code link was present in the markdown.
- Local login-node Python is missing NumPy, so only syntax checks and repository validation were run locally; actual execution is submitted through the managed container setup.
- No prior job logs or score artifacts were found during the continuation audit, so the current milestone remains `none` until a submitted job completes successfully.

## Deviations from Paper

- The paper evaluates on MetaWorld, RLBench, LIBERO, and real robot tasks. This reproduction uses a deterministic procedural continuous-control substitute with multiple task families and shifted adaptation tasks. The substitution keeps the imitation-learning structure, continuous trajectory outputs, multitask setting, and adaptation protocol while avoiding large simulator and robot-data dependencies.
- The paper uses image and joint-angle observations with U-Net diffusion modules. This reproduction uses compact MLP denoisers over low-dimensional observations and flattened short trajectories. The FDP algorithmic computation is unchanged: DDPM noise prediction, multiple components, router weights, and weighted score composition.
