# Experiment Overview

## multitask_learning
Tests whether the reproduced system succeeds on a multitask continuous-control
imitation benchmark with several task families and behavior modes. The purpose
is to measure overall task success in the paper's central multitask setting.

## reduced_budget_inference
Tests whether a method can preserve useful task success under a smaller
inference budget. This prevents the benchmark from rewarding accuracy gains
that require substantially more active computation at evaluation time.

## limited_update_adaptation
Tests whether a policy can adapt to shifted tasks with limited additional data
while updating only a subset of its parameters. This evaluates adaptation
quality rather than only base multitask performance.
