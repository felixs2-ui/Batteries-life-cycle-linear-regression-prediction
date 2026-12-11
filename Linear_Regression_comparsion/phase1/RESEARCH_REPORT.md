# Early-cycle electrochemical features and linear prediction

## Data and design

The available processed data contain 138 summary CSVs and 138 interpolated curve CSVs. The existing `cell_features_batch1.csv` supplies verified cell IDs, lifetimes, barcodes and the original paper group assignments for 121 physical cells: 40 training, 41 primary test and 40 secondary test. The other 17 files were not assigned a reliable label and paper split here, so they were not silently added. All derived predictors use cycles 10–100. Each row in `comprehensive_battery_features.csv` is one battery. Cell ID, barcode, group and lifetime are excluded from predictors.

The original baseline `log_variance` was preserved. An independently computed value from the supplied discharge curves correlates 0.9999998 with it across 121 cells; its small numerical differences reflect interpolation/grid details. Thus this check also validates the curve extraction, while the two variables should be considered duplicates for scientific interpretation.

## What was measured

The feature table has 121 rows and 96 columns, including four metadata/outcome columns. Its feature dictionary gives formulas, raw sources, units, cycle intervals and limitations. Categories cover discharge curve shape, charge/discharge capacity, DC resistance, temperature, charging duration, coulombic efficiency and energy/average voltage. In this cohort all derived feature columns are populated after invalid-ratio rules; this does **not** establish that every raw reading is artifact-free.

The original curve CSV contains interpolated voltage samples and no verified within-cycle time coordinate. It is unsuitable for reliable heating-rate, duration or $\int VI\,dt$ calculations. Summary energy and temperature integrals were used instead. Differential-capacity peaks were not extracted: robust smoothing, peak identity and width comparisons need a quality audit beyond the interpolated curves. Charge policy was omitted because the provided per-cell files do not contain a verified policy mapping. Batch/cell IDs were used for tracking and grouping only.

## Model findings

All selection and tuning used the 40 training cells. The model comparison table distinguishes 5-fold training out-of-fold error from test error. The two paper test groups have been examined in earlier project notebooks, so they are not historically untouched. They were not used to tune this analysis.

| Workflow | Training CV RMSE, log10 cycles | Primary test R², log scale | Primary test RMSE, cycles | Secondary test R², log scale | Secondary test RMSE, cycles |
|---|---:|---:|---:|---:|---:|
| Original log-variance OLS | 0.074 | 0.837 | 157 | 0.599 | 206 |
| All features Lasso | 0.076 | 0.885 | 158 | 0.404 | 235 |
| Forward adjusted R² OLS | 0.068 | 0.848 | 178 | 0.701 | 184 |

The forward adjusted-R² sequence chose `log_variance`, mean energy efficiency, low-voltage mean ΔQ, and ΔQ standard deviation. Adjusted R² rose from 0.796 to 0.830 on training data. The primary test's log-scale R² improved slightly, but its cycle RMSE worsened. The secondary test improved on both displayed measures. The all-feature Lasso improved primary log-scale R², but its cycle RMSE was approximately the same as baseline and it worsened on the secondary group. This mixed result does not establish a reliable overall improvement over the simpler baseline.

Across 20 bootstrap samples, the recomputed log variance was selected in every fit and the original log variance in 50%. They carry almost identical information, so their frequencies should be considered together. Mean energy efficiency appeared in 70%, charging-duration mean and resistance variability in 60% each, but their selection was less stable. A zero Lasso coefficient does not establish physical irrelevance; correlated predictors can substitute for one another.

The group comparisons do not show a consistent incremental benefit from capacity, resistance, temperature, charging duration, efficiency or energy features over the original baseline across the two paper test groups. The energy-only model's primary test cycle RMSE exceeds 11,000 cycles because back-transforming an extrapolated log prediction magnifies error. These are predictive comparisons, not tests of causal degradation mechanisms. The secondary group is especially different from training for several feature-only models, consistent with batch or charging-policy transfer difficulty. No mechanism can be inferred from these coefficients alone.

## Limitations and next work

Only 40 batteries are available for training, while the candidate pool is much wider. The 5-fold CV estimates are noisy and the bootstrap frequencies depend on sample composition. The feature groups include correlated measurements, and the grouped Lasso experiments are exploratory. The forward model uses training-only correlation screening before subset selection, repeated inside each CV fold; it is not an exhaustive search over all features. Conventional p-values after this selection would be misleading and are not reported.

The random 80/20 split from the older notebook, one-standard-error Lasso rule, drop-one-group ablations, post-Lasso OLS, and quantitative differential-capacity peak validation are not included in this version. A stronger next experiment would collect more cells under controlled policies, independently verify the policy and batch metadata, and pre-register a small set of physical predictors before evaluating a newly collected batch.

## Reproduction

From this folder, run notebooks `01`, `02`, then `03` with Python, NumPy, pandas, SciPy, scikit-learn, matplotlib, seaborn and Jupyter installed. `analysis.py` holds the reusable extraction and model functions; `build_notebooks.py` creates the notebook templates. The delivered notebooks contain executed outputs. CSV results and PNG figures are stored beside them and in `figures/`.
