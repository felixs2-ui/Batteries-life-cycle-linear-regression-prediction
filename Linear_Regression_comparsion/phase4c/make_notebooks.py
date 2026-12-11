"""Create and execute the three outcome-free Phase 4C audit notebooks."""
from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

HERE = Path(__file__).resolve().parent


def notebook(filename, heading, cells):
    book = nbf.v4.new_notebook()
    book.cells = [nbf.v4.new_markdown_cell(heading)] + [nbf.v4.new_code_cell(c) for c in cells]
    book.metadata.kernelspec = {"display_name": "Python 3", "language": "python", "name": "python3"}
    book.metadata.language_info = {"name": "python"}
    path = HERE / filename
    NotebookClient(book, timeout=900, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
    nbf.write(book, path)
    print(f"Executed {path.name}: {len(book.cells)-1} code cells")


notebook("12_transferability_protocol_and_identity_audit.ipynb",
         "# Phase 4C.0: locked transfer protocol and independent identity audit\n\n"
         "Outcome-free audit. See `TRANSFERABILITY_PROTOCOL.md` for the prespecified decision rule.", [
    "from pathlib import Path\nimport pandas as pd, json\np=Path('.')\nmanifest=json.loads((p/'analysis_manifest.json').read_text())\nassert manifest['decision']=='Phase 4C.2 blocked'\nprint('Protocol SHA256:', manifest['protocol']['sha256'])",
    "cross=pd.read_csv('external_cell_identity_crosswalk.csv')\nmissing=pd.read_csv('portal_records_absent_from_mat.csv')\nassert len(cross)==45\nprint('MAT rows:',len(cross),'channel+barcode agreements:',cross.barcode_agrees.sum(),'portal-only:',len(missing))\ndisplay(cross[['mat_row','channel_number','barcode','portal_test_id','mapping_status','physical_independence']].head())",
    "mapping=pd.read_csv('external_cycle_mapping_audit.csv')\ndisplay(mapping)\nassert (pd.read_csv('external_feature_exclusion_log.csv').primary_cohort_admitted==False).all()",
])

notebook("13_external_feature_reconstruction.ipynb",
         "# Phase 4C.1: early-cycle feature reconstruction\n\n"
         "Only cycle 10–100 measurements are reconstructed. Numeric values remain candidates until frozen-feature equivalence is verified.", [
    "import pandas as pd\nfrom pathlib import Path\np=Path('.')\nreplay=pd.read_csv(p/'logvariance_reproduction_audit.csv')\nprint('Training replay count:',len(replay))\ndisplay(replay.head())",
    "voltage=pd.read_csv('external_voltage_coverage_audit.csv')\nenergy=pd.read_csv('external_energy_efficiency_features.csv')\nchecks=pd.read_csv('external_energy_integration_audit.csv')\nassert len(energy)==45\nprint('External candidate energy rows:',len(energy),'voltage audit rows:',len(voltage))\ndisplay(checks.describe(include='all').T.head(12))",
    "from IPython.display import Image, display\ndisplay(Image(filename='figures/representative_early_curves.png'))",
])

notebook("14_external_measurement_quality_and_distribution_shift.ipynb",
         "# Phase 4C.1: quality and predictor shift\n\n"
         "Comparisons below are outcome-free and candidate-only. No external predictions are computed.", [
    "import pandas as pd\nfrom IPython.display import Image, display\nqc=pd.read_csv('external_early_cycle_qc.csv')\nex=pd.read_csv('external_feature_exclusion_log.csv')\nrow31=pd.read_csv('row31_early_alignment_audit.csv')\nprint('QC rows:',len(qc),'primary admitted:',ex.primary_cohort_admitted.sum())\ndisplay(row31)",
    "shift=pd.read_csv('external_predictor_shift_candidates.csv')\ndisplay(shift)\ndisplay(Image(filename='figures/candidate_predictor_shift.png'))",
    "policy=pd.read_csv('external_policy_feature_distributions.csv')\ncor=pd.read_csv('external_candidate_feature_correlations.csv',index_col=0)\nprint('Policy-level rows:',len(policy))\ndisplay(cor)",
])
