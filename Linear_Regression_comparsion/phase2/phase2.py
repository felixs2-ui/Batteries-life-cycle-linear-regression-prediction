"""Phase 2: frozen physics-based reduction, nested linear workflows, diagnostics."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import pearsonr
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Lasso, LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, GroupKFold, KFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
PHASE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PHASE_ROOT / 'phase1'))
from analysis import get_data, metrics
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FIG = HERE / 'figures'
FIG.mkdir(exist_ok=True)

SEED=42
ALPHAS=np.logspace(-4,0,25)
FOLDS=KFold(5,shuffle=True,random_state=SEED)
META=['cell_id','barcode','paper_split','cycle_life']

def read():
    data=get_data(); dictionary=pd.read_csv(PHASE_ROOT/'phase1'/'feature_dictionary.csv')
    assert data.cell_id.is_unique and set(data.paper_split)=={'Train','Prim. Test','Sec. test'}
    assert all(c in data for c in dictionary.feature_name)
    return data,dictionary

def reduce_features():
    """A priori mathematical reduction: no lifetime or test data consulted."""
    data,d=read(); features=d.feature_name.tolist(); keep=[]; reasons={}
    for col in features:
        reason=None
        if col=='delta_q_log_variance_recomputed':
            reason='Same physical curve variance as original log_variance; numerical grid difference.'
        elif col=='delta_q_std':
            reason='Exact transform: recomputed log variance = 2 log10(delta_q_std).'
        elif col.endswith('_delta') and col[:-6]+'_10' in features and col[:-6]+'_100' in features:
            reason='Exact difference of cycle 100 and cycle 10 values already retained.'
        elif col.endswith('_50') and col[:-3]+'_10' in features and col[:-3]+'_100' in features:
            reason='Middle snapshot omitted to limit strongly overlapping temporal representations; endpoints, mean and slope retained.'
        elif col=='discharge_retention':
            reason='Exact ratio of discharge_capacity_100 to discharge_capacity_10.'
        if reason: reasons[col]=reason
        else: keep.append(col)
    d['retained_in_reduced_pool']=d.feature_name.isin(keep)
    d['reduction_reason']=d.feature_name.map(reasons).fillna('Retained as a distinct candidate measurement or summary.')
    d.to_csv(HERE/'reduced_feature_dictionary.csv',index=False)
    train=data.paper_split.eq('Train'); x=data.loc[train,features]
    rows=[]
    for i,a in enumerate(features):
        for b in features[i+1:]:
            r=x[[a,b]].corr().iloc[0,1]
            if not np.isfinite(r) or abs(r)<.98: continue
            if {a,b}=={'log_variance','delta_q_log_variance_recomputed'}:
                kind='same physical definition; numerical near-duplicate'
            elif {a,b}=={'delta_q_log_variance_recomputed','delta_q_std'}:
                kind='exact deterministic log/standard-deviation transform'
            elif (a.endswith('_delta') and b.endswith(('_10','_100'))) or (b.endswith('_delta') and a.endswith(('_10','_100'))):
                kind='algebraically related temporal summaries'
            else:
                kind='empirical correlation; physical equivalence not established'
            rows.append({'feature_a':a,'feature_b':b,'train_pearson_r':r,'relationship':kind,
                         'a_retained':a in keep,'b_retained':b in keep})
    # Pearson screening cannot discover a deterministic nonlinear transform.
    rows.append({'feature_a':'delta_q_log_variance_recomputed','feature_b':'delta_q_std',
                 'train_pearson_r':x[['delta_q_log_variance_recomputed','delta_q_std']].corr().iloc[0,1],
                 'relationship':'exact deterministic transform: log variance = 2 log10(SD)',
                 'a_retained':False,'b_retained':False})
    for col in reasons:
        if col.endswith('_delta'):
            stem=col[:-6]
            rows.append({'feature_a':col,'feature_b':stem+'_100 minus '+stem+'_10',
                         'train_pearson_r':np.nan,'relationship':'exact deterministic difference of two retained endpoints',
                         'a_retained':False,'b_retained':True})
    rows.append({'feature_a':'discharge_retention','feature_b':'discharge_capacity_100 / discharge_capacity_10',
                 'train_pearson_r':np.nan,'relationship':'exact deterministic ratio of two retained endpoints',
                 'a_retained':False,'b_retained':True})
    report=pd.DataFrame(rows).sort_values('train_pearson_r',key=lambda s:s.abs(),ascending=False)
    report.to_csv(HERE/'feature_redundancy_report.csv',index=False)
    assert 'log_variance' in keep and 'energy_efficiency_mean' in keep
    return keep,report,d

def _pipeline(alpha):
    return make_pipeline(SimpleImputer(strategy='median',keep_empty_features=True),StandardScaler(),Lasso(alpha=alpha,max_iter=20000))

def _tune_lasso(x,y,rule='min',groups=None,alpha_grid=ALPHAS):
    # The entire pipeline is fitted anew in every inner training fold.
    cv=GroupKFold(3) if groups is not None else KFold(3,shuffle=True,random_state=SEED)
    search=GridSearchCV(_pipeline(.01),{'lasso__alpha':alpha_grid},cv=cv,
                        scoring='neg_mean_squared_error',refit=False,n_jobs=1)
    search.fit(x,y,groups=groups)
    mse=-search.cv_results_['mean_test_score']
    sd=search.cv_results_['std_test_score']/np.sqrt(3)
    best=int(np.argmin(mse)); chosen=best
    if rule=='1se':
        eligible=np.flatnonzero(mse<=mse[best]+sd[best])
        chosen=int(eligible[np.argmax(alpha_grid[eligible])])
    alpha=float(alpha_grid[chosen]); fitted=_pipeline(alpha).fit(x,y)
    return fitted,{'alpha':alpha,'min_alpha':float(alpha_grid[best]),'min_mse':float(mse[best]),
                   'one_se_threshold':float(mse[best]+sd[best]),'grid_mse':mse,'grid_se':sd}

def _fit_workflow(x,y,kind,groups=None):
    if kind=='ols':
        model=make_pipeline(SimpleImputer(strategy='median',keep_empty_features=True),StandardScaler(),LinearRegression()).fit(x,y)
        return {'model':model,'selected':list(x.columns),'alpha':np.nan,'kind':kind}
    rule='1se' if '1se' in kind or 'post' in kind else 'min'
    model,info=_tune_lasso(x,y,rule,groups)
    coef=model[-1].coef_; selected=list(x.columns[np.abs(coef)>1e-8])
    if kind=='post':
        transformed=model[:-1].transform(x)
        indices=np.flatnonzero(np.abs(coef)>1e-8)
        if 0<len(indices)<len(y)-1 and np.linalg.matrix_rank(np.column_stack([np.ones(len(y)),transformed[:,indices]]))==len(indices)+1:
            ols=LinearRegression().fit(transformed[:,indices],y)
            return {'model':model,'post':ols,'indices':indices,'selected':selected,'alpha':info['alpha'],'kind':kind,'info':info}
        # Explicit fallback is recorded; never fit invalid unrestricted OLS.
        return {'model':model,'selected':selected,'alpha':info['alpha'],'kind':'post_fallback_lasso','info':info}
    return {'model':model,'selected':selected,'alpha':info['alpha'],'kind':kind,'info':info}

def _predict(fit,x):
    if 'post' in fit:
        return fit['post'].predict(fit['model'][:-1].transform(x)[:,fit['indices']])
    return fit['model'].predict(x)

def _evaluate(name,cols,kind,data,cohort_mode='paper'):
    train=data.paper_split.eq('Train'); xt=data.loc[train,cols].reset_index(drop=True)
    yt=np.log10(data.loc[train,'cycle_life']).reset_index(drop=True)
    oof=np.empty(len(xt)); fold_rows=[]
    for fold,(a,b) in enumerate(FOLDS.split(xt)):
        fit=_fit_workflow(xt.iloc[a],yt.iloc[a],kind)
        oof[b]=_predict(fit,xt.iloc[b])
        fold_rows.append({'model':name,'fold':fold,'alpha':fit['alpha'],'n_selected':len(fit['selected'])})
    final=_fit_workflow(xt,yt,kind)
    rows=[]; predictions=[]
    for cohort in ['Train','Prim. Test','Sec. test']:
        mask=data.paper_split.eq(cohort); y=np.log10(data.loc[mask,'cycle_life']); pred=_predict(final,data.loc[mask,cols])
        row={'model':name,'cohort':cohort,'n':int(mask.sum()),'n_features':len(cols),
             'nested_cv_rmse_log':float(np.sqrt(mean_squared_error(yt,oof))),
             'nested_cv_mae_log':float(mean_absolute_error(yt,oof)),
             'nested_cv_r2_log':float(r2_score(yt,oof)),**metrics(y,pred),
             'selected_alpha':final['alpha'],'n_selected':len(final['selected']),'actual_workflow':final['kind']}
        if cohort=='Train' and kind=='ols' and len(cols)<len(y)-1:
            row['train_adjusted_r2']=1-(1-row['r2_log'])*(len(y)-1)/(len(y)-len(cols)-1)
        rows.append(row)
        for cid,truth,logp in zip(data.loc[mask,'cell_id'],data.loc[mask,'cycle_life'],pred):
            predictions.append({'model':name,'cohort':cohort,'cell_id':cid,'actual_cycles':truth,'predicted_log10':logp,'predicted_cycles':10**logp,'error_cycles':10**logp-truth})
    return rows,predictions,fold_rows,final

def refined_models():
    data,d=read(); reduced,_,_=reduce_features(); full=d.feature_name.tolist()
    recipes=[('baseline',['log_variance'],'ols'),('energy_only',['energy_efficiency_mean'],'ols'),
             ('baseline_plus_energy',['log_variance','energy_efficiency_mean'],'ols'),
             ('baseline_plus_low_voltage',['log_variance','delta_q_low_voltage_mean'],'ols'),
             ('baseline_energy_low_voltage',['log_variance','energy_efficiency_mean','delta_q_low_voltage_mean'],'ols'),
             ('forward_original',['log_variance','energy_efficiency_mean','delta_q_low_voltage_mean','delta_q_std'],'ols'),
             ('forward_without_redundant_std',['log_variance','energy_efficiency_mean','delta_q_low_voltage_mean'],'ols'),
             ('full_lasso_min',full,'min'),('reduced_lasso_min',reduced,'min'),
             ('full_lasso_1se',full,'1se'),('reduced_lasso_1se',reduced,'1se'),
             ('full_post_lasso_ols',full,'post'),('reduced_post_lasso_ols',reduced,'post')]
    all_rows=[]; all_pred=[]; all_folds=[]; selections=[]; final_fits={}
    for name,cols,kind in recipes:
        rows,preds,folds,fit=_evaluate(name,cols,kind,data)
        all_rows+=rows; all_pred+=preds; all_folds+=folds; final_fits[name]=fit
        selections += [{'model':name,'feature':c,'alpha':fit['alpha']} for c in fit['selected']]
    comparison=pd.DataFrame(all_rows); comparison.to_csv(HERE/'refined_model_comparison.csv',index=False)
    pd.DataFrame(all_pred).to_csv(HERE/'phase2_predictions.csv',index=False)
    pd.DataFrame(all_folds).to_csv(HERE/'phase2_outer_fold_audit.csv',index=False)
    pd.DataFrame(selections).to_csv(HERE/'phase2_selected_features.csv',index=False)
    # Full-train alpha diagnostics and coefficient paths. These are descriptions, not test-guided tuning.
    xt=data.loc[data.paper_split.eq('Train'),reduced]; yt=np.log10(data.loc[data.paper_split.eq('Train'),'cycle_life'])
    path=[]
    for alpha in ALPHAS:
        fit=_pipeline(alpha).fit(xt,yt)
        path += [{'alpha':alpha,'feature':c,'standardized_coefficient':v} for c,v in zip(reduced,fit[-1].coef_)]
    pd.DataFrame(path).to_csv(HERE/'lasso_coefficient_paths.csv',index=False)
    fit=final_fits['reduced_lasso_min']; info=fit['info']
    pd.DataFrame({'alpha':ALPHAS,'mean_mse':info['grid_mse'],'standard_error':info['grid_se']}).to_csv(HERE/'lasso_alpha_selection.csv',index=False)
    return comparison,pd.DataFrame(all_pred),final_fits

def adjusted_r2_detail():
    data,d=read(); train=data[data.paper_split.eq('Train')]; y=np.log10(train.cycle_life)
    sequence=['log_variance','energy_efficiency_mean','delta_q_low_voltage_mean','delta_q_std']
    rows=[]; previous=[]; before_r2=0.; before_adj=0.
    for feature in sequence:
        cols=previous+[feature]; fit=LinearRegression().fit(train[cols],y)
        r2=fit.score(train[cols],y); p=len(cols); adj=1-(1-r2)*(len(train)-1)/(len(train)-p-1)
        cvpred=np.empty(len(train))
        for a,b in FOLDS.split(train):
            f=LinearRegression().fit(train.iloc[a][cols],y.iloc[a]); cvpred[b]=f.predict(train.iloc[b][cols])
        definition=d.set_index('feature_name').loc[feature]
        rows.append({'step':p,'feature':feature,'formula':definition.mathematical_definition,
                     'physical_category':definition.physical_category,'physical_meaning':definition.electrochemical_significance,
                     'r2_before':before_r2,'r2_after':r2,'adjusted_r2_before':before_adj,'adjusted_r2_after':adj,
                     'fixed_subset_cv_rmse_log':np.sqrt(mean_squared_error(y,cvpred)),
                     'max_abs_correlation_with_previous':train[previous].corrwith(train[feature]).abs().max() if previous else np.nan,
                     'redundancy_note':'Same delta-Q curve; std is deterministic transform of recomputed log variance.' if feature=='delta_q_std' else 'Inspect correlation; association does not imply identical physics.'})
        previous=cols; before_r2=r2; before_adj=adj
    detail=pd.DataFrame(rows);detail.to_csv(HERE/'adjusted_r2_phase2_detail.csv',index=False)
    return detail

def group_ablation():
    data,d=read(); reduced,_,_=reduce_features()
    groups={g:[c for c in reduced if d.set_index('feature_name').loc[c,'physical_category']==g]
            for g in sorted(d.physical_category.unique())}
    rows=[]; folds=[]; selections=[]
    recipes=[('baseline',['log_variance'],'ols'),('reduced_full',reduced,'min')]
    for group,cols in groups.items():
        recipes.append(('baseline_plus_'+group,list(dict.fromkeys(['log_variance']+cols)),'min'))
        recipes.append(('full_minus_'+group,[c for c in reduced if c not in cols],'min'))
    for name,cols,kind in recipes:
        result,_,audit,fit=_evaluate(name,cols,kind,data)
        rows += result; folds += audit
        selections += [{'model':name,'feature':c} for c in fit['selected']]
    out=pd.DataFrame(rows);out.to_csv(HERE/'updated_feature_group_ablation.csv',index=False)
    pd.DataFrame(folds).to_csv(HERE/'phase2_ablation_fold_audit.csv',index=False)
    pd.DataFrame(selections).to_csv(HERE/'phase2_ablation_selected.csv',index=False)
    return out

def selection_stability(n_boot=100):
    data,d=read(); reduced,_,_=reduce_features(); full=d.feature_name.tolist()
    train=data[data.paper_split.eq('Train')].reset_index(drop=True); y=np.log10(train.cycle_life)
    rng=np.random.default_rng(SEED); rows=[]
    alpha_grid=np.logspace(-4,0,15)
    for pool,cols in [('full',full),('reduced',reduced)]:
        for repeat in range(n_boot):
            sampled=rng.integers(0,len(train),len(train))
            # GroupKFold keeps every copy of an original battery in the same inner fold.
            x=train.iloc[sampled][cols].reset_index(drop=True); yy=y.iloc[sampled].reset_index(drop=True)
            fit,info=_tune_lasso(x,yy,groups=sampled,alpha_grid=alpha_grid)
            for c,coef in zip(cols,fit[-1].coef_):
                rows.append({'pool':pool,'repeat':repeat,'feature':c,'physical_category':d.set_index('feature_name').loc[c,'physical_category'],
                             'selected':abs(coef)>1e-8,'standardized_coefficient':coef,'alpha':info['alpha'],
                             'unique_batteries':len(np.unique(sampled))})
    out=pd.DataFrame(rows);out.to_csv(HERE/'updated_feature_selection_stability.csv',index=False)
    group=out.groupby(['pool','repeat','physical_category']).selected.any().reset_index()
    group.groupby(['pool','physical_category']).selected.mean().rename('group_selection_frequency').reset_index().to_csv(HERE/'phase2_group_selection_frequency.csv',index=False)
    return out

def distribution_shift():
    data,d=read(); chosen=['log_variance','energy_efficiency_mean','delta_q_low_voltage_mean',
                           'delta_q_std','dc_internal_resistance_std','charge_duration_mean']
    train=data[data.paper_split.eq('Train')]; rows=[]
    for feature in chosen:
        mean=train[feature].mean(); sd=train[feature].std(); low=train[feature].min(); high=train[feature].max()
        for cohort,sub in data.groupby('paper_split'):
            x=sub[feature]
            rows.append({'feature':feature,'cohort':cohort,'n':len(x),'mean':x.mean(),'std':x.std(),
                         'min':x.min(),'max':x.max(),'training_min':low,'training_max':high,
                         'standardized_mean_difference':(x.mean()-mean)/sd if sd>0 else np.nan,
                         'below_training_range':int((x<low).sum()),'above_training_range':int((x>high).sum())})
    shift=pd.DataFrame(rows);shift.to_csv(HERE/'distribution_shift_report.csv',index=False)
    # Fit every unsupervised transform on original training data only.
    reduced,_,_=reduce_features(); imputer=SimpleImputer(strategy='median',keep_empty_features=True)
    scale=StandardScaler(); xt=scale.fit_transform(imputer.fit_transform(train[reduced]))
    pca=PCA(n_components=2,random_state=SEED).fit(xt)
    coords=pca.transform(scale.transform(imputer.transform(data[reduced])))
    pd.DataFrame({'cell_id':data.cell_id,'cohort':data.paper_split,'pc1':coords[:,0],'pc2':coords[:,1]}).to_csv(HERE/'phase2_pca_coordinates.csv',index=False)
    fig,ax=plt.subplots(figsize=(7,5))
    for cohort,sub in pd.DataFrame({'cohort':data.paper_split,'pc1':coords[:,0],'pc2':coords[:,1]}).groupby('cohort'):
        ax.scatter(sub.pc1,sub.pc2,label=cohort,alpha=.7)
    ax.set(xlabel=f'PC1 ({pca.explained_variance_ratio_[0]:.1%} training variance)',
           ylabel=f'PC2 ({pca.explained_variance_ratio_[1]:.1%})',title='Training-fitted PCA')
    ax.legend();fig.tight_layout();fig.savefig(FIG/'phase2_pca_shift.png',dpi=150);plt.close(fig)
    return shift

def random_split_comparison():
    data,d=read(); reduced,_,_=reduce_features()
    a,b=train_test_split(np.arange(len(data)),test_size=.2,random_state=42)
    y=np.log10(data.cycle_life); rows=[]
    for name,cols,kind in [('baseline',['log_variance'],'ols'),('reduced_lasso_1se',reduced,'1se')]:
        fit=_fit_workflow(data.iloc[a][cols],y.iloc[a],kind)
        pred=_predict(fit,data.iloc[b][cols])
        rows.append({'model':name,'cohort':'historical_random_80_20','n':len(b),**metrics(y.iloc[b],pred),
                     'alpha':fit['alpha'],'selected_features':len(fit['selected'])})
    out=pd.DataFrame(rows);out.to_csv(HERE/'phase2_random_split.csv',index=False)
    return out

def energy_audit():
    data,_=read(); rows=[]
    for row in data.itertuples(index=False):
        path=ROOT/'summary_csv'/f'{row.cell_id}_structure_summary.csv'
        s=pd.read_csv(path).set_index('cycle_index').loc[10:100]
        ratio=s.discharge_energy/s.charge_energy
        reported=s.energy_efficiency
        rows.append({'cell_id':row.cell_id,'cohort':row.paper_split,'derived_mean_energy_efficiency':ratio.mean(),
                     'feature_value':row.energy_efficiency_mean,'reported_summary_mean':reported.mean(),
                     'max_abs_cycle_difference_from_reported':(ratio-reported).abs().max(),
                     'ratio_min':ratio.min(),'ratio_max':ratio.max(),
                     'invalid_energy_pairs':int(((s.discharge_energy<=0)|(s.charge_energy<=0)).sum())})
    out=pd.DataFrame(rows);out.to_csv(HERE/'energy_efficiency_audit.csv',index=False)
    return out

def energy_outlier_diagnostics():
    """Retrospective examination of the previous voltage/energy group Lasso."""
    data,_=read(); old=pd.read_csv(PHASE_ROOT/'phase1'/'per_battery_predictions.csv')
    selected=pd.read_csv(PHASE_ROOT/'phase1'/'selected_features.csv')
    selected=selected[(selected.model=='voltage_energy') & selected.selected].feature.tolist()
    worst=old[(old.model=='voltage_energy') & (old.cohort=='Prim. Test')].sort_values('predicted_cycles',ascending=False).iloc[0]
    cell=data.set_index('cell_id').loc[worst.cell_id]; train=data[data.paper_split.eq('Train')]
    rows=[]
    for feature in selected:
        value=cell[feature]
        rows.append({'cell_id':worst.cell_id,'actual_cycles':worst.actual_cycles,
                     'predicted_log10':np.log10(worst.predicted_cycles),'predicted_cycles':worst.predicted_cycles,
                     'feature':feature,'feature_value':value,'training_min':train[feature].min(),
                     'training_max':train[feature].max(),
                     'outside_training_range':bool(value<train[feature].min() or value>train[feature].max())})
    out=pd.DataFrame(rows);out.to_csv(HERE/'energy_outlier_diagnostics.csv',index=False)
    raw=pd.read_csv(ROOT/'summary_csv'/f'{worst.cell_id}_structure_summary.csv')
    raw=raw[raw.cycle_index.between(10,100)].copy()
    raw['charge_energy_to_median']=raw.charge_energy/raw.charge_energy.median()
    raw['discharge_energy_to_median']=raw.discharge_energy/raw.discharge_energy.median()
    raw[['cycle_index','charge_energy','discharge_energy','energy_efficiency','charge_capacity',
         'discharge_capacity','paused','charge_energy_to_median','discharge_energy_to_median']].to_csv(
             HERE/'energy_outlier_raw_cycles.csv',index=False)
    return out

def plots():
    data,_=read(); pred=pd.read_csv(HERE/'phase2_predictions.csv'); stability=pd.read_csv(HERE/'updated_feature_selection_stability.csv')
    train=data[data.paper_split.eq('Train')]
    fig,axes=plt.subplots(1,3,figsize=(14,4))
    axes[0].scatter(train.log_variance,train.energy_efficiency_mean)
    axes[0].set(xlabel='log variance',ylabel='mean energy efficiency')
    axes[1].scatter(train.energy_efficiency_mean,np.log10(train.cycle_life))
    axes[1].set(xlabel='mean energy efficiency',ylabel='log10(cycle life)')
    for name in ['baseline','baseline_plus_energy']:
        p=pred[(pred.model==name)&(pred.cohort=='Train')]
        axes[2].scatter(p.predicted_log10,np.log10(p.actual_cycles)-p.predicted_log10,label=name,alpha=.7)
    axes[2].axhline(0,color='black',lw=1);axes[2].legend(fontsize=8)
    axes[2].set(xlabel='fitted log10 life',ylabel='log residual')
    fig.tight_layout();fig.savefig(FIG/'phase2_energy_incremental.png',dpi=150);plt.close(fig)
    paths=pd.read_csv(HERE/'lasso_coefficient_paths.csv'); top=paths[paths.alpha.eq(paths.alpha.min())].assign(magnitude=lambda q:q.standardized_coefficient.abs()).nlargest(12,'magnitude').feature
    fig,ax=plt.subplots(figsize=(8,5))
    for c in top:
        p=paths[paths.feature.eq(c)];ax.plot(p.alpha,p.standardized_coefficient,label=c)
    ax.set_xscale('log');ax.set(xlabel='Lasso alpha',ylabel='standardized coefficient');ax.legend(fontsize=6,ncol=2)
    fig.tight_layout();fig.savefig(FIG/'phase2_lasso_paths.png',dpi=150);plt.close(fig)
    alpha=pd.read_csv(HERE/'lasso_alpha_selection.csv');fig,ax=plt.subplots(figsize=(6,4))
    ax.errorbar(alpha.alpha,alpha.mean_mse,yerr=alpha.standard_error,fmt='o-');ax.set_xscale('log')
    comparison=pd.read_csv(HERE/'refined_model_comparison.csv')
    for model,color in [('reduced_lasso_min','tab:blue'),('reduced_lasso_1se','tab:orange')]:
        chosen=comparison[(comparison.model.eq(model))&(comparison.cohort.eq('Train'))].selected_alpha.iloc[0]
        ax.axvline(chosen,color=color,ls='--',label=model)
    ax.legend(fontsize=7)
    ax.set(xlabel='Lasso alpha',ylabel='inner-CV mean squared log error');fig.tight_layout();fig.savefig(FIG/'phase2_alpha_selection.png',dpi=150);plt.close(fig)
    chosen=comparison[(comparison.model.eq('reduced_lasso_min'))&(comparison.cohort.eq('Train'))].selected_alpha.iloc[0]
    coefficients=paths[np.isclose(paths.alpha,chosen)].set_index('feature').standardized_coefficient
    coefficients=coefficients[coefficients.abs()>1e-8].sort_values()
    fig,ax=plt.subplots(figsize=(8,max(3,len(coefficients)*.35)))
    coefficients.plot.barh(ax=ax);ax.set_xlabel('Standardized Lasso coefficient')
    fig.tight_layout();fig.savefig(FIG/'phase2_standardized_coefficients.png',dpi=150);plt.close(fig)
    freq=stability.groupby(['pool','feature']).selected.mean().unstack(0).fillna(0)
    top=freq.max(axis=1).nlargest(20).index;fig,ax=plt.subplots(figsize=(10,5));freq.loc[top].plot.bar(ax=ax)
    ax.set(ylabel='selection frequency');fig.tight_layout();fig.savefig(FIG/'phase2_selection_stability.png',dpi=150);plt.close(fig)
    fig,axes=plt.subplots(2,3,figsize=(12,7))
    for ax,feature in zip(axes.flat,['log_variance','energy_efficiency_mean','delta_q_low_voltage_mean','delta_q_std','dc_internal_resistance_std','charge_duration_mean']):
        for group,sub in data.groupby('paper_split'):
            ax.hist(sub[feature],bins=12,alpha=.45,label=group)
        ax.set_title(feature,fontsize=9)
    axes[0,0].legend(fontsize=7);fig.tight_layout();fig.savefig(FIG/'phase2_feature_distributions.png',dpi=150);plt.close(fig)
    p=pred[pred.model.isin(['baseline','reduced_lasso_1se'])]
    fig,ax=plt.subplots(figsize=(8,4))
    for (model,cohort),sub in p.groupby(['model','cohort']):
        ax.scatter([f'{model}\n{cohort}']*len(sub),sub.error_cycles,alpha=.4,s=12)
    ax.tick_params(axis='x',labelrotation=40);ax.set_ylabel('Prediction error (cycles)');fig.tight_layout();fig.savefig(FIG/'phase2_error_by_group.png',dpi=150);plt.close(fig)
