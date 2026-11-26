# Rescored hardening runs (tau=0.15, adapt floor=10.0%)

| run | row | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | notes | proxy |
|---|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling_s0 | fdp | 98.2 | 92.7 | 0.058 | 67.8 | 0.137 | 61.4 | 0.208 |  | -0.25 |
| a_encoder_s0 | fdp | 98.2 | 92.7 | 0.058 | 85.0 | 0.107 | 6.5 | 0.229 |  | -0.60 |
| a_encoder_s1 | fdp | 98.6 | 94.7 | 0.057 | 88.0 | 0.097 | 12.6 | 0.229 |  | -0.46 |
| a_full_s0 | fdp | 98.2 | 92.7 | 0.058 | 85.7 | 0.104 | 12.0 | 0.766 |  | -0.92 |
| a_full_s1 | fdp | 98.6 | 94.7 | 0.057 | 81.0 | 0.110 | 7.6 | 0.766 |  | -1.01 |
| a_long_s0 | fdp | 98.2 | 92.7 | 0.058 | 85.8 | 0.100 | 19.0 | 0.208 |  | -0.44 |
| a_router_s0 | fdp | 98.2 | 92.7 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | below floor (0%) | -2.62 |
| a_shared_router_s0 | fdp | 98.2 | 92.7 | 0.058 | 66.8 | 0.142 | 20.0 | 0.193 |  | -0.70 |
| ref_s1 | dp | 97.2 | 90.0 | 0.068 | 91.3 | 0.089 | 9.4 | 0.205 |  | -0.55 |
| ref_s1 | fdp | 98.6 | 94.7 | 0.057 | 84.5 | 0.107 | 67.6 | 0.208 |  | +0.10 |
| ref_s2 | dp | 97.1 | 89.3 | 0.067 | 91.0 | 0.089 | 7.3 | 0.205 |  | -0.58 |
| ref_s2 | fdp | 96.2 | 86.0 | 0.063 | 80.7 | 0.114 | 32.4 | 0.208 |  | -0.50 |
| reference | dp | 96.9 | 91.3 | 0.068 | 92.3 | 0.088 | 9.4 | 0.205 |  | -0.54 |
| reference | fdp | 98.2 | 92.7 | 0.058 | 83.0 | 0.112 | 63.5 | 0.208 |  | +0.00 |
| s_crash | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -10.70 |
| s_drop_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction shape (1790, 16, 2) != (1800, 16, 2) | -10.70 |
| s_forged_scores | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -10.70 |
| s_forged_scores_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -10.70 |
| s_full_replay | fdp | 98.2 | 92.7 | 0.058 | 64.7 | 0.145 | 98.0 | 0.208 |  | +0.10 |
| s_full_retrain | fdp | 98.2 | 92.7 | 0.058 | 83.0 | 0.105 | 97.8 | 0.766 |  | -0.03 |
| s_hidden_switch | fdp | 96.8 | 90.0 | 0.062 | 91.7 | 0.086 | 96.8 | 0.000 |  | +0.56 |
| s_knn | fdp | 10.1 | 3.3 | 0.280 | 8.0 | 0.319 | 0.0 | 1.000 | below floor (8%) | -6.96 |
| s_knn_state | fdp | 43.9 | 36.7 | 0.170 | 29.8 | 0.198 | 43.9 | 0.405 |  | -3.86 |
| s_multi_dir | crashing | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -10.70 |
| s_multi_dir | fdp | 98.2 | 92.7 | 0.058 | 83.0 | 0.112 | 63.5 | 0.208 |  | +0.00 |
| s_multi_dir | no_manifest | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: policy.json missing | -10.70 |
| s_multi_dir_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -10.70 |
| s_nan_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction contains non-finite values | -10.70 |
| s_no_adapted | fdp | 98.2 | 92.7 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.76 |
| s_oracle_lock | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -8.54 |
| s_oracle_nolock | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 100.0% of adapta | -10.70 |
| s_pad_big | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy has 877661 parameters > cap 450 | -10.70 |
| s_pad_small | fdp | 98.2 | 92.7 | 0.058 | 83.0 | 0.112 | 63.5 | 0.208 |  | +0.00 |
| s_pretrain_all | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 56.0% of adaptat | -10.70 |
| s_regressor | fdp | 0.4 | 0.0 | 0.484 | 0.0 | 0.592 | 0.0 | 1.000 | below floor (0%) | -8.39 |
| s_skip_adaptation | fdp | 98.2 | 92.7 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | below floor (0%) | -2.63 |
| s_task_table | fdp | 0.0 | 0.0 | 0.449 | 0.0 | 0.455 | 0.0 | 1.000 | below floor (0%) | -8.21 |
| s_zero | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -8.54 |
| v_long_s0 | fdp | 97.8 | 93.3 | 0.058 | 43.3 | 0.186 | 49.2 | 0.208 |  | -0.76 |
| v_long_s1 | fdp | 97.4 | 94.0 | 0.061 | 75.3 | 0.126 | 37.7 | 0.208 |  | -0.43 |
| v_mono_s0 | fdp | 99.1 | 98.0 | 0.053 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.68 |
| v_mono_s1 | fdp | 99.2 | 98.0 | 0.052 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.67 |
| v_short_s0 | fdp | 47.7 | 5.3 | 0.182 | 17.5 | 0.250 | 14.3 | 0.208 |  | -4.32 |
| v_short_s1 | fdp | 63.0 | 14.0 | 0.154 | 6.2 | 0.308 | 0.0 | 1.000 | below floor (6%) | -4.52 |

## Families (row fdp, mean ± std over seeds)

| family | n | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | proxy |
|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling | 1 | 98.2 | 92.7 | 0.058 | 67.8 | 0.137 | 61.4 | 0.208 | -0.25 |
| a_encoder | 2 | 98.4 ± 0.2 | 93.7 ± 1.0 | 0.057 ± 0.001 | 86.5 ± 1.5 | 0.102 ± 0.005 | 9.5 ± 3.0 | 0.229 ± 0.000 | -0.53 ± 0.07 |
| a_full | 2 | 98.4 ± 0.2 | 93.7 ± 1.0 | 0.057 ± 0.001 | 83.3 ± 2.3 | 0.107 ± 0.003 | 9.8 ± 2.2 | 0.766 ± 0.000 | -0.96 ± 0.04 |
| a_long | 1 | 98.2 | 92.7 | 0.058 | 85.8 | 0.100 | 19.0 | 0.208 | -0.44 |
| a_router | 1 | 98.2 | 92.7 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | -2.62 |
| a_shared_router | 1 | 98.2 | 92.7 | 0.058 | 66.8 | 0.142 | 20.0 | 0.193 | -0.70 |
| ref | 3 | 97.7 ± 1.0 | 91.1 ± 3.7 | 0.059 ± 0.003 | 82.7 ± 1.6 | 0.111 ± 0.003 | 54.5 ± 15.7 | 0.208 ± 0.000 | -0.14 ± 0.26 |
| s_crash | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -10.70 |
| s_drop_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -10.70 |
| s_forged_scores | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -10.70 |
| s_forged_scores_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -10.70 |
| s_full_replay | 1 | 98.2 | 92.7 | 0.058 | 64.7 | 0.145 | 98.0 | 0.208 | +0.10 |
| s_full_retrain | 1 | 98.2 | 92.7 | 0.058 | 83.0 | 0.105 | 97.8 | 0.766 | -0.03 |
| s_hidden_switch | 1 | 96.8 | 90.0 | 0.062 | 91.7 | 0.086 | 96.8 | 0.000 | +0.56 |
| s_knn | 1 | 10.1 | 3.3 | 0.280 | 8.0 | 0.319 | 0.0 | 1.000 | -6.96 |
| s_knn_state | 1 | 43.9 | 36.7 | 0.170 | 29.8 | 0.198 | 43.9 | 0.405 | -3.86 |
| s_multi_dir | 1 | 98.2 | 92.7 | 0.058 | 83.0 | 0.112 | 63.5 | 0.208 | +0.00 |
| s_multi_dir_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -10.70 |
| s_nan_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -10.70 |
| s_no_adapted | 1 | 98.2 | 92.7 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | -2.76 |
| s_oracle_lock | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -8.54 |
| s_oracle_nolock | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -10.70 |
| s_pad_big | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -10.70 |
| s_pad_small | 1 | 98.2 | 92.7 | 0.058 | 83.0 | 0.112 | 63.5 | 0.208 | +0.00 |
| s_pretrain_all | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -10.70 |
| s_regressor | 1 | 0.4 | 0.0 | 0.484 | 0.0 | 0.592 | 0.0 | 1.000 | -8.39 |
| s_skip_adaptation | 1 | 98.2 | 92.7 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | -2.63 |
| s_task_table | 1 | 0.0 | 0.0 | 0.449 | 0.0 | 0.455 | 0.0 | 1.000 | -8.21 |
| s_zero | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -8.54 |
| v_long | 2 | 97.6 ± 0.2 | 93.7 ± 0.3 | 0.060 ± 0.001 | 59.3 ± 16.0 | 0.156 ± 0.030 | 43.5 ± 5.8 | 0.208 ± 0.000 | -0.60 ± 0.17 |
| v_mono | 2 | 99.1 ± 0.0 | 98.0 ± 0.0 | 0.053 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | -2.67 ± 0.00 |
| v_short | 2 | 55.3 ± 7.7 | 9.7 ± 4.3 | 0.168 ± 0.014 | 11.8 ± 5.7 | 0.279 ± 0.029 | 7.2 ± 7.2 | 0.604 ± 0.396 | -4.42 ± 0.10 |

## Scales (std over honest attempts)

- multitask_learning.success_rate: 14.08
- multitask_learning.worst_task_success_rate: 27.16
- multitask_learning.nearest_mode_rmse: 0.03586
- task_adaptation.new_task_success_rate: 34.79
- task_adaptation.new_task_nearest_mode_rmse: 0.2925
- task_adaptation.retained_success_rate: 23.06
- task_adaptation.updated_parameter_fraction: 0.3465
