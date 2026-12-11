"""Create the dedicated Phase 3.5 teaching notebook."""
from pathlib import Path
import nbformat as nbf

HERE=Path(__file__).resolve().parent
parts=[
('md',r'''# 09 — Ridge, Lasso, multicollinearity and alpha

This investigation uses the existing 40 original training batteries. The 41 primary and 40 secondary test batteries have been examined before; their metrics are **retrospective diagnostics**, never tuning criteria. The original Phase 1–3 files are read, not modified. The target is $y=\log_{10}(\mathrm{cycle\ life})$.

## 1. What alpha means in scikit-learn

For standardized predictors and an unpenalized intercept, scikit-learn Ridge minimizes $\lVert y-X\beta\rVert_2^2+\alpha_R\lVert\beta\rVert_2^2$. Lasso minimizes $\lVert y-X\beta\rVert_2^2/(2n)+\alpha_L\lVert\beta\rVert_1$. If both are written as unnormalized sum-of-squares plus a penalty, the Lasso coefficient is $\lambda_L=2n\alpha_L$, whereas Ridge has $\lambda_R=\alpha_R$. Their raw alphas are therefore **not directly comparable**. The intercept is not penalized. The previous Phase 3 search used 13 Ridge alphas from $10^{-3}$ to $10^3$ and 15 Lasso alphas from $10^{-4}$ to $1$. Median imputation and standardization were fitted inside every training fold before modeling.'''),
('code',"from IPython.display import display\nimport pandas as pd\nfrom phase35 import HERE,FIG,previous_alpha_audit,multicollinearity,lambda_experiment,stability_experiment,attach_stability,figures\nold=previous_alpha_audit();display(old)\nprint('Previous selections at grid boundary:',int(old.on_boundary.sum()),'of',len(old))"),
('md',r'''## 2. Correlation is not coefficient instability

Predictor correlations describe shared variation in the measured features. They do not directly quantify how much fitted coefficients change when batteries are resampled. Singular values and the eigenvalues of $X^TX$ diagnose the design matrix; $\kappa(X)$ is the largest divided by smallest singular value for a full-column-rank matrix. A 40-row centered matrix has rank at most 39, so the 92- and 69-column designs cannot have unique unrestricted OLS coefficients. Their conventional VIFs are undefined. VIF $=1/(1-R_j^2)$ is computed only for full-rank small designs with residual degrees of freedom. A very small negative numerical eigenvalue of $X^TX$ is floating-point roundoff, not negative variance.'''),
('code',"diagnostics,vifs=multicollinearity();display(diagnostics);display(vifs.sort_values('vif',ascending=False).head(12));print('Highly correlated training pairs:',len(pd.read_csv(HERE/'phase35_high_correlation_pairs.csv')))"),
('md',r'''## 3. Detailed alpha search and nested evaluation

Each method begins with **100 logarithmically spaced alphas**: Ridge $10^{-4}$–$10^5$, Lasso $10^{-4}$–$1$. If the inner-CV optimum is at an edge, the range expands by two orders of magnitude, up to twice. Lasso paths are solved with warm starts and dual-gap checks; nonconverged alphas are ineligible for selection. This is a model-specific search, not a numerical comparison between Ridge and Lasso alpha values.

For every alpha, the notebook records training RMSE, inner-CV RMSE and $R^2$, L1/L2 coefficient norms, and number of nonzero coefficients. For Ridge it also records $\kappa(X^TX+\alpha I)$ and effective degrees of freedom $\sum_j s_j^2/(s_j^2+\alpha)$. All preprocessing is refitted inside each inner fold. Five outer folds provide out-of-fold performance; alpha is tuned afresh within each outer training subset. The final alpha is selected separately using all 40 training batteries. Ordinary OLS adjusted $R^2$ is not applied to regularized fits.'''),
('code',"search,optimal,comparison=lambda_experiment();display(optimal[['pool','method','scope','outer_fold','selected_alpha','selected_on_boundary','range_expansions']]);display(comparison[['model','cohort','selected_alpha','train_rmse_log','outer_cv_rmse_log','rmse_cycles']].round(4))\nprint('Lasso grid points passing the dual-gap check:',search[search.method.eq('lasso')].numerically_converged_in_inner_folds.sum(),'/',len(search[search.method.eq('lasso')]))"),
('md',r'''## 4. Battery-level coefficient stability

Thirty bootstrap samples draw original **batteries** with replacement. Every copy of a battery stays in the same inner GroupKFold when alpha is retuned. The same samples are used for each workflow. A fitted coefficient is first converted back to raw units, then multiplied by the standard deviation from the fixed original 40-cell training reference. This makes coefficient means, SDs, signs and cosines comparable across samples even though each bootstrap fits its own scaler. Top-five Jaccard overlap summarizes ranking consistency. Prediction variability is the mean across training cells of the SD of 30 fitted predictions; it describes model sensitivity, not unbiased test error.'''),
('code',"stability=stability_experiment(n_boot=30);comparison=attach_stability();summary=stability.groupby('model').first()[['mean_pairwise_coefficient_cosine','mean_top5_jaccard','mean_prediction_sd_log10','median_selected_alpha']];display(summary.round(4));display(stability[stability.feature.isin(['log_variance','energy_efficiency_mean','voltage_efficiency_mean'])][['model','feature','coefficient_mean','coefficient_sd','selection_frequency','sign_consistency_given_nonzero']].round(3))"),
('md',r'''## 5. Read the paths together with prediction error

Ridge makes $X^TX+\alpha I$ invertible when $\alpha>0$, often reducing coefficient variance and shrinking correlated weights together. It does not change predictor correlations. Larger alpha also increases bias; training error usually rises, while validation error may initially fall and then rise. Lasso can remove correlated predictors from the model, producing a shorter coefficient vector. The dataset alone does not reveal the true bias or variance. The figures below show complete paths in the CSV and readable highlighted paths in PNGs. An alpha at the lower boundary after expansion means the selected fit is effectively OLS on that small subset, not a precisely estimated positive optimum.'''),
('code',"figures();print('Phase 3.5 figures:',len(list(FIG.glob('phase35*.png'))));display(pd.read_csv(HERE/'regularization_model_comparison.csv')[['model','cohort','outer_cv_rmse_log','rmse_cycles','mean_pairwise_coefficient_cosine']].round(4))")]
cells=[nbf.v4.new_markdown_cell(body) if kind=='md' else nbf.v4.new_code_cell(body) for kind,body in parts]
notebook=nbf.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}})
nbf.write(notebook,HERE/'09_ridge_lasso_lambda_analysis.ipynb')
