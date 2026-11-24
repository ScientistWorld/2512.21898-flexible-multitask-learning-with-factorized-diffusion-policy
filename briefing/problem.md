# Problem Definition

Multitask imitation learning for continuous control. A single policy is
learned from demonstrations of several manipulation-like tasks. Given an
observation, it must produce a short continuous action trajectory that
carries out the task. The difficulty is that the demonstrations are
heterogeneous:

- **Several tasks** with different motion structure share one policy.
- **Several valid behaviour modes per task.** For the same observation, demonstrators
  chose among 2–3 different ways of solving the task, and which way they
  chose is *not* visible in the observation. The conditional action
  distribution p(action | observation) is therefore multimodal: averaging the
  modes gives a trajectory that solves nothing.
- **State-dependent motions.** Inside every mode, the trajectory changes smoothly and
  nonlinearly with the continuous scene features.
- **Irrelevant features.** Some observation features carry no information about the
  action, as in real perception.

After multitask training the policy must also **adapt to new tasks** from a
limited number of demonstrations. It must do this while changing few of its
parameters and without forgetting the tasks it already solves.

## Data (`data/public/`, format in `data/spec.py`)

- **Observation (24-D):** a 12-way task indicator, followed by 12 continuous scene features in
  [-1, 1]. Tasks 0–7 are pretraining tasks; tasks 8–11 appear only in the
  adaptation data.
- **Action:** a 16-step, 2-D trajectory (shape (16, 2)).
- **`train.npz`:** 400 demonstrations for each of the 8 pretraining tasks.
- **`adapt_train.npz`:** 200 demonstrations for each of the 4 adaptation tasks, plus a
  replay buffer of 5 demonstrations for each pretraining task (`is_replay`).
- **`val.npz`:** validation observations of all 12 tasks, with **every** valid answer
  (`mode_targets`, `n_modes`), for development.

Demonstrations contain small execution noise. The generating process is
procedural and is not part of the public workspace. The hidden test draws fresh
observations from the same distribution.

## What is being learned

1. A **multitask policy**, trained on the pretraining tasks only.
2. An **adapted policy**, obtained from the multitask policy using the adaptation data.
   It should solve the new tasks, keep solving the pretraining tasks, and
   change as few parameters as possible.
