# Phase 4B.1 readiness decision

**Decision: B — Attia Batch 9 is a distinct later physical-cell cohort, but direct validation under the frozen Phase 3 protocol is not permitted.** It would require a separately specified transferability experiment. Phase 4B.2 was not run. No external lifetime values were extracted or used, and no model errors were calculated. The portal's per-cell ID pages displayed capacity plots during barcode collection; those plots were not analyzed.

## Gate results

| Gate | Finding | Status |
|---|---|---|
| Source and terms | [Official MATR Batch 9](https://data.matr.io/1/projects/5d80e633f405260001c0b60a/batches/5dcef1fe110002c7215b2c94) provides the MATLAB file and says all data are CC BY 4.0. Portal says updated June 16, 2021. | Passed for research reuse with attribution |
| Physical identity | Official portal exposes 46 test records with 46 unique barcodes. None overlaps the 121 unique local original barcodes. Batch start is January 24, 2019, with a January 29 replacement; original source IDs/dates are from earlier batches. MATLAB has 45 rows. Its opaque string objects have not been decoded into a row-to-portal barcode crosswalk. | Strong cohort-level independence; row-level link unresolved |
| Cell and chamber | Portal documents A123 APR18650M1A LFP/graphite, nominal 1.1 Ah, 30 °C chamber, 4C discharge. | Broadly compatible |
| Charging protocol | The original frozen protocol describes 72 one- or two-step policies. Attia uses six-step, fixed 10-minute policies; Batch 9 tests nine protocols. | **Direct replication gate fails** |
| Cycle labels | Portal says the inconsistent first cycle was removed. MATLAB summary labels begin at 1; the local processed data use their own cycle-index convention. Mapping has not been locked. | Unresolved |
| Frozen baseline | Local notebook uses the population variance of 1,000 aligned `Qd` values on 2.8–3.5 V. External stored `Vdlin` is 1,000 points on 2.0–3.5 V. Raw `V` and `Qd` exist, but an equivalent 2.8–3.5 V re-interpolation has not been verified. | Unscorable as currently processed |
| Energy efficiency | MATLAB summary has no charge/discharge energy fields. Per-cycle `I`, `V`, and `t` exist, but the time unit, sign/phase boundaries, and equivalence of energy integration to the local Wh summaries remain unverified. | Unscorable as currently processed |
| Lifetime endpoint | The portal says cells were cycled to failure or beyond. Its exact recorded 0.88 Ah first-crossing and cycle-label definition were not verified without opening outcomes. | Unresolved |
| Early record QC | All 45 MATLAB rows have 10–100 labels and trace objects at 10 and 100. MAT row 31 has 833 cycle labels but 834 charge/discharge summary values. | One unresolved alignment error; full measurement QC incomplete |
| Frozen models | The three OLS coefficient sets reproduce from the 40-cell frozen training manifest to maximum absolute difference ~5.6e-17. File hashes are in `analysis_manifest.json`. | Passed for original training data |

The official batch page describes a failed channel 46, a replacement on channel 48, an attempted channel 5 replacement, and Arbin interruptions on channels 45 and 48. The portal's 46 test records versus 45 MATLAB rows must be resolved before any per-cell analysis. No portal record was silently dropped or counted twice.

## Required before any future analysis

1. Define a separate transferability question and prespecify how six-step charging changes the target population and interpretation. Do not call its result direct replication of the frozen protocol.
2. Map each MATLAB row to an official test ID and barcode, accounting for failed/replacement cells and repeated channels.
3. Lock the local-to-external cycle-label mapping, 2.8–3.5 V curve extraction without extrapolation, and raw `I`/`V`/`t` energy integration after verifying units and phase segmentation.
4. Resolve MAT row 31's summary-length discrepancy and interruptions; lock QC actions before accessing external lifetimes.
5. Verify the 0.88 Ah first-crossing endpoint, censoring, and outcome handling before any scoring.

The full audit is in `11_external_data_acquisition_and_audit.ipynb` and `RESEARCH_REPORT_PHASE4B_1.md`. The separate transfer study belongs to a future, user-reviewed direction; no Phase 4C or Phase 5 work was started.
