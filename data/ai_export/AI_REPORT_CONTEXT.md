# ISO 19206-2 Pedestrian Target — Numerical Data Package for AI Report Writing

## 1. Optimization Selected Optima (Iteration 1 | Simplicity-First: J2=0.50, J1=0.30, J3=0.20)
| mechanism   |   J1_impact |   J2_dfa_sec |   J3_cost_eur |   weighted_score |   part_count | joint_type      |   foam_rho_kg_m3 |   foam_t_mm |   tube_d_mm |   rmse_theta_deg |
|:------------|------------:|-------------:|--------------:|-----------------:|-------------:|:----------------|-----------------:|------------:|------------:|-----------------:|
| mechA       |      0.4318 |        456.5 |        1460.9 |           0.1228 |           62 | magnetic_velcro |            28.08 |        69.4 |        22.3 |             3    |
| mechB       |      0.4426 |        429   |        1555.6 |           0.1116 |           56 | magnetic_velcro |            28.24 |        69.8 |        22.3 |             1.06 |
| mechC       |      1.0135 |        525   |        1893.4 |           0.5519 |           42 | shear_pin       |            28.18 |        70   |        25.5 |             0.35 |

## 2. 18-Run Computer Vision & AEB Validation (YOLOv8m-pose, imgsz=1280)
scenario mechanism  detection_rate_pct  mean_confidence  depth_mae_m  depth_rmse_m  pose_knee_rmse_deg  aeb_trigger_time_s  final_clearance_m  carrier_bbox_leakage_px
      S1     mechA               74.44            0.763        1.157         2.252               14.46               1.500              6.667                   -11.87
      S1     mechB               73.33            0.781        1.104         2.236               15.48               1.633              5.334                   -11.87
      S1     mechC               74.44            0.774        1.117         2.224               17.14               1.667              5.000                   -11.71
      S2     mechA               55.56            0.762        0.848         0.982               14.74               1.267              6.333                    -2.42
      S2     mechB               57.78            0.727        0.935         1.231               14.86               1.267              6.333                    -5.10
      S2     mechC               56.67            0.766        0.857         0.996               14.01               1.267              6.333                    -2.86
      S3     mechA               48.89            0.770        1.257         2.940               13.70               1.433              5.786                   -17.42
      S3     mechB               47.78            0.757        1.201         2.985               12.00               1.433              5.786                   -17.64
      S3     mechC               50.00            0.751        1.287         2.930               11.00               1.333              6.897                   -17.00
      S4     mechA               83.33            0.597        1.354         2.010               30.03               1.500              7.540                    -9.38
      S4     mechB               88.89            0.585        1.102         1.507               29.12               1.467              7.864                   -12.64
      S4     mechC               88.89            0.591        1.173         1.399               29.04               1.467              7.864                   -15.36
      S5     mechA               55.56            0.651        2.105         3.762               12.73               1.667              5.000                    -1.72
      S5     mechB               56.67            0.630        2.129         4.035               12.38               1.600              5.667                   -13.06
      S5     mechC               60.00            0.637        2.165         3.939               12.82               1.700              4.667                   -12.24
      S6     mechA               15.56            0.341        2.166         4.480                2.78               1.500              6.667                   -46.24
      S6     mechB               20.00            0.345        1.810         3.948                2.46               1.467              7.000                   -36.46
      S6     mechC               13.33            0.355        2.183         4.748                2.26               1.467              7.000                   -52.71

## 3. Monte Carlo Robustness (N=1000, +/-25% weight & constant perturbation)
{
  "trials": 1000,
  "win_rate_pct": {
    "mechA": 38.6,
    "mechB": 61.3,
    "mechC": 0.1
  },
  "nominal_gap_B_minus_A": -0.0939
}

## 4. Resolution Comparison (imgsz=640 PoC vs imgsz=1280 Iter 1)
[
  {
    "config": "Baseline PoC (imgsz=640)",
    "detection_rate_pct": 57.78,
    "first_detection_dist_m": 17.33,
    "depth_mae_m": 0.417,
    "mean_confidence": 0.81
  },
  {
    "config": "Iter 1 Mech B (imgsz=1280)",
    "detection_rate_pct": 73.33,
    "first_detection_dist_m": 22.33,
    "depth_mae_m": 1.104,
    "mean_confidence": 0.781
  }
]

## 5. Realistic Hollow BOM Summary & Iteration 1 vs. Iteration 2 Mass Refinement
{
  "mechA": {
    "total_parts_listed": 63,
    "hollow_realistic_total_mass_kg": 18.5,
    "dummy_only_mass_kg": 8.17,
    "direct_bom_cost_eur": 2129.7,
    "direct_bom_cost_mtoman_est": 181.0
  },
  "mechB": {
    "total_parts_listed": 56,
    "hollow_realistic_total_mass_kg": 17.84,
    "dummy_only_mass_kg": 7.51,
    "direct_bom_cost_eur": 2145.5,
    "direct_bom_cost_mtoman_est": 182.4
  },
  "mechC": {
    "total_parts_listed": 42,
    "hollow_realistic_total_mass_kg": 20.18,
    "dummy_only_mass_kg": 9.85,
    "direct_bom_cost_eur": 2166.0,
    "direct_bom_cost_mtoman_est": 184.1
  }
}

## 6. YOLOv8 n/s/m/l Benchmark (640 vs 1280, fig19)
[
  {
    "model": "yolov8n-pose",
    "imgsz": 640,
    "fps": 55.3,
    "det_rate_pct": 60.0,
    "mean_conf": 0.644,
    "depth_mae_m": 0.564
  },
  {
    "model": "yolov8n-pose",
    "imgsz": 1280,
    "fps": 53.0,
    "det_rate_pct": 90.0,
    "mean_conf": 0.675,
    "depth_mae_m": 0.804
  },
  {
    "model": "yolov8s-pose",
    "imgsz": 640,
    "fps": 75.4,
    "det_rate_pct": 51.11,
    "mean_conf": 0.68,
    "depth_mae_m": 0.545
  },
  {
    "model": "yolov8s-pose",
    "imgsz": 1280,
    "fps": 43.8,
    "det_rate_pct": 71.11,
    "mean_conf": 0.744,
    "depth_mae_m": 0.866
  },
  {
    "model": "yolov8m-pose",
    "imgsz": 640,
    "fps": 57.2,
    "det_rate_pct": 52.22,
    "mean_conf": 0.72,
    "depth_mae_m": 0.538
  },
  {
    "model": "yolov8m-pose",
    "imgsz": 1280,
    "fps": 19.6,
    "det_rate_pct": 73.33,
    "mean_conf": 0.781,
    "depth_mae_m": 1.104
  },
  {
    "model": "yolov8l-pose",
    "imgsz": 640,
    "fps": 33.3,
    "det_rate_pct": 55.56,
    "mean_conf": 0.748,
    "depth_mae_m": 0.702
  },
  {
    "model": "yolov8l-pose",
    "imgsz": 1280,
    "fps": 11.2,
    "det_rate_pct": 77.78,
    "mean_conf": 0.769,
    "depth_mae_m": 0.805
  }
]

## 7. Available Per-Figure Numerical CSVs (`data/ai_export/tables/`)
- `bom_mechA.csv`
- `bom_mechB.csv`
- `bom_mechC.csv`
- `fig01_gait_kinematics.csv`
- `fig02_pareto_3panels.csv`
- `fig03_nsga2_convergence.csv`
- `fig04_score_and_radar.csv`
- `fig05_cad_mass_breakdown.csv`
- `fig06_sensitivity_4panel.csv`
- `fig07_correlation_heatmap.csv`
- `fig08_cv_scenario_heatmaps.csv`
- `fig09_ablation_and_trajectories.csv`
- `fig10_carrier_leakage_and_aeb.csv`
- `fig11_scenarios_metadata.csv`
- `fig12_cad_views_summary.csv`
- `fig13_monte_carlo_trials.csv`
- `fig13_tornado_sensitivity.csv`
- `fig14_impact_and_aeb_physics.csv`
- `fig15_resolution_640_vs_1280.csv`
- `fig16_tipping_stability.csv`
- `fig17_iter1_vs_iter2_refinement.csv`
- `fig18_pareto_parallel_coords.csv`
- `fig19_yolo_models_benchmark.csv`


## 8. Iteration 2 (BS ISO 19206-2:2018 Official Normative Upgrade)
Applied Clauses: 5.3 (60 km/h), 5.4 (hand-tool repair), 5.6.1 + Annex A Table A.1 (exact dimensions + 5 deg torso lean), Annex B.2.1 (long sleeves, hair cap, matte shoes), Annex D Clause D.1 (hip-only mechA_hip), Hollow CAD shell.

### Iteration 2 Optimization & Hollow CAD Results (4 Mechanisms @ 60 km/h)
| mechanism   |   J1_impact_60kmh |   J2_dfa_sec |   J3_cost_eur |   weighted_score |   part_count | joint_type      |   cad_hollow_total_kg |   cad_dummy_kg |   cad_hard_above_055m_kg |
|:------------|------------------:|-------------:|--------------:|-----------------:|-------------:|:----------------|----------------------:|---------------:|-------------------------:|
| mechA_hip   |            0.4842 |        225.5 |        1152.2 |           0.071  |           30 | magnetic_velcro |                24.437 |          6.364 |                    0.435 |
| mechA       |            0.5243 |        456.5 |        1463.5 |           0.2603 |           62 | magnetic_velcro |                23.239 |          6.715 |                    0.641 |
| mechB       |            0.5894 |        429   |        1589.7 |           0.2854 |           56 | magnetic_velcro |                25.655 |          7.06  |                    0.621 |
| mechC       |            1.2818 |        525   |        1897   |           0.557  |           42 | shear_pin       |                29.407 |         11.054 |                    4.046 |

### CV Validation Comparison: v01 (Iter 1) vs. v02 (ISO 19206-2:2018 Iter 2) on S1 (Day) & S5 (Night)
| ver   | scenario   | mechanism   |   detection_rate_pct |   mean_confidence |   depth_mae_m |   pose_knee_rmse_deg |   aeb_trigger_time_s |   final_clearance_m |   carrier_bbox_leakage_px |
|:------|:-----------|:------------|---------------------:|------------------:|--------------:|---------------------:|---------------------:|--------------------:|--------------------------:|
| v01   | S1         | mechA       |                74.44 |             0.763 |         1.157 |                14.46 |                1.5   |               6.667 |                    -11.87 |
| v01   | S1         | mechB       |                73.33 |             0.781 |         1.104 |                15.48 |                1.633 |               5.334 |                    -11.87 |
| v01   | S1         | mechC       |                74.44 |             0.774 |         1.117 |                17.14 |                1.667 |               5     |                    -11.71 |
| v02   | S1         | mechA       |                71.11 |             0.77  |         0.731 |                15.15 |                1.433 |               7.334 |                     -5.24 |
| v02   | S1         | mechA_hip   |                67.78 |             0.729 |         1.041 |                 4.77 |                1.333 |               8.334 |                    -14.77 |
| v02   | S1         | mechB       |                71.11 |             0.771 |         0.863 |                16.22 |                1.333 |               8.334 |                     -4.68 |
| v02   | S1         | mechC       |                73.33 |             0.764 |         1.055 |                14.43 |                1.267 |               9     |                    -13.61 |
| v01   | S5         | mechA       |                55.56 |             0.651 |         2.105 |                12.73 |                1.667 |               5     |                     -1.72 |
| v01   | S5         | mechB       |                56.67 |             0.63  |         2.129 |                12.38 |                1.6   |               5.667 |                    -13.06 |
| v01   | S5         | mechC       |                60    |             0.637 |         2.165 |                12.82 |                1.7   |               4.667 |                    -12.24 |
| v02   | S5         | mechA       |                63.33 |             0.645 |         0.776 |                11.41 |                1.067 |              11     |                     -2.43 |
| v02   | S5         | mechA_hip   |                53.33 |             0.645 |         0.615 |                 4.67 |                1.367 |               8     |                    -12.21 |
| v02   | S5         | mechB       |                57.78 |             0.662 |         0.9   |                14.46 |                1.6   |               5.667 |                    -12.58 |
| v02   | S5         | mechC       |                61.11 |             0.678 |         0.657 |                13.11 |                1.567 |               6     |                    -10.77 |

Total PNG figures in docs/figures/: 22
Total numerical CSVs in data/ai_export/tables/: 25
