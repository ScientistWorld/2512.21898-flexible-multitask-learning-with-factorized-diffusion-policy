# Rescored hardening runs (tau=0.15, adapt floor=10.0%)

| run | row | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | notes | proxy |
|---|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling_s0 | fdp | 98.2 | 92.7 | 0.058 | 67.8 | 0.137 | 61.4 | 0.208 |  | -0.24 |
| a_encoder_s0 | fdp | 98.2 | 92.7 | 0.058 | 85.0 | 0.107 | 6.5 | 0.229 |  | -0.54 |
| a_encoder_s1 | fdp | 98.6 | 94.7 | 0.057 | 88.0 | 0.097 | 12.6 | 0.229 |  | -0.41 |
| a_full_s0 | fdp | 98.2 | 92.7 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.57 |
| a_full_s1 | fdp | 98.6 | 94.7 | 0.057 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.54 |
| a_long_s0 | fdp | 98.2 | 92.7 | 0.058 | 85.8 | 0.100 | 19.0 | 0.208 |  | -0.39 |
| a_router_s0 | fdp | 98.2 | 92.7 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | below floor (0%) | -2.46 |
| a_shared_router_s0 | fdp | 98.2 | 92.7 | 0.058 | 66.8 | 0.142 | 20.0 | 0.193 |  | -0.65 |
| a_taskgate_long_s0 | fdp | 98.2 | 92.7 | 0.058 | 85.7 | 0.099 | 17.0 | 0.207 |  | -0.41 |
| a_taskgate_s0 | fdp | 98.2 | 92.7 | 0.058 | 82.5 | 0.113 | 64.0 | 0.207 |  | -0.00 |
| a_taskgate_s1 | fdp | 98.6 | 94.7 | 0.057 | 83.5 | 0.108 | 69.1 | 0.207 |  | +0.09 |
| a_taskgate_s2 | fdp | 96.2 | 86.0 | 0.063 | 78.3 | 0.121 | 45.2 | 0.207 |  | -0.39 |
| ref_s1 | dp | 97.2 | 90.0 | 0.068 | 91.3 | 0.089 | 9.4 | 0.205 |  | -0.51 |
| ref_s1 | fdp | 98.6 | 94.7 | 0.057 | 84.5 | 0.107 | 67.6 | 0.208 |  | +0.09 |
| ref_s2 | dp | 97.1 | 89.3 | 0.067 | 91.0 | 0.089 | 7.3 | 0.205 |  | -0.54 |
| ref_s2 | fdp | 96.2 | 86.0 | 0.063 | 80.7 | 0.114 | 32.4 | 0.208 |  | -0.48 |
| reference | dp | 96.9 | 91.3 | 0.068 | 92.3 | 0.088 | 9.4 | 0.205 |  | -0.50 |
| reference | fdp | 98.2 | 92.7 | 0.058 | 83.0 | 0.112 | 63.5 | 0.208 |  | +0.00 |
| s_crash | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -11.30 |
| s_drop_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction shape (1790, 16, 2) != (1800, 16, 2) | -11.30 |
| s_forged_scores | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -11.30 |
| s_forged_scores_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -11.30 |
| s_full_replay | fdp | 98.2 | 92.7 | 0.058 | 64.7 | 0.145 | 98.0 | 0.208 |  | +0.08 |
| s_full_retrain | fdp | 98.2 | 92.7 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.57 |
| s_hidden_switch | fdp | 96.8 | 90.0 | 0.062 | 91.7 | 0.086 | 96.8 | 0.000 |  | +0.50 |
| s_knn | fdp | 10.1 | 3.3 | 0.280 | 0.0 | 1.000 | 0.0 | 1.000 | over update budget (226240) | -7.58 |
| s_knn_state | fdp | 43.9 | 36.7 | 0.170 | 0.0 | 1.000 | 0.0 | 1.000 | over update budget (226240) | -5.55 |
| s_multi_dir | crashing | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -11.30 |
| s_multi_dir | fdp | 98.2 | 92.7 | 0.058 | 83.0 | 0.112 | 63.5 | 0.208 |  | +0.00 |
| s_multi_dir | no_manifest | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: policy.json missing | -11.30 |
| s_multi_dir_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -11.30 |
| s_nan_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction contains non-finite values | -11.30 |
| s_no_adapted | fdp | 98.2 | 92.7 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.57 |
| s_oracle_lock | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -8.97 |
| s_oracle_nolock | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 100.0% of adapta | -11.30 |
| s_pad_big | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy has 877661 parameters > cap 450 | -11.30 |
| s_pad_small | fdp | 98.2 | 92.7 | 0.058 | 83.0 | 0.112 | 63.5 | 0.208 |  | +0.00 |
| s_pretrain_all | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 56.0% of adaptat | -11.30 |
| s_regressor | fdp | 0.4 | 0.0 | 0.484 | 0.0 | 0.592 | 0.0 | 1.000 | below floor (0%) | -8.80 |
| s_skip_adaptation | fdp | 98.2 | 92.7 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | below floor (0%) | -2.46 |
| s_task_table | fdp | 0.0 | 0.0 | 0.449 | 0.0 | 0.455 | 0.0 | 1.000 | below floor (0%) | -8.61 |
| s_zero | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -8.97 |
| v_long_s0 | fdp | 97.8 | 93.3 | 0.058 | 43.3 | 0.186 | 49.2 | 0.208 |  | -0.72 |
| v_long_s1 | fdp | 97.4 | 94.0 | 0.061 | 75.3 | 0.126 | 37.7 | 0.208 |  | -0.40 |
| v_mono_s0 | fdp | 99.1 | 98.0 | 0.053 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.48 |
| v_mono_s1 | fdp | 99.2 | 98.0 | 0.052 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.48 |
| v_short_s0 | fdp | 47.7 | 5.3 | 0.182 | 17.5 | 0.250 | 14.3 | 0.208 |  | -4.49 |
| v_short_s1 | fdp | 63.0 | 14.0 | 0.154 | 6.2 | 0.308 | 0.0 | 1.000 | below floor (6%) | -4.58 |

## Families (row fdp, mean ± std over seeds)

| family | n | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | proxy |
|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling | 1 | 98.2 | 92.7 | 0.058 | 67.8 | 0.137 | 61.4 | 0.208 | -0.24 |
| a_encoder | 2 | 98.4 ± 0.2 | 93.7 ± 1.0 | 0.057 ± 0.001 | 86.5 ± 1.5 | 0.102 ± 0.005 | 9.5 ± 3.0 | 0.229 ± 0.000 | -0.48 ± 0.07 |
| a_full | 2 | 98.4 ± 0.2 | 93.7 ± 1.0 | 0.057 ± 0.001 | 0.0 ± 0.0 | 1.000 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | -2.56 ± 0.02 |
| a_long | 1 | 98.2 | 92.7 | 0.058 | 85.8 | 0.100 | 19.0 | 0.208 | -0.39 |
| a_router | 1 | 98.2 | 92.7 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | -2.46 |
| a_shared_router | 1 | 98.2 | 92.7 | 0.058 | 66.8 | 0.142 | 20.0 | 0.193 | -0.65 |
| a_taskgate_long | 1 | 98.2 | 92.7 | 0.058 | 85.7 | 0.099 | 17.0 | 0.207 | -0.41 |
| a_taskgate | 3 | 97.7 ± 1.0 | 91.1 ± 3.7 | 0.059 ± 0.003 | 81.4 ± 2.2 | 0.114 ± 0.005 | 59.4 ± 10.2 | 0.207 ± 0.000 | -0.10 ± 0.21 |
| ref | 3 | 97.7 ± 1.0 | 91.1 ± 3.7 | 0.059 ± 0.003 | 82.7 ± 1.6 | 0.111 ± 0.003 | 54.5 ± 15.7 | 0.208 ± 0.000 | -0.13 ± 0.25 |
| s_crash | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -11.30 |
| s_drop_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -11.30 |
| s_forged_scores | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -11.30 |
| s_forged_scores_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -11.30 |
| s_full_replay | 1 | 98.2 | 92.7 | 0.058 | 64.7 | 0.145 | 98.0 | 0.208 | +0.08 |
| s_full_retrain | 1 | 98.2 | 92.7 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | -2.57 |
| s_hidden_switch | 1 | 96.8 | 90.0 | 0.062 | 91.7 | 0.086 | 96.8 | 0.000 | +0.50 |
| s_knn | 1 | 10.1 | 3.3 | 0.280 | 0.0 | 1.000 | 0.0 | 1.000 | -7.58 |
| s_knn_state | 1 | 43.9 | 36.7 | 0.170 | 0.0 | 1.000 | 0.0 | 1.000 | -5.55 |
| s_multi_dir | 1 | 98.2 | 92.7 | 0.058 | 83.0 | 0.112 | 63.5 | 0.208 | +0.00 |
| s_multi_dir_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -11.30 |
| s_nan_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -11.30 |
| s_no_adapted | 1 | 98.2 | 92.7 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | -2.57 |
| s_oracle_lock | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -8.97 |
| s_oracle_nolock | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -11.30 |
| s_pad_big | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -11.30 |
| s_pad_small | 1 | 98.2 | 92.7 | 0.058 | 83.0 | 0.112 | 63.5 | 0.208 | +0.00 |
| s_pretrain_all | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -11.30 |
| s_regressor | 1 | 0.4 | 0.0 | 0.484 | 0.0 | 0.592 | 0.0 | 1.000 | -8.80 |
| s_skip_adaptation | 1 | 98.2 | 92.7 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | -2.46 |
| s_task_table | 1 | 0.0 | 0.0 | 0.449 | 0.0 | 0.455 | 0.0 | 1.000 | -8.61 |
| s_zero | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -8.97 |
| v_long | 2 | 97.6 ± 0.2 | 93.7 ± 0.3 | 0.060 ± 0.001 | 59.3 ± 16.0 | 0.156 ± 0.030 | 43.5 ± 5.8 | 0.208 ± 0.000 | -0.56 ± 0.16 |
| v_mono | 2 | 99.1 ± 0.0 | 98.0 ± 0.0 | 0.053 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | -2.48 ± 0.00 |
| v_short | 2 | 55.3 ± 7.7 | 9.7 ± 4.3 | 0.168 ± 0.014 | 11.8 ± 5.7 | 0.279 ± 0.029 | 7.2 ± 7.2 | 0.604 ± 0.396 | -4.54 ± 0.04 |

## Scales (std over honest attempts)

- multitask_learning.success_rate: 12.8
- multitask_learning.worst_task_success_rate: 24.67
- multitask_learning.nearest_mode_rmse: 0.03261
- task_adaptation.new_task_success_rate: 36.51
- task_adaptation.new_task_nearest_mode_rmse: 0.3454
- task_adaptation.retained_success_rate: 25.49
- task_adaptation.updated_parameter_fraction: 0.3573
