"""Create Phase 2 notebook sources; execution is done separately with nbclient."""
from pathlib import Path
import nbformat as nbf

HERE=Path(__file__).resolve().parent
def save(filename,parts):
    cells=[nbf.v4.new_markdown_cell(body) if kind=='md' else nbf.v4.new_code_cell(body) for kind,body in parts]
    nbf.write(nbf.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}}),HERE/filename)

save('04_feature_selection_refinement.ipynb',[
('md',r'''# Phase 2 — Feature selection refinement

This notebook extends the executed Phase 1 notebooks without altering them. Each cell is one battery. Only cycles 10–100 contribute predictors. The outcome is $y=\log_{10}(\mathrm{cycle\ life})$. The original paper groups are 40 Train, 41 Primary Test and 40 Secondary Test. The tests were already inspected in Phase 1, so test comparisons here are retrospective.

## Redundancy audit

For the interpolated difference curve $\Delta Q(V)$, `delta_q_log_variance_recomputed` is $\log_{10}(\operatorname{Var}(\Delta Q))=2\log_{10}(\operatorname{SD}(\Delta Q))$. Original `log_variance` uses the same physical curve but a slightly different voltage grid. We preserve the original baseline and remove the recomputed value and SD from the reduced pool. If both endpoints are retained, a 100–10 difference is algebraically redundant; middle-cycle snapshots are omitted to limit overlapping representations. Empirical $|r|>0.98$ is reported separately and does not by itself establish identical physics.'''),
('code',"from IPython.display import display\nimport pandas as pd\nfrom phase2 import HERE, read, reduce_features, adjusted_r2_detail, refined_models\ndata,dictionary=read(); reduced, redundancy, reduced_dictionary=reduce_features()\nprint('Original candidate pool:',len(dictionary),'Reduced pool:',len(reduced))\ndisplay(reduced_dictionary[['feature_name','physical_category','retained_in_reduced_pool','reduction_reason']].head(20))\ndisplay(redundancy.head(25))"),
('md',r'''## Adjusted $R^2$ sequence

For $n$ training batteries and $p$ predictors, $R^2_{adj}=1-(1-R^2)(n-1)/(n-p-1)$ when $n>p+1$ and the design is full rank. A nested OLS training $R^2$ cannot decrease after adding a column, but adjusted $R^2$ can. The table below reproduces the Phase 1 forward sequence and shows both fit statistics before and after each addition. Its fixed-subset CV column is descriptive. The Phase 1 notebook separately repeats the entire forward search within each outer fold; the forward model below uses the frozen four-feature sequence for a transparent follow-up comparison.'''),
('code',"detail=adjusted_r2_detail(); display(detail)\nprint('Train correlation, original log variance versus delta-Q SD:',data.loc[data.paper_split.eq('Train'),['log_variance','delta_q_std']].corr().iloc[0,1])"),
('md',r'''## Nested model comparison

Every workflow uses the same five outer training folds. Each outer training portion independently fits median imputation, scaling and a three-fold inner alpha search. Minimum-error Lasso takes the alpha with the lowest mean inner-fold squared log error. The one-standard-error rule takes the **largest** alpha within one standard error of that minimum. Post-Lasso OLS refits an unpenalized regression on features selected by the one-standard-error Lasso; it falls back to Lasso when the selected OLS design lacks degrees of freedom or full rank. This full procedure is repeated in each outer fold. Test groups are evaluated only after fitting the final workflow to all 40 training cells.'''),
('code',"comparison,predictions,final_fits=refined_models(); display(comparison[['model','cohort','nested_cv_rmse_log','r2_log','rmse_cycles','selected_alpha','n_selected']].round(4))\ndisplay(pd.read_csv(HERE/'phase2_selected_features.csv').query(\"model in ['reduced_lasso_min','reduced_lasso_1se','reduced_post_lasso_ols']\"))"),
('md',r'''Mean energy efficiency is the mean over cycles 10–100 of $E_{discharge,k}/E_{charge,k}$ from the summary CSV, a dimensionless ratio. It is observational and may reflect protocol or measurement conditions as well as cell state. Comparing baseline, energy-only and combined OLS models tests incremental *prediction*, not causation. Correlated variables can replace one another in Lasso; zero coefficients are not evidence of physical irrelevance.''')])

save('05_model_robustness_and_distribution_shift.ipynb',[
('md',r'''# Phase 2 — Robustness and distribution shift

Model selection is confined to the original 40 training batteries. Group ablation uses identical outer folds and tunes each Lasso workflow independently. Bootstrap resampling below samples training batteries with replacement; GroupKFold keeps all copies of the same battery together inside the inner alpha search, preventing duplicate-cell train/validation overlap. Frequencies describe selection stability, not causal importance.'''),
('code',"from IPython.display import display\nimport pandas as pd\nfrom phase2 import HERE, group_ablation, selection_stability, distribution_shift, random_split_comparison, energy_audit, plots\nablation=group_ablation(); display(ablation[ablation.cohort.eq('Train')][['model','nested_cv_rmse_log','nested_cv_r2_log']].sort_values('nested_cv_rmse_log'))"),
('code',"stability=selection_stability(n_boot=100)\nfreq=stability.groupby(['pool','feature']).selected.mean().rename('frequency').reset_index(); display(freq.sort_values(['pool','frequency'],ascending=[True,False]).groupby('pool').head(15))\ndisplay(pd.read_csv(HERE/'phase2_group_selection_frequency.csv'))\nprint('Minimum unique training batteries per bootstrap:',stability.unique_batteries.min())"),
('md',r'''## Retrospective distribution diagnostics

For a feature $x$, standardized mean difference is $(\bar x_{group}-\bar x_{train})/s_{train}$. Out-of-range counts compare individual test values with the training minimum and maximum. These summaries use test predictors for diagnosis, but they are not fed back into selection. The PCA imputer, scaler and axes are fitted on training predictors only. Previously inspected test outcomes make these diagnostics retrospective rather than fresh independent validation.'''),
('code',"shift=distribution_shift(); display(shift.sort_values('standardized_mean_difference',key=lambda s:s.abs(),ascending=False).head(18))\ndisplay(random_split_comparison())\naudit=energy_audit(); display(audit[['derived_mean_energy_efficiency','feature_value','reported_summary_mean','max_abs_cycle_difference_from_reported','invalid_energy_pairs']].describe())"),
('code',"plots(); old=pd.read_csv(HERE.parent/'phase1'/'per_battery_predictions.csv'); extreme=old[(old.model=='voltage_energy') & (old.cohort=='Prim. Test')].sort_values('predicted_cycles',ascending=False).head(5); display(extreme)\nprint('Figures written to:',HERE/'figures')"),
('md',r'''The older energy-only group Lasso can produce an extremely high cycle-scale prediction because exponentiating a high log-scale prediction multiplies the error. The audit and per-battery tables identify the affected cell; this does not justify changing its value after seeing the test outcome. Batch or charging-policy explanations require verified metadata and cannot be inferred from these plots alone.''')])
