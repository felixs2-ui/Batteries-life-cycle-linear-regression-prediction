"""Phase 3: interpretable efficiency, curve regions, robust QC and linear models."""
from pathlib import Path
import sys
from itertools import combinations
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import pearsonr, spearmanr, trim_mean, median_abs_deviation, theilslopes
from sklearn.linear_model import LinearRegression, HuberRegressor, Ridge, Lasso, ElasticNet
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import KFold, GridSearchCV
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
PHASE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PHASE_ROOT / 'phase1'))
sys.path.insert(0, str(PHASE_ROOT / 'phase2'))
from analysis import metrics
from phase2 import read
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FIG = HERE / 'figures'
FIG.mkdir(exist_ok=True)

SEED=42
CV=KFold(5,shuffle=True,random_state=SEED)
META=['cell_id','barcode','paper_split','cycle_life']

def _summary(cell_id):
    return pd.read_csv(ROOT/'summary_csv'/f'{cell_id}_structure_summary.csv').set_index('cycle_index').loc[10:100].copy()

def decompose_efficiency():
    """Cycle-wise identity; mean of products is not product of means."""
    data,_=read(); cell_rows=[]; cycle_rows=[]
    for row in data.itertuples(index=False):
        s=_summary(row.cell_id)
        qc=s.charge_capacity; qd=s.discharge_capacity
        ec=s.charge_energy; ed=s.discharge_energy
        ce=(qd/qc).where((qc>0)&(qd>0))
        vc=(ec/qc).where((qc>0)&(ec>0))
        vd=(ed/qd).where((qd>0)&(ed>0))
        ve=vd/vc
        ee=(ed/ec).where((ed>0)&(ec>0))
        frame=pd.DataFrame({'cell_id':row.cell_id,'cycle_index':s.index,'coulombic_efficiency':ce,
                            'average_charge_voltage':vc,'average_discharge_voltage':vd,
                            'voltage_efficiency':ve,'energy_efficiency':ee,
                            'identity_error':ee-ce*ve})
        cycle_rows.append(frame)
        rec={'cell_id':row.cell_id,'paper_split':row.paper_split,'cycle_life':row.cycle_life}
        for name,x in [('coulombic',ce),('voltage',ve),('energy',ee)]:
            x=x.replace([np.inf,-np.inf],np.nan).dropna()
            rec[f'{name}_efficiency_mean']=x.mean()
            rec[f'{name}_efficiency_median']=x.median()
            rec[f'{name}_efficiency_trimmed_mean']=trim_mean(x,.1) if len(x)>10 else np.nan
            rec[f'{name}_efficiency_mad']=median_abs_deviation(x,scale='normal') if len(x)>2 else np.nan
            rec[f'{name}_efficiency_delta']=x.get(100,np.nan)-x.get(10,np.nan)
            rec[f'{name}_efficiency_robust_slope']=theilslopes(x.to_numpy(),x.index.to_numpy())[0] if len(x)>=10 else np.nan
        rec['mean_of_cycle_products']=(ce*ve).mean()
        rec['product_of_component_means']=ce.mean()*ve.mean()
        rec['mean_charge_voltage']=vc.mean();rec['mean_discharge_voltage']=vd.mean()
        cell_rows.append(rec)
    cells=pd.DataFrame(cell_rows);cycles=pd.concat(cycle_rows,ignore_index=True)
    cells.to_csv(HERE/'energy_efficiency_decomposition.csv',index=False)
    cycles.to_csv(HERE/'phase3_cycle_efficiency.csv',index=False)
    assert np.nanmax(np.abs(cycles.identity_error))<1e-10
    assert np.allclose(cells.energy_efficiency_mean,data.set_index('cell_id').loc[cells.cell_id,'energy_efficiency_mean'])
    return cells,cycles

def _ols_cv(data,columns):
    train=data[data.paper_split.eq('Train')].reset_index(drop=True)
    x=train[columns];y=np.log10(train.cycle_life);oof=np.empty(len(train))
    for a,b in CV.split(train):
        p=make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),LinearRegression()).fit(x.iloc[a],y.iloc[a])
        oof[b]=p.predict(x.iloc[b])
    model=make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),LinearRegression()).fit(x,y)
    return model,oof

def incremental_value():
    data,_=read(); cells,_=decompose_efficiency()
    extra=['cell_id']+[c for c in cells if c not in data.columns and c not in ('paper_split','cycle_life')]
    data=data.merge(cells[extra],on='cell_id',validate='one_to_one')
    models={
        'log_variance':['log_variance'],
        'energy_mean':['energy_efficiency_mean'],
        'logvar_plus_energy':['log_variance','energy_efficiency_mean'],
        'logvar_plus_coulombic':['log_variance','coulombic_efficiency_mean'],
        'logvar_plus_voltage':['log_variance','voltage_efficiency_mean'],
        'logvar_plus_both_components':['log_variance','coulombic_efficiency_mean','voltage_efficiency_mean'],
        'logvar_plus_energy_median':['log_variance','energy_efficiency_median'],
        'logvar_plus_energy_trimmed':['log_variance','energy_efficiency_trimmed_mean'],
    }
    rows=[];pred_rows=[];oof_map={};fitted={}
    train=data[data.paper_split.eq('Train')]; ytrain=np.log10(train.cycle_life)
    for name,columns in models.items():
        model,oof=_ols_cv(data,columns);oof_map[name]=oof;fitted[name]=model
        for group,sub in data.groupby('paper_split',sort=False):
            y=np.log10(sub.cycle_life); pred=model.predict(sub[columns]); p=len(columns)
            r={'model':name,'cohort':group,'n':len(sub),'oof_rmse_log':np.sqrt(mean_squared_error(ytrain,oof)),
               'oof_mae_log':mean_absolute_error(ytrain,oof),'oof_r2_log':r2_score(ytrain,oof),**metrics(y,pred)}
            if group=='Train':
                r['training_adjusted_r2']=1-(1-r['r2_log'])*(len(sub)-1)/(len(sub)-p-1)
            rows.append(r)
            for cid,actual,pr in zip(sub.cell_id,sub.cycle_life,pred):
                pred_rows.append({'model':name,'cohort':group,'cell_id':cid,'actual_cycles':actual,
                                  'predicted_log10':pr,'predicted_cycles':10**pr,'error_cycles':10**pr-actual})
    out=pd.DataFrame(rows);out.to_csv(HERE/'incremental_predictive_value.csv',index=False)
    pd.DataFrame(pred_rows).to_csv(HERE/'phase3_incremental_predictions.csv',index=False)
    return data,out,oof_map,fitted

def partial_and_bootstrap(n_boot=2000):
    data,comparison,oof,models=incremental_value()
    train=data[data.paper_split.eq('Train')].reset_index(drop=True)
    y=np.log10(train.cycle_life); base=train.log_variance; energy=train.energy_efficiency_mean
    # Marginal and conditional associations. Full-sample partial plot is descriptive.
    y_resid=y-LinearRegression().fit(base.to_frame(),y).predict(base.to_frame())
    e_resid=energy-LinearRegression().fit(base.to_frame(),energy).predict(base.to_frame())
    # Fold-out residuals prevent evaluating baseline fit on its own training observations.
    fold_e=np.empty(len(train))
    for a,b in CV.split(train):
        fit=LinearRegression().fit(base.iloc[a].to_numpy().reshape(-1,1),energy.iloc[a])
        fold_e[b]=energy.iloc[b]-fit.predict(base.iloc[b].to_numpy().reshape(-1,1))
    oof_y_resid=y.to_numpy()-oof['log_variance']
    assoc=[]
    for label,x,z in [('marginal_energy_life',energy,y),('partial_energy_life',e_resid,y_resid),
                       ('oof_baseline_residual_vs_energy_residual',fold_e,oof_y_resid)]:
        assoc.append({'comparison':label,'pearson_r':pearsonr(x,z).statistic,'spearman_rho':spearmanr(x,z).statistic,'n':len(x)})
    pd.DataFrame(assoc).to_csv(HERE/'phase3_associations.csv',index=False)
    r=base.corr(energy);vif=1/(1-r*r)
    rng=np.random.default_rng(SEED);coefs=[]
    X=train[['log_variance','energy_efficiency_mean']].to_numpy(); yy=y.to_numpy()
    for repeat in range(n_boot):
        ids=rng.integers(0,len(train),len(train)); fit=LinearRegression().fit(X[ids],yy[ids])
        coefs.append({'repeat':repeat,'intercept':fit.intercept_,'log_variance_coef':fit.coef_[0],
                      'energy_efficiency_coef':fit.coef_[1],'vif_each':vif})
    pd.DataFrame(coefs).to_csv(HERE/'phase3_coefficient_bootstrap.csv',index=False)
    fig,axes=plt.subplots(1,3,figsize=(14,4))
    axes[0].scatter(energy,y);axes[0].set(xlabel='mean energy efficiency',ylabel='log10 lifetime',title='Marginal')
    axes[1].scatter(e_resid,y_resid);axes[1].set(xlabel='energy residual after log variance',ylabel='life residual after log variance',title='Added-variable plot')
    axes[2].scatter(fold_e,oof_y_resid);axes[2].set(xlabel='fold-out energy residual',ylabel='fold-out baseline life residual',title='Out-of-fold residuals')
    fig.tight_layout();fig.savefig(FIG/'phase3_partial_regression.png',dpi=150);plt.close(fig)
    return pd.DataFrame(assoc),vif,pd.DataFrame(coefs),oof

def paired_uncertainty(n_boot=5000):
    data,_,oof,_=incremental_value(); train=data[data.paper_split.eq('Train')].reset_index(drop=True)
    y=np.log10(train.cycle_life).to_numpy();rng=np.random.default_rng(SEED);rows=[]
    for candidate in ['energy_mean','logvar_plus_energy','logvar_plus_coulombic','logvar_plus_voltage',
                      'logvar_plus_both_components','logvar_plus_energy_median','logvar_plus_energy_trimmed']:
        a=oof['log_variance'];b=oof[candidate]
        rmse=np.sqrt(np.mean((y-a)**2))-np.sqrt(np.mean((y-b)**2))
        mae=np.mean(np.abs(y-a))-np.mean(np.abs(y-b))
        sample=rng.integers(0,len(y),(n_boot,len(y)))
        br=np.sqrt(np.mean((y[sample]-a[sample])**2,axis=1))-np.sqrt(np.mean((y[sample]-b[sample])**2,axis=1))
        bm=np.mean(np.abs(y[sample]-a[sample]),axis=1)-np.mean(np.abs(y[sample]-b[sample]),axis=1)
        rows.append({'candidate':candidate,'n':len(y),'rmse_improvement_log':rmse,
                     'rmse_ci_low':np.percentile(br,2.5),'rmse_ci_high':np.percentile(br,97.5),
                     'mae_improvement_log':mae,'mae_ci_low':np.percentile(bm,2.5),'mae_ci_high':np.percentile(bm,97.5),
                     'method':'paired bootstrap of fixed 5-fold training out-of-fold predictions; post-discovery exploratory'})
    out=pd.DataFrame(rows);out.to_csv(HERE/'prediction_uncertainty.csv',index=False)
    return out

def _delta_q_curve(cell_id):
    path=ROOT/'curve_csv'/f'{cell_id}_structure_curves.csv'
    chunks=[]
    for chunk in pd.read_csv(path,usecols=['cycle_index','step_type','voltage','discharge_capacity'],chunksize=100000):
        last=chunk.cycle_index.max()
        part=chunk[chunk.cycle_index.isin([10,100])&chunk.step_type.eq('discharge')]
        if len(part):chunks.append(part)
        if last>100:break
    curve=pd.concat(chunks);grid=np.linspace(2.8,3.5,300);interpolated={}
    for cycle in [10,100]:
        part=curve[curve.cycle_index.eq(cycle)].groupby('voltage',as_index=False).discharge_capacity.mean().sort_values('voltage')
        if len(part)<100 or part.voltage.min()>2.8 or part.voltage.max()<3.5:raise ValueError(f'Insufficient curve: {cell_id}, {cycle}')
        interpolated[cycle]=np.interp(grid,part.voltage,part.discharge_capacity)
    return grid,interpolated[100]-interpolated[10]

def curve_regions():
    data,_=read();rows=[];examples=[]
    training=data[data.paper_split.eq('Train')].sort_values('cycle_life')
    representatives=[training.iloc[i].cell_id for i in [0,len(training)//2,-1]]
    for row in data.itertuples(index=False):
        grid,dq=_delta_q_curve(row.cell_id)
        regions={'low_2p8_3p1':grid<3.1,'middle_3p1_3p3':(grid>=3.1)&(grid<3.3),'high_3p3_3p5':grid>=3.3}
        rec={'cell_id':row.cell_id,'paper_split':row.paper_split,'cycle_life':row.cycle_life,
             'overall_log_variance_recomputed':np.log10(np.var(dq,ddof=0))}
        rec.update({f'delta_q_{name}_mean':dq[mask].mean() for name,mask in regions.items()})
        rows.append(rec)
        if row.cell_id in representatives:
            examples.append(pd.DataFrame({'cell_id':row.cell_id,'cycle_life':row.cycle_life,'voltage':grid,'delta_q':dq}))
    out=pd.DataFrame(rows);out.to_csv(HERE/'phase3_voltage_regions.csv',index=False)
    ex=pd.concat(examples);ex.to_csv(HERE/'phase3_representative_delta_q.csv',index=False)
    fig,ax=plt.subplots(figsize=(8,5))
    for cid,sub in ex.groupby('cell_id'):
        ax.plot(sub.voltage,sub.delta_q,label=f'{cid} ({int(sub.cycle_life.iloc[0])} cycles)')
    for v in [3.1,3.3]:ax.axvline(v,color='gray',ls='--',lw=1)
    ax.set(xlabel='Voltage (V)',ylabel='Q100(V) - Q10(V) (Ah)',title='Representative training-cell discharge curves')
    ax.legend(fontsize=7);fig.tight_layout();fig.savefig(FIG/'phase3_delta_q_regions.png',dpi=150);plt.close(fig)
    return out

def region_incremental():
    original,_=read();regions=curve_regions();data=original.merge(regions.drop(columns=['paper_split','cycle_life']),on='cell_id',validate='one_to_one')
    features=[c for c in regions if c.startswith('delta_q_') and c.endswith('_mean')]
    train=data[data.paper_split.eq('Train')].reset_index(drop=True);y=np.log10(train.cycle_life)
    rows=[]
    for feature in features:
        model,oof=_ols_cv(data,['log_variance',feature])
        rows.append({'workflow':'fixed_'+feature,'selected_feature':feature,
                     'train_oof_rmse_log':np.sqrt(mean_squared_error(y,oof)),
                     'train_pearson_with_log_variance':train[feature].corr(train.log_variance),
                     'train_pearson_with_life':train[feature].corr(y)})
    # Nested region choice: inner validation within each outer training portion.
    oof=np.empty(len(train));chosen=[]
    for a,b in CV.split(train):
        inner=KFold(3,shuffle=True,random_state=SEED);scores=[]
        for feature in features:
            pred=np.empty(len(a));subset=train.iloc[a].reset_index(drop=True);ys=y.iloc[a].reset_index(drop=True)
            for ia,ib in inner.split(subset):
                fit=LinearRegression().fit(subset.iloc[ia][['log_variance',feature]],ys.iloc[ia])
                pred[ib]=fit.predict(subset.iloc[ib][['log_variance',feature]])
            scores.append(np.sqrt(mean_squared_error(ys,pred)))
        best=features[int(np.argmin(scores))];chosen.append(best)
        fit=LinearRegression().fit(train.iloc[a][['log_variance',best]],y.iloc[a]);oof[b]=fit.predict(train.iloc[b][['log_variance',best]])
    rows.append({'workflow':'nested_region_selection','selected_feature':'fold-specific: '+','.join(chosen),
                 'train_oof_rmse_log':np.sqrt(mean_squared_error(y,oof)),
                 'train_pearson_with_log_variance':np.nan,'train_pearson_with_life':np.nan})
    out=pd.DataFrame(rows);out.to_csv(HERE/'phase3_region_incremental.csv',index=False)
    return out

def measurement_quality():
    data,_=read();rows=[];features=[]
    for row in data.itertuples(index=False):
        s=_summary(row.cell_id)
        qc=s.charge_capacity;qd=s.discharge_capacity;ec=s.charge_energy;ed=s.discharge_energy
        ce=qd/qc; ee=ed/ec
        energy_ref=ec.median();discharge_ref=ed.median();capacity_ref=qd.median()
        for k,r in s.iterrows():
            flags=[]
            if any(pd.isna(r[x]) or r[x]<=0 for x in ['charge_capacity','discharge_capacity','charge_energy','discharge_energy']):flags.append('nonpositive_or_missing_capacity_energy')
            if not pd.isna(r.paused) and r.paused!=0:flags.append('nonzero_paused_code')
            if r.charge_energy/energy_ref>1.2 or r.discharge_energy/discharge_ref>1.2:flags.append('energy_above_1p2_cell_median')
            if r.discharge_capacity/capacity_ref>1.2:flags.append('discharge_capacity_above_1p2_cell_median')
            if ee.loc[k]<=0 or ee.loc[k]>1.05:flags.append('energy_efficiency_outside_0_1p05')
            if ce.loc[k]<=0 or ce.loc[k]>1.2:flags.append('coulombic_efficiency_outside_0_1p2')
            rows.append({'cell_id':row.cell_id,'paper_split':row.paper_split,'cycle_index':k,
                         'flags':'|'.join(flags),'n_flags':len(flags),**r.to_dict()})
        rec={'cell_id':row.cell_id,'paper_split':row.paper_split,'cycle_life':row.cycle_life}
        for name,x in [('charge_energy',ec),('discharge_energy',ed),('energy_efficiency',ee),('coulombic_efficiency',ce)]:
            rec[f'{name}_mean']=x.mean();rec[f'{name}_median']=x.median()
            rec[f'{name}_trimmed_mean']=trim_mean(x.dropna(),.1)
            rec[f'{name}_mad']=median_abs_deviation(x.dropna(),scale='normal')
            rec[f'{name}_robust_slope']=theilslopes(x.to_numpy(),x.index.to_numpy())[0]
        features.append(rec)
    audit=pd.DataFrame(rows);audit.to_csv(HERE/'measurement_quality_audit.csv',index=False)
    feat=pd.DataFrame(features);feat.to_csv(HERE/'phase3_robust_cycle_features.csv',index=False)
    return audit,feat

def robust_summary_comparison():
    """Place ordinary and robust summaries side by side without deleting cycles."""
    data,_=read();robust=pd.read_csv(HERE/'phase3_robust_cycle_features.csv')
    columns=['cell_id','charge_energy_mean','charge_energy_std','charge_energy_slope','discharge_energy_mean',
             'discharge_energy_std','discharge_energy_slope','energy_efficiency_mean']
    extra=['cell_id','charge_energy_median','charge_energy_trimmed_mean','charge_energy_mad','charge_energy_robust_slope',
           'discharge_energy_median','discharge_energy_trimmed_mean','discharge_energy_mad','discharge_energy_robust_slope',
           'energy_efficiency_median','energy_efficiency_trimmed_mean','energy_efficiency_mad','energy_efficiency_robust_slope']
    out=data[columns].merge(robust[extra],on='cell_id',validate='one_to_one')
    out.to_csv(HERE/'phase3_robust_summary_comparison.csv',index=False)
    return out

def _model_spec(kind):
    if kind=='ols':return LinearRegression(),{}
    if kind=='huber':return HuberRegressor(max_iter=2000),{'huberregressor__epsilon':[1.35,1.5,2.0],'huberregressor__alpha':[.0001,.01]}
    if kind=='ridge':return Ridge(),{'ridge__alpha':np.logspace(-3,3,13)}
    if kind=='lasso':return Lasso(max_iter=20000),{'lasso__alpha':np.logspace(-4,0,15)}
    if kind=='elastic':return ElasticNet(max_iter=20000),{'elasticnet__alpha':np.logspace(-4,0,10),
                                                          'elasticnet__l1_ratio':[.2,.5,.8]}
    raise ValueError(kind)

def _fit_model(x,y,kind):
    estimator,grid=_model_spec(kind)
    pipe=make_pipeline(SimpleImputer(strategy='median',keep_empty_features=True),StandardScaler(),estimator)
    if not grid:return pipe.fit(x,y),{}
    search=GridSearchCV(pipe,grid,cv=KFold(3,shuffle=True,random_state=SEED),
                        scoring='neg_mean_squared_error',refit=True,n_jobs=1)
    search.fit(x,y)
    return search.best_estimator_,search.best_params_

def regularized_comparison():
    data,dictionary=read();audit,robust=measurement_quality()
    added=robust[['cell_id','energy_efficiency_median','energy_efficiency_trimmed_mean',
                  'energy_efficiency_mad','charge_energy_mad','discharge_energy_mad']]
    data=data.merge(added,on='cell_id',validate='one_to_one')
    reduced=pd.read_csv(PHASE_ROOT/'phase2'/'reduced_feature_dictionary.csv').query('retained_in_reduced_pool').feature_name.tolist()
    full=dictionary.feature_name.tolist()
    recipes=[('baseline_ols',['log_variance'],'ols'),
             ('energy_mean_ols',['log_variance','energy_efficiency_mean'],'ols'),
             ('energy_median_ols',['log_variance','energy_efficiency_median'],'ols'),
             ('energy_trimmed_ols',['log_variance','energy_efficiency_trimmed_mean'],'ols'),
             ('energy_mean_huber',['log_variance','energy_efficiency_mean'],'huber'),
             ('energy_mean_ridge',['log_variance','energy_efficiency_mean'],'ridge'),
             ('full_ridge',full,'ridge'),('reduced_ridge',reduced,'ridge'),
             ('full_lasso',full,'lasso'),('reduced_lasso',reduced,'lasso'),
             ('full_elastic_net',full,'elastic'),('reduced_elastic_net',reduced,'elastic')]
    train=data[data.paper_split.eq('Train')].reset_index(drop=True); y=np.log10(train.cycle_life)
    rows=[];predictions=[];fold_audit=[];oof_map={};coefficient_rows=[]
    for name,cols,kind in recipes:
        oof=np.empty(len(train))
        for fold,(a,b) in enumerate(CV.split(train)):
            fit,parameters=_fit_model(train.iloc[a][cols],y.iloc[a],kind)
            oof[b]=fit.predict(train.iloc[b][cols])
            fold_audit.append({'model':name,'fold':fold,'best_parameters':str(parameters)})
            if kind in ('ridge','lasso','elastic'):
                coefficient_rows.extend({'model':name,'fold':fold,'feature':col,'standardized_coefficient':coef}
                                        for col,coef in zip(cols,fit[-1].coef_))
        oof_map[name]=oof
        fitted,parameters=_fit_model(train[cols],y,kind)
        for group,sub in data.groupby('paper_split',sort=False):
            target=np.log10(sub.cycle_life);pred=fitted.predict(sub[cols])
            rows.append({'model':name,'cohort':group,'n':len(sub),'n_features':len(cols),
                         'outer_cv_rmse_log':np.sqrt(mean_squared_error(y,oof)),
                         'outer_cv_mae_log':mean_absolute_error(y,oof),'outer_cv_r2_log':r2_score(y,oof),
                         **metrics(target,pred),'final_parameters':str(parameters)})
            for cid,actual,p in zip(sub.cell_id,sub.cycle_life,pred):
                predictions.append({'model':name,'cohort':group,'cell_id':cid,'actual_cycles':actual,
                                    'predicted_log10':p,'predicted_cycles':10**p,'error_cycles':10**p-actual})
    comparison=pd.DataFrame(rows);comparison.to_csv(HERE/'robust_model_comparison.csv',index=False)
    pd.DataFrame(predictions).to_csv(HERE/'phase3_robust_predictions.csv',index=False)
    pd.DataFrame(fold_audit).to_csv(HERE/'phase3_regularization_fold_audit.csv',index=False)
    coef_table=pd.DataFrame(coefficient_rows)
    coef_table.to_csv(HERE/'phase3_coefficient_fold.csv',index=False)
    similarity=[]
    for name,part in coef_table.groupby('model'):
        matrix=part.pivot(index='fold',columns='feature',values='standardized_coefficient').to_numpy()
        cosines=[];jaccards=[]
        for i,j in combinations(range(len(matrix)),2):
            a,b=matrix[i],matrix[j]
            cosines.append(float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b))) if np.linalg.norm(a)*np.linalg.norm(b)>0 else np.nan)
            top_a=set(np.argsort(np.abs(a))[-5:]);top_b=set(np.argsort(np.abs(b))[-5:])
            jaccards.append(len(top_a&top_b)/len(top_a|top_b))
        similarity.append({'model':name,'n_folds':len(matrix),
                           'mean_pairwise_coefficient_cosine':np.nanmean(cosines),
                           'mean_top5_jaccard':np.mean(jaccards),
                           'mean_nonzero_features':np.mean(np.count_nonzero(np.abs(matrix)>1e-8,axis=1))})
    pd.DataFrame(similarity).to_csv(HERE/'phase3_coefficient_stability_summary.csv',index=False)
    # Paired training OOF bootstrap: identical validation batteries for all workflows.
    rng=np.random.default_rng(SEED);idx=rng.integers(0,len(y),(3000,len(y)));yy=y.to_numpy()
    base=oof_map['baseline_ols'];unc=[]
    for name,oof in oof_map.items():
        if name=='baseline_ols':continue
        br=np.sqrt(np.mean((yy[idx]-base[idx])**2,axis=1))-np.sqrt(np.mean((yy[idx]-oof[idx])**2,axis=1))
        bm=np.mean(np.abs(yy[idx]-base[idx]),axis=1)-np.mean(np.abs(yy[idx]-oof[idx]),axis=1)
        unc.append({'candidate':name,'n':len(y),
                    'rmse_improvement_log':np.sqrt(np.mean((yy-base)**2))-np.sqrt(np.mean((yy-oof)**2)),
                    'rmse_ci_low':np.percentile(br,2.5),'rmse_ci_high':np.percentile(br,97.5),
                    'mae_improvement_log':np.mean(np.abs(yy-base))-np.mean(np.abs(yy-oof)),
                    'mae_ci_low':np.percentile(bm,2.5),'mae_ci_high':np.percentile(bm,97.5),
                    'method':'paired bootstrap of fixed outer-fold training predictions; exploratory post-discovery'})
    previous=pd.read_csv(HERE/'prediction_uncertainty.csv') if (HERE/'prediction_uncertainty.csv').exists() else pd.DataFrame()
    pd.concat([previous,pd.DataFrame(unc)],ignore_index=True).drop_duplicates('candidate',keep='last').to_csv(HERE/'prediction_uncertainty.csv',index=False)
    return comparison

def diagnostic_plots():
    data,_=read();inc=pd.read_csv(HERE/'incremental_predictive_value.csv');rob=pd.read_csv(HERE/'robust_model_comparison.csv')
    pred=pd.read_csv(HERE/'phase3_robust_predictions.csv')
    fig,axes=plt.subplots(1,2,figsize=(11,4))
    subset=pred[pred.cohort.eq('Train')]
    for name in ['baseline_ols','energy_mean_ols','energy_mean_huber']:
        p=subset[subset.model.eq(name)]
        axes[0].scatter(p.predicted_log10,np.log10(p.actual_cycles)-p.predicted_log10,label=name,alpha=.6)
    axes[0].axhline(0,color='black',lw=1);axes[0].set(xlabel='Fitted log10 lifetime',ylabel='Train log residual')
    axes[0].legend(fontsize=7)
    focus=rob[rob.cohort.eq('Train')].sort_values('outer_cv_rmse_log')
    axes[1].barh(focus.model,focus.outer_cv_rmse_log);axes[1].set_xlabel('Outer-fold RMSE (log10 cycles)')
    fig.tight_layout();fig.savefig(FIG/'phase3_regression_comparison.png',dpi=150);plt.close(fig)
    audit=pd.read_csv(HERE/'measurement_quality_audit.csv')
    cell=audit[audit.cell_id.eq('FastCharge_000045_CH1')]
    fig,axes=plt.subplots(1,2,figsize=(10,4))
    axes[0].plot(cell.cycle_index,cell.charge_energy,label='Charge');axes[0].plot(cell.cycle_index,cell.discharge_energy,label='Discharge')
    axes[0].legend();axes[0].set(xlabel='Cycle',ylabel='Energy (Wh)')
    axes[1].plot(cell.cycle_index,cell.discharge_capacity,label='Discharge capacity')
    axes[1].set(xlabel='Cycle',ylabel='Capacity (Ah)')
    fig.tight_layout();fig.savefig(FIG/'phase3_abnormal_cycle.png',dpi=150);plt.close(fig)

def freeze_external_models():
    """Export coefficients fitted only on the original 40 training batteries."""
    data,_=read();decomp=pd.read_csv(HERE/'energy_efficiency_decomposition.csv')
    data=data.merge(decomp[['cell_id','energy_efficiency_median']],on='cell_id',validate='one_to_one')
    train=data[data.paper_split.eq('Train')].sort_values('cell_id').copy()
    train[['cell_id','cycle_life','log_variance','energy_efficiency_mean','energy_efficiency_median']].to_csv(
        HERE/'frozen_training_manifest.csv',index=False)
    y=np.log10(train.cycle_life);rows=[]
    for name,cols in [('primary_baseline',['log_variance']),
                      ('primary_two_predictor',['log_variance','energy_efficiency_mean']),
                      ('secondary_median_sensitivity',['log_variance','energy_efficiency_median'])]:
        fit=LinearRegression().fit(train[cols],y)
        rows.append({'model':name,'term':'intercept','coefficient':fit.intercept_,'training_n':len(train),'target':'log10(cycle_life)'})
        rows += [{'model':name,'term':c,'coefficient':v,'training_n':len(train),'target':'log10(cycle_life)'} for c,v in zip(cols,fit.coef_)]
    out=pd.DataFrame(rows);out.to_csv(HERE/'frozen_external_model_coefficients.csv',index=False)
    return out
