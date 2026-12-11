"""Create Phase 3 notebook sources without changing Phases 1 and 2."""
from pathlib import Path
import nbformat as nbf

HERE=Path(__file__).resolve().parent
def save(name,parts):
    cells=[nbf.v4.new_markdown_cell(body) if kind=='md' else nbf.v4.new_code_cell(body) for kind,body in parts]
    nb=nbf.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}})
    nbf.write(nb,HERE/name)

save('06_energy_efficiency_interpretation.ipynb',[
('md',r'''# 6. Energy efficiency and incremental prediction

We retain the Phase 1 original 121-cell cohort and 40 training cells. The original paper test groups have already been inspected; any test comparison is retrospective. All new predictors use cycles 10–100. The response is $\log_{10}(L)$, where $L$ is cycle life.

For cycle $k$, coulombic efficiency is $Q_{d,k}/Q_{c,k}$, average charge voltage is $E_{c,k}/Q_{c,k}$, average discharge voltage is $E_{d,k}/Q_{d,k}$, voltage efficiency is $\bar V_{d,k}/\bar V_{c,k}$, and energy efficiency is $E_{d,k}/E_{c,k}$. Capacities are Ah, energies Wh, voltages V and efficiencies dimensionless. Therefore $\eta_{E,k}=\eta_{Q,k}\eta_{V,k}$ exactly for valid cycles. However, $\operatorname{mean}(\eta_Q\eta_V)$ need not equal $\operatorname{mean}(\eta_Q)\operatorname{mean}(\eta_V)$. These quantities are based on the processed per-cycle summary, not raw time integrations.'''),
('code',"from IPython.display import display\nimport pandas as pd\nimport numpy as np\nfrom phase3 import HERE,FIG,decompose_efficiency,incremental_value,partial_and_bootstrap,paired_uncertainty,region_incremental\ncells,cycles=decompose_efficiency()\nprint('Cell rows:',len(cells),'Cycle rows:',len(cycles),'Maximum identity error:',cycles.identity_error.abs().max())\ndisplay(cells[['coulombic_efficiency_mean','voltage_efficiency_mean','energy_efficiency_mean','mean_of_cycle_products','product_of_component_means']].describe())"),
('md',r'''## Marginal versus conditional association

A marginal association compares energy efficiency directly with life. A conditional association compares what remains of each after accounting for log variance. The added-variable plot regresses both $y$ and energy efficiency on log variance, then plots their residuals. Since log variance and energy efficiency were identified through earlier exploration, conventional coefficient p-values and confidence intervals are not confirmatory. An out-of-fold baseline residual plot avoids correlating training residuals from a model that fitted those same outcomes.'''),
('code',"data,comparison,oof,models=incremental_value()\ndisplay(comparison[['model','cohort','oof_rmse_log','r2_log','rmse_cycles','training_adjusted_r2']].round(4))\nassoc,vif,bootstrap,oof=partial_and_bootstrap()\ndisplay(assoc);print('VIF for each predictor in two-variable model:',round(vif,3))\ndisplay(bootstrap[['log_variance_coef','energy_efficiency_coef']].quantile([.025,.5,.975]))\ndisplay(paired_uncertainty())"),
('md',r'''## Low-voltage capacity difference

The original feature is $\operatorname{mean}_{2.8\le V<3.1}\{Q_{100}(V)-Q_{10}(V)\}$ on a 300-point 2.8–3.5 V grid. For exploratory comparison we predefine adjacent middle (3.1–3.3 V) and high (3.3–3.5 V) regions. The chosen region in `nested_region_selection` is selected independently inside each outer training fold; no test outcome chooses a region. Region associations do not identify an electrode degradation mechanism.'''),
('code',"region_results=region_incremental();display(region_results)")])

save('07_robust_statistics_and_data_quality.ipynb',[
('md',r'''# 7. Measurement quality and robust summaries

All raw observations are preserved. A flag is a review cue, not automatic deletion. The audit checks nonpositive/missing capacity or energy, nonzero `paused` codes, physically unusual efficiency ratios, and a cycle's energy or discharge capacity above 1.2 times its cell's early-window median. The 1.2 threshold is a transparent physics-oriented screening rule and uses no battery lifetimes. A nonzero `paused` code alone is not proof of an artifact. Representative `FastCharge_000045_CH1` is investigated because Phase 2 identified a specific extreme prediction; conclusions about it are retrospective.

Median and 10% trimmed mean reduce sensitivity to isolated extremes. Scaled MAD is a robust variability estimate. Theil–Sen slope is the median of pairwise slopes; it is less sensitive than an OLS slope to an isolated cycle. These do not automatically correct physically unusual measurements.'''),
('code',"from IPython.display import display\nimport pandas as pd\nfrom phase3 import HERE,measurement_quality\naudit,robust=measurement_quality()\nprint('Audited cycles:',len(audit),'Flagged:',sum(audit.n_flags>0),'Batteries with flags:',audit.loc[audit.n_flags>0,'cell_id'].nunique())\ndisplay(audit[audit.n_flags.gt(0)][['cell_id','paper_split','cycle_index','flags','paused','charge_energy','discharge_energy','discharge_capacity']])\ndisplay(robust[['energy_efficiency_mean','energy_efficiency_median','energy_efficiency_trimmed_mean','energy_efficiency_mad','charge_energy_mad']].describe())"),
('code',"cell=audit[audit.cell_id.eq('FastCharge_000045_CH1')].set_index('cycle_index')\ndisplay(cell.loc[10:16][['charge_capacity','discharge_capacity','charge_energy','discharge_energy','charge_duration','temperature_average','temperature_maximum','temperature_minimum','paused','flags']])\nprint('Cycle-12 charge energy / cell median:',cell.loc[12,'charge_energy']/cell.charge_energy.median())\nprint('Other flagged cells:',audit.loc[(audit.n_flags>0)&~audit.cell_id.eq('FastCharge_000045_CH1'),'cell_id'].nunique())"),
('code',"from phase3 import robust_summary_comparison\nsummary=robust_summary_comparison().set_index('cell_id')\ndisplay(summary.loc[['FastCharge_000045_CH1'],['charge_energy_mean','charge_energy_median','charge_energy_trimmed_mean','charge_energy_std','charge_energy_mad','charge_energy_slope','charge_energy_robust_slope']])\nprint('Across-cell correlation, charge-energy OLS vs robust slope:',summary[['charge_energy_slope','charge_energy_robust_slope']].corr().iloc[0,1])"),
('md',r'''The original mean-based energy-efficiency model and median/trimmed alternatives are compared in notebook 06 using identical training folds. Robustness must be judged by paired predictive results and sensitivity, not by improving a previously inspected test case. An unusual capacity/energy jump may be a measurement artifact or a real interruption; the processed CSV alone cannot settle the cause.''')])

save('08_regularized_regression_comparison.ipynb',[
('md',r'''# 8. Linear and robust regression

All models use the same five outer training folds. Ridge minimizes squared loss plus $\lambda\sum_j\beta_j^2$; Lasso uses $\lambda\sum_j|\beta_j|$; Elastic Net combines L1 and L2. Ridge spreads weight across correlated predictors, whereas Lasso can choose one representative. Huber regression uses quadratic loss for small residuals and linear loss for large residuals. OLS uses squared loss without penalty. Each inner three-fold search refits imputation and standardization, and each outer fold repeats that full workflow. The small baseline and two-predictor OLS models remain references. No nonlinear machine-learning models are introduced.'''),
('code',"from IPython.display import display\nimport pandas as pd\nfrom phase3 import HERE,regularized_comparison,diagnostic_plots\ncomparison=regularized_comparison()\ndisplay(comparison[['model','cohort','outer_cv_rmse_log','r2_log','rmse_cycles','final_parameters']].round(4))\ndisplay(pd.read_csv(HERE/'prediction_uncertainty.csv')[['candidate','rmse_improvement_log','rmse_ci_low','rmse_ci_high','mae_improvement_log','mae_ci_low','mae_ci_high']].round(4))\ndisplay(pd.read_csv(HERE/'phase3_coefficient_stability_summary.csv').round(3))"),
('md',r'''The uncertainty table resamples *paired* training batteries and their already computed out-of-fold predictions. A positive improvement means the candidate has lower error than the original log-variance baseline. These intervals quantify sampling variation of fixed fold predictions and do not correct for earlier model discovery or test reuse. The paper test groups are presented as retrospective transfer diagnostics only.'''),
('code',"diagnostic_plots(); print('Figures:',HERE/'figures')"),
('md',r'''## Frozen future validation

The next dataset must be genuinely independent and use the locked protocol in `EXTERNAL_VALIDATION_PROTOCOL.md`. The following cell exports coefficients fitted only to the original 40 training batteries. A future cohort may be scored with these coefficients, but may not be used to refit them.'''),
('code',"from phase3 import freeze_external_models\ndisplay(freeze_external_models())")])
