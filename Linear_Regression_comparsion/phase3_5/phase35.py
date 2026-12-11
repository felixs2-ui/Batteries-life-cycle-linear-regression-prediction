"""Phase 3.5: ridge/lasso alpha, collinearity and coefficient stability."""
from itertools import combinations
from pathlib import Path
import sys
import ast
import re
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression, Ridge, Lasso, lasso_path
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import KFold, GroupKFold
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
PHASE_ROOT = Path(__file__).resolve().parent.parent
for phase in ('phase1','phase2','phase3'):
    sys.path.insert(0, str(PHASE_ROOT / phase))
from analysis import metrics
from phase2 import read
HERE = Path(__file__).resolve().parent
FIG = HERE / 'figures'
FIG.mkdir(exist_ok=True)

SEED=42
OUTER=KFold(5,shuffle=True,random_state=SEED)
RIDGE_GRID=np.logspace(-4,5,100)
LASSO_GRID=np.logspace(-4,0,100)

def cohorts_and_pools():
    data,dictionary=read()
    efficiency=pd.read_csv(PHASE_ROOT/'phase3'/'energy_efficiency_decomposition.csv')[['cell_id','voltage_efficiency_mean']]
    data=data.merge(efficiency,on='cell_id',validate='one_to_one')
    full=dictionary.feature_name.tolist()
    reduced=pd.read_csv(PHASE_ROOT/'phase2'/'reduced_feature_dictionary.csv').query('retained_in_reduced_pool').feature_name.tolist()
    small=['log_variance','energy_efficiency_mean','voltage_efficiency_mean','discharge_capacity_10',
           'dc_internal_resistance_100','temperature_average_mean','charge_duration_mean']
    pools={'full_92':full,'reduced_69':reduced,'two_predictor':['log_variance','energy_efficiency_mean'],
           'small_physical_7':small}
    assert len(full)==92 and len(reduced)==69 and data.cell_id.is_unique
    return data,pools

def previous_alpha_audit():
    from phase3 import _model_spec
    folds=pd.read_csv(PHASE_ROOT/'phase3'/'phase3_regularization_fold_audit.csv')
    final=pd.read_csv(PHASE_ROOT/'phase3'/'robust_model_comparison.csv').query("cohort == 'Train'")
    rows=[]
    for name,kind in [('energy_mean_ridge','ridge'),('full_ridge','ridge'),('reduced_ridge','ridge'),
                      ('full_lasso','lasso'),('reduced_lasso','lasso')]:
        _,grid=_model_spec(kind); values=list(grid.values())[0]; lo=float(np.min(values));hi=float(np.max(values))
        for fold in range(5):
            text=folds[(folds.model==name)&(folds.fold==fold)].best_parameters.iloc[0]
            match=re.search(r"(?:ridge|lasso)__alpha': (?:np\.float64\()?([0-9eE.+-]+)",text)
            if not match:raise ValueError(f'Cannot parse historical alpha {name} fold {fold}: {text}')
            alpha=float(match.group(1))
            rows.append({'model':name,'scope':'outer_fold','fold':fold,'alpha':alpha,'grid_min':lo,'grid_max':hi,
                         'grid_n':len(values),'on_boundary':np.isclose(alpha,lo) or np.isclose(alpha,hi)})
        text=final.loc[final.model.eq(name),'final_parameters'].iloc[0]
        match=re.search(r"(?:ridge|lasso)__alpha': (?:np\.float64\()?([0-9eE.+-]+)",text)
        alpha=float(match.group(1))
        rows.append({'model':name,'scope':'all_40_training','fold':np.nan,'alpha':alpha,'grid_min':lo,
                     'grid_max':hi,'grid_n':len(values),'on_boundary':np.isclose(alpha,lo) or np.isclose(alpha,hi)})
    out=pd.DataFrame(rows);out.to_csv(HERE/'phase35_previous_alpha_audit.csv',index=False)
    return out

def _scale(x):
    imp=SimpleImputer(strategy='median',keep_empty_features=True).fit(x)
    scaler=StandardScaler().fit(imp.transform(x))
    return imp,scaler,scaler.transform(imp.transform(x))

def multicollinearity():
    data,pools=cohorts_and_pools(); train=data[data.paper_split.eq('Train')]
    diagnostics=[];spectra=[];pairs=[];vifs=[]
    for pool,cols in pools.items():
        x=train[cols];_,_,z=_scale(x)
        singular=np.linalg.svd(z,compute_uv=False)
        eigen=np.linalg.eigvalsh(z.T@z)
        rank=np.linalg.matrix_rank(z);p=len(cols);n=len(x)
        nonzero=singular[singular>singular.max()*1e-12]
        condition=float(nonzero.max()/nonzero.min()) if rank==p else np.inf
        diagnostics.append({'pool':pool,'n_train':n,'n_predictors':p,'centered_rank':rank,
                            'full_column_rank':rank==p,'condition_number':condition,
                            'largest_singular':singular.max(),'smallest_nonzero_singular':nonzero.min(),
                            'smallest_xtx_eigenvalue':eigen.min(),'largest_xtx_eigenvalue':eigen.max(),
                            'vif_valid':p<n-1 and rank==p})
        spectra += [{'pool':pool,'index':i+1,'singular_value':v,'eigenvalue_xtx':v*v} for i,v in enumerate(singular)]
        corr=x.corr()
        corr.to_csv(HERE/f'phase35_correlation_{pool}.csv')
        for i,a in enumerate(cols):
            for b in cols[i+1:]:
                r=corr.loc[a,b]
                if np.isfinite(r) and abs(r)>.98:pairs.append({'pool':pool,'feature_a':a,'feature_b':b,'train_pearson_r':r})
        if p<n-1 and rank==p:
            for j,col in enumerate(cols):
                others=np.delete(z,j,axis=1)
                r2=LinearRegression().fit(others,z[:,j]).score(others,z[:,j])
                vifs.append({'pool':pool,'feature':col,'vif':1/(1-r2) if r2<1 else np.inf})
    result=pd.DataFrame(diagnostics);result.to_csv(HERE/'multicollinearity_diagnostics.csv',index=False)
    pd.DataFrame(spectra).to_csv(HERE/'phase35_singular_values.csv',index=False)
    pd.DataFrame(pairs).to_csv(HERE/'phase35_high_correlation_pairs.csv',index=False)
    pd.DataFrame(vifs).to_csv(HERE/'phase35_valid_vifs.csv',index=False)
    return result,pd.DataFrame(vifs)

def _fit_scaled(x,y,method,alpha):
    model=Ridge(alpha=alpha) if method=='ridge' else Lasso(alpha=alpha,max_iter=20000,tol=1e-4)
    return model.fit(x,y)

def _fold_data(x,y,cv):
    folds=[]
    for a,b in cv:
        imp,scale,z=_scale(x.iloc[a])
        validation=scale.transform(imp.transform(x.iloc[b]))
        folds.append((z,np.asarray(y)[a],validation,np.asarray(y)[b],a,b))
    return folds

def _search(x,y,method,grid,cv,groups=None,detail=False):
    """Inner validation; imputation/scaling trained separately in every fold."""
    splits=list(cv.split(x,y,groups))
    folds=_fold_data(x,y,splits)
    imp,scale,z=_scale(x);y=np.asarray(y)
    eigen=np.linalg.eigvalsh(z.T@z) if method=='ridge' and detail else None
    rows=[];paths=[];best_score=np.inf;best_alpha=None
    if method=='lasso':
        predictions=np.empty((len(x),len(grid)))
        validity=np.ones(len(grid),dtype=bool)
        for z_train,y_train,z_val,_,_,b in folds:
            centered=y_train-y_train.mean()
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',ConvergenceWarning)
                _,coef,gaps=lasso_path(z_train,centered,alphas=grid[::-1],max_iter=20000,tol=1e-4)
            predictions[b,:]=z_val@coef[:,::-1]+y_train.mean()
            validity &= gaps[::-1] <= 1e-4*np.mean(centered**2)+1e-10
        full_coef=full_gaps=None
        if detail:
            centered=y-y.mean()
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',ConvergenceWarning)
                _,full_coef,full_gaps=lasso_path(z,centered,alphas=grid[::-1],max_iter=20000,tol=1e-4)
            full_coef=full_coef[:,::-1];full_gaps=full_gaps[::-1]
        for j,alpha in enumerate(grid):
            rmse=float(np.sqrt(mean_squared_error(y,predictions[:,j])))
            if validity[j] and rmse<best_score:best_score=rmse;best_alpha=float(alpha)
            if detail:
                coef=full_coef[:,j];train_pred=z@coef+y.mean()
                rows.append({'alpha':float(alpha),'train_rmse_log':np.sqrt(mean_squared_error(y,train_pred)),
                             'inner_cv_rmse_log':rmse,'inner_cv_r2_log':r2_score(y,predictions[:,j]),
                             'coefficient_l1_norm':np.linalg.norm(coef,1),'coefficient_l2_norm':np.linalg.norm(coef,2),
                             'n_nonzero':int(np.count_nonzero(np.abs(coef)>1e-8)),
                             'regularized_condition_number':np.nan,'ridge_effective_df':np.nan,
                             'numerically_converged_in_inner_folds':bool(validity[j]),
                             'full_train_dual_gap':float(full_gaps[j])})
                paths += [{'alpha':float(alpha),'feature':c,'standardized_coefficient':v}
                          for c,v in zip(x.columns,coef)]
        if best_alpha is None:raise RuntimeError('No converged Lasso alpha on grid')
        return best_alpha,best_score,rows,paths
    for alpha in grid:
        prediction=np.empty(len(x))
        for z_train,y_train,z_val,_,_,b in folds:
            fit=_fit_scaled(z_train,y_train,method,float(alpha))
            prediction[b]=fit.predict(z_val)
        rmse=float(np.sqrt(mean_squared_error(y,prediction)))
        if rmse<best_score:
            best_score=rmse;best_alpha=float(alpha)
        if detail:
            fit=_fit_scaled(z,y,method,float(alpha));coef=fit.coef_
            train_rmse=float(np.sqrt(mean_squared_error(y,fit.predict(z))))
            row={'alpha':float(alpha),'train_rmse_log':train_rmse,'inner_cv_rmse_log':rmse,
                 'inner_cv_r2_log':r2_score(y,prediction),'coefficient_l1_norm':np.linalg.norm(coef,1),
                 'coefficient_l2_norm':np.linalg.norm(coef,2),'n_nonzero':int(np.count_nonzero(np.abs(coef)>1e-8)),
                 'numerically_converged_in_inner_folds':True,'full_train_dual_gap':np.nan}
            if method=='ridge':
                row['regularized_condition_number']=float((eigen.max()+alpha)/(max(0.,eigen.min())+alpha))
                row['ridge_effective_df']=float(np.sum(eigen[eigen>1e-10]/(eigen[eigen>1e-10]+alpha)))
            else:
                row['regularized_condition_number']=np.nan;row['ridge_effective_df']=np.nan
            rows.append(row)
            paths += [{'alpha':float(alpha),'feature':c,'standardized_coefficient':v}
                      for c,v in zip(x.columns,coef)]
    return best_alpha,best_score,rows,paths

def _adaptive(x,y,method,cv,groups=None,detail=False,grid=None):
    grid=(RIDGE_GRID if method=='ridge' else LASSO_GRID) if grid is None else grid
    expanded=0
    while True:
        alpha,score,rows,paths=_search(x,y,method,grid,cv,groups,detail)
        boundary=np.isclose(alpha,grid[0]) or np.isclose(alpha,grid[-1])
        if not boundary or expanded>=2:break
        if np.isclose(alpha,grid[0]):grid=np.logspace(np.log10(grid[0])-2,np.log10(grid[-1]),len(grid))
        else:grid=np.logspace(np.log10(grid[0]),np.log10(grid[-1])+2,len(grid))
        expanded+=1
    return alpha,score,grid,expanded,boundary,rows,paths

def lambda_experiment():
    data,pools=cohorts_and_pools();train=data[data.paper_split.eq('Train')].reset_index(drop=True)
    y=np.log10(train.cycle_life).to_numpy();results=[];optimal=[];paths=[];comparison=[]
    for pool,cols in pools.items():
        x=train[cols]
        for method in ['ridge','lasso']:
            inner=KFold(3,shuffle=True,random_state=SEED)
            final_alpha,final_score,grid,expanded,boundary,rows,coefpaths=_adaptive(x,y,method,inner,detail=True)
            results += [{'pool':pool,'method':method,**row} for row in rows]
            paths += [{'pool':pool,'method':method,**row} for row in coefpaths]
            optimal.append({'pool':pool,'method':method,'scope':'all_40_training','outer_fold':np.nan,
                            'selected_alpha':final_alpha,'inner_cv_rmse_log':final_score,
                            'grid_min':float(grid[0]),'grid_max':float(grid[-1]),'grid_n':len(grid),
                            'range_expansions':expanded,'selected_on_boundary':boundary})
            oof=np.empty(len(train))
            for fold,(a,b) in enumerate(OUTER.split(train)):
                inner=KFold(3,shuffle=True,random_state=SEED)
                alpha,score,fold_grid,exp,edge,_,_=_adaptive(x.iloc[a],y[a],method,inner,detail=False)
                imp,scale,z=_scale(x.iloc[a]);fit=_fit_scaled(z,y[a],method,alpha)
                oof[b]=fit.predict(scale.transform(imp.transform(x.iloc[b])))
                optimal.append({'pool':pool,'method':method,'scope':'outer_fold','outer_fold':fold,
                                'selected_alpha':alpha,'inner_cv_rmse_log':score,
                                'grid_min':float(fold_grid[0]),'grid_max':float(fold_grid[-1]),
                                'grid_n':len(fold_grid),'range_expansions':exp,'selected_on_boundary':edge})
            imp,scale,z=_scale(x);fit=_fit_scaled(z,y,method,final_alpha)
            for cohort,subset in data.groupby('paper_split',sort=False):
                target=np.log10(subset.cycle_life);pred=fit.predict(scale.transform(imp.transform(subset[cols])))
                comparison.append({'model':f'{pool}_{method}','cohort':cohort,'n':len(subset),
                                   'selected_alpha':final_alpha,'train_rmse_log':np.sqrt(mean_squared_error(y,fit.predict(z))),
                                   'outer_cv_rmse_log':np.sqrt(mean_squared_error(y,oof)),
                                   'outer_cv_mae_log':mean_absolute_error(y,oof),'outer_cv_r2_log':r2_score(y,oof),
                                   **metrics(target,pred),'n_predictors':len(cols)})
    # Valid reference OLS models. No unrestricted OLS on wide, rank-deficient pools.
    for name,cols in [('baseline_ols',['log_variance']),('two_predictor_ols',pools['two_predictor']),
                      ('small_physical_ols',pools['small_physical_7'])]:
        x=train[cols];oof=np.empty(len(train))
        for a,b in OUTER.split(train):
            imp,scale,z=_scale(x.iloc[a]);fit=LinearRegression().fit(z,y[a])
            oof[b]=fit.predict(scale.transform(imp.transform(x.iloc[b])))
        imp,scale,z=_scale(x);fit=LinearRegression().fit(z,y)
        for cohort,subset in data.groupby('paper_split',sort=False):
            target=np.log10(subset.cycle_life);pred=fit.predict(scale.transform(imp.transform(subset[cols])))
            comparison.append({'model':name,'cohort':cohort,'n':len(subset),'selected_alpha':np.nan,
                               'train_rmse_log':np.sqrt(mean_squared_error(y,fit.predict(z))),
                               'outer_cv_rmse_log':np.sqrt(mean_squared_error(y,oof)),
                               'outer_cv_mae_log':mean_absolute_error(y,oof),'outer_cv_r2_log':r2_score(y,oof),
                               **metrics(target,pred),'n_predictors':len(cols)})
    # Existing Elastic Net numbers are labelled references, not rerun with the 100-point grids.
    old=pd.read_csv(PHASE_ROOT/'phase3'/'robust_model_comparison.csv')
    for name in ['full_elastic_net','reduced_elastic_net']:
        for row in old[old.model.eq(name)].itertuples(index=False):
            comparison.append({'model':name+'_phase3_reference','cohort':row.cohort,'n':row.n,'selected_alpha':np.nan,
                               'train_rmse_log':np.nan,'outer_cv_rmse_log':row.outer_cv_rmse_log,
                               'outer_cv_mae_log':row.outer_cv_mae_log,'outer_cv_r2_log':row.outer_cv_r2_log,
                               'r2_log':row.r2_log,'r2_cycles':row.r2_cycles,'rmse_cycles':row.rmse_cycles,
                               'mae_cycles':row.mae_cycles,'mape_percent':row.mape_percent,'n_predictors':row.n_features})
    pd.DataFrame(results).to_csv(HERE/'lambda_search_results.csv',index=False)
    pd.DataFrame(optimal).to_csv(HERE/'optimal_lambda_by_fold.csv',index=False)
    pd.DataFrame(paths).to_csv(HERE/'regularization_coefficient_paths.csv',index=False)
    out=pd.DataFrame(comparison);out.to_csv(HERE/'regularization_model_comparison.csv',index=False)
    return pd.DataFrame(results),pd.DataFrame(optimal),out

def stability_experiment(n_boot=30):
    data,pools=cohorts_and_pools();train=data[data.paper_split.eq('Train')].reset_index(drop=True)
    y=np.log10(train.cycle_life).to_numpy();rng=np.random.default_rng(SEED)
    samples=[rng.integers(0,len(train),len(train)) for _ in range(n_boot)]
    workflows=[(pool,method) for pool in pools for method in ['ridge','lasso']]
    workflows += [('two_predictor','ols'),('small_physical_7','ols')]
    coefficient_rows=[];prediction_rows=[];summary=[]
    for pool,method in workflows:
        cols=pools[pool];x=train[cols]
        reference_scale=StandardScaler().fit(SimpleImputer(strategy='median').fit_transform(x)).scale_
        vectors=[];pred_vectors=[];alphas=[];unique_counts=[]
        for repeat in range(n_boot):
            sampled=samples[repeat]
            unique_counts.append(len(np.unique(sampled)))
            sampled_x=x.iloc[sampled].reset_index(drop=True);sampled_y=y[sampled]
            if method=='ols':alpha=np.nan
            else:
                grid=np.logspace(-4,5,25) if method=='ridge' else np.logspace(-4,0,25)
                alpha,_,_,_,_,_,_=_adaptive(sampled_x,sampled_y,method,GroupKFold(3),
                                            groups=sampled,detail=False,grid=grid)
            imp,scale,z=_scale(sampled_x)
            model=LinearRegression().fit(z,sampled_y) if method=='ols' else _fit_scaled(z,sampled_y,method,alpha)
            # Convert each fit to the same reference SD: beta_original * SD_full_training.
            reference_coefficients=model.coef_/scale.scale_*reference_scale
            vectors.append(reference_coefficients);alphas.append(alpha)
            predictions=model.predict(scale.transform(imp.transform(x)))
            pred_vectors.append(predictions)
            coefficient_rows += [{'model':f'{pool}_{method}','repeat':repeat,'feature':c,
                                  'reference_standardized_coefficient':v,'alpha':alpha,
                                  'unique_batteries':len(np.unique(sampled))}
                                 for c,v in zip(cols,reference_coefficients)]
            prediction_rows += [{'model':f'{pool}_{method}','repeat':repeat,'cell_id':cid,'predicted_log10':p}
                                for cid,p in zip(train.cell_id,predictions)]
        matrix=np.asarray(vectors);pred_matrix=np.asarray(pred_vectors)
        cosines=[];jaccards=[]
        for i,j in combinations(range(n_boot),2):
            a,b=matrix[i],matrix[j];den=np.linalg.norm(a)*np.linalg.norm(b)
            if den>0:cosines.append(float(np.dot(a,b)/den))
            aa=set(np.flatnonzero(np.abs(a)>1e-8)[np.argsort(np.abs(a[np.abs(a)>1e-8]))[-5:]])
            bb=set(np.flatnonzero(np.abs(b)>1e-8)[np.argsort(np.abs(b[np.abs(b)>1e-8]))[-5:]])
            if aa|bb:jaccards.append(len(aa&bb)/len(aa|bb))
        model_metrics={'model':f'{pool}_{method}','n_resamples':n_boot,
                       'mean_pairwise_coefficient_cosine':np.mean(cosines) if cosines else np.nan,
                       'mean_top5_jaccard':np.mean(jaccards) if jaccards else np.nan,
                       'mean_prediction_sd_log10':np.std(pred_matrix,axis=0,ddof=1).mean(),
                       'median_selected_alpha':np.nanmedian(alphas) if method!='ols' else np.nan,
                       'mean_unique_batteries':np.mean(unique_counts)}
        for j,c in enumerate(cols):
            values=matrix[:,j];nonzero=values[np.abs(values)>1e-8]
            sign=max(np.mean(nonzero>0),np.mean(nonzero<0)) if len(nonzero) else np.nan
            summary.append({**model_metrics,'feature':c,'coefficient_mean':values.mean(),
                            'coefficient_sd':values.std(ddof=1),'selection_frequency':len(nonzero)/n_boot,
                            'sign_consistency_given_nonzero':sign})
    pd.DataFrame(coefficient_rows).to_csv(HERE/'phase35_bootstrap_coefficients.csv',index=False)
    pd.DataFrame(prediction_rows).to_csv(HERE/'phase35_bootstrap_predictions.csv',index=False)
    out=pd.DataFrame(summary);out.to_csv(HERE/'regularization_stability_comparison.csv',index=False)
    return out

def attach_stability():
    comparison=pd.read_csv(HERE/'regularization_model_comparison.csv')
    stability=pd.read_csv(HERE/'regularization_stability_comparison.csv')
    summary=stability.groupby('model',as_index=False).first()[['model','mean_pairwise_coefficient_cosine',
                                                              'mean_top5_jaccard','mean_prediction_sd_log10']]
    comparison=comparison.merge(summary,on='model',how='left',validate='many_to_one')
    comparison['stability_basis']=np.where(comparison.mean_pairwise_coefficient_cosine.notna(),
                                           '30 paired training-cell bootstraps','not estimated in Phase 3.5')
    comparison.to_csv(HERE/'regularization_model_comparison.csv',index=False)
    return comparison

def figures():
    search=pd.read_csv(HERE/'lambda_search_results.csv')
    optimal=pd.read_csv(HERE/'optimal_lambda_by_fold.csv')
    paths=pd.read_csv(HERE/'regularization_coefficient_paths.csv')
    diagnostics=pd.read_csv(HERE/'multicollinearity_diagnostics.csv')
    spectra=pd.read_csv(HERE/'phase35_singular_values.csv')
    important=['log_variance','energy_efficiency_mean','voltage_efficiency_mean','discharge_capacity_10',
               'dc_internal_resistance_100','temperature_average_mean','charge_duration_mean']
    for method in ['ridge','lasso']:
        fig,axes=plt.subplots(1,2,figsize=(14,5))
        full=paths[(paths.method==method)&(paths.pool=='full_92')]
        for _,part in full.groupby('feature'):
            axes[0].plot(part.alpha,part.standardized_coefficient,color='gray',alpha=.14,lw=.7)
        for feature in ['log_variance','energy_efficiency_mean','discharge_capacity_10',
                        'dc_internal_resistance_100','temperature_average_mean']:
            part=full[full.feature==feature]
            axes[0].plot(part.alpha,part.standardized_coefficient,label=feature,lw=2)
        small=paths[(paths.method==method)&(paths.pool=='small_physical_7')]
        for feature in important:
            part=small[small.feature==feature]
            axes[1].plot(part.alpha,part.standardized_coefficient,label=feature,lw=1.5)
        for ax,pool in zip(axes,['full_92','small_physical_7']):
            chosen=optimal[(optimal.method==method)&(optimal.pool==pool)&(optimal.scope=='all_40_training')].selected_alpha.iloc[0]
            ax.axvline(chosen,color='black',ls='--',lw=1,label='final alpha')
            ax.set_xscale('log');ax.set(xlabel=f'{method.title()} alpha (log scale)',ylabel='Standardized coefficient',title=pool)
            ax.legend(fontsize=7,ncol=2)
        fig.tight_layout();fig.savefig(FIG/f'phase35_{method}_coefficient_paths.png',dpi=150);plt.close(fig)
    for metric,filename,ylabel in [
        ('train_rmse_log','phase35_training_error.png','Training RMSE (log10 cycles)'),
        ('inner_cv_rmse_log','phase35_cv_error.png','Inner CV RMSE (log10 cycles)'),
        ('coefficient_l2_norm','phase35_coefficient_l2_norm.png','Coefficient L2 norm')]:
        fig,axes=plt.subplots(1,2,figsize=(12,4))
        for ax,method in zip(axes,['ridge','lasso']):
            for pool,part in search[search.method==method].groupby('pool'):
                ax.plot(part.alpha,part[metric],label=pool)
                chosen=optimal[(optimal.method==method)&(optimal.pool==pool)&(optimal.scope=='all_40_training')].selected_alpha.iloc[0]
                point=part.iloc[np.argmin(np.abs(np.log(part.alpha)-np.log(chosen)))]
                ax.plot(chosen,point[metric],'o',ms=4)
            ax.set_xscale('log');ax.set(xlabel=f'{method.title()} alpha (log scale)',ylabel=ylabel,title=method.title());ax.legend(fontsize=7)
        fig.tight_layout();fig.savefig(FIG/filename,dpi=150);plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4))
    for pool,part in search[search.method=='lasso'].groupby('pool'):
        ax.plot(part.alpha,part.n_nonzero,label=pool)
        chosen=optimal[(optimal.method=='lasso')&(optimal.pool==pool)&(optimal.scope=='all_40_training')].selected_alpha.iloc[0]
        point=part.iloc[np.argmin(np.abs(np.log(part.alpha)-np.log(chosen)))]
        ax.plot(chosen,point.n_nonzero,'o',ms=4)
    ax.set_xscale('log');ax.set(xlabel='Lasso alpha (log scale)',ylabel='Nonzero coefficients');ax.legend(fontsize=7)
    fig.tight_layout();fig.savefig(FIG/'phase35_lasso_nonzero.png',dpi=150);plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4))
    for pool,part in search[search.method=='ridge'].groupby('pool'):
        ax.plot(part.alpha,part.regularized_condition_number,label=pool)
        chosen=optimal[(optimal.method=='ridge')&(optimal.pool==pool)&(optimal.scope=='all_40_training')].selected_alpha.iloc[0]
        point=part.iloc[np.argmin(np.abs(np.log(part.alpha)-np.log(chosen)))]
        ax.plot(chosen,point.regularized_condition_number,'o',ms=4)
    ax.set_xscale('log');ax.set_yscale('log');ax.set(xlabel='Ridge alpha (log scale)',ylabel='Condition number of XᵀX + alpha I')
    ax.legend(fontsize=7);fig.tight_layout();fig.savefig(FIG/'phase35_regularized_condition.png',dpi=150);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(12,4))
    for ax,method in zip(axes,['ridge','lasso']):
        subset=optimal[(optimal.method==method)&(optimal.scope=='outer_fold')]
        for i,(pool,part) in enumerate(subset.groupby('pool')):
            ax.scatter([i]*len(part),part.selected_alpha,label=pool)
        ax.set_yscale('log');ax.set_xticks(range(subset.pool.nunique()),sorted(subset.pool.unique()),rotation=25)
        ax.set(ylabel=f'{method.title()} selected alpha (log scale)',title=f'{method.title()} outer-fold choices')
    fig.tight_layout();fig.savefig(FIG/'phase35_alpha_fold_variability.png',dpi=150);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(12,4))
    for ax,pool in zip(axes,['full_92','reduced_69']):
        corr=pd.read_csv(HERE/f'phase35_correlation_{pool}.csv',index_col=0)
        im=ax.imshow(corr.to_numpy(),vmin=-1,vmax=1,cmap='coolwarm');ax.set(title=f'{pool}: training predictor correlations',xlabel='Predictor index',ylabel='Predictor index')
    fig.colorbar(im,ax=axes.ravel().tolist(),shrink=.8)
    fig.savefig(FIG/'phase35_correlation_matrices.png',dpi=150,bbox_inches='tight');plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4))
    for pool,part in spectra.groupby('pool'):
        ax.semilogy(part['index'],np.maximum(part.singular_value,1e-15),label=pool)
    ax.set(xlabel='Singular-value index',ylabel='Singular value of standardized X (log scale)');ax.legend(fontsize=7)
    fig.tight_layout();fig.savefig(FIG/'phase35_singular_spectra.png',dpi=150);plt.close(fig)
