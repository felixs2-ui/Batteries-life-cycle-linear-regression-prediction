# Phase 2 — Feature selection, robustness and electrochemical interpretation

**After folder organization:** Phase 1 input tables and original model results are in `../phase1/`; this phase's notebooks, outputs and figures are in this folder.

## Scope and reproducibility

This is an extension of Phase 1. Its three notebooks, raw CSVs, comprehensive feature table and model results were preserved. The two new executed notebooks are `04_feature_selection_refinement.ipynb` and `05_model_robustness_and_distribution_shift.ipynb`. `phase2.py` contains their reusable calculations. The cohort remains 121 batteries: 40 original Train, 41 Primary Test and 40 Secondary Test. All predictors use only cycles 10–100; outcome and cell identifiers never enter a model. The two paper test groups and the historical random split have been inspected in prior work. All test analyses below are **retrospective**, not independent new validation.

## Redundancy audit and reduced pool

The original 92-feature pool was reduced to **69** by rules fixed from feature definitions, without using lifetime or test outcomes. Original `log_variance` stays. `delta_q_log_variance_recomputed` uses the same physical ΔQ curve on a slightly different grid; the training Pearson correlation with the original is 0.99999977. Also,

\[
\log_{10}\{\mathrm{Var}(\Delta Q)\}=2\log_{10}\{\mathrm{SD}(\Delta Q)\}
\]

holds to a maximum numerical discrepancy of about $1.5\times10^{-14}$ in the supplied feature table. The recomputed log variance and ΔQ standard deviation were therefore removed. Cycle 100–10 differences were removed when both endpoints were kept, as was discharge retention when its numerator and denominator were kept. Middle-cycle snapshots were omitted while endpoints, means, slopes and variability were retained. The complete reasoning is in `reduced_feature_dictionary.csv`.

`feature_redundancy_report.csv` contains the explicit mathematical relationships plus 85 training-set pairs with $|r|>0.98$ that are **empirically** correlated. High correlation alone does not make different physical measurements identical. For example, low-voltage mean ΔQ and ΔQ standard deviation correlate about −0.9994 in training, yet only the latter is mathematically determined by curve variance. These two were compared in the forward-model follow-up instead of assuming identical mechanisms.

## Adjusted R² and focused energy-efficiency analysis

The Phase 1 forward sequence was reproduced. The training adjusted $R^2$ values after adding each feature were 0.7962 (`log_variance`), 0.8089 (mean energy efficiency), 0.8277 (low-voltage mean ΔQ) and 0.8297 (ΔQ standard deviation). The matching training $R^2$, fixed-subset out-of-fold RMSE, formulas, physical categories and correlations with prior predictors are in `adjusted_r2_phase2_detail.csv`. The fourth feature adds only 0.0020 adjusted $R^2$ and is a nonlinear representation of the same ΔQ variance signal. Removing it improves primary-test cycle RMSE from 178 to 156 and secondary-test RMSE from 184 to 177 in the retrospective comparison. This is suggestive, not a new unbiased test.

Mean energy efficiency is the average of $E_{discharge,k}/E_{charge,k}$ for cycles 10–100. It is dimensionless. For all 121 cells, its recomputation matches the summary CSV's `energy_efficiency` to floating-point precision; no nonpositive charge/discharge energy pairs occurred in this window. It is strongly correlated with `log_variance` in training ($r=-0.859$), but it adds some distinct predictive information in a **prespecified two-predictor OLS follow-up**:

| Model | Nested train CV RMSE, log10 cycles | Primary test RMSE, cycles | Secondary test RMSE, cycles |
|---|---:|---:|---:|
| Original log-variance OLS | 0.0741 | 156.9 | 205.8 |
| Log variance + mean energy efficiency OLS | 0.0719 | 141.4 | 189.7 |
| Log variance + low-voltage mean ΔQ OLS | 0.0788 | 172.0 | 198.0 |
| Original four-feature forward OLS | 0.0695* | 177.9 | 184.1 |

\*The table's forward OLS row uses its already identified fixed four-feature sequence. The Phase 1 notebook separately evaluated the complete forward-selection procedure inside each fold. The Phase 2 fixed-sequence CV must not be mistaken for a new unbiased assessment of feature discovery.

## Full, reduced and post-Lasso comparisons

Phase 2 used the same five outer training folds for every workflow. Within each outer training portion, a three-fold inner search refitted median imputation and scaling for each alpha. Minimum-error and one-standard-error rules used the same logarithmic 25-alpha grid. Post-Lasso OLS repeated selection inside outer folds and refitted OLS only when its selected design had residual degrees of freedom and full rank. Conventional post-selection p-values were not reported.

| Model | Nested train CV RMSE, log10 cycles | Primary test RMSE, cycles | Secondary test RMSE, cycles |
|---|---:|---:|---:|
| Full Lasso, minimum error | 0.0738 | 183.1 | 204.7 |
| Reduced Lasso, minimum error | 0.0764 | 183.1 | 204.7 |
| Full Lasso, one SE | 0.0806 | 203.3 | 216.3 |
| Reduced Lasso, one SE | 0.0748 | 203.4 | 216.2 |
| Full post-Lasso OLS | 0.0787 | 144.3 | 242.4 |
| Reduced post-Lasso OLS | 0.0738 | 144.4 | 242.5 |

The reduced and full models make nearly identical test predictions at their chosen alpha, so removing redundant columns simplifies interpretation without a clear generalization gain. Post-Lasso OLS has a strong primary-test result but a poor secondary-test result. No one workflow wins consistently across both paper groups. `refined_model_comparison.csv` includes log- and cycle-scale R², MAE and MAPE; `lasso_alpha_selection.csv`, `lasso_coefficient_paths.csv` and the figures show tuning and shrinkage.

## Feature groups and stability

`updated_feature_group_ablation.csv` compares baseline plus each physical group and reduced full Lasso minus each group, using identical outer folds and independent tuning. Some larger groups improve training CV markedly: baseline plus voltage/energy has RMSE 0.0539 and baseline plus capacity 0.0566, versus 0.0741 for baseline alone. Their primary-test cycle RMSEs are 264.5 and 315.8, however. This disagreement is consistent with overfitting or group shift; it is not evidence that those groups are uniquely useful. Removing the discharge-curve group also removes the original `log_variance`, so its deterioration primarily reflects loss of the established baseline. Group-level selection frequencies are in `phase2_group_selection_frequency.csv`.

There are **100 battery-level bootstrap samples per pool**. All copies of a sampled battery stay together in the inner GroupKFold. The reduced pool selects original `log_variance` in 100% of samples and mean energy efficiency in 84%; the full pool selects the near-duplicate recomputed log variance in 99%, original log variance in 40%, and mean energy efficiency in 81%. The original/recomputed split demonstrates how near-duplicates compete for Lasso credit. Temperature-related variables are often selected as a group, but individual temperature coefficients vary. Selection frequency describes stability of a predictive workflow, not proof of a physical cause.

## Distribution shift and the extreme energy prediction

Relative to training, the secondary-test mean energy efficiency is 1.38 training standard deviations higher, mean log variance is 1.28 lower, low-voltage mean ΔQ is 1.10 higher, and resistance variability is 1.17 lower. Thirty-three of its 40 resistance-variability values fall below the training minimum. These descriptive shifts help explain why a model may transfer poorly, but they do not establish a charging-policy cause. The PCA plot uses a training-fitted imputer, scaler and axes. Distribution and range counts are in `distribution_shift_report.csv`.

The **Phase 1 voltage/energy feature-group Lasso**, not the single mean-energy-efficiency OLS, predicted **73,562.7 cycles** for `FastCharge_000045_CH1` (actual 1,852; predicted log10 life 4.8667). Its mean energy efficiency is 0.8864, slightly above the training maximum 0.88485. More strikingly, cycle 12 has charge energy 5.286 Wh and discharge energy 4.811 Wh, versus roughly 3.697 and 3.276 Wh on ordinary nearby cycles; `paused=-128` there. This pushes early energy standard deviations far outside training ranges. The old Lasso used 12 correlated voltage/energy predictors, and extrapolation followed by $10^{\hat y}$ magnified the cycle-scale error. `energy_outlier_diagnostics.csv` gives each selected predictor, training range and log/cycle prediction; `energy_outlier_raw_cycles.csv` preserves the cycle-level evidence. This is a retrospective artifact investigation. The test cell was **not** edited or excluded to improve reported performance.

## Historical random split and data limits

The prior seed-42 random 80/20 split gives baseline RMSE 119.1 cycles and reduced one-SE Lasso RMSE 120.8 cycles. It mixes paper cohorts and has been used in earlier research, so it is an exploratory historical comparison only. See `phase2_random_split.csv`.

The README describes dQ/dV and charging-policy fields in original `.pkl`/`.mat` data, but those files are absent from this checkout; the available processed curve CSVs lack a time axis and a verified policy map. No differential-capacity peak or charging-policy predictor was fabricated. Derivatives of the interpolated curves would require a separate smoothing, peak-identity and measurement-quality audit. None of these associations demonstrates an electrochemical mechanism. The next credible test is a preregistered small predictor set evaluated on a newly collected, policy-documented battery cohort.

## Run order

From this folder, execute notebook `04` then `05`. They use `phase2.py`, the existing feature table and dictionary, and standard scientific Python packages. Both delivered notebooks were executed from beginning to end. The notebooks create the required Phase 2 CSVs and figures under `figures/`.
