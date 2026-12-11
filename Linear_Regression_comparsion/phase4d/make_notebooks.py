from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient
H=Path(__file__).resolve().parent
def build(name,title,cells):
    b=nbf.v4.new_notebook();b.cells=[nbf.v4.new_markdown_cell(title)]+[nbf.v4.new_code_cell(c) for c in cells]
    b.metadata.kernelspec={'display_name':'Python 3','language':'python','name':'python3'}
    NotebookClient(b,kernel_name='python3',timeout=900,resources={'metadata':{'path':str(H)}}).execute()
    nbf.write(b,H/name);print('Executed',name)
build('18_harmonized_data_and_feature_pipeline.ipynb','# Phase 4D.1 — common MAT-native early features\n\nThe analysis reads only Attia cycles 10–100 and no Attia lifetime field.',[
"import pandas as pd\nfrom IPython.display import display\na=pd.read_csv('harmonized_source_cohort_manifest.csv');b=pd.read_csv('harmonized_external_cohort_manifest.csv');print('Source:',len(a),'eligible:',a.early_feature_eligible.sum());print('External:',len(b),'eligible:',b.early_feature_eligible.sum());print('Barcode overlap:',len(set(a.barcode)&set(b.barcode)))",
"q=pd.read_csv('harmonized_measurement_quality_audit.csv');display(q.loc[~q.feature_eligible]);display(q.groupby('cohort')[['max_charge_capacity_relative_error','max_discharge_capacity_relative_error','gap_intervals']].agg(['median','max']))",
"s=pd.read_csv('harmonized_source_features.csv');e=pd.read_csv('harmonized_external_early_features.csv');display(pd.DataFrame({'source_mean':s[['log_variance','mean_energy_efficiency']].mean(),'external_mean':e[['log_variance','mean_energy_efficiency']].mean()}))"])
build('19_harmonized_source_model_development.ipynb','# Phase 4D.2 — source outcome gate\n\nThis notebook documents the stopped model-development step. Censored records are not fitted as failures.',[
"import pandas as pd,json\nfrom IPython.display import display\nlock=json.load(open('pre_outcome_feature_lock.json'));print('Locked source eligible barcodes:',len(lock['source_eligible_barcodes']));print('Locked external eligible barcodes:',len(lock['external_eligible_barcodes']))",
"ep=pd.read_csv('harmonized_source_endpoint_audit.csv');display(ep.lifetime_status.value_counts());print('Feature eligible with observed endpoint:',((ep.feature_eligible)&ep.lifetime_status.eq('observed')).sum());print('Author label equals recorded length+1:',(ep.author_cycle_life==ep.summary_length+1).sum());assert not ((ep.feature_eligible)&ep.lifetime_status.eq('observed')).any()",
"from pathlib import Path\nassert not Path('harmonized_frozen_model_coefficients.csv').exists()\nassert not Path('harmonized_training_oof_predictions.csv').exists()\nprint('No OLS model or external prediction was generated.')"])
