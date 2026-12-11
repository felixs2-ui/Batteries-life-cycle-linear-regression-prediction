"""Same MAT-native early feature functions for source and external; no outcome reads."""
from pathlib import Path
import sys
import h5py,numpy as np,pandas as pd
H=Path(__file__).resolve().parent; P=H.parent
sys.path.insert(0,str(P/'phase4c'))
from reconstruct_features import early_trace,discharge_curve,phase_integrals,GRID

SOURCES=[('source',P/'phase4c1b/original_data/2017-05-12_batchdata_updated_struct_errorcorrect.mat',P/'phase4c1b/original_mat_identity.csv'),
         ('external',P/'phase4b/external_data/2019-01-24_batchdata_updated_struct_errorcorrect.mat',P/'phase4c/mat_identity_metadata.csv')]

def run():
    ids={k:pd.read_csv(i,dtype={'barcode':str,'channel':str,'policy':str}) for k,_,i in SOURCES}
    overlap=set(ids['source'].barcode)&set(ids['external'].barcode)
    assert not overlap and all(x.barcode.is_unique for x in ids.values())
    feats=[]; energ=[]; qc=[]; manifests=[]
    for cohort,path,_ in SOURCES:
        with h5py.File(path) as f:
            b=f['batch']; ident=ids[cohort]
            assert len(ident)==b['cycles'].shape[0]
            for z in ident.itertuples(index=False):
                j=int(z.mat_row); cycles=f[b['cycles'][j,0]]; summ=f[b['summary'][j,0]]
                reasons=[]; series=[]; coverage=[]
                if not z.barcode or pd.isna(z.barcode) or not z.policy or pd.isna(z.policy):reasons.append('missing identity or policy')
                if cycles['I'].shape[0]<100 or summ['cycle'].size<100:reasons.append('incomplete 10–100 window')
                for label in range(10,101):
                    ix=label-1
                    try:
                        i=early_trace(f,cycles,'I',ix);v=early_trace(f,cycles,'V',ix);t=early_trace(f,cycles,'t',ix)
                        it=phase_integrals(t,i,v)
                        if it is None: raise ValueError('invalid I/V/t arrays')
                        qc_ref=float(summ['QCharge'][0,ix]);qd_ref=float(summ['QDischarge'][0,ix])
                        it['charge_capacity_mat_ah']=qc_ref;it['discharge_capacity_mat_ah']=qd_ref
                        it['charge_capacity_relative_error']=abs(it['charge_capacity_integrated_ah']-qc_ref)/qc_ref if qc_ref>0 else np.nan
                        it['discharge_capacity_relative_error']=abs(it['discharge_capacity_integrated_ah']-qd_ref)/qd_ref if qd_ref>0 else np.nan
                        ec=it['charge_energy_candidate_wh'];ed=it['discharge_energy_candidate_wh'];cq=it['charge_capacity_integrated_ah'];dq=it['discharge_capacity_integrated_ah']
                        it['energy_efficiency']=ed/ec if ec>0 else np.nan
                        it['coulombic_efficiency']=dq/cq if cq>0 else np.nan
                        it['voltage_efficiency']=(ed/dq)/(ec/cq) if min(ec,ed,cq,dq)>0 else np.nan
                        it['identity_error']=abs(it['energy_efficiency']-it['coulombic_efficiency']*it['voltage_efficiency'])
                        it.update(cohort=cohort,mat_row=j,barcode=z.barcode,cycle_label=label,policy=z.policy)
                        series.append(it)
                    except Exception as e:reasons.append(f'cycle {label}: {e}')
                    if label in (10,100):
                        try:
                            q=early_trace(f,cycles,'Qd',ix)
                            curve,status,lo,hi,n=discharge_curve(i,v,q)
                            coverage.append((label,curve,status,lo,hi,n))
                            if curve is None:reasons.append(f'cycle {label} discharge: {status}')
                        except Exception as e:reasons.append(f'cycle {label} discharge: {e}')
                energ+=series
                if len(series)!=91:reasons.append('incomplete 91-cycle energy series')
                logv=np.nan
                if len(coverage)==2 and all(x[1] is not None for x in coverage):
                    logv=float(np.log10(np.var(coverage[1][1]-coverage[0][1])))
                    if not np.isfinite(logv):reasons.append('nonfinite log variance')
                if series:
                    df=pd.DataFrame(series)
                    if (~np.isfinite(df[['charge_energy_candidate_wh','discharge_energy_candidate_wh','charge_capacity_integrated_ah','discharge_capacity_integrated_ah','energy_efficiency']])).any().any():reasons.append('nonfinite energy or capacity')
                    if (df[['charge_energy_candidate_wh','discharge_energy_candidate_wh','charge_capacity_integrated_ah','discharge_capacity_integrated_ah']]<=0).any().any():reasons.append('nonpositive energy or capacity')
                    review=int(((df.charge_capacity_relative_error>0.05)|(df.discharge_capacity_relative_error>0.05)).sum())
                    if review:reasons.append(f'{review} cycles exceed 5% Ah review threshold')
                    max_identity=float(df.identity_error.max());
                    if max_identity>1e-10:reasons.append('efficiency decomposition identity failed')
                    mean=float(df.energy_efficiency.mean());med=float(df.energy_efficiency.median())
                    cqmean=float(df.coulombic_efficiency.mean());vmean=float(df.voltage_efficiency.mean())
                    max_qc=float(df.charge_capacity_relative_error.max());max_qd=float(df.discharge_capacity_relative_error.max())
                    gaps=int(df.gap_over_one_minute_intervals.sum());resets=int(df.negative_dt_intervals.sum())
                else:review=0;mean=med=cqmean=vmean=max_qc=max_qd=np.nan;gaps=resets=0
                admitted=not reasons
                feats.append({'cohort':cohort,'mat_row':j,'barcode':z.barcode,'channel':z.channel,'policy':z.policy,
                              'log_variance':logv,'mean_energy_efficiency':mean,'median_energy_efficiency':med,
                              'mean_coulombic_efficiency':cqmean,'mean_voltage_efficiency':vmean,
                              'complete_cycles':len(series),'feature_eligible':admitted})
                qc.append({'cohort':cohort,'mat_row':j,'barcode':z.barcode,'energy_cycles':len(series),'voltage_cycles_full':sum(x[1] is not None for x in coverage),
                           'max_charge_capacity_relative_error':max_qc,'max_discharge_capacity_relative_error':max_qd,
                           'cycles_over_5pct_review':review,'gap_intervals':gaps,'negative_dt_intervals':resets,
                           'feature_eligible':admitted,'reasons':'; '.join(reasons)})
                manifests.append({'cohort':cohort,'mat_row':j,'barcode':z.barcode,'channel':z.channel,'policy':z.policy,
                                  'batch_date':'2017-05-12' if cohort=='source' else '2019-01-24','physically_independent_from_other_batch':True,
                                  'early_feature_eligible':admitted,'eligibility_reason':'; '.join(reasons)})
    pd.DataFrame(energ).to_csv(H/'harmonized_cycle_energy.csv',index=False)
    pd.DataFrame(qc).to_csv(H/'harmonized_measurement_quality_audit.csv',index=False)
    df=pd.DataFrame(feats)
    df.loc[df.cohort.eq('source')].to_csv(H/'harmonized_source_features.csv',index=False)
    df.loc[df.cohort.eq('external')].to_csv(H/'harmonized_external_early_features.csv',index=False)
    mf=pd.DataFrame(manifests)
    mf.loc[mf.cohort.eq('source')].to_csv(H/'harmonized_source_cohort_manifest.csv',index=False)
    mf.loc[mf.cohort.eq('external')].to_csv(H/'harmonized_external_cohort_manifest.csv',index=False)
    pd.DataFrame([{'feature':name,'definition':definition,'unit':unit} for name,definition,unit in [
        ('log_variance','log10 population variance of Qd100(V)-Qd10(V) on 1000-point 2.8–3.5 V grid','log10(Ah²)'),
        ('mean_energy_efficiency','mean over all retained MAT labels 10–100 of Edis/Echg','dimensionless'),
        ('median_energy_efficiency','median of 91 per-cycle Edis/Echg ratios','dimensionless'),
        ('mean_coulombic_efficiency','mean of integrated Qdis/Qchg','dimensionless'),
        ('mean_voltage_efficiency','mean of (Edis/Qdis)/(Echg/Qchg)','dimensionless')]]).to_csv(H/'harmonized_feature_dictionary.csv',index=False)
    pd.DataFrame([{'cohort':k,'raw_path':str(path),'mat_rows':len(ids[k]),'barcode_overlap_between_cohorts':len(overlap),
                   'source_provenance':'Hugging Face public mirror of MATR' if k=='source' else 'official MATR download',
                   'units_source':'authors cell_analysis.m: I C rate, t minutes, V volts'} for k,path,_ in SOURCES]).to_csv(H/'harmonized_data_provenance_audit.csv',index=False)
    pd.DataFrame([{'cohort':k,'raw_cycle_ids':'unique Cycle_Index excluding first and last, per cell_analysis.m',
                   'retained_mat_labels':'1..k','selected_early_labels':'10..100',
                   'old_json_equivalence':'not asserted','same_mat_processing_code_for_both_dates':True} for k,_,_ in SOURCES]).to_csv(H/'harmonized_cycle_convention_audit.csv',index=False)
    print(pd.DataFrame(qc).groupby('cohort').feature_eligible.agg(['count','sum']).to_string())

if __name__=='__main__':run()
