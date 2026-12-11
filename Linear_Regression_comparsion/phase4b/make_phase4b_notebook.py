"""Build the Phase 4B.1 teaching notebook without changing prior phases."""
from pathlib import Path

import nbformat as nbf


HERE = Path(__file__).resolve().parent
cells = [
    nbf.v4.new_markdown_cell("""# 11 — External data acquisition and eligibility audit

**Question.** Can Attia Batch 9 directly test the frozen Severson-trained models on independent batteries?

This notebook follows the frozen [Phase 3 protocol](../phase3/EXTERNAL_VALIDATION_PROTOCOL.md) and [Phase 4A amendment](../phase4a/EXTERNAL_VALIDATION_PROTOCOL_AMENDMENT.md). It reads the original official MATLAB file in place. It does **not** read `batch/cycle_life`, fit external data, predict, or calculate model errors. The separate audit script records the source, SHA-256 hash, raw schema, physical IDs from the official portal, early-cycle field availability, and gate decision."""),
    nbf.v4.new_markdown_cell("""## 1. Provenance and immutable raw file

The official [MATR project](https://data.matr.io/1/projects/5d80e633f405260001c0b60a) identifies A123 APR18650M1A LFP/graphite cells in a 30 °C chamber, 4C discharge, and six-step fixed 10-minute charging. The [Batch 9 page](https://data.matr.io/1/projects/5d80e633f405260001c0b60a/batches/5dcef1fe110002c7215b2c94) records the start date, failed/replacement channels, and a removed inconsistent first cycle. The portal states CC BY 4.0 and a June 16, 2021 data update. The downloaded `.mat` is preserved unchanged under `external_data/`."""),
    nbf.v4.new_code_cell("""from pathlib import Path
import pandas as pd
from build_phase4b_1 import main

main()  # raises an error if the raw file size is incomplete; never opens lifetime values
here = Path.cwd()
pd.read_csv(here / 'external_download_manifest.csv').T"""),
    nbf.v4.new_markdown_cell("""## 2. Independence is a physical-cell question

A different paper or filename does not prove independence. The official portal lists each test's barcode and date. Compare all published Batch 9 barcodes with the 121 original local barcodes. The portal has 46 test records, while the MATLAB struct has 45 entries, so a row-level mapping remains unresolved. The failed channel 46 and replacement channel 48 are specifically documented by the portal. An unmatched barcode supports a distinct cell, but the mismatch prevents assuming which portal cell corresponds to every MATLAB row."""),
    nbf.v4.new_code_cell("""ids = pd.read_csv(here / 'external_cell_independence_audit.csv')
print('Portal test records:', len(ids))
print('Distinct portal barcodes:', ids.portal_barcode.nunique())
print('Barcode overlaps with original 121:', int(ids.original_barcode_overlap.sum()))
ids.head()"""),
    nbf.v4.new_markdown_cell("""## 3. Schema and early-cycle quality

The HDF5 schema names are observations, not proof that each field uses the same measurement convention as the original data. The source has no per-cycle energy summary field. Reconstructing energy would require a verified time unit, current sign, charge/discharge boundaries and a matching integration rule. The stored `Vdlin` grid is 2.0–3.5 V; the local frozen baseline uses 2.8–3.5 V. We must not silently score the stored array as if it were the local feature.

The audit checks labels and the existence of early traces. A summary array length mismatch is preserved as an unresolved QC issue. It does not remove a cell based on prediction error."""),
    nbf.v4.new_code_cell("""schema = pd.read_csv(here / 'external_raw_schema_audit.csv')
quality = pd.read_csv(here / 'external_measurement_quality_audit.csv')
display(schema[['location', 'shape', 'notes']])
print('MAT cell entries:', len(quality))
print('Complete 10–100 labels:', int(quality.complete_10_100_labels.sum()))
print('Cycle 10 and 100 traces present:', int((quality.cycle10_trace_present & quality.cycle100_trace_present).sum()))
print('Aligned summary lengths:', int(quality.summary_lengths_aligned.sum()))
display(quality.loc[~quality.summary_lengths_aligned])"""),
    nbf.v4.new_markdown_cell("""## 4. Frozen-model reproducibility on original training cells

This is a numerical check of the **existing** coefficients using only the original 40 training rows. It does not authorize external prediction. A linear regression re-fit here is solely to compare against the archived coefficients; the external file is never an input."""),
    nbf.v4.new_code_cell("""import numpy as np
from sklearn.linear_model import LinearRegression

train = pd.read_csv(here / '../phase3/frozen_training_manifest.csv')
coef = pd.read_csv(here / '../phase3/frozen_external_model_coefficients.csv')
models = {
    'primary_baseline': ['log_variance'],
    'primary_two_predictor': ['log_variance', 'energy_efficiency_mean'],
    'secondary_median_sensitivity': ['log_variance', 'energy_efficiency_median'],
}
checks = []
for name, features in models.items():
    fit = LinearRegression().fit(train[features], np.log10(train.cycle_life))
    archived = coef.loc[coef.model.eq(name), 'coefficient'].to_numpy()
    discrepancy = np.max(np.abs(np.r_[fit.intercept_, fit.coef_] - archived))
    checks.append({'model': name, 'training_n': len(train), 'max_abs_coefficient_difference': discrepancy})
checks = pd.DataFrame(checks)
assert len(train) == 40 and checks.max_abs_coefficient_difference.max() < 1e-12
checks"""),
    nbf.v4.new_markdown_cell("""## 5. Gate decision

**Class B — independent cohort prospect requiring a separately defined transferability experiment.** The charging design differs from the one- or two-step design named in the frozen direct-validation protocol. Cycle labels, exact lifetime endpoint, row-level identity crosswalk, voltage interpolation and energy equivalence also remain unresolved. Therefore Phase 4B.2 must not run. See `EXTERNAL_VALIDATION_READINESS.md` and `RESEARCH_REPORT_PHASE4B_1.md` for the evidence and next requirements. The MAT lifetime field was never opened. Portal cell-ID pages displayed capacity plots during barcode collection, but their values were not extracted or used."""),
    nbf.v4.new_code_cell("""display(pd.read_csv(here / 'external_experimental_compatibility.csv'))
display(pd.read_csv(here / 'external_feature_reproduction_audit.csv'))
display(pd.read_csv(here / 'external_cohort_eligibility.csv'))"""),
]
notebook = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}})
nbf.write(notebook, HERE / "11_external_data_acquisition_and_audit.ipynb")
