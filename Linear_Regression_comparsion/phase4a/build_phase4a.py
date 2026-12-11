"""Build a source-only external dataset audit and lock one exploratory fit.

Never downloads or reads external battery measurements or outcomes.
"""
from pathlib import Path
import json
import pandas as pd
import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Lasso
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'phase3_5'))
from phase35 import cohorts_and_pools

SOURCES = {
    'attia': 'https://data.matr.io/1/projects/5d80e633f405260001c0b60a',
    'attia_paper': 'https://doi.org/10.1038/s41586-020-1994-5',
    'hust': 'https://doi.org/10.17632/nsc7hnsg4s.2',
    'wheeler': 'https://doi.org/10.57745/OLBXKT',
    'wheeler_paper': 'https://doi.org/10.1038/s41597-025-04712-7',
    'severson': 'https://data.matr.io/1/projects/5c48dd2bc625d700019f3204',
    'geslin': 'https://purl.stanford.edu/td676xr4322',
    'geslin_paper': 'https://doi.org/10.1038/s41560-024-01675-8',
    'matrix': 'https://data.matr.io/11/',
    'matrix_paper': 'https://doi.org/10.1039/d4ee05609d',
}

rows = [
 dict(rank=1,dataset_id='ATTIA_BATCH9',dataset_name='Attia 2020 later fast-charge batch (Batch 9)',category='A-conditional',original_publication='Attia et al., Nature 2020',doi_or_official_url=SOURCES['attia'],paper_url=SOURCES['attia_paper'],access='Public MATR portal; direct project page requires JavaScript; raw package not downloaded in Phase 4A',license='Reported CC BY 4.0 by secondary catalog; verify original portal before reuse',physical_batteries='45 full-life Batch 9 reported in literature; reconcile with portal manifest',chemistry='LFP/graphite',manufacturer_model='A123 APR18650M1A',nominal_capacity_Ah=1.1,charge_protocol='Variable multistep extreme fast charge; exact policies per cell require manifest',discharge_protocol='Common discharge reported; exact current/cutoffs require raw protocol audit',temperature_C='Controlled; verify setpoint and trace',life_endpoint='Reported full life for Batch 9; confirm 0.88 Ah convention and cycle count',raw_variables='MATLAB/HDF5 cycle summaries and curves likely; fields not independently audited',voltage_capacity_curves='Likely; verify cycle 10 and 100 full 2.8–3.5 V coverage',energy='Likely summary fields or derivable V I t; verify both phases and Wh',cycles_10_100='Likely; verify per physical cell',feature_compatibility='Conditional; no feature certified yet',overlap='Distinct later experimental batch suggested by date and paper; physical ID and raw-trace crosswalk pending',missing_information='Original file inventory; licenses; exact IDs; raw energy, IR, temperature, Q(V), endpoint',preprocessing='Decode MAT structs; map cycle numbering; validate units, phase sign, interpolation and QC',scientific_use='Closest direct replication if all gates pass'),
 dict(rank=2,dataset_id='HUST77',dataset_name='HUST personalized multistage discharge',category='B',original_publication='Yuan, Ma and Xu, Real-time personalized health status prediction of lithium-ion batteries using deep transfer learning',doi_or_official_url=SOURCES['hust'],paper_url=SOURCES['hust'],access='Public Mendeley metadata and Download All; file inventory not exposed in text view',license='CC BY 4.0 on official Mendeley record',physical_batteries='77 stated by publisher',chemistry='LFP/graphite',manufacturer_model='A123 APR18650M1A reported in later studies; verify original files',nominal_capacity_Ah=1.1,charge_protocol='Identical charge protocol across cells; exact steps unknown',discharge_protocol='Different multistage discharge protocols',temperature_C='30',life_endpoint='Full-life study; exact threshold/cycle convention needs verification',raw_variables='Cycle charge/discharge data described; original field schema not audited',voltage_capacity_curves='Unknown from repository metadata',energy='Unknown; may require V I t integration if raw traces exist',cycles_10_100='Expected but not verified per cell',feature_compatibility='Discharge-policy shift changes Q(V) meaning; only transferability after curve/energy audit',overlap='Independent institution and distinct experiment reported; physical-cell crosswalk still required',missing_information='Raw field inventory; cell identifiers; Q(V) range; energy; IR; endpoint',preprocessing='Map multistage discharge traces and cycle labels; predeclare transfer estimand',scientific_use='High-value protocol transfer, not direct frozen-model replication'),
 dict(rank=3,dataset_id='WHEELER20',dataset_name='Wheeler first/second-life A123 study',category='B',original_publication='Wheeler et al., Scientific Data 2025',doi_or_official_url=SOURCES['wheeler'],paper_url=SOURCES['wheeler_paper'],access='Public Recherche Data Gouv landing page; file-level access not audited',license='Check dataset version/file-level terms before reuse',physical_batteries='20 stated by official record',chemistry='LFP/graphite',manufacturer_model='A123 18650; exact model suffix to verify',nominal_capacity_Ah=1.1,charge_protocol='Multiple conditions including high current and EV use',discharge_protocol='Multiple conditions including partial discharge and reduced voltage window',temperature_C='Unknown for each cell from accessible record',life_endpoint='Aged up to 40% capacity loss; derive 80% crossing only from raw trajectory',raw_variables='Extensive aging data described; per-cycle schema not audited',voltage_capacity_curves='Unknown; periodic characterization may differ from aging cycles',energy='Unknown',cycles_10_100='Unknown as matching aging-cycle curves',feature_compatibility='Some cells may lack common 2.8–3.5 V window; needs separate transfer plan',overlap='Different French laboratory and 2025 publication; ID/trace crosswalk required',missing_information='File inventory, phase traces, diagnostics frequency, temperature, cycle mapping, endpoint',preprocessing='Disambiguate first/second life and diagnostic vs aging cycles',scientific_use='Independent chemistry-matched transfer test if measurements suffice'),
 dict(rank=4,dataset_id='GESLIN_DYNAMIC',dataset_name='Geslin dynamic cycling dataset',category='C',original_publication='Geslin et al., Nature Energy 2025',doi_or_official_url=SOURCES['geslin'],paper_url=SOURCES['geslin_paper'],access='Stanford Digital Repository linked from original paper; landing page unavailable to text crawler',license='Dataset license not confirmed; article CC BY-NC-ND 4.0 is not automatically dataset license',physical_batteries='Not verified in Phase 4A',chemistry='Commercial lithium-ion; exact chemistry to confirm from paper/data',manufacturer_model='Unknown',nominal_capacity_Ah='',charge_protocol='Non-accelerated EV-like cycling',discharge_protocol='Dynamic load profiles',temperature_C='Unknown',life_endpoint='90% SOH analyses in paper; not established as local 80%-nominal endpoint',raw_variables='Original paper says battery dataset available; schema not audited',voltage_capacity_curves='Unknown',energy='Unknown',cycles_10_100='Unknown',feature_compatibility='Voltage window/endpoint/protocol differ; no direct score',overlap='Later Stanford experiment but crosswalk not performed',missing_information='Chemistry, exact cells, fields, endpoint, license',preprocessing='Would require a new transfer model definition',scientific_use='Potential future out-of-domain study'),
 dict(rank=5,dataset_id='MATRIX2025',dataset_name='TRI/Stanford aging matrix',category='C',original_publication='van Vlijmen et al., Energy & Environmental Science 2025',doi_or_official_url=SOURCES['matrix'],paper_url=SOURCES['matrix_paper'],access='Public metadata and processed data; raw download about 178 GiB per portal example',license='CC BY-NC 4.0 on official portal',physical_batteries='359 stated in original paper',chemistry='NCA/graphite+SiOx',manufacturer_model='21700 commercial, model not established here',nominal_capacity_Ah='',charge_protocol='207 cycling protocols with varied rates/voltage windows',discharge_protocol='Varied rates/voltage windows',temperature_C='Controlled but value not audited',life_endpoint='Several SOH metrics, local 80%-nominal endpoint not verified',raw_variables='Raw and structured datasets linked; not inspected',voltage_capacity_curves='Potentially raw, not verified',energy='Unknown',cycles_10_100='Unknown per eligible cell',feature_compatibility='Different chemistry and voltage range (2.7–4.2 V diagnostics); direct log variance invalid',overlap='New later study; physical crosswalk pending but chemistry rules out direct validation',missing_information='Per-cell schema, exact endpoint, energies',preprocessing='New chemistry-specific feature and model development required',scientific_use='Out-of-domain benchmark only'),
 dict(rank=6,dataset_id='SEVERSON_MATR',dataset_name='Severson 2019 original MATR cohorts and mirrors',category='C',original_publication='Severson et al., Nature Energy 2019',doi_or_official_url=SOURCES['severson'],paper_url='https://doi.org/10.1038/s41560-019-0356-8',access='Public MATR portal',license='Verify source terms',physical_batteries='124 in publication; local cleaned analysis has 121',chemistry='LFP/graphite',manufacturer_model='A123 APR18650M1A',nominal_capacity_Ah=1.1,charge_protocol='Fast charge experimental policies',discharge_protocol='Common 4C discharge',temperature_C='30',life_endpoint='80% nominal capacity',raw_variables='Local original data already used',voltage_capacity_curves='Yes in local analysis',energy='Yes in local analysis',cycles_10_100='Yes for local 121',feature_compatibility='Technically high but no independence',overlap='Certain: source of original 121 batteries',missing_information='None relevant to rejection',preprocessing='None; exclude all originals and mirrors',scientific_use='Negative control for provenance audit only')
]
pd.DataFrame(rows).to_csv(HERE/'external_dataset_candidates.csv',index=False)

features = {
 'log_variance':'Qd at cycles 10 and 100 on 1000-point 2.8–3.5 V grid; log10 population variance of Q100-Q10; Ah',
 'energy_efficiency_mean':'Arithmetic mean of per-cycle Edis/Echg, cycles 10–100; both energies Wh',
 'energy_efficiency_median':'Median of per-cycle Edis/Echg, cycles 10–100',
 'coulombic_efficiency_mean':'Arithmetic mean of per-cycle Qdis/Qchg, cycles 10–100; capacities Ah',
 'voltage_efficiency_mean':'Arithmetic mean of (Edis/Qdis)/(Echg/Qchg), cycles 10–100',
 'discharge_capacity_10':'Cycle 10 discharge capacity, Ah',
 'dc_internal_resistance_100':'Cycle 100 DC internal resistance, ohm; same measurement protocol required',
 'temperature_average_mean':'Mean of per-cycle average temperature, cycles 10–100, degrees C',
 'charge_duration_mean':'Mean of per-cycle charging duration, cycles 10–100, seconds',
}
status = {
 'ATTIA_BATCH9': ['unverified']*9,
 'HUST77': ['unverified','unverified','unverified','unverified','unverified','unverified','unverified','unverified','unverified'],
 'WHEELER20': ['unverified']*9,
 'GESLIN_DYNAMIC': ['incompatible','unverified','unverified','unverified','unverified','unverified','unverified','unverified','unverified'],
 'MATRIX2025': ['incompatible','unverified','unverified','unverified','unverified','unverified','unverified','unverified','unverified'],
 'SEVERSON_MATR': ['available_but_not_independent']*9,
}
feature_rows=[]
for dataset_id,states in status.items():
    for (name,definition),state in zip(features.items(),states):
        feature_rows.append(dict(dataset_id=dataset_id,feature=name,frozen_definition=definition,status=state,required_verification=('2.8–3.5 V full common coverage; cycle convention; no extrapolation' if name=='log_variance' else 'Raw field presence, units, cycle indices, segmentation, positive valid denominators and same instrument definition'),source_url=next(r['doi_or_official_url'] for r in rows if r['dataset_id']==dataset_id)))
pd.DataFrame(feature_rows).to_csv(HERE/'external_feature_compatibility.csv',index=False)

provenance=[]
for r in rows:
    provenance.append(dict(dataset_id=r['dataset_id'],physical_cell_independence=('failed' if r['dataset_id']=='SEVERSON_MATR' else 'pending'),repository_independence='Repository location is not evidence of distinct physical cells',source_publication=r['original_publication'],official_source=r['doi_or_official_url'],overlap_risk=r['overlap'],crosswalk_required='Compare original source experiment/date/batch and physical IDs against 121 original IDs; inspect file hashes and duplicate capacity traces before opening outcome table',license_check=r['license'],outcome_accessed='no',decision=r['category']))
pd.DataFrame(provenance).to_csv(HERE/'external_data_provenance_audit.csv',index=False)

# Preserve Phase 3 files; fit only the preselected Phase 3.5 seven-feature Lasso on original Train 40.
data,pools=cohorts_and_pools()
train=data.loc[data.paper_split.eq('Train')].copy()
assert len(train)==40 and set(train.cell_id)==set(pd.read_csv(ROOT/'phase3'/'frozen_training_manifest.csv').cell_id)
cols=pools['small_physical_7']
alpha=0.007924828983539177 # Phase 3.5 optimal_lambda_by_fold.csv, all_40_training
imp=SimpleImputer(strategy='median').fit(train[cols])
xi=imp.transform(train[cols])
scale=StandardScaler().fit(xi)
z=scale.transform(xi)
model=Lasso(alpha=alpha,max_iter=20000,tol=1e-4).fit(z,np.log10(train.cycle_life))
assert model.n_iter_ < model.max_iter
pd.DataFrame([dict(feature=c,imputer_median=im,scaler_mean=mu,scaler_scale=sd,units=features[c].split(';')[-1].strip() if c in features else '') for c,im,mu,sd in zip(cols,imp.statistics_,scale.mean_,scale.scale_)]).to_csv(HERE/'exploratory_seven_feature_preprocessing.csv',index=False)
pd.DataFrame([dict(term='intercept',standardized_coefficient=model.intercept_,raw_coefficient=np.nan)]+[dict(term=c,standardized_coefficient=v,raw_coefficient=v/s) for c,v,s in zip(cols,model.coef_,scale.scale_)]).to_csv(HERE/'exploratory_seven_feature_coefficients.csv',index=False)

cells=[]
def add_md(s):
    cells.append({'cell_type':'markdown','id':f'phase4a-{len(cells):02d}','metadata':{},'source':s.splitlines(True)})
def add_code(s):
    cells.append({'cell_type':'code','id':f'phase4a-{len(cells):02d}','execution_count':None,'metadata':{},'outputs':[],'source':s.splitlines(True)})
add_md('# Phase 4A — External dataset compatibility audit\n\nThis notebook reads only source-derived metadata tables. It does not load external cell measurements or outcomes and does not score any model. See `RESEARCH_REPORT_PHASE4A.md` for source evidence and decisions.\n')
add_code('from pathlib import Path\nimport pandas as pd\nHERE = Path.cwd()\nassert (HERE / "external_dataset_candidates.csv").exists(), "Run from phase4a directory"\n')
add_code('candidates = pd.read_csv(HERE / "external_dataset_candidates.csv")\nfeatures = pd.read_csv(HERE / "external_feature_compatibility.csv")\nprovenance = pd.read_csv(HERE / "external_data_provenance_audit.csv")\nassert candidates.dataset_id.is_unique\nassert len(features) == len(candidates) * 9\nassert provenance.outcome_accessed.eq("no").all()\n')
add_md('## Ranked candidates and decision gates\n\n`A-conditional` means potentially suitable only after raw measurement, cycle-life, license, and physical-cell independence gates pass. No candidate is certified for Phase 4B yet.\n')
add_code('display(candidates[["rank","dataset_id","category","physical_batteries","chemistry","feature_compatibility","overlap"]])\n')
add_code('display(features.pivot(index="dataset_id", columns="feature", values="status"))\n')
add_code('display(provenance[["dataset_id","physical_cell_independence","overlap_risk","decision"]])\n')
add_md('## Pre-outcome lock\n\nThe Phase 3 primary coefficients remain in `../phase3/frozen_external_model_coefficients.csv`. The optional seven-feature Lasso is locked from the original Train 40 only and is secondary exploratory. It cannot replace the primary comparison. The source-only audit stops here.\n')
nb={'cells':cells,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'}},'nbformat':4,'nbformat_minor':5}
(HERE/'10_external_dataset_compatibility.ipynb').write_text(json.dumps(nb,indent=1),encoding='utf-8')
print('Wrote Phase 4A tables, notebook, and exploratory lock; no external outcomes accessed.')
