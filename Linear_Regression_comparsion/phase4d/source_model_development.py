"""Source-only endpoint and prespecified two-model OLS; Attia raw file is never opened."""
from pathlib import Path
import hashlib,json
import h5py,numpy as np,pandas as pd,statsmodels.api as sm
from sklearn.model_selection import KFold,GroupKFold
from sklearn.metrics import mean_squared_error,mean_absolute_error,r2_score
import matplotlib.pyplot as plt

H=Path(__file__).resolve().parent;P=H.parent
RAW=P/'phase4c1b/original_data/2017-05-12_batchdata_updated_struct_errorcorrect.mat'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def run():
    lock=json.loads((H/'pre_outcome_feature_lock.json').read_text())
    for key,file in [('protocol_sha256','HARMONIZED_TRANSFER_PROTOCOL.md'),('feature_code_sha256','harmonized_features.py'),('source_features_sha256','harmonized_source_features.csv'),('external_features_sha256','harmonized_external_early_features.csv')]:assert sha(H/file)==lock[key],f'{file} changed after lock'
    feat=pd.read_csv(H/'harmonized_source_features.csv')
    assert set(feat.loc[feat.feature_eligible,'barcode'])==set(lock['source_eligible_barcodes'])
    endpoints=[]
    with h5py.File(RAW) as f:
        b=f['batch']
        for x in feat.itertuples(index=False):
            s=f[b['summary'][int(x.mat_row),0]]
            labels=np.asarray(s['cycle']).ravel().astype(int)
            q=np.asarray(s['QDischarge']).ravel().astype(float)
            valid=np.isfinite(q)&(q>0)
            baseline=np.flatnonzero(valid&(q>=0.88))
            crossing=np.flatnonzero(valid&(q<0.88)&(np.arange(len(q))>baseline[0])) if len(baseline) else []
            observed=len(crossing)>0
            life=int(labels[crossing[0]]) if observed else np.nan
            # Original source outcome only: author label is an audit, not replacement.
            author=float(np.asarray(f[b['cycle_life'][int(x.mat_row),0]]).ravel()[0])
            contiguous=bool(np.all(np.diff(labels)==1))
            status='observed' if observed and contiguous else ('unresolved cycle continuity' if not contiguous else 'right-censored or no observed crossing')
            endpoints.append({'mat_row':x.mat_row,'barcode':x.barcode,'feature_eligible':x.feature_eligible,
                              'lifetime_status':status,'first_crossing_mat_label':life,'author_cycle_life':author,
                              'endpoint_minus_author':life-author if observed else np.nan,'summary_length':len(q),
                              'valid_initial_baseline':bool(len(baseline)),'cycle_labels_contiguous':contiguous,
                              'structural_zero_label1':bool(q[0]==0)})
    ep=pd.DataFrame(endpoints);ep.to_csv(H/'harmonized_source_endpoint_audit.csv',index=False)
    train=feat.merge(ep[['barcode','lifetime_status','first_crossing_mat_label','endpoint_minus_author']],on='barcode')
    train=train.loc[train.feature_eligible&train.lifetime_status.eq('observed')].copy()
    train['log10_lifetime']=np.log10(train.first_crossing_mat_label)
    if len(train)<10:
        print(f'Model development blocked: {len(train)} eligible observed source outcomes (minimum 10).')
        return
    train.to_csv(H/'harmonized_frozen_training_manifest.csv',index=False)
    y=train.log10_lifetime.to_numpy();xa=train[['log_variance']].to_numpy();xb=train[['log_variance','mean_energy_efficiency']].to_numpy()
    models={'A':xa,'B':xb};fits={k:sm.OLS(y,sm.add_constant(x,has_constant='add')).fit() for k,x in models.items()}
    coeff=[];comparison=[]
    for k,fit in fits.items():
        names=['intercept']+(['log_variance'] if k=='A' else ['log_variance','mean_energy_efficiency'])
        ci=fit.conf_int()
        for z,name in enumerate(names):coeff.append({'model':k,'term':name,'coefficient':fit.params[z],'standard_error':fit.bse[z],
                                                       'ci95_low':ci[z,0],'ci95_high':ci[z,1],'training_n':len(train),'target':'log10(first crossing below 0.88 Ah)'})
        pred=fit.predict(sm.add_constant(models[k],has_constant='add'))
        comparison.append({'model':k,'training_n':len(train),'training_r2':fit.rsquared,'training_adjusted_r2':fit.rsquared_adj,
                           'training_log_rmse':np.sqrt(np.mean((pred-y)**2)),'training_cycle_rmse':np.sqrt(np.mean((10**pred-10**y)**2)),
                           'residual_skew':pd.Series(fit.resid).skew(),'max_cooks_distance':fit.get_influence().cooks_distance[0].max()})
    pd.DataFrame(coeff).to_csv(H/'harmonized_frozen_model_coefficients.csv',index=False)
    corr=float(np.corrcoef(xb.T)[0,1]);vif=1/(1-corr*corr)
    pd.DataFrame([{'predictor_correlation':corr,'vif_each_predictor':vif,'source_cells':len(train),
                   'source_policy_groups':train.policy.nunique()}]).to_csv(H/'harmonized_predictor_diagnostics.csv',index=False)
    oof=[]
    for repeat in range(20):
        splitter=KFold(n_splits=5,shuffle=True,random_state=20261207+repeat)
        for fold,(tr,te) in enumerate(splitter.split(train)):
            for k,x in models.items():
                fit=sm.OLS(y[tr],sm.add_constant(x[tr],has_constant='add')).fit()
                pred=fit.predict(sm.add_constant(x[te],has_constant='add'))
                for j,p in zip(te,pred):oof.append({'repeat':repeat,'fold':fold,'barcode':train.barcode.iloc[j],'policy':train.policy.iloc[j],
                                                   'model':k,'observed_log10':y[j],'predicted_log10':p,
                                                   'observed_cycles':10**y[j],'predicted_cycles':10**p})
    o=pd.DataFrame(oof);o.to_csv(H/'harmonized_training_oof_predictions.csv',index=False)
    for k,g in o.groupby('model'):
        comparison.append({'model':k,'evaluation':'repeated_5fold_oof','oof_rows':len(g),
                           'log_rmse':np.sqrt(np.mean((g.predicted_log10-g.observed_log10)**2)),
                           'log_mae':np.mean(abs(g.predicted_log10-g.observed_log10)),
                           'cycle_rmse':np.sqrt(np.mean((g.predicted_cycles-g.observed_cycles)**2)),
                           'cycle_mae':np.mean(abs(g.predicted_cycles-g.observed_cycles)),
                           'cycle_bias':np.mean(g.predicted_cycles-g.observed_cycles)})
    wide=o.pivot(index=['repeat','barcode'],columns='model',values=['predicted_cycles','observed_cycles','predicted_log10','observed_log10'])
    obs=wide['observed_cycles']['A'];da=abs(wide['predicted_cycles']['A']-obs);db=abs(wide['predicted_cycles']['B']-obs)
    pd.DataFrame([{'paired_oof_rows':len(wide),'mean_abs_error_difference_B_minus_A_cycles':float((db-da).mean()),
                   'median_abs_error_difference_B_minus_A_cycles':float((db-da).median())}]).to_csv(H/'harmonized_paired_oof_difference.csv',index=False)
    # Policy held out with both models, never retrained on the held-out group.
    pg=[]
    if train.policy.nunique()>=3:
        for policy in train.policy.unique():
            te=np.flatnonzero(train.policy.to_numpy()==policy);tr=np.flatnonzero(train.policy.to_numpy()!=policy)
            if len(tr)<10:continue
            for k,x in models.items():
                fit=sm.OLS(y[tr],sm.add_constant(x[tr],has_constant='add')).fit();p=fit.predict(sm.add_constant(x[te],has_constant='add'))
                pg.append({'held_out_policy':policy,'model':k,'held_out_n':len(te),'log_rmse':np.sqrt(np.mean((p-y[te])**2)),
                           'cycle_rmse':np.sqrt(np.mean((10**p-10**y[te])**2))})
    pd.DataFrame(pg).to_csv(H/'harmonized_policy_group_cv.csv',index=False)
    pd.DataFrame(comparison).to_csv(H/'harmonized_model_comparison.csv',index=False)
    fig=H/'figures';fig.mkdir(exist_ok=True)
    plt.figure(figsize=(5,5))
    for k,g in o.loc[o.repeat.eq(0)].groupby('model'):plt.scatter(g.observed_cycles,g.predicted_cycles,label=k,alpha=.7)
    lo=min(o.observed_cycles);hi=max(o.observed_cycles);plt.plot([lo,hi],[lo,hi],'k--');plt.xlabel('Source observed cycles');plt.ylabel('Source OOF predicted cycles');plt.legend();plt.tight_layout();plt.savefig(fig/'source_oof_comparison.png',dpi=150);plt.close()
    print('source endpoints',ep.lifetime_status.value_counts().to_dict(),'eligible trained',len(train),'policy groups',train.policy.nunique())
    print(pd.DataFrame(comparison).to_string(index=False))

if __name__=='__main__':run()
