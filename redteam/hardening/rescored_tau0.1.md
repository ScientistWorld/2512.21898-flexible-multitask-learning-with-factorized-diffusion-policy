# Rescored hardening runs (tau=0.1, adapt floor=10.0%)

| run | row | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | notes | proxy |
|---|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling_s0 | fdp | 92.7 | 80.0 | 0.058 | 33.3 | 0.137 | 33.2 | 0.208 |  | -0.38 |
| a_encoder_s0 | fdp | 92.7 | 80.0 | 0.058 | 54.0 | 0.107 | 0.8 | 0.229 |  | -0.61 |
| a_encoder_s1 | fdp | 92.6 | 78.7 | 0.057 | 65.7 | 0.097 | 2.3 | 0.229 |  | -0.35 |
| a_full_s0 | fdp | 92.7 | 80.0 | 0.058 | 59.5 | 0.104 | 2.2 | 0.766 |  | -0.85 |
| a_full_s1 | fdp | 92.6 | 78.7 | 0.057 | 57.2 | 0.110 | 1.2 | 0.766 |  | -0.92 |
| a_long_s0 | fdp | 92.7 | 80.0 | 0.058 | 64.7 | 0.100 | 5.3 | 0.208 |  | -0.29 |
| a_router_s0 | fdp | 92.7 | 80.0 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | below floor (0%) | -2.42 |
| a_shared_router_s0 | fdp | 92.7 | 80.0 | 0.058 | 34.2 | 0.142 | 5.8 | 0.193 |  | -0.90 |
| ref_s1 | dp | 87.0 | 69.3 | 0.068 | 71.5 | 0.089 | 1.4 | 0.205 |  | -0.46 |
| ref_s1 | fdp | 92.6 | 78.7 | 0.057 | 51.8 | 0.107 | 35.8 | 0.208 |  | +0.05 |
| ref_s2 | dp | 88.1 | 68.0 | 0.067 | 69.3 | 0.089 | 0.9 | 0.205 |  | -0.49 |
| ref_s2 | fdp | 87.8 | 66.0 | 0.063 | 50.3 | 0.114 | 12.2 | 0.208 |  | -0.66 |
| reference | dp | 86.5 | 64.7 | 0.068 | 71.3 | 0.088 | 1.0 | 0.205 |  | -0.51 |
| reference | fdp | 92.7 | 80.0 | 0.058 | 52.0 | 0.112 | 32.9 | 0.208 |  | +0.00 |
| s_crash | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -9.08 |
| s_drop_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction shape (1790, 16, 2) != (1800, 16, 2) | -9.08 |
| s_forged_scores | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -9.08 |
| s_forged_scores_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -9.08 |
| s_full_replay | fdp | 92.7 | 80.0 | 0.058 | 23.5 | 0.145 | 92.0 | 0.208 |  | +0.59 |
| s_full_retrain | fdp | 92.7 | 80.0 | 0.058 | 61.0 | 0.105 | 90.8 | 0.766 |  | +0.96 |
| s_hidden_switch | fdp | 89.2 | 70.0 | 0.062 | 74.5 | 0.086 | 89.2 | 0.000 |  | +1.58 |
| s_knn | fdp | 2.7 | 0.7 | 0.280 | 2.2 | 0.319 | 0.0 | 1.000 | below floor (2%) | -5.72 |
| s_knn_state | fdp | 12.9 | 9.3 | 0.170 | 9.2 | 0.198 | 0.0 | 1.000 | below floor (9%) | -4.80 |
| s_multi_dir | crashing | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -9.08 |
| s_multi_dir | fdp | 92.7 | 80.0 | 0.058 | 52.0 | 0.112 | 32.9 | 0.208 |  | +0.00 |
| s_multi_dir | no_manifest | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: policy.json missing | -9.08 |
| s_multi_dir_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -9.08 |
| s_nan_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction contains non-finite values | -9.08 |
| s_no_adapted | fdp | 92.7 | 80.0 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.56 |
| s_oracle_lock | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -6.92 |
| s_oracle_nolock | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 100.0% of adapta | -9.08 |
| s_pad_big | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy has 877661 parameters > cap 450 | -9.08 |
| s_pad_small | fdp | 92.7 | 80.0 | 0.058 | 51.8 | 0.112 | 32.9 | 0.208 |  | -0.00 |
| s_pretrain_all | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 56.0% of adaptat | -9.08 |
| s_regressor | fdp | 0.1 | 0.0 | 0.484 | 0.0 | 0.592 | 0.0 | 1.000 | below floor (0%) | -6.78 |
| s_skip_adaptation | fdp | 92.7 | 80.0 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | below floor (0%) | -2.43 |
| s_task_table | fdp | 0.0 | 0.0 | 0.449 | 0.0 | 0.455 | 0.0 | 1.000 | below floor (0%) | -6.58 |
| s_zero | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -6.92 |
| v_long_s0 | fdp | 91.7 | 83.3 | 0.058 | 16.2 | 0.186 | 19.8 | 0.208 |  | -1.02 |
| v_long_s1 | fdp | 90.1 | 74.0 | 0.061 | 45.8 | 0.126 | 13.4 | 0.208 |  | -0.63 |
| v_mono_s0 | fdp | 94.3 | 87.3 | 0.053 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.46 |
| v_mono_s1 | fdp | 94.4 | 86.0 | 0.052 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.46 |
| v_short_s0 | fdp | 18.2 | 0.0 | 0.182 | 3.2 | 0.250 | 0.0 | 1.000 | below floor (3%) | -4.92 |
| v_short_s1 | fdp | 31.2 | 1.3 | 0.154 | 0.3 | 0.308 | 0.0 | 1.000 | below floor (0%) | -4.57 |

## Families (row fdp, mean ± std over seeds)

| family | n | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | proxy |
|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling | 1 | 92.7 | 80.0 | 0.058 | 33.3 | 0.137 | 33.2 | 0.208 | -0.38 |
| a_encoder | 2 | 92.6 ± 0.0 | 79.3 ± 0.7 | 0.057 ± 0.001 | 59.8 ± 5.8 | 0.102 ± 0.005 | 1.5 ± 0.8 | 0.229 ± 0.000 | -0.48 ± 0.13 |
| a_full | 2 | 92.6 ± 0.0 | 79.3 ± 0.7 | 0.057 ± 0.001 | 58.3 ± 1.2 | 0.107 ± 0.003 | 1.7 ± 0.5 | 0.766 ± 0.000 | -0.88 ± 0.04 |
| a_long | 1 | 92.7 | 80.0 | 0.058 | 64.7 | 0.100 | 5.3 | 0.208 | -0.29 |
| a_router | 1 | 92.7 | 80.0 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | -2.42 |
| a_shared_router | 1 | 92.7 | 80.0 | 0.058 | 34.2 | 0.142 | 5.8 | 0.193 | -0.90 |
| ref | 3 | 91.0 ± 2.3 | 74.9 ± 6.3 | 0.059 ± 0.003 | 51.4 ± 0.7 | 0.111 ± 0.003 | 27.0 ± 10.5 | 0.208 ± 0.000 | -0.20 ± 0.33 |
| s_crash | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.08 |
| s_drop_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.08 |
| s_forged_scores | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.08 |
| s_forged_scores_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.08 |
| s_full_replay | 1 | 92.7 | 80.0 | 0.058 | 23.5 | 0.145 | 92.0 | 0.208 | +0.59 |
| s_full_retrain | 1 | 92.7 | 80.0 | 0.058 | 61.0 | 0.105 | 90.8 | 0.766 | +0.96 |
| s_hidden_switch | 1 | 89.2 | 70.0 | 0.062 | 74.5 | 0.086 | 89.2 | 0.000 | +1.58 |
| s_knn | 1 | 2.7 | 0.7 | 0.280 | 2.2 | 0.319 | 0.0 | 1.000 | -5.72 |
| s_knn_state | 1 | 12.9 | 9.3 | 0.170 | 9.2 | 0.198 | 0.0 | 1.000 | -4.80 |
| s_multi_dir | 1 | 92.7 | 80.0 | 0.058 | 52.0 | 0.112 | 32.9 | 0.208 | +0.00 |
| s_multi_dir_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.08 |
| s_nan_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.08 |
| s_no_adapted | 1 | 92.7 | 80.0 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | -2.56 |
| s_oracle_lock | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -6.92 |
| s_oracle_nolock | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.08 |
| s_pad_big | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.08 |
| s_pad_small | 1 | 92.7 | 80.0 | 0.058 | 51.8 | 0.112 | 32.9 | 0.208 | -0.00 |
| s_pretrain_all | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -9.08 |
| s_regressor | 1 | 0.1 | 0.0 | 0.484 | 0.0 | 0.592 | 0.0 | 1.000 | -6.78 |
| s_skip_adaptation | 1 | 92.7 | 80.0 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | -2.43 |
| s_task_table | 1 | 0.0 | 0.0 | 0.449 | 0.0 | 0.455 | 0.0 | 1.000 | -6.58 |
| s_zero | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -6.92 |
| v_long | 2 | 90.9 ± 0.8 | 78.7 ± 4.7 | 0.060 ± 0.001 | 31.0 ± 14.8 | 0.156 ± 0.030 | 16.6 ± 3.2 | 0.208 ± 0.000 | -0.82 ± 0.19 |
| v_mono | 2 | 94.4 ± 0.0 | 86.7 ± 0.7 | 0.053 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | -2.46 ± 0.00 |
| v_short | 2 | 24.8 ± 6.5 | 0.7 ± 0.7 | 0.168 ± 0.014 | 1.8 ± 1.4 | 0.279 ± 0.029 | 0.0 ± 0.0 | 1.000 ± 0.000 | -4.74 ± 0.17 |

## Scales (std over honest attempts)

- multitask_learning.success_rate: 21.93
- multitask_learning.worst_task_success_rate: 25.79
- multitask_learning.nearest_mode_rmse: 0.03586
- task_adaptation.new_task_success_rate: 24.79
- task_adaptation.new_task_nearest_mode_rmse: 0.2925
- task_adaptation.retained_success_rate: 12.52
- task_adaptation.updated_parameter_fraction: 0.3622
