# Phase 3.5 — Ridge, multicollinearity and regularization strength

**After folder organization:** Phase 1–3 inputs are in the sibling phase folders; this phase's notebook, outputs and figures are in this folder.

## Scope

This is a dedicated statistical extension of Phases 1–3. It uses only the original **40 training batteries** for feature analysis, alpha tuning, nested cross-validation and bootstrap stability. The previously inspected 41 primary and 40 secondary test batteries appear only in **retrospective** model comparison. No independent-validation or Phase 4 work was performed. The existing files were preserved; all new tables, figures and the executed `09_ridge_lasso_lambda_analysis.ipynb` are in the same directory.

## 1. Audit of the previous alpha search

For standardized predictors and an unpenalized intercept, scikit-learn Ridge minimizes

\[
\|y-X\beta\|_2^2+\alpha_R\|\beta\|_2^2,
\]

whereas Lasso minimizes

\[
\frac{1}{2n}\|y-X\beta\|_2^2+\alpha_L\|\beta\|_1.
\]

If both are rewritten with unnormalized squared-error loss, the Lasso penalty multiplier is $2n\alpha_L$, while Ridge's is $\alpha_R$. Their raw alpha magnitudes cannot be compared as if they were the same lambda. The previous Phase 3 pipeline imputed each predictor by the training-fold median, standardized using that fold, and used three inner folds inside five outer folds. Its Ridge grid had **13** logarithmic values from $10^{-3}$ to $10^3$; Lasso had **15** from $10^{-4}$ to $1$. **None** of its recorded outer-fold or final selected alphas was on a grid boundary. The exact fold values and final values are in `phase35_previous_alpha_audit.csv`. The old ranges were broad enough for the wide-pool optima but coarse for a sensitivity analysis.

## 2. Multicollinearity

| Training design | Predictors | Centered rank | Condition number of standardized $X$ | VIF status |
|---|---:|---:|---:|---|
| Full pool | 92 | 39 | Infinite | Undefined |
| Reduced pool | 69 | 39 | Infinite | Undefined |
| Log variance + mean energy efficiency | 2 | 2 | 3.63 | Each 3.81 |
| Seven physical predictors | 7 | 7 | 64.1 | Valid, but very large for efficiency pair |

With 40 centered rows, rank cannot exceed 39. The 92- and 69-column designs cannot identify a unique unrestricted OLS coefficient vector; conventional VIF is not meaningful there. The seven-predictor set deliberately includes both mean energy and voltage efficiency to examine a scientifically meaningful near-duplicate: their VIFs are about **592** and **620**. Predictor correlation exists in the data whether the model is Ridge or OLS. Ridge modifies the fitted inverse problem, not the correlations. See `multicollinearity_diagnostics.csv`, `phase35_valid_vifs.csv`, `phase35_high_correlation_pairs.csv`, the correlation matrices and singular-value figures.

## 3. Detailed alpha search

Phase 3.5 started with **100** logarithmic alphas per method: Ridge $10^{-4}$–$10^5$, Lasso $10^{-4}$–$1$. An edge optimum triggered up to two expansions of two orders of magnitude. The 100-point grids were evaluated with fold-specific imputation and scaling; five outer folds independently repeated inner alpha selection. The final alpha was selected separately on all 40 training cells. The Lasso path solver used warm starts and dual-gap checks; all 400 final-search Lasso grid rows passed the recorded inner-fold numerical check.

| Pool | Method | Final alpha | Selected predictors | Nested OOF RMSE, log10 cycles | Training RMSE, log10 cycles |
|---|---|---:|---:|---:|---:|
| Full 92 | Ridge | 28.48 | 92 nonzero | 0.08774 | 0.03740 |
| Full 92 | Lasso | 0.02205 | 4 nonzero | 0.07109 | 0.05309 |
| Reduced 69 | Ridge | 43.29 | 69 nonzero | 0.08744 | 0.04575 |
| Reduced 69 | Lasso | 0.02420 | 4 nonzero | 0.07425 | 0.05442 |
| Two predictors | Ridge | 0.811 | 2 | 0.07233 | 0.06900 |
| Two predictors | Lasso | approximately 0 | 2 | 0.07127 | 0.06895 |
| Seven physical predictors | Ridge | approximately 0 | 7 | 0.06781 | 0.04455 |
| Seven physical predictors | Lasso | 0.00792 | 4 | 0.06176 | 0.05033 |

The two-predictor final Lasso and seven-predictor final Ridge selected $10^{-8}$ after both downward expansions and remained on the lower boundary. This means the CV objective preferred a nearly unpenalized fit, **not** that $10^{-8}$ is a precisely identified optimum. Several corresponding outer folds also approached zero; every such case is flagged in `optimal_lambda_by_fold.csv`. The wide-pool optima were interior and close to Phase 3's coarse values (full Ridge 31.62, full Lasso 0.01931). All per-alpha training RMSE, inner-CV RMSE/$R^2$, coefficient norms, nonzero counts and numerical diagnostics are in `lambda_search_results.csv`; complete coefficients are in `regularization_coefficient_paths.csv`.

At the selected full-pool Ridge alpha, $\kappa(X^TX+\alpha I)$ is **47.45** and effective degrees of freedom are approximately **13.98**. For reduced Ridge they are **24.15** and **10.61**. This is a substantial improvement in algebraic conditioning from the singular unpenalized design. Ridge retains all 92 or 69 coefficients, however; effective degrees of freedom measure shrinkage, not a count of selected variables. Ordinary OLS adjusted $R^2$ was not applied to Ridge or Lasso.

## 4. Coefficient and prediction stability

Thirty paired training-battery bootstrap samples were used for every workflow. Duplicate copies of a battery were kept together in the inner GroupKFold used to retune alpha. Coefficients were converted to raw units and multiplied by the **same original-training standard deviation** before comparison. `regularization_stability_comparison.csv` contains each feature's mean, SD, selection frequency and sign consistency, plus model-level coefficient cosine, top-five Jaccard and prediction variability. `phase35_bootstrap_coefficients.csv` and `phase35_bootstrap_predictions.csv` preserve every replicate.

| Workflow | Mean pairwise coefficient cosine | Mean top-five Jaccard | Mean SD of fitted log predictions |
|---|---:|---:|---:|
| Full Ridge | 0.723 | 0.178 | 0.0399 |
| Full Lasso | 0.659 | 0.281 | 0.0348 |
| Reduced Ridge | 0.717 | 0.246 | 0.0425 |
| Reduced Lasso | 0.717 | 0.323 | 0.0330 |
| Two-predictor OLS | 0.942 | 1.000 | 0.0189 |
| Two-predictor Ridge | 0.959 | 1.000 | 0.0192 |

Ridge modestly improves *coefficient direction* stability in the full pool and two-predictor model. It does not improve the full-pool top-five ranking or fitted-prediction variability in these samples. With many correlated variables, Ridge spreads weight across them while Lasso can choose a sparse representative; which variables rank highest may still fluctuate. Regularization has multiple notions of stability and none is equivalent to prediction accuracy.

## 5. Bias–variance and predictive comparison

The full Ridge model has much lower **training** RMSE than full Lasso (0.0374 versus 0.0531), yet higher **nested out-of-fold** RMSE (0.0877 versus 0.0711). Its primary/secondary retrospective cycle RMSE is **156.9/210.2**, compared with **184.1/204.9** for full Lasso, **156.9/205.8** for original log-variance OLS and **141.4/189.7** for two-predictor OLS. No model wins uniformly across all cohorts and scales. The seven-feature OLS has OOF RMSE 0.0594, better than seven-feature Ridge 0.0678 and Lasso 0.0618, but this small predictor set was assembled after Phases 1–3 and its CV score is exploratory rather than an unbiased model-discovery estimate. The Phase 3 Elastic Net results are included as labelled references, without rerunning them on the new grids.

As alpha grows, coefficient norms and Ridge effective degrees of freedom shrink, and training error rises. Inner-CV error has an optimum or flat region whose location varies by fold; the true statistical bias and variance are not identifiable from this one small dataset. The wide Ridge pool may fare worse because the 40-cell sample provides little evidence for distributing weight over dozens of correlated and weak features, and shrinkage can add bias to strong signals. Lasso's sparsity is helpful here but its feature choices are not physically definitive.

## Answers to the research questions

1. **Was the old search broad enough?** Yes for the wide-pool optima: no old selections were on a boundary. It was too coarse to show detailed paths and near-zero behavior in small subsets.
2. **Which alphas were selected?** Full/reduced Ridge 28.48/43.29; full/reduced Lasso 0.02205/0.02420. All outer-fold values are in `optimal_lambda_by_fold.csv`.
3. **How sensitive are results?** Coefficients, active Lasso count and validation error vary with alpha; wide-pool fold optima vary materially, especially Lasso. See the eight separate lambda figures.
4. **Does Ridge improve numerical stability?** Yes: it makes $X^TX+\alpha I$ invertible and reduces its condition number to finite values at selected wide-pool alphas.
5. **Does Ridge improve coefficient stability?** In some senses, modestly for full and two-predictor fits; not consistently for top-five ranking or prediction variability.
6. **Does Ridge improve prediction?** Not consistently. Full/reduced Ridge have worse nested OOF RMSE than original log-variance OLS and full Lasso.
7. **Why might Ridge lose to Lasso?** It keeps many weak, correlated coefficients and can trade variance reduction for bias; Lasso's sparse solution may better match the limited effective signal.
8. **Why does sample size matter?** Forty training batteries cannot uniquely identify 69–92 coefficients. Alpha and ranking choices vary by resample, and test-group estimates are noisy and historically reused.
9. **What was learned?** A numerically well-conditioned model can still generalize poorly; stability must be defined explicitly and evaluated separately from prediction error.

## Reproduction and limits

Run `09_ridge_lasso_lambda_analysis.ipynb` from this directory. It calls `phase35.py`, reads existing Phase 1–3 tables without modifying them, and writes only Phase 3.5 results. Eight requested lambda figures plus correlation and singular-spectrum figures are under `figures/`. The notebook has been executed from beginning to end. Results reflect the given 40-cell training group, fixed five outer folds and 30 bootstrap samples; previously inspected test groups are not independent confirmation. No future validation or Phase 4 work was started.
