# Project 1 — Phase 4C.0–4C.1 report

## Research question and decision

This phase prepared a **frozen-model transferability test**: does early energy efficiency add predictive value beyond discharge-capacity log variance when the original Severson models are applied to physically independent Attia cells under different fast-charging policies? The [transferability protocol](TRANSFERABILITY_PROTOCOL.md) fixes the models, common-cohort comparison, primary cycle-scale RMSE rule, uncertainty calculations, and endpoint rule before outcome analysis. **The next prediction phase is blocked.** The numerical early features exist, but their equivalence to the original frozen model inputs is not established.

The original 40-cell training set used one- or two-step fast-charging structures. Attia Batch 9 has nine six-step policies, with five MATLAB cells per policy. Cell chemistry and nominal test conditions are broadly similar, but cell lot, measurement system, time history and other conditions may also differ. A future model comparison would assess transfer under this bundle of changes; it could not isolate a causal policy effect.

## Data, identity and physical independence

The official 2019-01-24 MAT was preserved unchanged and its SHA-256 verified against [Phase 4B](../phase4b/RESEARCH_REPORT_PHASE4B_1.md). The portal has **46** distinct test IDs/barcodes, whereas the MAT contains **45** rows. Read-only MATLAB element indexing decoded the MAT barcode, channel and readable policy fields. A two-key check confirmed **45/45** channel-and-barcode matches. All 45 physical barcodes differ from the original 121-cell list. The portal-only record is **channel 46, barcode `EL150800769584`**, consistent with the portal note about an initial failed channel; it is explicitly excluded from the MAT crosswalk. Replacement and interruption annotations are retained in the portal audit and are not reasons by themselves to discard an otherwise valid early window. See `external_cell_identity_crosswalk.csv` and `portal_records_absent_from_mat.csv`.

The authors' [batch assembly source](https://github.com/chueh-ermon/BMS-autoanalysis/blob/master/batch_analysis.m) warns that its barcode assignment could be wrong. This makes the independent portal agreement material. The MATLAB export script references only the three metadata fields; MATLAB's internal deserialization behavior is not fully inspectable. No external lifetime value was deliberately requested, recorded or analyzed by that script.

## Cycle and feature reconstruction

The authors' [cell analysis source](https://github.com/chueh-ermon/BMS-autoanalysis/blob/master/cell_analysis.m) removes the first and final raw cycle IDs, then labels retained cycles starting at 1. It also converts raw current in amperes to stored C rate by dividing by 1.1 and raw time in seconds to stored minutes by dividing by 60. The local frozen labels 10 and 100 come from a separate processed CSV pipeline; their exact physical-cycle mapping is **unresolved**. `external_cycle_mapping_audit.csv` records the systems without assuming a one-cycle offset.

The frozen log-variance is

`log10[population variance of (Qdis,100(V) − Qdis,10(V))]`,

with discharge capacity in Ah on 1,000 equally spaced voltages from **2.8 to 3.5 V**. Local processed curves replay all 40 stored training values, with maximum absolute difference **4.91×10⁻¹⁰** due to CSV precision. The external MATLAB `Qdlin` is on a different 2.0–3.5 V grid and was not substituted. Instead, the script selects the main discharge trace, sorts measured voltage, handles duplicate voltages, and linearly interpolates onto the frozen grid without extrapolation. All **90** cycle-10/100 traces cover the interval; all **45** candidate log-variance values are finite. A raw-to-processed equivalence test on original Severson traces remains unavailable.

For each of **4,095** external early cycles (45 × 91 labels), charge and discharge energies were reconstructed by trapezoidal integration of `V(t)I(t)` after converting stored C-rate current to amperes and minutes to hours. Positive current is charge and negative current discharge. Rest/current-sign boundaries, nonpositive time steps and steps over one minute are not bridged. Across these traces the audit found **46** nonmonotonic time intervals and **46** gaps over one minute; the corresponding pairs were skipped, not silently integrated. All 45 cells have positive energies and a complete 91-cycle candidate window. The numerical identity `eta_E = eta_Q × eta_V` holds to at most about **3.33×10⁻¹⁶**. Median per-cell absolute relative differences between integrated and reported early capacity are **0.72%** for charge and **1.22%** for discharge; the worst per-cell maximum differences are **1.44%** and **3.04%**. These checks support numerical plausibility, but do not prove that the original stored Wh summaries use an equivalent measurement convention. The original raw Severson time/current/voltage traces are not locally available; no `original_energy_reconstruction_validation.csv` was fabricated.

The energy-ratio mean is calculated over all 91 candidate cycles 10–100; median and charge/voltage-efficiency decomposition are also recorded. Complete definitions and units are in [FEATURE_DEFINITIONS.md](FEATURE_DEFINITIONS.md). No external predictor was independently standardized or imputed.

## Early quality and predictor shift

MAT row 31 has 833 cycle labels and 834 charge/discharge summary values. Comparing only the first 100 raw cycle capacity maxima with the first 100 summary values gives **zero** maximum difference for both quantities. The required early alignment is supported; full-life alignment is still unresolved. The source MAT lacks a directly usable per-cycle interruption code, so the portal notes remain a separate QC annotation. Unusual candidate values are retained and flagged rather than removed.

| Candidate predictor | Training mean | Attia mean | Mean difference / training SD | Attia outside training range |
| --- | ---: | ---: | ---: | ---: |
| Log variance | −3.410143 | −3.940737 | −1.36 | 0 |
| Mean energy efficiency | 0.872539 | 0.877381 | +0.93 | 0 |
| Median energy efficiency | 0.872707 | 0.877393 | +0.90 | 0 |
| Coulombic efficiency | 1.000267 | 1.000165 | −0.39 | 2 below |
| Voltage efficiency | 0.872306 | 0.877236 | +0.95 | 0 |

These are **outcome-free candidate distributions**, not validated model-input distributions. Per-policy summaries and predictor correlations are in the CSV audits. The figures below show representative early traces and the two primary predictor distributions.

![Early discharge curves](figures/representative_early_curves.png)

![Candidate predictor shift](figures/candidate_predictor_shift.png)

## Outcome isolation and endpoint

No external lifetime labels, frozen-model predictions, model errors or full-life trajectory analysis were produced. Earlier portal capacity plots were incidentally visible during Phase 4B. During this phase, a row-31 debugging command inadvertently displayed two terminal capacity entries of **0.0 Ah**. They were not used in feature decisions. The protocol and manifest disclose this; complete outcome blindness is not claimed.

The later endpoint algorithm is prespecified as the first observed discharge-capacity crossing **strictly below 0.88 Ah**, after verified cycle alignment. Cells without an observed crossing are censored/unresolved and cannot enter the primary observed-lifetime RMSE as if they failed. The stored MATLAB `cycle_life` uses a different documented confirmation rule and cannot be accepted without comparison. Actual endpoint verification requires later, separately authorized outcome access.

## Readiness

**45** rows pass the physical identity check; **45** have both numerical candidate predictors; **0** pass the common primary-model compatibility gate. The blocker is the unverified cycle-label mapping and original raw-to-feature/Wh equivalence. The [readiness ledger](EXTERNAL_FEATURE_RECONSTRUCTION_READINESS.md) lists the exact reopening work. The three executed notebooks (12–14), scripts, crosswalk, audits, figures and hashes in `analysis_manifest.json` make this phase reproducible. Phase 4C.2, Phase 4C.3 and Phase 5 were not performed.
