# Problem Definition

The paper studies multitask imitation learning for continuous robot control. A
policy observes the current scene and robot state and predicts a short
continuous action trajectory. The challenge is that a single multitask dataset
contains several task families and behavior modes, so the conditional action
distribution is diverse and often multimodal.

This reproduction uses a deterministic procedural substitute for the original
robot suites. Each example contains a task indicator, continuous state features,
and a target 16-step, 2-D action trajectory. The benchmark keeps the same
problem shape: learn one policy over multiple manipulation-like tasks and then
adapt to shifted tasks with limited additional demonstrations.
