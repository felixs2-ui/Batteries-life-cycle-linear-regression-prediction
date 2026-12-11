# Beyond discharge-capacity variance in early battery cycle-life prediction

## Abstract

Early discharge-capacity curve changes predict lithium-ion battery cycle life. We asked whether mean early-cycle energy efficiency adds reproducible information and improves prediction across fast-charging protocols. Historical analyses of 121 Severson cells motivated the efficiency term, but their repeatedly inspected test groups provide retrospective evidence. A failed measurement-equivalence check blocked direct application of the historical coefficients to Attia data. In the locked Phase 4D v2 analysis, a shared MATLAB-trace pipeline produced features at retained cycle labels 10–100. Two ordinary least-squares models were trained on 43 Severson Batch 2 cells and applied without adjustment to 45 physically distinct Attia Batch 9 cells across nine charging policies. Lifetime was the first valid discharge capacity strictly below 0.88 Ah after an at-or-above-threshold baseline. Adding efficiency increased source adjusted log-scale R² from 0.637 to 0.704, but increased source out-of-fold cycle RMSE from 52.72 to 70.85 cycles (paired difference +18.12, 95% bootstrap interval −1.44 to +47.54). Frozen external RMSE rose from 94.28 to 98.37 cycles (difference +4.09, within-policy paired interval −8.29 to +14.67, policy-cluster interval −12.57 to +19.47). Voltage efficiency accounted for most within-cohort variation in energy efficiency, while the external cohort shifted substantially in both main predictors. The results establish a source-fit association and leave the direction of incremental predictive value uncertain. They do not establish reproducible improvement or cross-protocol generalization for the added efficiency term.

## Introduction

Predicting cycle life before substantial capacity fade can shorten battery screening. A discharge curve contains information about how much charge a cell delivers at different voltages. Changes across the curve can be measurable even when an aggregate capacity statistic changes little. Energy efficiency offers a complementary measurement that responds to charge throughput and to the voltages at which energy enters and leaves the cell. Its dependence on the charging schedule also makes transportability an empirical question.

This study moved from broad feature discovery to a focused comparison of two frozen linear models. Earlier work identified mean energy efficiency as a candidate and revealed a measurement compatibility problem. The final study used new source coefficients estimated from features reconstructed under a common definition and evaluated their predictive performance on a separate experimental batch.

## Literature background

Severson et al. (2019) reported early-life prediction in a study of 124 commercial lithium iron phosphate/graphite cells. Their discharge-curve variance feature summarizes the changes between cycles 10 and 100 along the voltage axis. Attia et al. (2020) optimized six-step fast-charging protocols using early prediction and sequential experiment selection. Their Batch 9 provides a distinct group of cells of the same commercial type with a different charging design. The present comparison uses those experimental data and its own feature and endpoint rules. [Severson et al., original article](https://web.mit.edu/braatzgroup/Severson_NatureEnergy_2019.pdf) · [Attia et al., original article](https://web.mit.edu/braatzgroup/Attia_Nature_2020.pdf)

Full-cell terminal voltage under load reflects electrode potentials, ohmic losses and kinetic and transport polarization. In separate work on insertion electrodes, Dreyer et al. (2010) documented path dependence in LiFePO₄. This supports considering hysteresis among possible contributors to charge–discharge voltage separation. A voltage averaged over a fast-charging segment also reflects the applied current and state-of-charge trajectory. [Dreyer et al., original article](https://www.nature.com/articles/nmat2730)

Ridge and Lasso offer different approaches to correlated predictors. Ridge penalizes squared coefficients and improves conditioning of the penalized normal equations. Lasso penalizes absolute coefficients and can set coefficients to zero. Both trade bias against variance, with predictive consequences that depend on how tuning and evaluation are performed. [Hoerl and Kennard, original article](https://stat.cmu.edu/technometrics/70-79/VOL-12-01/v1201055.pdf) · [Tibshirani, original article](https://rss.onlinelibrary.wiley.com/doi/pdf/10.1111/j.2517-6161.1996.tb02080.x)

## Research questions

The primary question was whether early-cycle energy efficiency provides reproducible incremental predictive value beyond discharge-capacity log-variance and whether that value generalizes across different fast-charging protocols. The primary transfer criterion was lower cycle-scale RMSE for the frozen two-predictor model on the same external cells, with paired uncertainty. Secondary questions addressed which features survived statistical screening, whether regularization improved numerical or predictive stability, and whether the voltage or charge-throughput component better explained variation in energy efficiency.

## Dataset

The historical local JSON-derived cohort contained 121 cells (40 training, 41 historical primary test and 40 historical secondary test). These counts describe the archived processed analysis, distinct from the 124 cells reported in the publication and from the physical MAT inventory below. Both historical test groups were inspected during multiple phases.

The MAT-based source and target studies used A123 APR18650M1A LFP/graphite cells (1.1 Ah nominal capacity), 30 °C chamber conditions and nominal 4C discharge. Source policies principally used one or two fast-charge steps. Attia Batch 9 represents nine six-step policies with five cells each. Four policy-label rates describe variable charging segments through 80% state of charge, with subsequent fixed charge steps. Matching cell type and nominal conditions narrows the transfer comparison. Batch, instrumentation and protocol may still vary together. [Severson, experimental methods](https://web.mit.edu/braatzgroup/Severson_NatureEnergy_2019.pdf#page=7) · [Attia, experimental methods](https://web.mit.edu/braatzgroup/Attia_Nature_2020.pdf#page=7)

| MAT cohort | Physical cells | Early-feature eligible | Observed first crossings among eligible | Right-censored among eligible | Analytical role |
|---|---:|---:|---:|---:|---|
| Severson Batch 1, 2017-05-12 | 46 | 45 | 0 | 45 | Source censoring sensitivity |
| Severson Batch 2, 2017-06-30 | 43 | 43 | 43 | 0 | Locked primary training and source CV |
| Severson Batch 3, 2018-04-12 | 46 | 46 | 0 | 46 | Source censoring sensitivity |
| Attia Batch 9, 2019-01-24 | 45 | 45 | 45 | 0 | Frozen external evaluation |

Five MAT rows in Batch 2 were continuation tails for Batch 1 cells. The barcode/channel crosswalk assigns them once to Batch 1 for endpoint auditing, extending their retained labels after the original segments. The Batch 2 primary set therefore contains 43 physical cells after excluding these five rows. One Batch 1 cell, EL150800453240, failed early measurement eligibility. Normalized source and Attia barcodes did not overlap. The locked source and external observed lifetimes spanned 148–713 and 443–1,082 retained cycles, respectively. See the [physical identity audit](../phase4d/SOURCE_BATCHES_123_AUDIT.md) and [v2 cohort manifest](../phase4d/harmonized_v2_cohort_manifest.csv).

## Methods

### Analysis design and endpoint

Phase 4D v1 proposed a Batch 1 source model. The observed-endpoint gate failed when the records yielded no valid strict crossings. The subsequent three-batch audit found observed events in Batch 2 and none in Batches 1 or 3 under the same rule, including after assigning known continuations. The versioned v2 amendment therefore set Batch 2 as the sole primary OLS source and reserved Batches 1 and 3 for censoring sensitivity.

Lifetime L is the first retained MAT label with finite positive summary discharge capacity strictly below 0.88 Ah (80% of nominal capacity), after a valid baseline at or above threshold. Equality does not trigger an event. A later recovery leaves the first crossing in place. Invalid and structural zeros are ignored. A valid baseline without a crossing yields right censoring at the last valid retained label. Without a valid baseline the endpoint is unresolved. Author lifetime is an audit comparator. In particular, a value equal to summary length plus one cannot establish a crossing.

The protocol disclosed prior exposure to Attia candidate feature distributions and portal capacity curves, incidental display of two terminal zero entries during earlier debugging, and the source endpoint-attainability audit. The v2 feature stage used identity metadata and early labels, then locked features and eligibility by file hash. Attia endpoints were sealed during source model development and accessed in the transfer stage after the full-source coefficients and cohort manifest were frozen. The cohort is physically independent and execution was outcome-sealed at the specified stages, with these antecedent exposures.

### Models, validation and error definitions

Let x denote discharge-capacity log-variance and e mean energy efficiency as a fraction. Both models regress y = log₁₀(L) with an intercept. Model A uses x, and Model B uses x and e. Cycle-scale prediction is 10 raised to the predicted log₁₀ lifetime, with no transformation correction or target recalibration. The full-source fits use identical cells. For source out-of-fold (OOF) evaluation, both models use the same shuffled five-fold partitions in 20 repeats (seeds 20261207 through 20261226). Each cell receives one OOF prediction per repeat, yielding 860 predictions per model on 43 cells. A 10,000-draw paired cell bootstrap carries all 20 predictions for each sampled cell together. Leave-one-policy-out source CV also trains on the remaining source policies in each split.

Signed prediction error and bias use predicted minus observed on the indicated scale. Negative bias is underprediction. RMSE is the square root of mean squared error and weights large misses more heavily than mean absolute error (MAE). MAPE averages absolute cycle errors divided by observed lifetime, expressed in percent. The primary model difference is RMSE(B) − RMSE(A), so a negative value favors B. Relative RMSE improvement is 100 × [RMSE(A) − RMSE(B)] / RMSE(A). External percentile intervals use 10,000 paired battery resamples within the nine fixed policies (seed 20261207). A second bootstrap resamples whole policy clusters, and an omission sensitivity recomputes errors after dropping one policy at a time from evaluation using the same predictions. The resampling intervals quantify differences in aggregate scores conditional on archived predictions. They are neither individual prediction intervals nor estimates of variability from refitting the entire pipeline.

## Feature engineering

For retained labels 10 and 100, select the sustained negative-current discharge segment with greatest discharge-capacity gain. Sort each curve by voltage, average capacities at duplicate voltages, and interpolate measured discharge capacity Q(V) in Ah onto 1,000 equally spaced points between 2.8 and 3.5 V. Both traces must support the full grid. At each point form ΔQ(V) = Q₁₀₀(V) − Q₁₀(V), then compute x = log₁₀[Var(ΔQ(V))] using population variance over the grid. This statistic measures variation in the difference curve across voltage. A uniform shift in capacity leaves that variance unchanged.

For each retained label 10 through 100, convert stored C-rate to amperes by multiplying by 1.1 and minutes to hours by dividing by 60. Use trapezoids over adjacent finite same-sign samples to integrate charge and discharge separately. In each phase, integrating |I| gives Q in Ah and integrating V|I| gives E in Wh. Exclude rests, sign transitions, nonpositive time steps and gaps longer than one minute. The main efficiency feature is the arithmetic mean of the 91 ratios E-discharge/E-charge. Supporting features are median energy efficiency, mean coulombic efficiency and mean voltage efficiency.

Eligibility required a unique normalized barcode, readable policy, all 91 retained labels, finite positive integrated charge and discharge Ah and Wh, valid full-support discharge curves, finite features, and per-cycle efficiency identity error ≤10⁻¹⁰. Integrated-versus-summary capacity disagreement above 5% triggered review, as did diagnostics for phase coverage and potential measurement faults. The audit recorded skipped time steps, resets, gaps and adjacent summary capacity jumps strictly above 0.02 Ah. An unresolved major fault blocked eligibility. The protocol used native retained labels in all batches, including Batch 1 with a structural zero at label 1. No imputation or shift to match historical JSON cycles was applied. See the [v2 protocol](../phase4d/HARMONIZED_TRANSFER_PROTOCOL_V2.md), [early-feature lock](../phase4d/pre_outcome_feature_lock_v2.json) and [measurement audit](../phase4d/harmonized_v2_measurement_quality_audit.csv).

## Statistical analysis

### Historical discovery and retrospective performance

Phase 1 engineered 92 candidates spanning discharge-curve shape, capacity fade, resistance, temperature, charging duration, efficiencies and voltage. Forward selection by adjusted R² selected log-variance, mean energy efficiency, low-voltage mean ΔQ and ΔQ standard deviation. Training adjusted R² increased from 0.796 to 0.830, with mixed retrospective errors. Phase 2 removed 23 features by rules based on feature definitions. For example, ΔQ standard deviation and log-variance encode the same dispersion, because log₁₀ variance equals twice log₁₀ standard deviation for the same curve grid and variance convention. Reduced-pool Lasso selected log-variance in 100% and mean energy efficiency in 84% of 100 battery bootstrap samples. Near-duplicates competed in the full pool, so frequency depended on the available predictors.

The historical two-term OLS reduced training OOF log RMSE from 0.07408 to 0.07187. The Phase 3 paired improvement used A minus B and was 0.00220 log₁₀ cycles (95% interval −0.00424 to +0.00851). On the 41- and 40-cell retrospective groups, respectively, cycle RMSE changed from 156.9 to 141.4 and from 205.8 to 189.7 cycles. These are descriptive results after prior feature discovery and evaluation on those groups. The Phase 3 mean-coulombic add-on yielded 0.07538 OOF log RMSE, mean voltage 0.07128, median energy 0.07117 and both efficiency components together 0.06974. The voltage-window and robust-summary analyses produced small, exploratory differences. A separate historical voltage/energy feature-group Lasso produced a very large error on a cell with an anomalous early-cycle energy record, illustrating how extrapolation in log space can become extreme on the cycle scale. That cell remained in the retrospective analysis.

### Locked Phase 4D v2 source model

| Model | Term | Coefficient | SE | Classical 95% t interval |
|---|---|---:|---:|---:|
| A | Intercept | 1.71816 | 0.11019 | [1.49563, 1.94068] |
| A | Log-variance | −0.29373 | 0.03400 | [−0.36239, −0.22506] |
| B | Intercept | −4.19779 | 1.85047 | [−7.93773, −0.45784] |
| B | Log-variance | −0.21123 | 0.04009 | [−0.29226, −0.13021] |
| B | Mean energy efficiency | +7.10206 | 2.21827 | [2.61877, 11.58535] |

The efficiency term has classical p = 0.00268. At fixed x, increasing e by one percentage point (0.01 on the fraction scale) multiplies B’s predicted life by 10^(7.10206 × 0.01), about 1.178. This describes a conditional model association. Predictor Pearson r was −0.643 and VIF 1.70. Residual skew and Shapiro–Wilk tests indicated departures from normality in both fits. Cell EL150800460605 had Cook’s distances 4.59 and 7.09 for A and B and remained in both fits. Cell EL150800460599 had the highest leverage in Model B (0.642) and a Cook's distance of 5.59 in B versus 0.012 in A. Its influence is consistent with Model B being more sensitive to which cells were included in a training fold. These diagnostics limit reliance on classical inference and help explain why fitted associations require a separate prediction check.

| Source assessment | Metric | A | B | B − A and paired 95% interval where applicable |
|---|---|---:|---:|---|
| In-sample | Log R² | 0.6454 | 0.7177 | |
| In-sample | Adjusted log R² | 0.6368 | 0.7036 | |
| In-sample | Log RMSE | 0.05549 | 0.04950 | |
| In-sample | Cycle RMSE | 44.15 | 47.10 | |
| Repeated OOF | Log RMSE | 0.06883 | 0.07873 | +0.00990 [−0.00248, +0.03520] |
| Repeated OOF | Cycle RMSE | 52.72 | 70.85 | +18.12 [−1.44, +47.54] |
| Repeated OOF | Cycle MAE | 39.01 | 46.20 | +7.20 [−0.97, +20.08] |
| Source policy-held-out CV | Cycle RMSE | 50.25 | 71.01 | |

Displayed differences use full-precision values. Model B improved fit to the modeled log endpoint while its cycle-scale training RMSE and both OOF RMSEs rose. Both paired OOF RMSE intervals include zero. Source grouped CV comprised 41 policies, 40 with one cell each and one with three, and therefore mostly resembles leaving out individual cells. Supporting v2 OOF cycle RMSEs for adding median energy, mean coulombic and mean voltage efficiency to x were 70.02, 55.22 and 71.07 cycles. Each exceeds A’s 52.72 cycles in this source cohort.

![Archived Phase 4D v2 source out-of-fold comparison](../phase4d/figures/phase4d_v2_source_oof_comparison.png)

*Figure 1. Archived v2 source OOF comparison. The plotted predictions originate from held-out folds of Batch 2. Repeated predictions for a cell share its endpoint.*

### Right-censoring sensitivity

The archived censored-normal model on log₁₀ life used 43 observed Batch 2 failures and 91 right-censored Batch 1/3 cells. Observed cells contributed a density and censored cells contributed survival probability beyond the last valid label. A sensitivity excluding six author-flagged Batch 3 cells retained 43 failures and 85 censored cells. In both analyses the slopes had the same signs as the primary OLS slopes and were about 1.93–2.30 times their magnitudes. The nested likelihood-ratio comparison favored adding efficiency in sample (p ≈ 0.00011 and 0.000059). It depends on the assumed common conditional log-normal lifetime distribution and ignorable censoring given predictors. Different batch stopping rules can undermine these assumptions. The sensitivity models did not generate the external predictions.

## Electrochemical interpretation

Per cycle, define coulombic efficiency ηQ = Q-discharge/Q-charge and voltage efficiency ηV = (E-discharge/Q-discharge)/(E-charge/Q-charge). Since each E/Q is a charge-weighted mean terminal voltage, energy efficiency ηE = ηQ × ηV. The maximum archived per-cycle identity discrepancy was 3.33 × 10⁻¹⁶. At the cell level the mean of the product equals the product of the two means plus their within-cell cycle covariance. This distinction matters when attributing between-cell variability.

In the archived v2 decomposition, voltage’s signed covariance share of between-cell energy-efficiency variance was 98.28% in Batch 2 and 126.34% in Batch 9. The corresponding coulombic shares were +1.75% and −26.45%, with small interaction and within-cell covariance terms. These shares are covariance contributions divided by total variance. In Batch 9 the negative charge contribution partly offsets the voltage component, allowing that component’s share to exceed 100%. Mean voltage and mean energy efficiency correlated at r = 0.998 in Batch 2 and 0.936 in Batch 9. The variance decomposition describes what drives variation in the feature. Predictive improvement requires a separate evaluation, and the v2 supporting OOF comparisons showed no such improvement.

Measured ηQ exceeded one in 3,893/3,913 Batch 2 cycles and 4,074/4,095 Batch 9 cycles. This pattern is consistent with integration, segmentation, sampling or unequal boundary states of charge. It limits interpretation of these ratios as precise estimates of parasitic charge loss. Average charge–discharge voltage separation is likewise a composite of terminal-voltage losses and protocol-dependent state trajectories. Faster steps can increase charge voltage through ohmic, kinetic and concentration polarization. Discharge voltage can fall with impedance or changes in state and temperature under load. Intrinsic hysteresis in LFP is also plausible. The study’s full-cell traces and regressions cannot isolate these effects, heat generation, lithium plating, or a specific degradation pathway. [Dreyer et al., primary evidence on path dependence](https://www.nature.com/articles/nmat2730)

The Phase 4D.4 diagnostics below were calculated after viewing external errors. With baseline log residual defined as observed minus predicted (positive means A underpredicts), energy-efficiency Pearson r was +0.432 pooled, +0.303 after centering both variables within policy, and +0.622 across the nine policy means. Voltage efficiency retained a within-policy r of +0.472. Charge voltage related more strongly to residual across policy means (−0.805) than after within-policy centering (−0.290), whereas discharge voltage had a within-policy r of +0.509. This is consistent with both protocol and cell-level contributions to the efficiency signal. Each policy contains five cells and the across-policy correlation uses nine means. The pooled centered observations share estimated group means. These descriptive correlations are insufficient to identify causal pathways or establish a new prediction rule.

## Regularization findings

Phase 3 and Phase 3.5 explored Ridge, Lasso and, in Phase 3, Elastic Net on the historical cohort. Phase 3.5 tuned penalties inside the training folds of nested CV. With 40 training cells, centered predictor rank could be at most 39, leaving the 92- and 69-feature OLS designs rank deficient. In the exploratory seven-feature design, mean energy and voltage efficiency had VIFs of approximately 592 and 620. At selected penalties, the full and reduced Ridge penalized normal matrices had condition numbers 47.45 and 24.15, and effective degrees of freedom 13.98 and 10.61. These are measures of the penalized fit, with Ridge retaining the predictor terms.

Full Ridge had lower training log RMSE than full Lasso (0.0374 versus 0.0531) and higher nested OOF log RMSE (0.0877 versus 0.0711). The selected seven-feature OLS achieved 0.0594 OOF log RMSE versus 0.0678 for Ridge and 0.0618 for Lasso on that feature set. Prior feature discovery makes the seven-feature comparison exploratory. Numerical stabilization did not reliably improve prediction, and neither broader feature selection nor penalty tuning was used to alter the locked Phase 4D v2 comparison.

## Measurement reconstruction

Phase 4A screened independent datasets and prioritized Attia Batch 9 for its matched cell type and similar nominal test conditions. Phase 4B.1 acquired the official MATLAB file and stopped direct validation under the original compatibility protocol. Phase 4C documented 45 unique Attia identities, 90 reconstructed label-10/100 curves and 4,095 integrated cycles. All 45 had numerical candidate predictors, but zero passed the full legacy frozen-model compatibility gate. The candidate features were used to investigate reconstruction and shift. The legacy coefficients were never scored on Attia in Phase 4B.2 or 4C.2.

Phase 4C.1B recovered Severson Batch 1 MAT traces but lacked the original FastCharge JSON files and their barcode metadata. Forty historical training channels had unique candidate matches. Capacity-based alignment favored different offsets for different cells (32 and 8), leaving physical and cycle correspondence uncertain. Across 80 curve comparisons, median and maximum curve RMSE were 0.00266 and 0.08575 Ah. The median and maximum absolute log-variance difference were 0.03264 and 1.10846 log units. The local processed curves alone reconstructed the frozen statistic to within 4.91 × 10⁻¹⁰. Across 3,640 candidate cycle comparisons, charge/discharge energy MAE was 0.02133/0.02434 Wh. The signed cell-level mean-efficiency difference (MAT minus local CSV) averaged +0.443 percentage points, and the mean absolute difference was 0.479 percentage points. Given the historical coefficient of 8.09162 per unit efficiency, a +0.5 percentage-point input difference implies about +9.76% in predicted life at fixed log-variance. That is a coefficient sensitivity calculation. Missing JSON provenance, unresolved alignments, discrepancies and absence of a prior equivalence tolerance prevented legacy-model transfer. The later shared MAT pipeline harmonized numerical definitions while instrument-level equivalence remained unverified.

## External transfer results

### Endpoint reconciliation

All 45 Attia cells qualified for the same frozen A/B comparison. All had observed events, with zero unresolved or right-censored endpoints. The strict endpoint agreed with author lifetime for 43 cells. Channels 45 and 48 had documented interruptions and crossed at labels 1,056 and 872 before recovering to at least threshold on the next retained cycle. Their author lifetimes (1,166 and 1,089) coincide with later below-threshold observations. Endpoint minus author lifetime was therefore −110 and −217 cycles. Both cells were retained under the first-crossing rule. A separate mismatch at zero-based MAT row 31 was traced to an unlabeled trailing 0.0 Ah summary entry. All 833 labeled entries agreed with trace maxima, and the valid crossing remained label 560 (0.87813 Ah, following 0.88034 Ah at 559). The retained labels had no gaps, which does not establish uninterrupted wall-clock operation. In the source, all 43 endpoints agreed with author lifetimes, including the first crossing at 509 for EL150800460610 despite recovery on the next retained label.

### Locked primary and supporting metrics

| Metric | A | B | B − A |
|---|---:|---:|---:|
| Cycle RMSE (cycles), primary | 94.28 | 98.37 | +4.09 |
| Cycle MAE (cycles) | 69.44 | 68.45 | −1.00 |
| Cycle bias (cycles) | −8.16 | −24.41 | −16.25 |
| Cycle R² | 0.6633 | 0.6335 | −0.0298 |
| Log RMSE (log₁₀ cycles) | 0.05196 | 0.05215 | +0.00019 |
| Log MAE (log₁₀ cycles) | 0.03965 | 0.03856 | −0.00109 |
| Log bias (log₁₀ cycles) | +0.00126 | −0.00856 | −0.00982 |
| Log R² | 0.7233 | 0.7213 | −0.0021 |
| MAPE (%) | 9.12 | 8.62 | −0.49 percentage points |

Differences are calculated before rounding. The primary B − A interval was [−8.29, +14.67] cycles with paired within-policy resampling and [−12.57, +19.47] cycles with policy-cluster resampling. Relative improvement was −4.34%, with intervals [−15.38%, +9.55%] and [−19.62%, +14.41%], respectively. These data allow either an improvement or a deterioration of primary RMSE. Supporting MAE and MAPE point estimates favor B, and paired within-policy intervals for those differences span zero. B shifted the mean prediction downward, with a paired within-policy cycle bias-difference interval of [−24.55, −7.72] cycles. This signed difference is distinct from the difference in prediction accuracy.

![Archived comparison of frozen life predictions and observed endpoints](../phase4d/figures/phase4d_v2_external_predictions.png)

*Figure 2. Frozen model predictions versus observed first-crossing cycle labels for the same 45 Attia cells. The top panels show predictions against the parity line. The bottom panels show prediction minus observation with a zero-error reference.*

### Policy sensitivity and domain shift

Seven of nine policies had a lower B RMSE point estimate. The two that worsened were 4.8-5.2-5.2-4.16 (115.18 to 146.43 cycles) and 6-5.6-4.4-3.834 (110.93 to 153.53 cycles). Their combined increase in squared errors (about 97,198 cycles²) exceeded the decrease across the other seven policies (about 61,736 cycles²). The pooled RMSE uses squared cell errors and thus differs from counting policy wins. In the archived leave-one-policy-out sensitivity, omitting either of these two policies gave B − A of −0.74 or −2.88 cycles, respectively. Omitting any other policy left the difference positive. The full comparison retains every eligible cell.

![Archived external RMSE by charging policy](../phase4d/figures/phase4d_v2_external_policy_rmse.png)

*Figure 3. Frozen cycle-scale RMSE and MAE by Attia charging policy, with five cells per group. Each group contributes to the pooled comparison.*

In the post hoc domain-shift audit, target mean x was −3.941 versus source −3.231 (−2.75 source SD), while mean e was 0.87738 versus 0.87052 (+0.687 percentage points, +1.47 source SD). For Model B, 33 target cells lay outside the two-dimensional rectangle defined by the source marginal ranges of x and e, and 12 lay inside. Points inside the rectangle could still differ from source observations. Model A uses x alone. Relative to its one-dimensional source x range, 31 target cells were below the source minimum and 14 were within range. A’s cycle RMSE was 104.81 among the 31 extrapolated cells and 65.17 among the 14 within-range cells. Its pooled bias of −8.16 cycles combined an average −28.76 cycles in the extrapolated group with +37.46 cycles in the within-range group.

The post hoc frozen-coefficient decomposition clarifies why B can underpredict more despite a positive efficiency slope. Since both full-source OLS equations include intercepts and share the source data, their log predictions agree at the source predictor means. Subtracting A from B gives 0.082495(x − source mean x) + 7.10206(e − source mean e). On Attia these terms averaged −0.05858 and +0.04876 log₁₀ cycles, respectively. The shallower x slope in B reduced its life predictions in the low-x target region by more than the average positive efficiency contribution raised them. The combined mean difference was −0.00982 log₁₀ cycles. Back-transforming per cell gave an average B − A difference of −16.25 cycles. These quantities are on different scales, linked by the per-cell exponential transformation.

## Limitations

The independent transfer sample consists of one Attia batch and nine clusters. Bootstrap intervals describe the observed population and design only to the extent that the resampling units represent it, and the cluster estimate has limited precision. The study cannot disentangle the effect of protocol from simultaneous changes in batch, cell-to-cell conditions, apparatus and lifetime distribution. Many target predictions extrapolate beyond source feature ranges. Source OOF repeats reuse the same 43 cells, and source policies are mostly singletons. Prior exposure to target feature summaries, excerpted curves and debugging entries limits any claim of complete outcome blindness.

The endpoint describes the first valid recorded crossing and can differ from operational or persistence-based lifetime, especially after interruptions. The source’s right-censored batches cannot establish failures or assess frozen transfer. The censoring likelihood assumes common conditional life behavior across batches and suitable censoring. These assumptions remain uncertain. Original JSON-to-MAT measurement equivalence was unresolved, and common MAT processing cannot establish equivalence of instruments or test boundaries. The results apply to the analyzed cell type, predictors, endpoint and two linear models. They do not identify an electrochemical causal mechanism.

## Discussion

The project established log-variance as a strong baseline across the local discovery studies and the frozen comparison. Screening produced other credible candidates, including capacity, temperature and voltage features. Redundancy rules avoided giving several representations of one signal separate scientific interpretations. Regularization improved the conditioning of broad historical designs but showed no uniform predictive advantage.

Energy efficiency was a reasonable candidate: it improved historical point estimates, had a positive conditional slope in the v2 source fit, and its voltage component captured most variation in the feature. Repeated OOF prediction and frozen transfer provide the direct checks on incremental predictive value. Both primary-scale point estimates favored A and both uncertainty intervals straddled zero. The historical and v2 analyses changed measurement pipeline, training cohort and endpoint definition together, so their differences cannot be assigned to any one of these changes. The external model differences also show why a lower typical absolute error can coexist with poorer RMSE when errors in the long-lived tail grow.

Within-policy diagnostics suggest measurable associations remain once policy means are removed. Their sample sizes, variable signs across policies and post hoc status constrain interpretation. The results are compatible with efficiency carrying information about both cell state and how the cell was cycled. The locked analysis supports retaining A as the comparison baseline for this transfer task. It leaves open the magnitude and direction of an incremental efficiency effect under other independently measured conditions.

## Conclusion

Early-cycle mean energy efficiency showed a conditional association with cycle life after accounting for discharge-capacity log-variance. The archived evidence did not establish reproducible incremental prediction or generalization of that increment across fast-charging protocols. Model B’s primary RMSE was higher in both repeated source OOF evaluation and frozen Attia transfer, with paired intervals allowing improvement or deterioration. Shared MAT processing made the comparison possible, while cohort and measurement differences limit how broadly it can be interpreted.

## References

1. Severson, K. A., Attia, P. M., Jin, N., et al. (2019). Data-driven prediction of battery cycle life before capacity degradation. *Nature Energy*, 4, 383–391. [DOI 10.1038/s41560-019-0356-8](https://doi.org/10.1038/s41560-019-0356-8)
2. Attia, P. M., Grover, A., Jin, N., et al. (2020). Closed-loop optimization of fast-charging protocols for batteries with machine learning. *Nature*, 578, 397–402. [DOI 10.1038/s41586-020-1994-5](https://doi.org/10.1038/s41586-020-1994-5)
3. Dreyer, W., Jamnik, J., Guhlke, C., Huth, R., Moškon, J., & Gaberšček, M. (2010). The thermodynamic origin of hysteresis in insertion batteries. *Nature Materials*, 9, 448–453. [DOI 10.1038/nmat2730](https://doi.org/10.1038/nmat2730)
4. Hoerl, A. E., & Kennard, R. W. (1970). Ridge regression: Biased estimation for nonorthogonal problems. *Technometrics*, 12(1), 55–67. [DOI 10.1080/00401706.1970.10488634](https://doi.org/10.1080/00401706.1970.10488634)
5. Tibshirani, R. (1996). Regression shrinkage and selection via the Lasso. *Journal of the Royal Statistical Society: Series B*, 58(1), 267–288. [DOI 10.1111/j.2517-6161.1996.tb02080.x](https://doi.org/10.1111/j.2517-6161.1996.tb02080.x)

## Appendix A. Source-to-claim traceability

The archive records the analysis versions, saved notebook outputs and tabulated results. This manuscript synthesizes those artifacts. Its checks use existing outputs without re-executing feature extraction, fitting models or running new experiments. The [project handoff](../../Instruction.md) defines the original question and report requirements.

| Claim and evidence status | Evidence in the project archive |
|---|---|
| Historical discovery of efficiency, 92 candidates and adjusted R² sequence | [Phase 1 report](../phase1/RESEARCH_REPORT.md), [feature selection notebook](../phase1/03_statistical_feature_selection_and_prediction.ipynb) and [Phase 2 adjusted R² table](../phase2/adjusted_r2_phase2_detail.csv) |
| Historical 69-feature reduction, selection frequencies and retrospective comparisons | [Phase 2 report](../phase2/RESEARCH_REPORT_PHASE2.md), [reduction notebook](../phase2/04_feature_selection_refinement.ipynb) and [robustness notebook](../phase2/05_model_robustness_and_distribution_shift.ipynb) |
| Historical OOF improvement sign and interval, exploratory efficiency decomposition and outlier review | [Phase 3 report](../phase3/RESEARCH_REPORT_PHASE3.md), [historical comparison](../phase3/incremental_predictive_value.csv), [paired gain and interval](../phase3/prediction_uncertainty.csv), [decomposition notebook](../phase3/06_energy_efficiency_interpretation.ipynb) and [quality notebook](../phase3/07_robust_statistics_and_data_quality.ipynb) |
| Historical exploratory regularization, conditioning and nested validation | [Phase 3 regularization notebook](../phase3/08_regularized_regression_comparison.ipynb), [Phase 3.5 report](../phase3_5/RESEARCH_REPORT_PHASE3_5.md), [Phase 3.5 notebook](../phase3_5/09_ridge_lasso_lambda_analysis.ipynb) and [multicollinearity data](../phase3_5/multicollinearity_diagnostics.csv) |
| External dataset screening and acquisition, direct legacy validation gate | [Phase 4A report](../phase4a/RESEARCH_REPORT_PHASE4A.md), [Phase 4B.1 report](../phase4b/RESEARCH_REPORT_PHASE4B_1.md) and [readiness decision](../phase4b/EXTERNAL_VALIDATION_READINESS.md) |
| Attia reconstructions and unverified legacy compatibility | [Phase 4C.1 report](../phase4c/RESEARCH_REPORT_PHASE4C_1.md), [reconstruction notebook](../phase4c/13_external_feature_reconstruction.ipynb) and [compatibility gate](../phase4c/EXTERNAL_FEATURE_RECONSTRUCTION_READINESS.md) |
| Legacy MAT-to-processed comparisons, energy errors and unresolved alignment | [Phase 4C.1B report](../phase4c1b/RESEARCH_REPORT_PHASE4C_1B.md), [curve notebook](../phase4c1b/16_original_discharge_curve_equivalence.ipynb), [energy notebook](../phase4c1b/17_original_energy_measurement_equivalence.ipynb) and [equivalence gate](../phase4c1b/MEASUREMENT_EQUIVALENCE_READINESS.md) |
| Historical v1 source endpoint blocker and v2 cohort amendment | [v1 source report](../phase4d/RESEARCH_REPORT_PHASE4D_2.md), [source inventory audit](../phase4d/SOURCE_BATCHES_123_AUDIT.md), [physical crosswalk](../phase4d/source_batches_123_identity_crosswalk.csv) and [v2 protocol](../phase4d/HARMONIZED_TRANSFER_PROTOCOL_V2.md) |
| Locked v2 feature rules, eligibility and lock before modeling | [Feature notebook](../phase4d/20_harmonized_v2_protocol_and_features.ipynb), [v2 extraction code](../phase4d/harmonized_features_v2.py), [shared reconstruction code](../phase4c/reconstruct_features.py), [feature lock](../phase4d/pre_outcome_feature_lock_v2.json) and [quality audit](../phase4d/harmonized_v2_measurement_quality_audit.csv) |
| Locked v2 primary source models, endpoint and OOF metrics | [Source report](../phase4d/RESEARCH_REPORT_PHASE4D_2_V2.md), [source notebook](../phase4d/21_harmonized_v2_source_model_development.ipynb), [endpoint audit](../phase4d/harmonized_v2_source_endpoint_audit.csv), [coefficients](../phase4d/harmonized_v2_frozen_model_coefficients.csv), [fit and OOF summary](../phase4d/harmonized_v2_model_comparison.csv), [paired OOF results](../phase4d/harmonized_v2_paired_oof_difference.csv) and [Figure 1](../phase4d/figures/phase4d_v2_source_oof_comparison.png) |
| Source CV by policy, exploratory supporting features and right-censoring likelihood | [Grouped source CV](../phase4d/harmonized_v2_policy_group_cv.csv), [supporting efficiency results](../phase4d/harmonized_v2_supporting_efficiency_sensitivity.csv) and [censoring sensitivity](../phase4d/harmonized_v2_censored_sensitivity.csv) |
| Locked external endpoints, frozen predictions, metrics and uncertainty | [Transfer report](../phase4d/RESEARCH_REPORT_PHASE4D_3_V2.md), [transfer notebook](../phase4d/22_harmonized_v2_external_transfer_evaluation.ipynb), [endpoint audit](../phase4d/harmonized_v2_external_endpoint_audit.csv), [predictions](../phase4d/harmonized_v2_external_predictions.csv), [metrics](../phase4d/harmonized_v2_external_metrics_summary.csv), [bootstrap](../phase4d/harmonized_v2_external_paired_bootstrap.csv) and [Figure 2](../phase4d/figures/phase4d_v2_external_predictions.png) |
| Prespecified external sensitivity to policy mix | [Policy results](../phase4d/harmonized_v2_external_policy_metrics.csv), [policy omissions](../phase4d/harmonized_v2_external_lopo_sensitivity.csv) and [Figure 3](../phase4d/figures/phase4d_v2_external_policy_rmse.png) |
| Post hoc v2 electrochemistry, variance decomposition, distribution shifts and error patterns | [Interpretation report](../phase4d/RESEARCH_REPORT_PHASE4D_4_V2.md), [interpretation notebook](../phase4d/23_harmonized_v2_electrochemical_interpretation.ipynb), [decomposition](../phase4d/harmonized_v2_efficiency_decomposition_summary.csv), [domain shift](../phase4d/harmonized_v2_domain_shift_analysis.csv), [policy electrochemistry](../phase4d/harmonized_v2_policy_electrochemistry.csv) and [residual diagnostics](../phase4d/harmonized_v2_residual_efficiency_diagnostics.csv) |
| Execution provenance and ordering | [Source readiness](../phase4d/HARMONIZED_TRANSFER_READINESS_V2.md), [source analysis manifest](../phase4d/analysis_manifest_v2.json), [external manifest](../phase4d/analysis_manifest_v2_phase4d3.json) and [post hoc manifest](../phase4d/analysis_manifest_v2_phase4d4.json) |
