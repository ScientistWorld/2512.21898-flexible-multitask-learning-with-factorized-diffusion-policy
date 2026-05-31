# Experiment Overview

## multitask_learning
Tests whether the reproduced system succeeds on a multitask continuous-control
imitation benchmark with several task families and behavior modes. The purpose
is to measure overall task success in the paper's central multitask setting.

## component_pruning
Tests whether reducing the number of active policy components preserves a useful
amount of task success. This captures the paper's claim that modular structure
can be partially reconstructed for lower component usage without collapsing
performance.

## new_module_adaptation
Tests whether a policy can adapt to shifted tasks with limited additional data
while updating only a subset of its parameters. This evaluates the paper's
adaptation claim rather than only the base multitask benefit.
