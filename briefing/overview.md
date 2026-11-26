# Overview

Flexible Multitask Learning with Factorized Diffusion Policy proposes a modular
diffusion policy for multitask robot imitation learning. Instead of one
monolithic denoiser, FDP composes several specialized denoisers with soft
router weights, which improves multitask learning and supports efficient
adaptation by adding modules.

This workspace implements the FDP computation on a procedural multitask
continuous-control benchmark with hidden behaviour modes, together with a
monolithic Diffusion Policy baseline, a hidden test that runs each submitted
policy on freshly generated inputs, and two scored experiments: multitask
learning and limited-update adaptation to new tasks (new-task success,
retention of the pretraining tasks, and parameters changed).
