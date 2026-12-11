# Phase 3 — Energy efficiency, robust statistics and independent-validation preparation

**After folder organization:** Phase 1 and 2 inputs are in `../phase1/` and `../phase2/`; this phase's notebooks, outputs and figures are in this folder.

## Cohort and interpretation boundary

The original 121 physical batteries and paper split were retained: 40 Train, 41 Primary Test, 40 Secondary Test. Every new predictor uses cycles 10–100. The test groups have already informed Phases 1 and 2; all test figures here are retrospective diagnostics. Phase 3 adds three executed notebooks (`06`–`08`), their CSV audit trails and a frozen external-validation protocol. No new independent cells were available.

The original [Severson et al. study](https://petermattia.com/papers/Severson%2C%20Attia%20et%20al.%20-%202019%20-%20Data-driven%20prediction%20of%20battery%20cycle%20life%20before%20capacity%20degradation.pdf#page=7) used commercial A123 APR18650M1A LFP/graphite cells (1.1 Ah), a 30 °C chamber, varied 0–80% SOC fast-charge policies and common 4 C discharge. Its lifetime endpoint was 80% of nominal capacity, or 0.88 Ah. The local analysis is a 121-cell processed subset with no reliable per-cell policy mapping; it must not be described as a full replication of the paper's 124 cells.

## 1. Incremental value of mean energy efficiency

The training Pearson/Spearman correlations of mean energy efficiency with log10 lifetime are **0.836/0.767**. After both lifetime and energy efficiency are residualized against original log variance, Pearson/Spearman correlations are **0.295/0.292**. Using *out-of-fold* baseline life residuals and fold-out energy residuals gives **0.279/0.289**. This is evidence of a modest conditional association: marginal association measures the unadjusted relationship, while conditional association asks whether energy efficiency explains variation left after log variance. The two-predictor VIF is **3.81**, reflecting material correlation but not rank failure.

| Training-only OLS workflow | Training R² | Adjusted R² | Five-fold OOF RMSE, log10 cycles |
|---|---:|---:|---:|
| Log variance | 0.8014 | 0.7962 | 0.07408 |
| Mean energy efficiency | 0.6992 | 0.6913 | 0.09371 |
| Log variance + mean energy efficiency | 0.8187 | 0.8089 | 0.07187 |

The two-predictor model's retrospective RMSE is 141.4 cycles on the primary group and 189.7 on the secondary, versus 156.9 and 205.8 for baseline. Training-only paired bootstrap of the fixed out-of-fold predictions estimates an RMSE improvement of **0.00220 log10 cycles**, with a **95% interval −0.00424 to 0.00851**; the interval crosses zero. The coefficient bootstrap (2,000 training-cell resamples) gives an exploratory 2.5%–97.5% range of **1.12–15.96** for the unstandardized mean-energy-efficiency coefficient, but earlier predictor discovery invalidates confirmatory interpretation of this interval. These small-sample results support further testing, not a significance claim. See `phase3_associations.csv`, `phase3_coefficient_bootstrap.csv`, `incremental_predictive_value.csv` and `prediction_uncertainty.csv`.

## 2. What energy efficiency contains

For each cycle, with capacity in Ah and energy in Wh,

\[
\eta_Q=Q_d/Q_c,\quad \bar V_c=E_c/Q_c,\quad \bar V_d=E_d/Q_d,\quad
\eta_V=\bar V_d/\bar V_c,\quad \eta_E=E_d/E_c=\eta_Q\eta_V.
\]

The identity holds across all **11,011** evaluated cycles to maximum floating-point error $3.33\times10^{-16}$. The product of the two cell-level means is *not* mathematically the mean of cycle-level products; their numerical difference is small here because cycle ratios vary little. The average cell-level coulombic efficiency is 1.00022 and voltage efficiency 0.87474, producing mean energy efficiency 0.87493. Many individual coulombic ratios are slightly above one (9,314/11,011; 99th percentile 1.0015), suggesting capacity-estimation or segmentation conventions at the measurement precision. They should not be interpreted as physically creating charge. The supplied data cannot isolate the cause.

Adding mean coulombic efficiency to log variance gives OOF RMSE **0.07538**, slightly worse than baseline. Adding mean voltage efficiency gives **0.07128**, near the **0.07187** from mean energy efficiency. Adding both components gives **0.06974**, but three predictors on 40 training cells and retrospective tests do not establish a reliable advantage. The pattern suggests that voltage hysteresis or polarization-related losses may carry more of this predictive signal than measured charge imbalance. Polarization, irreversible capacity loss, protocol effects and measurement effects remain hypotheses, not identified mechanisms. `energy_efficiency_decomposition.csv` contains one row per cell; `phase3_cycle_efficiency.csv` preserves the cycle-level arithmetic.

## 3. Voltage-region ΔQ

The local original low-voltage feature is the mean $Q_{100}(V)-Q_{10}(V)$ over **2.8–3.1 V** on a 300-point 2.8–3.5 V grid. Phase 3 also compares predefined middle **3.1–3.3 V** and high **3.3–3.5 V** regions. A fixed baseline-plus-low-region OLS gives OOF RMSE **0.07878**, middle **0.07441**, and high **0.07579**; the baseline alone is **0.07408**. Selecting the region anew inside each outer training fold gives **0.07355**. Fold choices vary (three middle, one low, one high), so the tiny gain and unstable choice do not support a specific voltage-window mechanism. Representative training-cell curves and all region values are in `phase3_representative_delta_q.csv`, `phase3_voltage_regions.csv` and `figures/phase3_delta_q_regions.png`.

## 4. Measurement quality and robust summaries

The cycle-level audit covers **11,011** records and flags **13** cycles in 13 batteries. Twelve flagged cycles are mainly nonzero `paused` codes without a large energy/capacity jump. `FastCharge_000045_CH1`, cycle 12, combines `paused=-128` with charge energy **5.286 Wh**, discharge energy **4.811 Wh** and discharge capacity **1.539 Ah**, versus approximately **3.697 Wh**, **3.276 Wh** and **1.077 Ah** in ordinary nearby cycles. That pattern is consistent with an abnormal record, but the processed CSV cannot distinguish a sensor/data artifact from an unusual interruption. No row was removed or overwritten. `measurement_quality_audit.csv` contains all raw summary fields needed for review and all flags.

Robust summaries were computed per battery: median, 10% trimmed mean, scaled median absolute deviation and Theil–Sen slope for energy/capacity-related quantities. For the abnormal cell, charge-energy mean/median/trimmed mean are **3.713/3.697/3.697 Wh**; ordinary SD versus scaled MAD are **0.1667/0.00141 Wh**; OLS versus robust cycle slope are **−0.001065/−0.0000143 Wh per cycle**. This illustrates strong sensitivity of SD and OLS slope to the isolated cycle. Replacing mean energy efficiency in the small OLS model with its median changes OOF RMSE from **0.07187 to 0.07117**; trimmed mean gives **0.07181**. These differences are small, with paired bootstrap intervals spanning zero. The median reduces sensitivity to isolated cycles but cannot by itself repair the old voltage/energy group's 73,563-cycle outlier, which involved several correlated energy statistics. `phase3_robust_cycle_features.csv` and `phase3_robust_summary_comparison.csv` preserve all alternatives.

## 5. OLS, Huber, Ridge, Lasso and Elastic Net

All workflows use the same five outer training folds; Ridge, Lasso, Elastic Net and Huber hyperparameters are tuned inside each outer training portion with a preprocessing pipeline. The full pool has 92 predictors and the Phase 2 reduced pool 69. The two-predictor Huber model is effectively indistinguishable from OLS in this sample, suggesting no influential *training response* outlier under its selected loss. Ridge distributes weight across correlated features; Lasso sparsifies, while Elastic Net combines L1 and L2 penalties. Their group-level differences should not be read as causal importance.

| Workflow | Outer-fold RMSE, log10 cycles | Primary test RMSE, cycles | Secondary test RMSE, cycles |
|---|---:|---:|---:|
| Baseline OLS | 0.07408 | 156.9 | 205.8 |
| Log variance + energy mean OLS | 0.07187 | 141.4 | 189.7 |
| Log variance + energy median OLS | 0.07117 | 139.6 | 188.7 |
| Log variance + energy mean Huber | 0.07187 | 141.4 | 189.7 |
| Full Ridge | 0.08724 | 153.0 | 210.4 |
| Reduced Ridge | 0.08761 | 205.2 | 217.2 |
| Full Lasso | 0.07453 | 178.2 | 205.1 |
| Reduced Lasso | 0.07734 | 178.2 | 205.1 |
| Full Elastic Net | 0.07110 | 187.9 | 206.6 |
| Reduced Elastic Net | 0.07577 | 190.0 | 207.3 |

Full Elastic Net has a low outer-fold error but poor primary-test cycle error relative to the small two-predictor model; full/reduced Ridge do not show a consistent transfer advantage. Across the five outer training fits, full-pool Elastic Net's mean pairwise standardized-coefficient cosine is **0.861** and its top-five-feature Jaccard overlap is **0.676**; full Lasso gives **0.855/0.393**. Reduced Ridge's coefficient cosine is **0.859** and top-five overlap **0.521**, compared with reduced Lasso **0.841/0.294**. Thus the L2-containing methods show some greater coefficient/ranking stability here, but this five-fold diagnostic does not establish better prediction. See `phase3_coefficient_fold.csv` and `phase3_coefficient_stability_summary.csv`. `robust_model_comparison.csv` includes log- and cycle-scale metrics, while `phase3_regularization_fold_audit.csv` records fold-specific tuning. Paired out-of-fold uncertainty intervals in `prediction_uncertainty.csv` often cross zero. Repeated experiments on new cells are needed to resolve differences this small.

## 6. Frozen next test

`EXTERNAL_VALIDATION_PROTOCOL.md` specifies a genuinely new compatible cell cohort, required raw charge/discharge curves and per-cycle Ah/Wh measurements, QC flags, locked predictors, coefficients, observation horizon and metrics. `frozen_external_model_coefficients.csv` and `frozen_training_manifest.csv` freeze OLS fits to the original 40 training cells. A new cohort must not be used for refitting or tuning. No independent validation has yet occurred.

## Remaining limits

Only 40 training cells support estimates across many correlated predictors. Bootstrap intervals here resample fixed out-of-fold predictions and do not account for earlier feature discovery; all historical test results are reused retrospectively. The project lacks raw `.mat`/`.pkl` charging-policy mappings and within-cycle time traces, preventing a causal separation of electrochemical response from policy/instrument effects. The local curve CSV spans 2.8–3.5 V, narrower than the 2.0–3.5 V interpolation described in the paper; the frozen protocol therefore specifies the local baseline exactly. No ordinary post-selection p-value is treated as confirmatory.

## Reproduction

Run notebooks `06`, `07`, then `08` from this directory. They use `phase3.py`, the unchanged Phase 1/2 tables, NumPy, pandas, SciPy, scikit-learn, matplotlib, Jupyter and nbclient. All delivered notebooks were executed from beginning to end. Re-running writes only Phase 3 outputs; original research files remain intact.
