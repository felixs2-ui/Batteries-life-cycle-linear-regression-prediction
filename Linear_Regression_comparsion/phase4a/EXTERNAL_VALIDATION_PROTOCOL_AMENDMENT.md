# Phase 4A amendment: candidate cohorts and exploratory model lock

**Status:** Fixed before external cell measurements or outcomes were loaded. The [Phase 3 primary protocol](../phase3/EXTERNAL_VALIDATION_PROTOCOL.md) controls the confirmatory analysis. This amendment does not change its coefficients, target, quality rules, or success criterion. Phase 4B requires a dataset choice after review.

## Hypotheses and analysis hierarchy

1. **Primary:** The frozen `log_variance + energy_efficiency_mean` OLS model has lower cycle-scale RMSE than frozen `log_variance` OLS on exactly the same independent, scorable A123 LFP/graphite cells. The Phase 3 paired bootstrap interval and log-scale metrics accompany the result.
2. **Secondary sensitivity:** The already frozen median-energy-efficiency OLS model tests whether isolated abnormal cycles explain a mean-based effect. It cannot replace the primary model post hoc.
3. **Secondary mechanistic descriptions:** Compare mean voltage efficiency with mean coulombic efficiency, using cycle-level identity `ηE=ηQ×ηV`. These comparisons are descriptive, not a causal diagnosis and not a model-selection exercise.
4. **Exploratory:** The seven-feature Lasso below probes transfer of the Phase 3.5 physical subset. Ridge-versus-Lasso and full-pool comparisons remain historical, exploratory observations and are not Phase 4B validation models. The seven-feature result cannot alter a primary conclusion.

## Exact seven predictors

All units and cycle indices are those of the local Phase 1–3 processed data. `10:100` means the 91 inclusive cycles.

| Predictor | Locked extraction |
|---|---|
| `log_variance` | `log10(var_population(Qd,100(V)−Qd,10(V)))`; discharge Q in Ah interpolated onto 1,000 points from **2.8 to 3.5 V**. This is the local grid, not the Severson paper's wider interval. |
| `energy_efficiency_mean` | Arithmetic mean of `Edis/Echg` per cycle 10–100, with energies in Wh. |
| `voltage_efficiency_mean` | Arithmetic mean of `(Edis/Qdis)/(Echg/Qchg)` per cycle 10–100; Wh/Ah is V. |
| `discharge_capacity_10` | Cycle-10 discharge capacity in Ah. |
| `dc_internal_resistance_100` | Cycle-100 recorded DC internal resistance in ohm; the measurement pulse and timing must match before scoring. |
| `temperature_average_mean` | Arithmetic mean of each cycle's average temperature, cycles 10–100, °C. |
| `charge_duration_mean` | Arithmetic mean of each cycle's charge duration, cycles 10–100, seconds; phase boundaries must match. |

## Frozen exploratory seven-feature Lasso

The optional model uses the **same 40 Train cell IDs** as `../phase3/frozen_training_manifest.csv` and target `log10(cycle_life)`. Feature order is the table above. `alpha=0.007924828983539177` is the already selected `small_physical_7` Lasso value from `../phase3_5/optimal_lambda_by_fold.csv` (`all_40_training`). No alpha search was rerun. The model was refitted once with this existing alpha and the Phase 3.5 preprocessing: median imputation, then `StandardScaler` using only Train 40, then scikit-learn Lasso with unpenalized intercept, `max_iter=20000`, `tol=1e-4`. The exact standardized coefficients and intercept are archived in `exploratory_seven_feature_coefficients.csv`; per-feature imputation medians and scaling means/scales in `exploratory_seven_feature_preprocessing.csv`. Prediction is `10**(intercept + Σ standardized_coefficient × (imputed_x−mean)/scale)`. The script `build_phase4a.py` reproduces the fit without reading any external data. The Phase 3 coefficients were neither read for refitting nor overwritten.

## Admission gates and QC

Only a cohort with confirmed **new physical cells** and identical core measurement definitions can enter the direct comparison. Before opening any external lifetime column: inventory source files, map physical cell IDs to dates/lots/batches, compare them with all 121 original IDs and available trace fingerprints, inspect license, verify 10/100 curve coverage and all 91 cycle-level energy/capacity records, and record acquisition protocol. A different repository name or a transformed copy does not establish independence. Keep cell IDs and feature-compatibility tables separate from the outcome table. Do not use lifetime values to choose eligible cells, preprocessing, voltage range, alpha, or features.

Apply the Phase 3 frozen quality actions: finite curves across the common 2.8–3.5 V grid; positive phase energies and capacities; full 10–100 window; documented 80%-of-1.1-Ah lifetime crossing; flag abnormal cycles but keep valid flagged records in the primary mean. Do not impute missing external cycles or infer DC resistance from a different measurement procedure. If a required predictor is absent, the seven-feature exploratory model is unscorable; it does not prevent the two primary models if their required predictors exist. If energy must be integrated, use ordered V/I/time traces, verified current sign and phase segmentation, Wh from `∫|VI|dt/3600`; check against instrument summaries before scoring. Any changed discharge policy, capacity endpoint, chemistry, or grid requires a separately declared transfer experiment, not silent direct validation.

## Metrics and stopping rule

For the primary pair, retain the Phase 3 locked metrics and paired battery bootstrap on the same eligible cells: log and cycle R²/RMSE/MAE, cycle MAPE, per-cell errors, missing/flag counts and observed-versus-predicted plots. For the seven-feature model, if all gates pass, report these same metrics on its own clearly stated common subset and predictor-range shifts, labelled exploratory. Do not compare its error to the primary pair on different cells without a matched-subset table. No external predictions or lifetime analyses are authorized in Phase 4A.
