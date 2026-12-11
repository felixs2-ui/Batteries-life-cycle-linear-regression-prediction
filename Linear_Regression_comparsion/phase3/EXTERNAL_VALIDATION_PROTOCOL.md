# Frozen protocol for a genuinely independent battery cohort

**Status:** Prepared after Phases 1–3, before access to any future external cohort. No independent cohort is included in this repository. Do not revise the primary analysis after viewing future outcomes.

## Target population and provenance

The closest replication target is commercial A123 APR18650M1A lithium iron phosphate (LFP)/graphite cells, nominal 1.1 Ah and 3.3 V, tested in a 30 °C chamber. The [original study's Methods](https://petermattia.com/papers/Severson%2C%20Attia%20et%20al.%20-%202019%20-%20Data-driven%20prediction%20of%20battery%20cycle%20life%20before%20capacity%20degradation.pdf#page=7) describe 72 one- or two-step fast-charge policies from 0% to 80% state of charge, then a common 1 C CC-CV charge to 3.6 V and 4 C CC-CV discharge to 2.0 V. The three original batches differed in rest periods. A new cohort should document cell lot, instrument, ambient and cell temperature, current/voltage calibration, protocol steps and rest periods per cell. Different chemistry or testing conditions require a separately labelled transfer study, not a direct replication claim.

Cycle life is the number of cycles until discharge capacity first falls below 80% of nominal 1.1 Ah, i.e. **0.88 Ah**, using the same cycle-label convention as the current CSVs. Follow every evaluation cell to end of life. Do not infer lifetime from early capacity trends.

## Lock and separation

1. Collect genuinely new physical cells with no identifier, raw trace or outcome overlap with the 121-cell research dataset. Prefer at least 50 cells across a new acquisition batch if feasible; report the achieved sample size and protocol coverage. Keep the cohort sealed until feature code, coefficients and QC logic below have been archived.
2. The fitting cohort is exactly the 40 `Train` cells listed in `frozen_training_manifest.csv`. The coefficients are in `frozen_external_model_coefficients.csv`. **Do not refit, reselect features, change thresholds or tune hyperparameters using the external cohort.**
3. Primary comparison: frozen original-log-variance OLS versus frozen log-variance-plus-mean-energy-efficiency OLS. Secondary sensitivity: frozen log-variance-plus-median-energy-efficiency OLS. The median model is exploratory and cannot replace the primary model after viewing results.
4. Predict $\widehat{\log_{10}(L)}=\beta_0+\sum_j\beta_jx_j$, then $\hat L=10^{\widehat{\log_{10}(L)}}$. Do not apply a back-transformation bias correction unless a separate pre-outcome calibration analysis on the 40 training cells fixes it in advance.

## Required measurements during cycles 10–100

| Predictor | Minimum measurement | Frozen calculation |
|---|---|---|
| Original `log_variance` | Discharge capacity versus voltage at cycles 10 and 100, with consistent voltage reference and discharge segmentation | Reproduce the local `auto_logvariance_discharge.ipynb` rule: interpolate both discharge curves to the same 1,000-point 2.8–3.5 V grid, compute $\Delta Q(V)=Q_{100}(V)-Q_{10}(V)$, then $\log_{10}[\operatorname{Var}_{population}(\Delta Q)]$. The local processed curve CSV uses this 2.8–3.5 V grid; the paper describes a wider 2.0–3.5 V grid, so do not silently substitute the paper grid. |
| Mean energy efficiency | Per-cycle charge energy and discharge energy in Wh for every cycle 10–100 | Arithmetic mean of $E_{discharge,k}/E_{charge,k}$, matching `phase3.py`; not a ratio of summed energies. |
| Median energy efficiency | Same per-cycle energies | Median of the 91 cycle-level ratios. |
| Coulombic efficiency, secondary mechanism analysis | Per-cycle charge and discharge capacity in Ah | $Q_{discharge,k}/Q_{charge,k}$; summarize over the same window. |
| Voltage efficiency, secondary mechanism analysis | Both capacities and energies | $[E_{discharge,k}/Q_{discharge,k}]/[E_{charge,k}/Q_{charge,k}]$. Verify $\eta_E=\eta_Q\eta_V$ cycle by cycle. |
| Low-voltage ΔQ, exploratory only | Same two discharge curves | Mean ΔQ on 2.8–3.1 V; do not add to the primary frozen model. |

If energy is derived from time/current/voltage traces, verify time ordering, current sign and charge/discharge segmentation; integrate Wh as $\int |VI|\,dt/3600$ with time in seconds. Preserve raw traces and the integration software version. An energy summary from a different instrument must be checked against this definition before scoring.

## Frozen data-quality actions

Require a valid, finite cycle 10 and 100 discharge curve on the common voltage range, positive charge/discharge energy and capacity for every included cycle, and an end-of-life label. If a required quantity is missing, mark the cell **unscorable** and report it; do not impute from later cycles. Archive all raw values and cell IDs, including unscorable cases.

Flag, without automatic removal, any nonzero `paused` code, nonpositive/missing capacity or energy, energy or discharge capacity above 1.2 times that cell's cycle-10–100 median, energy-efficiency ratio outside (0, 1.05], or coulombic-efficiency ratio outside (0, 1.2]. These rules are the Phase 3 audit in `phase3.py`. The primary analysis keeps all valid observations, including flagged ones. Secondary sensitivity may report median energy efficiency and a clearly labelled flagged-cycle exclusion, but the primary mean feature and evaluation cohort must not be altered after viewing outcomes. A flag alone does not prove an artifact.

## Locked evaluation

Compute on the same scorable batteries for every primary model: log-scale $R^2$, RMSE and MAE; cycle-scale $R^2$, RMSE and MAE; MAPE; and per-battery errors. Report the number of unscorable and flagged cells. Compare baseline and two-predictor errors as paired differences on the same batteries and provide a paired battery bootstrap 95% interval for RMSE and MAE differences. Report subgroup results by batch and documented charge policy only if subgroup sizes permit; do not retune within subgroups. Plot observed versus predicted cycles, log residuals, and predictor ranges relative to the 40-cell fitting cohort.

The primary success criterion is **lower cycle-scale RMSE for the two-predictor model on the independent cohort**, with the paired interval and log-scale RMSE shown for context. Do not declare success solely because one metric or a retrospectively chosen subgroup improves. Negative and inconclusive results must be reported.

## Interpretation boundary

The frozen comparison tests predictive transfer for a related LFP/graphite population. It does not prove that energy efficiency causes longer life or identify a unique degradation mechanism. Polarization, irreversible capacity loss, protocol and measurement effects remain competing explanations. Any changes motivated by this future cohort start a new discovery phase and need another independent cohort.
