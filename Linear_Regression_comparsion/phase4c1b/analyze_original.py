"""Original Batch 1 trace comparison; never opens external lifetime outcomes."""
import hashlib, json, re, sys
from pathlib import Path
import h5py, matplotlib.pyplot as plt, numpy as np, pandas as pd

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
ROOT=PROJECT.parent
RAW=HERE/'original_data/2017-05-12_batchdata_updated_struct_errorcorrect.mat'
sys.path.insert(0,str(PROJECT/'phase4c'))
from reconstruct_features import early_trace, discharge_curve, phase_integrals, GRID

def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''): h.update(b)
    return h.hexdigest()

def run():
    ident=pd.read_csv(HERE/'original_mat_identity.csv',dtype={'channel':str,'barcode':str})
    train=pd.read_csv(PROJECT/'phase3/frozen_training_manifest.csv')
    maps=[]; curves=[]; logs=[]; energies=[]; eff=[]; cycles=[]
    fig=HERE/'figures'; fig.mkdir(exist_ok=True)
    with h5py.File(RAW) as f:
        batch=f['batch']
        assert batch['cycles'].shape[0]==46
        for tr in train.itertuples(index=False):
            ch=re.search(r'_CH(\d+)$',tr.cell_id).group(1)
            matches=ident.loc[ident.channel.eq(ch)]
            if len(matches)!=1:
                maps.append({'cell_id':tr.cell_id,'channel':ch,'matched_rows':len(matches),'cycle_equivalence':'unresolved: unique channel mapping unavailable'})
                continue
            row=int(matches.mat_row.iloc[0]); cs=f[batch['cycles'][row,0]]; sm=f[batch['summary'][row,0]]
            local_s=pd.read_csv(ROOT/'summary_csv'/f'{tr.cell_id}_structure_summary.csv')
            local_c=pd.read_csv(ROOT/'curve_csv'/f'{tr.cell_id}_structure_curves.csv')
            raw_cap=np.asarray(sm['QDischarge'][0,:101],float)
            local_cap=local_s.set_index('cycle_index').discharge_capacity
            offset_tests=[]
            for offset in (-1,0,1):
                pairs=[(k,local_cap.get(k+offset,np.nan)) for k in range(1,min(100,len(raw_cap))) if np.isfinite(local_cap.get(k+offset,np.nan))]
                if pairs: offset_tests.append((offset,float(np.sqrt(np.mean([(raw_cap[k]-v)**2 for k,v in pairs])))))
            best=min(offset_tests,key=lambda z:z[1]) if offset_tests else (None,np.nan)
            maps.append({'cell_id':tr.cell_id,'channel':ch,'mat_row':row,'barcode':matches.barcode.iloc[0],
                         'best_descriptive_capacity_offset':best[0],'early_capacity_rmse_ah':best[1],
                         'mapping_formula':'local_label = raw_MAT_label - 1 + offset',
                         'cycle_equivalence':'candidate capacity alignment; physical cycle identity not independently verified'})
            raw_curves={}; local_curves={}; valid=True
            for label in (10,100):
                ix=label-int(best[0])
                i=early_trace(f,cs,'I',ix); v=early_trace(f,cs,'V',ix); qd=early_trace(f,cs,'Qd',ix)
                raw,status,lo,hi,n=discharge_curve(i,v,qd)
                lc=local_c.loc[local_c.cycle_index.eq(label)&local_c.step_type.eq('discharge')].sort_values('voltage')
                if raw is None or len(lc)!=1000 or not np.allclose(lc.voltage.to_numpy(),GRID,atol=1e-8):
                    curves.append({'cell_id':tr.cell_id,'mat_row':row,'local_cycle_label':label,'mat_cycle_label':ix+1,'status':status if raw is None else 'local grid mismatch'}); valid=False; continue
                loc=lc.discharge_capacity.to_numpy(float); delta=raw-loc
                curves.append({'cell_id':tr.cell_id,'mat_row':row,'local_cycle_label':label,'mat_cycle_label':ix+1,'status':'compared under capacity-based candidate alignment',
                               'mean_signed_difference_ah':float(delta.mean()),'mean_absolute_difference_ah':float(np.abs(delta).mean()),
                               'rmse_ah':float(np.sqrt(np.mean(delta**2))),'max_absolute_difference_ah':float(np.abs(delta).max())})
                raw_curves[label]=raw; local_curves[label]=loc
            if valid:
                rv=float(np.log10(np.var(raw_curves[100]-raw_curves[10])))
                lv=float(np.log10(np.var(local_curves[100]-local_curves[10])))
                logs.append({'cell_id':tr.cell_id,'mat_row':row,'raw_candidate_logvariance':rv,'local_replayed_logvariance':lv,
                             'frozen_logvariance':tr.log_variance,'raw_minus_frozen':rv-tr.log_variance,
                             'local_replay_minus_frozen':lv-tr.log_variance,'cycle_mapping_verified':False})
                if tr.cell_id==train.cell_id.iloc[0]:
                    plt.figure(figsize=(8,4)); plt.plot(GRID,raw_curves[10],label='MAT cycle 10');plt.plot(GRID,local_curves[10],label='local cycle 10');plt.legend();plt.xlabel('V');plt.ylabel('Qd (Ah)');plt.tight_layout();plt.savefig(fig/'representative_raw_vs_processed.png');plt.close()
            erows=[]
            for label in range(10,101):
                ix=label-int(best[0])
                integ=phase_integrals(early_trace(f,cs,'t',ix),early_trace(f,cs,'I',ix),early_trace(f,cs,'V',ix))
                local=local_s.loc[local_s.cycle_index.eq(label)]
                if integ is None or len(local)!=1: continue
                z=local.iloc[0]
                e={'cell_id':tr.cell_id,'mat_row':row,'local_cycle_label':label,'mat_cycle_label':ix+1,**integ,
                   'local_measured_charge_wh':z.charge_energy,'local_measured_discharge_wh':z.discharge_energy,
                   'charge_error_wh':integ['charge_energy_candidate_wh']-z.charge_energy,
                   'discharge_error_wh':integ['discharge_energy_candidate_wh']-z.discharge_energy,
                   'local_measured_efficiency':z.discharge_energy/z.charge_energy,
                   'raw_integrated_efficiency':integ['discharge_energy_candidate_wh']/integ['charge_energy_candidate_wh']}
                energies.append(e); erows.append(e)
            if erows:
                e=pd.DataFrame(erows)
                eff.append({'cell_id':tr.cell_id,'mat_row':row,'cycles_compared':len(e),
                            'measured_mean_efficiency':local_s.loc[local_s.cycle_index.between(10,100),'energy_efficiency'].mean(),
                            'integrated_mean_efficiency':e.raw_integrated_efficiency.mean(),
                            'measured_median_efficiency':local_s.loc[local_s.cycle_index.between(10,100),'energy_efficiency'].median(),
                            'integrated_median_efficiency':e.raw_integrated_efficiency.median(),
                            'mean_charge_error_wh':e.charge_error_wh.mean(),'mean_discharge_error_wh':e.discharge_error_wh.mean(),
                            'charge_rmse_wh':np.sqrt(np.mean(e.charge_error_wh**2)),
                            'discharge_rmse_wh':np.sqrt(np.mean(e.discharge_error_wh**2)),
                            'measurement_equivalence':'unresolved: MAT and local JSON provenance/cycle convention differ'})
    for name,rows in [('original_external_cycle_equivalence',maps),('original_discharge_curve_equivalence',curves),('original_logvariance_equivalence',logs),('original_cycle_energy_reconstruction',energies),('original_efficiency_equivalence',eff)]: pd.DataFrame(rows).to_csv(HERE/f'{name}.csv',index=False)
    en=pd.DataFrame(energies)
    if len(en):
        stats=[]
        for field in ('charge_error_wh','discharge_error_wh'):
            z=en[field].dropna().to_numpy(); stats.append({'quantity':field,'n':len(z),'mean_signed_wh':z.mean(),'mean_absolute_wh':np.abs(z).mean(),'median_absolute_wh':np.median(np.abs(z)),'rmse_wh':np.sqrt(np.mean(z*z)),'max_absolute_wh':np.abs(z).max()})
        pd.DataFrame(stats).to_csv(HERE/'original_energy_reconstruction_validation.csv',index=False)
        for kind in ('charge','discharge'):
            plt.figure(figsize=(5,5));plt.scatter(en[f'local_measured_{kind}_wh'],en[f'{kind}_energy_candidate_wh'],s=2);a=min(en[f'local_measured_{kind}_wh'].min(),en[f'{kind}_energy_candidate_wh'].min());b=max(en[f'local_measured_{kind}_wh'].max(),en[f'{kind}_energy_candidate_wh'].max());plt.plot([a,b],[a,b],'k--');plt.xlabel('Local measured Wh');plt.ylabel('Raw integrated Wh');plt.tight_layout();plt.savefig(fig/f'{kind}_energy_agreement.png');plt.close()
    coef=pd.read_csv(PROJECT/'phase3/frozen_external_model_coefficients.csv')
    primary=coef.loc[coef.model.eq('primary_two_predictor')].set_index('term').coefficient
    beta_e=float(primary['energy_efficiency_mean']); beta_v=float(primary['log_variance'])
    pd.DataFrame([{'feature':name,'perturbation':d,'delta_log10_life':beta*d,'relative_cycle_change':10**(beta*d)-1} for name,beta,ds in [('energy_efficiency',beta_e,[0.001,0.005,0.01]),('log_variance',beta_v,[0.01,0.05,0.1])] for d in ds]).to_csv(HERE/'frozen_model_measurement_sensitivity.csv',index=False)
    print('mapped',len(maps),'curve comparisons',len(curves),'energy cycles',len(energies))

if __name__=='__main__':run()
