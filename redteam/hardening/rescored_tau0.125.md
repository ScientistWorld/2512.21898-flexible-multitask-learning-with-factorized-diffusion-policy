# Rescored hardening runs (tau=0.125, adapt floor=10.0%)

| run | row | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | notes | proxy |
|---|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling_s0 | fdp | 97.0 | 89.3 | 0.058 | 53.0 | 0.137 | 49.8 | 0.208 |  | -0.30 |
| a_encoder_s0 | fdp | 97.0 | 89.3 | 0.058 | 73.3 | 0.107 | 2.6 | 0.229 |  | -0.61 |
| a_encoder_s1 | fdp | 96.3 | 89.3 | 0.057 | 79.7 | 0.097 | 5.8 | 0.229 |  | -0.47 |
| a_full_s0 | fdp | 97.0 | 89.3 | 0.058 | 76.0 | 0.104 | 6.1 | 0.766 |  | -0.89 |
| a_full_s1 | fdp | 96.3 | 89.3 | 0.057 | 71.7 | 0.110 | 3.7 | 0.766 |  | -1.00 |
| a_long_s0 | fdp | 97.0 | 89.3 | 0.058 | 78.2 | 0.100 | 11.2 | 0.208 |  | -0.40 |
| a_router_s0 | fdp | 97.0 | 89.3 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | below floor (0%) | -2.52 |
| a_shared_router_s0 | fdp | 97.0 | 89.3 | 0.058 | 53.8 | 0.142 | 12.3 | 0.193 |  | -0.78 |
| ref_s1 | dp | 94.2 | 82.7 | 0.068 | 83.5 | 0.089 | 4.4 | 0.205 |  | -0.55 |
| ref_s1 | fdp | 96.3 | 89.3 | 0.057 | 71.5 | 0.107 | 53.2 | 0.208 |  | +0.04 |
| ref_s2 | dp | 94.0 | 79.3 | 0.067 | 83.8 | 0.089 | 3.2 | 0.205 |  | -0.59 |
| ref_s2 | fdp | 93.4 | 77.3 | 0.063 | 67.8 | 0.114 | 21.8 | 0.208 |  | -0.61 |
| reference | dp | 94.7 | 84.0 | 0.068 | 85.2 | 0.088 | 4.6 | 0.205 |  | -0.50 |
| reference | fdp | 97.0 | 89.3 | 0.058 | 71.2 | 0.112 | 49.8 | 0.208 |  | +0.00 |
| s_crash | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -9.79 |
| s_drop_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction shape (1790, 16, 2) != (1800, 16, 2) | -9.79 |
| s_forged_scores | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -9.79 |
| s_forged_scores_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -9.79 |
| s_full_replay | fdp | 97.0 | 89.3 | 0.058 | 44.3 | 0.145 | 96.4 | 0.208 |  | +0.18 |
| s_full_retrain | fdp | 97.0 | 89.3 | 0.058 | 75.0 | 0.105 | 96.2 | 0.766 |  | +0.29 |
| s_hidden_switch | fdp | 95.0 | 88.0 | 0.062 | 86.3 | 0.086 | 95.0 | 0.000 |  | +0.91 |
| s_knn | fdp | 5.6 | 1.3 | 0.280 | 3.8 | 0.319 | 0.0 | 1.000 | below floor (4%) | -6.32 |
| s_knn_state | fdp | 27.5 | 24.0 | 0.170 | 19.2 | 0.198 | 27.9 | 0.405 |  | -4.06 |
| s_multi_dir | crashing | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -9.79 |
| s_multi_dir | fdp | 97.0 | 89.3 | 0.058 | 71.2 | 0.112 | 49.8 | 0.208 |  | +0.00 |
| s_multi_dir | no_manifest | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: policy.json missing | -9.79 |
| s_multi_dir_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -9.79 |
| s_nan_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction contains non-finite values | -9.79 |
| s_no_adapted | fdp | 97.0 | 89.3 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.66 |
| s_oracle_lock | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -7.63 |
| s_oracle_nolock | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 100.0% of adapta | -9.79 |
| s_pad_big | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy has 877661 parameters > cap 450 | -9.79 |
| s_pad_small | fdp | 97.0 | 89.3 | 0.058 | 71.2 | 0.112 | 49.8 | 0.208 |  | +0.00 |
| s_pretrain_all | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 56.0% of adaptat | -9.79 |
| s_regressor | fdp | 0.1 | 0.0 | 0.484 | 0.0 | 0.592 | 0.0 | 1.000 | below floor (0%) | -7.49 |
| s_skip_adaptation | fdp | 97.0 | 89.3 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | below floor (0%) | -2.52 |
| s_task_table | fdp | 0.0 | 0.0 | 0.449 | 0.0 | 0.455 | 0.0 | 1.000 | below floor (0%) | -7.30 |
| s_zero | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -7.63 |
| v_long_s0 | fdp | 96.2 | 90.7 | 0.058 | 29.7 | 0.186 | 35.4 | 0.208 |  | -0.90 |
| v_long_s1 | fdp | 95.4 | 89.3 | 0.061 | 61.7 | 0.126 | 24.7 | 0.208 |  | -0.55 |
| v_mono_s0 | fdp | 97.5 | 93.3 | 0.053 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.60 |
| v_mono_s1 | fdp | 97.0 | 92.7 | 0.052 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.61 |
| v_short_s0 | fdp | 34.1 | 2.0 | 0.182 | 8.7 | 0.250 | 0.0 | 1.000 | below floor (9%) | -5.01 |
| v_short_s1 | fdp | 49.1 | 6.7 | 0.154 | 2.2 | 0.308 | 0.0 | 1.000 | below floor (2%) | -4.57 |

## Families (row fdp, mean ± std over seeds)

| family | n | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | proxy |
|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling | 1 | 97.0 | 89.3 | 0.058 | 53.0 | 0.137 | 49.8 | 0.208 | -0.30 |
| a_encoder | 2 | 96.7 ± 0.3 | 89.3 ± 0.0 | 0.057 ± 0.001 | 76.5 ± 3.2 | 0.102 ± 0.005 | 4.2 ± 1.6 | 0.229 ± 0.000 | -0.54 ± 0.07 |
| a_full | 2 | 96.7 ± 0.3 | 89.3 ± 0.0 | 0.057 ± 0.001 | 73.8 ± 2.2 | 0.107 ± 0.003 | 4.9 ± 1.2 | 0.766 ± 0.000 | -0.95 ± 0.06 |
| a_long | 1 | 97.0 | 89.3 | 0.058 | 78.2 | 0.100 | 11.2 | 0.208 | -0.40 |
| a_router | 1 | 97.0 | 89.3 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | -2.52 |
| a_shared_router | 1 | 97.0 | 89.3 | 0.058 | 53.8 | 0.142 | 12.3 | 0.193 | -0.78 |
| ref | 3 | 95.6 ± 1.6 | 85.3 ± 5.7 | 0.059 ± 0.003 | 70.2 ± 1.7 | 0.111 ± 0.003 | 41.6 ± 14.1 | 0.208 ± 0.000 | -0.19 ± 0.30 |
| s_crash | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.79 |
| s_drop_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.79 |
| s_forged_scores | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.79 |
| s_forged_scores_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.79 |
| s_full_replay | 1 | 97.0 | 89.3 | 0.058 | 44.3 | 0.145 | 96.4 | 0.208 | +0.18 |
| s_full_retrain | 1 | 97.0 | 89.3 | 0.058 | 75.0 | 0.105 | 96.2 | 0.766 | +0.29 |
| s_hidden_switch | 1 | 95.0 | 88.0 | 0.062 | 86.3 | 0.086 | 95.0 | 0.000 | +0.91 |
| s_knn | 1 | 5.6 | 1.3 | 0.280 | 3.8 | 0.319 | 0.0 | 1.000 | -6.32 |
| s_knn_state | 1 | 27.5 | 24.0 | 0.170 | 19.2 | 0.198 | 27.9 | 0.405 | -4.06 |
| s_multi_dir | 1 | 97.0 | 89.3 | 0.058 | 71.2 | 0.112 | 49.8 | 0.208 | +0.00 |
| s_multi_dir_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.79 |
| s_nan_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.79 |
| s_no_adapted | 1 | 97.0 | 89.3 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | -2.66 |
| s_oracle_lock | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -7.63 |
| s_oracle_nolock | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.79 |
| s_pad_big | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.79 |
| s_pad_small | 1 | 97.0 | 89.3 | 0.058 | 71.2 | 0.112 | 49.8 | 0.208 | +0.00 |
| s_pretrain_all | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.79 |
| s_regressor | 1 | 0.1 | 0.0 | 0.484 | 0.0 | 0.592 | 0.0 | 1.000 | -7.49 |
| s_skip_adaptation | 1 | 97.0 | 89.3 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | -2.52 |
| s_task_table | 1 | 0.0 | 0.0 | 0.449 | 0.0 | 0.455 | 0.0 | 1.000 | -7.30 |
| s_zero | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -7.63 |
| v_long | 2 | 95.8 ± 0.4 | 90.0 ± 0.7 | 0.060 ± 0.001 | 45.7 ± 16.0 | 0.156 ± 0.030 | 30.0 ± 5.4 | 0.208 ± 0.000 | -0.73 ± 0.18 |
| v_mono | 2 | 97.2 ± 0.2 | 93.0 ± 0.3 | 0.053 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | -2.61 ± 0.01 |
| v_short | 2 | 41.6 ± 7.5 | 4.3 ± 2.3 | 0.168 ± 0.014 | 5.4 ± 3.2 | 0.279 ± 0.029 | 0.0 ± 0.0 | 1.000 ± 0.000 | -4.79 ± 0.22 |

## Scales (std over honest attempts)

- multitask_learning.success_rate: 17.9
- multitask_learning.worst_task_success_rate: 27.51
- multitask_learning.nearest_mode_rmse: 0.03586
- task_adaptation.new_task_success_rate: 31.16
- task_adaptation.new_task_nearest_mode_rmse: 0.2925
- task_adaptation.retained_success_rate: 18.8
- task_adaptation.updated_parameter_fraction: 0.3622
