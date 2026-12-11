from pathlib import Path
import nbformat as nbf

here=Path(__file__).resolve().parent
def write(name, sections):
    cells=[]
    for kind, body in sections:
        cells.append(nbf.v4.new_markdown_cell(body) if kind=='md' else nbf.v4.new_code_cell(body))
    nb=nbf.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}})
    nbf.write(nb,here/name)

write('01_comprehensive_feature_engineering.ipynb',[
('md',r'''# 1. Early-cycle electrochemical features

One row represents one physical battery. The paper split and lifetime are metadata and outcome. All predictors use cycles 10–100. Cycle labels are read directly from CSV. The original published `log_variance` is retained separately from a check computed on the available curve CSV.

For a per-cycle signal $x_k$, we retain $x_{10},x_{50},x_{100}$, $\bar x$, sample standard deviation, $x_{100}-x_{10}$ and an OLS slope over cycles 10–100. Coulombic efficiency is $Q_{discharge}/Q_{charge}$; energy efficiency is $E_{discharge}/E_{charge}$. The interpolated difference curve is $\Delta Q(V)=Q_{100}(V)-Q_{10}(V)$ on 2.8–3.5 V. See `feature_dictionary.csv` for each calculation and its units.

The source summaries already contain energy and temperature-time integrals. We do not integrate the interpolated curve as energy or infer a physical time axis from it. dQ/dV peak position/width, heating rate, and policy variables are omitted because the provided processed CSVs do not provide a verified time axis or charging-policy mapping for all cells.'''),
('code',"from pathlib import Path\nimport pandas as pd\nimport matplotlib.pyplot as plt\nfrom IPython.display import display\nfrom analysis import ROOT, HERE, FIG, engineer\nprint('Summary files:', len(list((ROOT/'summary_csv').glob('*.csv'))))\nprint('Curve files:', len(list((ROOT/'curve_csv').glob('*.csv'))))\nprint(pd.read_csv(ROOT/'cell_features_batch1.csv').paper_split.value_counts())\nprint(pd.read_csv(next((ROOT/'summary_csv').glob('*.csv'))).columns.tolist())\nprint(pd.read_csv(next((ROOT/'curve_csv').glob('*.csv')),nrows=3).columns.tolist())"),
('code',"features, dictionary = engineer()\nprint('Cells, columns:', features.shape)\ndisplay(features.head())\ndisplay(dictionary[['physical_category','missing_value_percentage']].groupby('physical_category').agg(['count','mean']))\nassert features.cell_id.is_unique\nassert features.paper_split.value_counts().to_dict()=={'Train':40,'Prim. Test':41,'Sec. test':40}"),
('code',"ax=features.loc[features.paper_split.eq('Train')].plot.scatter(x='log_variance',y='cycle_life',title='Original curve variance: training cells')\nax.figure.savefig(FIG/'baseline_scatter.png',dpi=150,bbox_inches='tight')\nplt.show()")])

write('02_exploratory_feature_analysis.ipynb',[
('md',r'''# 2. Training-only exploratory analysis

All predictor selection diagnostics here use only the 40 original training batteries. Pearson measures linear association; Spearman measures monotonic association. Correlation alone cannot identify incremental predictive value. Very high pairwise correlation signals redundancy, but does not prove one physical feature has no value.'''),
('code',"import numpy as np\nimport pandas as pd\nimport matplotlib.pyplot as plt\nimport seaborn as sns\nfrom IPython.display import display\nfrom analysis import HERE, FIG, get_data, META\ndata=get_data(); train=data[data.paper_split.eq('Train')].copy(); y=np.log10(train.cycle_life)\nX=train.drop(columns=META); X=X.select_dtypes('number')\nsummary=X.describe().T; summary['missing_percent']=100*X.isna().mean(); summary['n_unique']=X.nunique()\nsummary.to_csv(HERE/'training_feature_summary.csv'); display(summary.head(20))"),
('code',"corr=pd.DataFrame({'pearson':X.corrwith(y,method='pearson'),'spearman':X.corrwith(y,method='spearman')}); corr['abs_pearson']=corr.pearson.abs(); corr.sort_values('abs_pearson',ascending=False).to_csv(HERE/'training_correlations.csv'); display(corr.sort_values('abs_pearson',ascending=False).head(20))\nprint('Constant features:',X.columns[X.nunique()<=1].tolist())\npairs=X.corr().abs(); redundant=[(a,b,float(pairs.loc[a,b])) for i,a in enumerate(X.columns) for b in X.columns[i+1:] if pairs.loc[a,b]>.98]; print('Highly correlated pairs (>0.98):',len(redundant)); display(pd.DataFrame(redundant,columns=['a','b','absolute_r']).head(20))"),
('code',"top=corr.sort_values('abs_pearson',ascending=False).head(20).index; fig,ax=plt.subplots(figsize=(11,9)); sns.heatmap(X[top].corr(),ax=ax,cmap='coolwarm',center=0); fig.tight_layout(); fig.savefig(FIG/'training_correlation_heatmap.png',dpi=150); plt.show()\nfig,ax=plt.subplots(figsize=(10,4)); corr.sort_values('abs_pearson',ascending=False).head(20).pearson.plot.bar(ax=ax); fig.tight_layout(); fig.savefig(FIG/'training_target_correlations.png',dpi=150); plt.show()"),
('md',r'''Variance inflation factors are meaningful only for a full-rank design with more observations than columns. This feature pool exceeds the 40 training batteries, so a single unrestricted VIF table is undefined. Small candidate subsets can be checked after selection.''')])

write('03_statistical_feature_selection_and_prediction.ipynb',[
('md',r'''# 3. Statistical selection and prediction

The primary target is $\log_{10}(L)$. An OLS model with $p$ predictors and $n$ batteries has adjusted $R^2=1-(1-R^2)(n-1)/(n-p-1)$ when $n>p+1$ and the design is full rank. Training $R^2$ cannot fall when a predictor is added to a nested OLS fit on the same observations, whereas adjusted $R^2$ can fall.

Lasso minimizes squared error plus an L1 coefficient penalty. Each cross-validation fold fits median imputation, standardization and the Lasso alpha search using only its own training portion. The original test groups are evaluated after this procedure. Prior project notebooks have already inspected these test groups, so they are held out from *this* selection but are not historically untouched. Back-transformed predictions $10^{\hat y}$ estimate a median-like quantity and are not bias-corrected means.'''),
('code',"import numpy as np\nimport pandas as pd\nimport matplotlib.pyplot as plt\nfrom IPython.display import display\nfrom analysis import HERE, FIG, get_data, model_analysis\ndata=get_data(); print(data.paper_split.value_counts())\ncomparison=model_analysis(); display(comparison.round(3))"),
('code',"selected=pd.read_csv(HERE/'selected_features.csv'); stability=pd.read_csv(HERE/'feature_selection_stability.csv'); frequencies=stability.groupby('feature').selected.mean().sort_values(ascending=False); display(frequencies.head(20)); print('log_variance selection frequency:',frequencies.get('log_variance',np.nan))\nfig,ax=plt.subplots(figsize=(10,5)); frequencies.head(20).plot.bar(ax=ax); ax.set_ylabel('Bootstrap selection frequency'); fig.tight_layout(); fig.savefig(FIG/'selection_stability.png',dpi=150); plt.show()"),
('code',"ablation=pd.read_csv(HERE/'feature_group_ablation.csv').sort_values('cv_rmse_log'); display(ablation); fig,ax=plt.subplots(figsize=(9,5)); ablation.set_index('model').cv_rmse_log.plot.barh(ax=ax); ax.set_xlabel('Training out-of-fold RMSE (log10 cycles)'); fig.tight_layout(); fig.savefig(FIG/'feature_group_ablation.png',dpi=150); plt.show()\npred=pd.read_csv(HERE/'per_battery_predictions.csv'); fig,ax=plt.subplots(figsize=(6,6)); subset=pred[(pred.model=='all_measured') & (pred.cohort=='Prim. Test')]; ax.scatter(subset.actual_cycles,subset.predicted_cycles); ax.plot([0,2500],[0,2500],'k--'); ax.set(xlabel='Observed cycles',ylabel='Predicted cycles'); fig.tight_layout(); fig.savefig(FIG/'primary_test_predictions.png',dpi=150); plt.show()"),
('md',r'''## Adjusted R² forward selection

This example screens to 12 candidates by training-only correlation, then adds at most four full-rank OLS predictors while adjusted $R^2$ improves. Screening and the complete forward search are repeated independently inside each cross-validation training fold. This is an educational small-subset workflow; its selected coefficients are exploratory and ordinary post-selection p-values are not reported.'''),
('code',"from analysis import forward_adjusted_r2\nols_comparison, sequence=forward_adjusted_r2(); display(sequence); display(ols_comparison.round(3)); comparison=pd.concat([comparison,ols_comparison],ignore_index=True); comparison.to_csv(HERE/'model_comparison.csv',index=False)\nfig,ax=plt.subplots(figsize=(6,4)); ax.plot(sequence.step,sequence.adjusted_r2,'o-'); ax.set(xlabel='Selected predictors',ylabel='Training adjusted R²'); fig.tight_layout(); fig.savefig(FIG/'adjusted_r2_selection.png',dpi=150); plt.show()")])
