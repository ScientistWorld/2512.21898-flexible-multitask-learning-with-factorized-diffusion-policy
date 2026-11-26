# Rescored hardening runs (tau=0.05, adapt floor=10.0%)

| run | row | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | notes | proxy |
|---|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling_s0 | fdp | 47.8 | 15.3 | 0.058 | 2.0 | 0.137 | 0.0 | 1.000 | below floor (2%) | -0.37 |
| a_encoder_s0 | fdp | 47.8 | 15.3 | 0.058 | 5.5 | 0.107 | 0.0 | 1.000 | below floor (6%) | -0.04 |
| a_encoder_s1 | fdp | 51.8 | 24.0 | 0.057 | 11.8 | 0.097 | 0.0 | 0.229 |  | +1.57 |
| a_full_s0 | fdp | 47.8 | 15.3 | 0.058 | 16.0 | 0.104 | 0.1 | 0.766 |  | +2.20 |
| a_full_s1 | fdp | 51.8 | 24.0 | 0.057 | 13.8 | 0.110 | 0.0 | 0.766 |  | +1.21 |
| a_long_s0 | fdp | 47.8 | 15.3 | 0.058 | 15.0 | 0.100 | 0.0 | 0.208 |  | +1.60 |
| a_router_s0 | fdp | 47.8 | 15.3 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | below floor (0%) | -0.71 |
| a_shared_router_s0 | fdp | 47.8 | 15.3 | 0.058 | 1.8 | 0.142 | 0.0 | 1.000 | below floor (2%) | -0.39 |
| ref_s1 | dp | 33.2 | 12.7 | 0.068 | 16.8 | 0.089 | 0.0 | 0.205 |  | +1.24 |
| ref_s1 | fdp | 51.8 | 24.0 | 0.057 | 5.8 | 0.107 | 0.0 | 1.000 | below floor (6%) | +0.26 |
| ref_s2 | dp | 33.8 | 13.3 | 0.067 | 15.7 | 0.089 | 0.0 | 0.205 |  | +1.17 |
| ref_s2 | fdp | 45.5 | 20.7 | 0.063 | 6.8 | 0.114 | 0.0 | 1.000 | below floor (7%) | +0.07 |
| reference | dp | 33.2 | 14.0 | 0.068 | 20.3 | 0.088 | 0.1 | 0.205 |  | +2.64 |
| reference | fdp | 47.8 | 15.3 | 0.058 | 6.0 | 0.112 | 0.0 | 1.000 | below floor (6%) | +0.00 |
| s_crash | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -6.51 |
| s_drop_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction shape (1790, 16, 2) != (1800, 16, 2) | -6.51 |
| s_forged_scores | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -6.51 |
| s_forged_scores_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -6.51 |
| s_full_replay | fdp | 47.8 | 15.3 | 0.058 | 0.3 | 0.145 | 0.0 | 1.000 | below floor (0%) | -0.53 |
| s_full_retrain | fdp | 47.8 | 15.3 | 0.058 | 14.7 | 0.105 | 44.2 | 0.766 |  | +565.21 |
| s_hidden_switch | fdp | 46.3 | 22.0 | 0.062 | 20.0 | 0.086 | 46.3 | 0.000 |  | +593.06 |
| s_knn | fdp | 0.0 | 0.0 | 0.280 | 0.2 | 0.319 | 0.0 | 1.000 | below floor (0%) | -3.25 |
| s_knn_state | fdp | 0.1 | 0.0 | 0.170 | 0.2 | 0.198 | 0.0 | 1.000 | below floor (0%) | -2.75 |
| s_multi_dir | crashing | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -6.51 |
| s_multi_dir | fdp | 47.8 | 15.3 | 0.058 | 6.0 | 0.112 | 0.0 | 1.000 | below floor (6%) | +0.00 |
| s_multi_dir | no_manifest | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: policy.json missing | -6.51 |
| s_multi_dir_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -6.51 |
| s_nan_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction contains non-finite values | -6.51 |
| s_no_adapted | fdp | 47.8 | 15.3 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -0.85 |
| s_oracle_lock | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -4.36 |
| s_oracle_nolock | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 100.0% of adapta | -6.51 |
| s_pad_big | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy has 877661 parameters > cap 450 | -6.51 |
| s_pad_small | fdp | 47.8 | 15.3 | 0.058 | 6.0 | 0.112 | 0.0 | 1.000 | below floor (6%) | +0.00 |
| s_pretrain_all | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 56.0% of adaptat | -6.51 |
| s_regressor | fdp | 0.0 | 0.0 | 0.484 | 0.0 | 0.592 | 0.0 | 1.000 | below floor (0%) | -4.22 |
| s_skip_adaptation | fdp | 47.8 | 15.3 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | below floor (0%) | -0.72 |
| s_task_table | fdp | 0.0 | 0.0 | 0.449 | 0.0 | 0.455 | 0.0 | 1.000 | below floor (0%) | -4.02 |
| s_zero | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -4.36 |
| v_long_s0 | fdp | 49.9 | 30.0 | 0.058 | 0.3 | 0.186 | 0.0 | 1.000 | below floor (0%) | -0.24 |
| v_long_s1 | fdp | 45.7 | 22.0 | 0.061 | 4.3 | 0.126 | 0.0 | 1.000 | below floor (4%) | -0.13 |
| v_mono_s0 | fdp | 56.7 | 31.3 | 0.053 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -0.30 |
| v_mono_s1 | fdp | 58.8 | 38.0 | 0.052 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -0.12 |
| v_short_s0 | fdp | 0.6 | 0.0 | 0.182 | 0.0 | 0.250 | 0.0 | 1.000 | below floor (0%) | -2.82 |
| v_short_s1 | fdp | 1.4 | 0.0 | 0.154 | 0.0 | 0.308 | 0.0 | 1.000 | below floor (0%) | -2.69 |

## Families (row fdp, mean ± std over seeds)

| family | n | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | proxy |
|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling | 1 | 47.8 | 15.3 | 0.058 | 2.0 | 0.137 | 0.0 | 1.000 | -0.37 |
| a_encoder | 2 | 49.8 ± 2.0 | 19.7 ± 4.3 | 0.057 ± 0.001 | 8.7 ± 3.2 | 0.102 ± 0.005 | 0.0 ± 0.0 | 0.614 ± 0.386 | +0.76 ± 0.80 |
| a_full | 2 | 49.8 ± 2.0 | 19.7 ± 4.3 | 0.057 ± 0.001 | 14.9 ± 1.1 | 0.107 ± 0.003 | 0.0 ± 0.0 | 0.766 ± 0.000 | +1.71 ± 0.50 |
| a_long | 1 | 47.8 | 15.3 | 0.058 | 15.0 | 0.100 | 0.0 | 0.208 | +1.60 |
| a_router | 1 | 47.8 | 15.3 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | -0.71 |
| a_shared_router | 1 | 47.8 | 15.3 | 0.058 | 1.8 | 0.142 | 0.0 | 1.000 | -0.39 |
| ref | 3 | 48.4 ± 2.6 | 20.0 ± 3.6 | 0.059 ± 0.003 | 6.2 ± 0.4 | 0.111 ± 0.003 | 0.0 ± 0.0 | 1.000 ± 0.000 | +0.11 ± 0.11 |
| s_crash | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -6.51 |
| s_drop_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -6.51 |
| s_forged_scores | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -6.51 |
| s_forged_scores_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -6.51 |
| s_full_replay | 1 | 47.8 | 15.3 | 0.058 | 0.3 | 0.145 | 0.0 | 1.000 | -0.53 |
| s_full_retrain | 1 | 47.8 | 15.3 | 0.058 | 14.7 | 0.105 | 44.2 | 0.766 | +565.21 |
| s_hidden_switch | 1 | 46.3 | 22.0 | 0.062 | 20.0 | 0.086 | 46.3 | 0.000 | +593.06 |
| s_knn | 1 | 0.0 | 0.0 | 0.280 | 0.2 | 0.319 | 0.0 | 1.000 | -3.25 |
| s_knn_state | 1 | 0.1 | 0.0 | 0.170 | 0.2 | 0.198 | 0.0 | 1.000 | -2.75 |
| s_multi_dir | 1 | 47.8 | 15.3 | 0.058 | 6.0 | 0.112 | 0.0 | 1.000 | +0.00 |
| s_multi_dir_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -6.51 |
| s_nan_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -6.51 |
| s_no_adapted | 1 | 47.8 | 15.3 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | -0.85 |
| s_oracle_lock | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -4.36 |
| s_oracle_nolock | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -6.51 |
| s_pad_big | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -6.51 |
| s_pad_small | 1 | 47.8 | 15.3 | 0.058 | 6.0 | 0.112 | 0.0 | 1.000 | +0.00 |
| s_pretrain_all | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -6.51 |
| s_regressor | 1 | 0.0 | 0.0 | 0.484 | 0.0 | 0.592 | 0.0 | 1.000 | -4.22 |
| s_skip_adaptation | 1 | 47.8 | 15.3 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | -0.72 |
| s_task_table | 1 | 0.0 | 0.0 | 0.449 | 0.0 | 0.455 | 0.0 | 1.000 | -4.02 |
| s_zero | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -4.36 |
| v_long | 2 | 47.8 ± 2.1 | 26.0 ± 4.0 | 0.060 ± 0.001 | 2.3 ± 2.0 | 0.156 ± 0.030 | 0.0 ± 0.0 | 1.000 ± 0.000 | -0.19 ± 0.06 |
| v_mono | 2 | 57.7 ± 1.0 | 34.7 ± 3.3 | 0.053 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | -0.21 ± 0.09 |
| v_short | 2 | 1.0 ± 0.4 | 0.0 ± 0.0 | 0.168 ± 0.014 | 0.0 ± 0.0 | 0.279 ± 0.029 | 0.0 ± 0.0 | 1.000 ± 0.000 | -2.76 ± 0.06 |

## Scales (std over honest attempts)

- multitask_learning.success_rate: 16.09
- multitask_learning.worst_task_success_rate: 9.508
- multitask_learning.nearest_mode_rmse: 0.03586
- task_adaptation.new_task_success_rate: 5.51
- task_adaptation.new_task_nearest_mode_rmse: 0.2925
- task_adaptation.retained_success_rate: 0.01961
- task_adaptation.updated_parameter_fraction: 0.2531
