# Phase 4C.1 external feature readiness

**Decision: Phase 4C.2 is blocked.** Forty-five physically independent Attia Batch 9 MATLAB rows have complete *candidate* early features, but **zero** rows meet every prespecified frozen-model input compatibility gate. Do not open lifetime labels or score the frozen models under the current evidence.

## Gate ledger

| Gate | Result | Evidence / required resolution |
| --- | --- | --- |
| Raw provenance | Pass | The official 2,601,295,745-byte MAT SHA-256 matches the Phase 4B manifest (`9604dfd58926a99d8aece76e1c407defb7359190edcc21e4d4dd217a726882af`). |
| Cell identity | Pass for 45 MAT rows | MATLAB metadata were exported using read-only `matfile` element indexing. Each row's channel **and barcode** agrees with an official portal record; all 45 barcodes are absent from the original 121. The 46th portal record, channel 46 / `EL150800769584`, is absent from the MAT. It is not a model row. See the crosswalk and portal-only CSV. |
| Policy grouping | Pass | Nine readable policies, five MAT rows each. Portal interruption/replacement notes remain source annotations; no record is dropped for them without an early-window failure. |
| Frozen cycle labels | **Unresolved** | Authors' MATLAB preprocessing removes the first and last raw cycle IDs, then relabels retained cycles `1..k`. Local frozen labels come from a separate processed Severson pipeline. A simple offset is not justified. Compare original raw and local processed cycle IDs before admission. |
| Voltage feature | Candidate only | The local 40 training log-variance values replay from processed curves to maximum absolute difference `4.91×10⁻¹⁰` (CSV precision). All 90 external cycle-10/100 raw discharge curves support 2.8–3.5 V. Their 45 candidate features are finite, but interpolation of raw Attia curves has not been shown equivalent to original raw-to-processed curves. |
| Energy feature | Candidate only | All 4,095 early cycles yielded finite positive charge/discharge energy and capacity, with 45 complete 91-cycle candidate means/medians. Integration skips resets and gaps and agrees approximately with MAT capacity summaries. Original raw Severson current/voltage/time traces were not locally available, so reconstructed energy could not be compared with original stored Wh summaries. Internal consistency does not close this gate. |
| Row 31 | Early window pass; full-life alignment unresolved | The first 100 raw cycle maxima match the first 100 QCharge and QDischarge summary entries exactly. Their full array lengths differ (833 labels versus 834 capacity entries), so endpoint alignment remains unresolved. No arbitrary shift or truncation was applied. |
| Lifetime endpoint | Prespecified, not verified | The protocol specifies first observed discharge-capacity crossing below 0.88 Ah, with unresolved/censored records treated separately. The authors' stored `cycle_life` calculation includes other rules. Outcome access would be needed to verify this later. |

## Candidate measurements and shift

The external log-variance candidate mean is **−3.940737** versus training **−3.410143**, a difference of **−1.36 training standard deviations**. The external mean energy-efficiency candidate mean is **0.877381** versus training **0.872539**, a difference of **+0.93 training standard deviations**. The median efficiency and voltage-efficiency candidates shift by +0.90 and +0.95 training standard deviations, respectively. Two external coulombic-efficiency candidates are below the training range; none is excluded on that basis. All comparisons are descriptive and depend on unresolved measurement equivalence. See the predictor-shift, policy-distribution, and correlation CSVs.

## Reopen conditions

1. Establish a documented mapping between the original frozen processed cycle labels and Attia retained raw cycle IDs; verify the exact 10–100 aggregation window.
2. Reconstruct at least representative original raw discharge curves into the stored processed curves using the same interpolation and segment rules, or otherwise demonstrate raw-to-feature equivalence.
3. Obtain original raw current/voltage/time traces and reproduce original stored charge/discharge Wh measurements with the same integration procedure, including treatment of pulses and gaps. Then rerun energy features if the method must change.
4. Resolve any identity or quality issue that arises under those tests, retain all exclusions with reasons, and finalize `external_early_cycle_features.csv` only for the compatible common cohort.
5. Keep lifetime outcomes sealed until a separately authorized Phase 4C.2 step. That step must verify endpoint alignment, censoring and interrupted records before scoring.

The current outcome-free candidate file is `external_candidate_early_features.csv`. `external_early_cycle_features.csv` and `original_energy_reconstruction_validation.csv` are intentionally absent because their stated evidentiary conditions are unmet.
