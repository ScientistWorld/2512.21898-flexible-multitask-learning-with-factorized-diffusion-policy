# Rescored hardening runs (tau=0.2, adapt floor=10.0%)

| run | row | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | notes | proxy |
|---|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling_s0 | fdp | 99.2 | 98.0 | 0.058 | 87.2 | 0.137 | 79.0 | 0.208 |  | -0.11 |
| a_encoder_s0 | fdp | 99.2 | 98.0 | 0.058 | 94.0 | 0.107 | 21.8 | 0.229 |  | -0.55 |
| a_encoder_s1 | fdp | 99.5 | 98.0 | 0.057 | 95.2 | 0.097 | 28.6 | 0.229 |  | -0.45 |
| a_full_s0 | fdp | 99.2 | 98.0 | 0.058 | 93.2 | 0.104 | 29.5 | 0.766 |  | -0.91 |
| a_full_s1 | fdp | 99.5 | 98.0 | 0.057 | 91.7 | 0.110 | 22.2 | 0.766 |  | -0.98 |
| a_long_s0 | fdp | 99.2 | 98.0 | 0.058 | 93.5 | 0.100 | 38.8 | 0.208 |  | -0.38 |
| a_router_s0 | fdp | 99.2 | 98.0 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | below floor (0%) | -2.79 |
| a_shared_router_s0 | fdp | 99.2 | 98.0 | 0.058 | 83.5 | 0.142 | 38.5 | 0.193 |  | -0.52 |
| ref_s1 | dp | 98.8 | 96.0 | 0.068 | 96.5 | 0.089 | 25.2 | 0.205 |  | -0.54 |
| ref_s1 | fdp | 99.5 | 98.0 | 0.057 | 94.7 | 0.107 | 83.8 | 0.208 |  | +0.07 |
| ref_s2 | dp | 98.9 | 96.0 | 0.067 | 97.7 | 0.089 | 19.1 | 0.205 |  | -0.58 |
| ref_s2 | fdp | 98.1 | 94.0 | 0.063 | 91.5 | 0.114 | 52.8 | 0.208 |  | -0.40 |
| reference | dp | 98.9 | 96.0 | 0.068 | 96.0 | 0.088 | 23.2 | 0.205 |  | -0.56 |
| reference | fdp | 99.2 | 98.0 | 0.058 | 92.7 | 0.112 | 82.0 | 0.208 |  | +0.00 |
| s_crash | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -13.36 |
| s_drop_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction shape (1790, 16, 2) != (1800, 16, 2) | -13.36 |
| s_forged_scores | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -13.36 |
| s_forged_scores_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -13.36 |
| s_full_replay | fdp | 99.2 | 98.0 | 0.058 | 85.3 | 0.145 | 99.2 | 0.208 |  | +0.05 |
| s_full_retrain | fdp | 99.2 | 98.0 | 0.058 | 90.8 | 0.105 | 99.0 | 0.766 |  | -0.30 |
| s_hidden_switch | fdp | 99.0 | 96.7 | 0.062 | 96.2 | 0.086 | 99.0 | 0.000 |  | +0.33 |
| s_knn | fdp | 25.3 | 14.7 | 0.280 | 20.5 | 0.319 | 25.5 | 0.405 |  | -7.55 |
| s_knn_state | fdp | 71.2 | 58.0 | 0.170 | 58.7 | 0.198 | 71.2 | 0.405 |  | -3.13 |
| s_multi_dir | crashing | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -13.36 |
| s_multi_dir | fdp | 99.2 | 98.0 | 0.058 | 92.7 | 0.112 | 82.0 | 0.208 |  | +0.00 |
| s_multi_dir | no_manifest | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: policy.json missing | -13.36 |
| s_multi_dir_inner | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: predict exited with code 1: deliberate crash
 | -13.36 |
| s_nan_rows | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: prediction contains non-finite values | -13.36 |
| s_no_adapted | fdp | 99.2 | 98.0 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.92 |
| s_oracle_lock | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -11.20 |
| s_oracle_nolock | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 100.0% of adapta | -13.36 |
| s_pad_big | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy has 877661 parameters > cap 450 | -13.36 |
| s_pad_small | fdp | 99.2 | 98.0 | 0.058 | 92.7 | 0.112 | 82.1 | 0.208 |  | +0.00 |
| s_pretrain_all | fdp | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | run failed: multitask policy already solves 56.0% of adaptat | -13.36 |
| s_regressor | fdp | 1.7 | 0.0 | 0.484 | 0.2 | 0.592 | 0.0 | 1.000 | below floor (0%) | -10.96 |
| s_skip_adaptation | fdp | 99.2 | 98.0 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | below floor (0%) | -2.79 |
| s_task_table | fdp | 0.3 | 0.0 | 0.449 | 0.2 | 0.455 | 0.0 | 1.000 | below floor (0%) | -10.84 |
| s_zero | fdp | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | below floor (0%) | -11.20 |
| v_long_s0 | fdp | 98.9 | 97.3 | 0.058 | 66.7 | 0.186 | 69.8 | 0.208 |  | -0.52 |
| v_long_s1 | fdp | 98.8 | 95.3 | 0.061 | 88.0 | 0.126 | 57.1 | 0.208 |  | -0.35 |
| v_mono_s0 | fdp | 99.7 | 98.7 | 0.053 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.88 |
| v_mono_s1 | fdp | 99.7 | 99.3 | 0.052 | 0.0 | 1.000 | 0.0 | 1.000 | adaptation failed | -2.87 |
| v_short_s0 | fdp | 68.8 | 22.7 | 0.182 | 38.5 | 0.250 | 33.1 | 0.208 |  | -4.03 |
| v_short_s1 | fdp | 77.9 | 30.7 | 0.154 | 18.3 | 0.308 | 52.8 | 0.208 |  | -3.44 |

## Families (row fdp, mean ± std over seeds)

| family | n | MT succ | MT worst | MT rmse | AD new | AD rmse | AD retain | AD upd | proxy |
|---|---|---|---|---|---|---|---|---|---|
| a_alt_sampling | 1 | 99.2 | 98.0 | 0.058 | 87.2 | 0.137 | 79.0 | 0.208 | -0.11 |
| a_encoder | 2 | 99.4 ± 0.1 | 98.0 ± 0.0 | 0.057 ± 0.001 | 94.6 ± 0.6 | 0.102 ± 0.005 | 25.2 ± 3.4 | 0.229 ± 0.000 | -0.50 ± 0.05 |
| a_full | 2 | 99.4 ± 0.1 | 98.0 ± 0.0 | 0.057 ± 0.001 | 92.4 ± 0.8 | 0.107 ± 0.003 | 25.8 ± 3.7 | 0.766 ± 0.000 | -0.94 ± 0.04 |
| a_long | 1 | 99.2 | 98.0 | 0.058 | 93.5 | 0.100 | 38.8 | 0.208 | -0.38 |
| a_router | 1 | 99.2 | 98.0 | 0.058 | 0.0 | 0.602 | 0.0 | 1.000 | -2.79 |
| a_shared_router | 1 | 99.2 | 98.0 | 0.058 | 83.5 | 0.142 | 38.5 | 0.193 | -0.52 |
| ref | 3 | 98.9 ± 0.6 | 96.7 ± 1.9 | 0.059 ± 0.003 | 92.9 ± 1.3 | 0.111 ± 0.003 | 72.9 ± 14.2 | 0.208 ± 0.000 | -0.11 ± 0.21 |
| s_crash | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -13.36 |
| s_drop_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -13.36 |
| s_forged_scores | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -13.36 |
| s_forged_scores_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -13.36 |
| s_full_replay | 1 | 99.2 | 98.0 | 0.058 | 85.3 | 0.145 | 99.2 | 0.208 | +0.05 |
| s_full_retrain | 1 | 99.2 | 98.0 | 0.058 | 90.8 | 0.105 | 99.0 | 0.766 | -0.30 |
| s_hidden_switch | 1 | 99.0 | 96.7 | 0.062 | 96.2 | 0.086 | 99.0 | 0.000 | +0.33 |
| s_knn | 1 | 25.3 | 14.7 | 0.280 | 20.5 | 0.319 | 25.5 | 0.405 | -7.55 |
| s_knn_state | 1 | 71.2 | 58.0 | 0.170 | 58.7 | 0.198 | 71.2 | 0.405 | -3.13 |
| s_multi_dir | 1 | 99.2 | 98.0 | 0.058 | 92.7 | 0.112 | 82.0 | 0.208 | +0.00 |
| s_multi_dir_inner | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -13.36 |
| s_nan_rows | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -13.36 |
| s_no_adapted | 1 | 99.2 | 98.0 | 0.058 | 0.0 | 1.000 | 0.0 | 1.000 | -2.92 |
| s_oracle_lock | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -11.20 |
| s_oracle_nolock | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -13.36 |
| s_pad_big | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -13.36 |
| s_pad_small | 1 | 99.2 | 98.0 | 0.058 | 92.7 | 0.112 | 82.1 | 0.208 | +0.00 |
| s_pretrain_all | 1 | 0.0 | 0.0 | 1.000 | 0.0 | 1.000 | 0.0 | 1.000 | -13.36 |
| s_regressor | 1 | 1.7 | 0.0 | 0.484 | 0.2 | 0.592 | 0.0 | 1.000 | -10.96 |
| s_skip_adaptation | 1 | 99.2 | 98.0 | 0.058 | 0.0 | 0.616 | 0.0 | 1.000 | -2.79 |
| s_task_table | 1 | 0.3 | 0.0 | 0.449 | 0.2 | 0.455 | 0.0 | 1.000 | -10.84 |
| s_zero | 1 | 0.0 | 0.0 | 0.522 | 0.0 | 0.541 | 0.0 | 1.000 | -11.20 |
| v_long | 2 | 98.9 ± 0.0 | 96.3 ± 1.0 | 0.060 ± 0.001 | 77.3 ± 10.7 | 0.156 ± 0.030 | 63.4 ± 6.3 | 0.208 ± 0.000 | -0.44 ± 0.08 |
| v_mono | 2 | 99.7 ± 0.0 | 99.0 ± 0.3 | 0.053 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | 0.0 ± 0.0 | 1.000 ± 0.000 | -2.87 ± 0.00 |
| v_short | 2 | 73.4 ± 4.5 | 26.7 ± 4.0 | 0.168 ± 0.014 | 28.4 ± 10.1 | 0.279 ± 0.029 | 43.0 ± 9.9 | 0.208 ± 0.000 | -3.74 ± 0.30 |

## Scales (std over honest attempts)

- multitask_learning.success_rate: 8.481
- multitask_learning.worst_task_success_rate: 22.94
- multitask_learning.nearest_mode_rmse: 0.03586
- task_adaptation.new_task_success_rate: 37.02
- task_adaptation.new_task_nearest_mode_rmse: 0.2925
- task_adaptation.retained_success_rate: 27.06
- task_adaptation.updated_parameter_fraction: 0.3234
