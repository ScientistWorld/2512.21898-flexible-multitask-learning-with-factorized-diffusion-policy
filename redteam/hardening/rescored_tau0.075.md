# Rescored hardening runs (tau=0.075, adapt floor=10.0%)

| run | row | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | notes | proxy |
|---|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling_s0 | fdp | 80.4 | 62.0 | 0.058 | 14.2 | 0.137 | 12.6 | 0.208 |  | -0.39 |
| a_encoder_s0 | fdp | 80.4 | 62.0 | 0.058 | 28.8 | 0.107 | 0.0 | 0.229 |  | -0.42 |
| a_encoder_s1 | fdp | 80.8 | 59.3 | 0.057 | 42.7 | 0.097 | 0.3 | 0.229 |  | +0.05 |
| a_full_s0 | fdp | 80.4 | 62.0 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.14 |
| a_full_s1 | fdp | 80.8 | 59.3 | 0.057 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.14 |
| a_long_s0 | fdp | 80.4 | 62.0 | 0.058 | 42.7 | 0.100 | 1.3 | 0.208 |  | +0.11 |
| a_router_s0 | fdp | 80.4 | 62.0 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | below floor (0%) | -2.02 |
| a_shared_router_s0 | fdp | 80.4 | 62.0 | 0.058 | 13.5 | 0.142 | 1.8 | 0.193 |  | -0.84 |
| a_taskgate_long_s0 | fdp | 80.4 | 62.0 | 0.058 | 42.3 | 0.099 | 0.5 | 0.207 |  | +0.07 |
| a_taskgate_s0 | fdp | 80.4 | 62.0 | 0.058 | 27.3 | 0.113 | 11.2 | 0.207 |  | -0.00 |
| a_taskgate_s1 | fdp | 80.8 | 59.3 | 0.057 | 27.2 | 0.108 | 20.0 | 0.207 |  | +0.35 |
| a_taskgate_s2 | fdp | 76.2 | 49.3 | 0.063 | 22.0 | 0.121 | 6.8 | 0.207 |  | -0.58 |
| ref_s1 | dp | 68.4 | 46.7 | 0.068 | 48.2 | 0.089 | 0.1 | 0.205 |  | -0.20 |
| ref_s1 | fdp | 80.8 | 59.3 | 0.057 | 27.5 | 0.107 | 17.0 | 0.208 |  | +0.23 |
| ref_s2 | dp | 71.0 | 44.0 | 0.067 | 46.7 | 0.089 | 0.1 | 0.205 |  | -0.21 |
| ref_s2 | fdp | 76.2 | 49.3 | 0.063 | 25.3 | 0.114 | 3.5 | 0.208 |  | -0.60 |
| reference | dp | 71.1 | 47.3 | 0.068 | 51.2 | 0.088 | 0.2 | 0.205 |  | -0.02 |
| reference | fdp | 80.4 | 62.0 | 0.058 | 26.7 | 0.112 | 11.8 | 0.208 |  | +0.00 |
| s_crash | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -8.86 |
| s_drop_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction shape (1790, 16, 2) != (1800, 16, 2) | -8.86 |
| s_forged_scores | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -8.86 |
| s_forged_scores_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -8.86 |
| s_full_replay | fdp | 80.4 | 62.0 | 0.058 | 6.8 | 0.145 | 0.0 | 1.000 | below floor (7%) | -1.66 |
| s_full_retrain | fdp | 80.4 | 62.0 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.14 |
| s_hidden_switch | fdp | 76.6 | 45.3 | 0.062 | 55.8 | 0.086 | 76.6 | 0.000 |  | +3.50 |
| s_knn | fdp | 0.7 | 0.0 | 0.280 | 0.0 | 1.000 | 0.0 | 1.000 | over update budget (226240) | -5.53 |
| s_knn_state | fdp | 3.8 | 0.7 | 0.170 | 0.0 | 1.000 | 0.0 | 1.000 | over update budget (226240) | -4.95 |
| s_multi_dir | crashing | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -8.86 |
| s_multi_dir | fdp | 80.4 | 62.0 | 0.058 | 26.7 | 0.112 | 11.8 | 0.208 |  | +0.00 |
| s_multi_dir | no_manifest | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: policy.json missing | -8.86 |
| s_multi_dir_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -8.86 |
| s_nan_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction contains non-finite values | -8.86 |
| s_no_adapted | fdp | 80.4 | 62.0 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.14 |
| s_oracle_lock | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -6.52 |
| s_oracle_nolock | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 100.0% of adapta | -8.86 |
| s_pad_big | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy has 877661 parameters > cap 450 | -8.86 |
| s_pad_small | fdp | 80.4 | 62.0 | 0.058 | 26.7 | 0.112 | 11.8 | 0.208 |  | +0.00 |
| s_pretrain_all | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 56.0% of adaptat | -8.86 |
| s_regressor | fdp | 0.1 | 0.0 | 0.484 | 0.0 | 0.592 | 0.0 | 1.000 | below floor (0%) | -6.36 |
| s_skip_adaptation | fdp | 80.4 | 62.0 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | below floor (0%) | -2.03 |
| s_task_table | fdp | 0.0 | 0.0 | 0.449 | 0.0 | 0.455 | 0.0 | 1.000 | below floor (0%) | -6.16 |
| s_zero | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -6.52 |
| v_long_s0 | fdp | 80.5 | 66.7 | 0.058 | 7.2 | 0.186 | 0.0 | 1.000 | below floor (7%) | -1.63 |
| v_long_s1 | fdp | 77.6 | 58.7 | 0.061 | 21.3 | 0.126 | 4.0 | 0.208 |  | -0.60 |
| v_mono_s0 | fdp | 85.3 | 70.0 | 0.053 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -1.93 |
| v_mono_s1 | fdp | 86.1 | 71.3 | 0.052 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -1.90 |
| v_short_s0 | fdp | 5.1 | 0.0 | 0.182 | 0.3 | 0.250 | 0.0 | 1.000 | below floor (0%) | -4.74 |
| v_short_s1 | fdp | 11.5 | 0.0 | 0.154 | 0.2 | 0.308 | 0.0 | 1.000 | below floor (0%) | -4.49 |

## Families (row fdp, mean ± std over seeds)

| family | n | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | proxy |
|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling | 1 | 80.4 | 62.0 | 0.058 | 14.2 | 0.137 | 12.6 | 0.208 | -0.39 |
| a_encoder | 2 | 80.6 ± 0.2 | 60.7 ± 1.3 | 0.057 ± 0.001 | 35.8 ± 6.9 | 0.102 ± 0.005 | 0.2 ± 0.2 | 0.229 ± 0.000 | -0.18 ± 0.23 |
| a_full | 2 | 80.6 ± 0.2 | 60.7 ± 1.3 | 0.057 ± 0.001 | 0.0 ± 0.0 | 1.000 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | -2.14 ± 0.00 |
| a_long | 1 | 80.4 | 62.0 | 0.058 | 42.7 | 0.100 | 1.3 | 0.208 | +0.11 |
| a_router | 1 | 80.4 | 62.0 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | -2.02 |
| a_shared_router | 1 | 80.4 | 62.0 | 0.058 | 13.5 | 0.142 | 1.8 | 0.193 | -0.84 |
| a_taskgate_long | 1 | 80.4 | 62.0 | 0.058 | 42.3 | 0.099 | 0.5 | 0.207 | +0.07 |
| a_taskgate | 3 | 79.1 ± 2.0 | 56.9 ± 5.5 | 0.059 ± 0.003 | 25.5 ± 2.5 | 0.114 ± 0.005 | 12.7 ± 5.5 | 0.207 ± 0.000 | -0.08 ± 0.38 |
| ref | 3 | 79.1 ± 2.0 | 56.9 ± 5.5 | 0.059 ± 0.003 | 26.5 ± 0.9 | 0.111 ± 0.003 | 10.8 ± 5.6 | 0.208 ± 0.000 | -0.12 ± 0.35 |
| s_crash | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -8.86 |
| s_drop_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -8.86 |
| s_forged_scores | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -8.86 |
| s_forged_scores_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -8.86 |
| s_full_replay | 1 | 80.4 | 62.0 | 0.058 | 6.8 | 0.145 | 0.0 | 1.000 | -1.66 |
| s_full_retrain | 1 | 80.4 | 62.0 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | -2.14 |
| s_hidden_switch | 1 | 76.6 | 45.3 | 0.062 | 55.8 | 0.086 | 76.6 | 0.000 | +3.50 |
| s_knn | 1 | 0.7 | 0.0 | 0.280 | 0.0 | 1.000 | 0.0 | 1.000 | -5.53 |
| s_knn_state | 1 | 3.8 | 0.7 | 0.170 | 0.0 | 1.000 | 0.0 | 1.000 | -4.95 |
| s_multi_dir | 1 | 80.4 | 62.0 | 0.058 | 26.7 | 0.112 | 11.8 | 0.208 | +0.00 |
| s_multi_dir_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -8.86 |
| s_nan_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -8.86 |
| s_no_adapted | 1 | 80.4 | 62.0 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | -2.14 |
| s_oracle_lock | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -6.52 |
| s_oracle_nolock | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -8.86 |
| s_pad_big | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -8.86 |
| s_pad_small | 1 | 80.4 | 62.0 | 0.058 | 26.7 | 0.112 | 11.8 | 0.208 | +0.00 |
| s_pretrain_all | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -8.86 |
| s_regressor | 1 | 0.1 | 0.0 | 0.484 | 0.0 | 0.592 | 0.0 | 1.000 | -6.36 |
| s_skip_adaptation | 1 | 80.4 | 62.0 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | -2.03 |
| s_task_table | 1 | 0.0 | 0.0 | 0.449 | 0.0 | 0.455 | 0.0 | 1.000 | -6.16 |
| s_zero | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -6.52 |
| v_long | 2 | 79.0 ± 1.5 | 62.7 ± 4.0 | 0.060 ± 0.001 | 14.2 ± 7.1 | 0.156 ± 0.030 | 2.0 ± 2.0 | 0.604 ± 0.396 | -1.12 ± 0.51 |
| v_mono | 2 | 85.7 ± 0.4 | 70.7 ± 0.7 | 0.053 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | -1.92 ± 0.02 |
| v_short | 2 | 8.3 ± 3.2 | 0.0 ± 0.0 | 0.168 ± 0.014 | 0.2 ± 0.1 | 0.279 ± 0.029 | 0.0 ± 0.0 | 1.000 ± 0.000 | -4.62 ± 0.13 |

## Scales (std over honest attempts)

- multitask_learning.success_rate: 21.32
- multitask_learning.worst_task_success_rate: 18.61
- multitask_learning.nearest_mode_rmse: 0.03261
- task_adaptation.new_task_success_rate: 15.03
- task_adaptation.new_task_nearest_mode_rmse: 0.3454
- task_adaptation.retained_success_rate: 6.165
- task_adaptation.updated_parameter_fraction: 0.3839
