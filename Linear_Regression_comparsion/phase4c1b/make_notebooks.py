from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient
H=Path(__file__).resolve().parent
def write(name,title,cells):
    n=nbf.v4.new_notebook();n.cells=[nbf.v4.new_markdown_cell(title)]+[nbf.v4.new_code_cell(x) for x in cells]
    n.metadata.kernelspec={'display_name':'Python 3','language':'python','name':'python3'}
    NotebookClient(n,timeout=900,kernel_name='python3',resources={'metadata':{'path':str(H)}}).execute()
    nbf.write(n,H/name);print('Executed',name)
write('15_original_raw_data_recovery_and_cycle_mapping.ipynb','# Phase 4C.1B — raw recovery and cycle mapping\n\nNo external lifetime outcomes are read.',[
"import pandas as pd\nfrom IPython.display import display\ninv=pd.read_csv('original_raw_data_inventory.csv'); display(inv[['item','status','contains_I_V_t','contains_measured_Wh']])",
"m=pd.read_csv('original_external_cycle_equivalence.csv');print('Mapped:',len(m),'offset candidates:',m.best_descriptive_capacity_offset.value_counts().to_dict());display(m[['cell_id','mat_row','best_descriptive_capacity_offset','early_capacity_rmse_ah']].head())"])
write('16_original_discharge_curve_equivalence.ipynb','# Phase 4C.1B — raw versus processed discharge curves\n\nCapacity alignment is candidate-only.',[
"import pandas as pd\nfrom IPython.display import Image,display\nc=pd.read_csv('original_discharge_curve_equivalence.csv');l=pd.read_csv('original_logvariance_equivalence.csv');print('Comparisons',len(c),'median curve RMSE',c.rmse_ah.median());print('Median |raw-frozen log variance|',l.raw_minus_frozen.abs().median());display(Image(filename='figures/representative_raw_vs_processed.png'))"])
write('17_original_energy_measurement_equivalence.ipynb','# Phase 4C.1B — original energy measurement agreement\n\nThe original MAT has no Wh summary. The local CSV Wh provenance and exact physical-cycle mapping remain unresolved.',[
"import pandas as pd\nfrom IPython.display import Image,display\nv=pd.read_csv('original_energy_reconstruction_validation.csv');e=pd.read_csv('original_efficiency_equivalence.csv');display(v);print('Mean-efficiency MAE', (e.integrated_mean_efficiency-e.measured_mean_efficiency).abs().mean());display(Image(filename='figures/charge_energy_agreement.png'))",
"s=pd.read_csv('integration_method_sensitivity.csv');print('Cycles changed by 5-minute diagnostic',((s.charge_change_wh!=0)|(s.discharge_change_wh!=0)).sum());display(pd.read_csv('frozen_model_measurement_sensitivity.csv'))"])
