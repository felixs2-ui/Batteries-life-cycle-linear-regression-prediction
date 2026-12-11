"""Outcome-free diagnostic for one-minute versus five-minute gap handling."""
from pathlib import Path
import sys
import h5py,numpy as np,pandas as pd
HERE=Path(__file__).resolve().parent; PROJECT=HERE.parent
sys.path.insert(0,str(PROJECT/'phase4c'))
from reconstruct_features import early_trace

def integrate(t,i,v,gap):
    dt=np.diff(t); finite=np.isfinite(t)&np.isfinite(i)&np.isfinite(v)
    ok=finite[:-1]&finite[1:]&(dt>0)&(dt<=gap)
    a=i*1.1; p=a*v; dh=dt/60
    ch=ok&(i[:-1]>0)&(i[1:]>0); dis=ok&(i[:-1]<0)&(i[1:]<0)
    return float(np.sum((p[:-1]+p[1:])/2*dh*ch)),float(-np.sum((p[:-1]+p[1:])/2*dh*dis))

ident=pd.read_csv(HERE/'original_mat_identity.csv'); m=pd.read_csv(HERE/'original_external_cycle_equivalence.csv')
rows=[]
with h5py.File(HERE/'original_data/2017-05-12_batchdata_updated_struct_errorcorrect.mat') as f:
    for x in m.itertuples(index=False):
        cy=f[f['batch']['cycles'][int(x.mat_row),0]]
        for label in range(10,101):
            j=label-int(x.best_descriptive_capacity_offset)
            t=early_trace(f,cy,'t',j); i=early_trace(f,cy,'I',j); v=early_trace(f,cy,'V',j)
            c1,d1=integrate(t,i,v,1);c5,d5=integrate(t,i,v,5)
            rows.append({'cell_id':x.cell_id,'local_cycle_label':label,'primary_charge_wh':c1,'primary_discharge_wh':d1,
                         'diagnostic_5min_charge_wh':c5,'diagnostic_5min_discharge_wh':d5,
                         'charge_change_wh':c5-c1,'discharge_change_wh':d5-d1})
pd.DataFrame(rows).to_csv(HERE/'integration_method_sensitivity.csv',index=False)
