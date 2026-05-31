# Overview

Flexible Multitask Learning with Factorized Diffusion Policy proposes a modular
diffusion policy for multitask robot imitation learning. Instead of one
monolithic denoiser, FDP composes several specialized denoisers with soft
router weights, which improves multitask learning and supports efficient
adaptation by adding modules.

This workspace implements the core FDP computation on a small procedural
continuous-control benchmark, together with a monolithic Diffusion Policy
baseline, artifact-only evaluation, and scoring targets for multitask learning,
reduced-budget inference, and limited-update adaptation.
