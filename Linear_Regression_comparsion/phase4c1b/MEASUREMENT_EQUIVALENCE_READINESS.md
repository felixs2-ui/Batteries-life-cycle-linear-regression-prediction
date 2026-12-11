# Phase 4C.1B measurement readiness

**Decision: blocked.** The 2017 Batch 1 raw MAT is now available, but it does not contain measured Wh summaries. The local source `FastCharge` JSON files referenced by the conversion notebook are missing. Forty training channels each match one MAT channel, but channel alone does not establish the original JSON record's physical barcode or precise cycle identity.

| Check | Evidence | Decision |
| --- | --- | --- |
| Raw recovery | Public mirror of the official 2017-05-12 Batch 1 MAT, 3,025,320,241 bytes, SHA-256 `9d928ab978f0e3c70b31cb833a749fedd35094d01af76475d69b40aa3497f5ba`. Contains I/V/t/Q traces and capacities; no Wh fields. | Partial |
| Identity | 40/40 training cell channel numbers have a unique match among 46 MAT rows; MAT barcodes exported. Original JSON barcodes are unavailable. | Physical crosswalk unresolved |
| Cycle numbering | Early capacity matching suggests two candidate offset patterns: 32 cells one pattern, eight another. Median best early capacity RMSE 0.00194 Ah, with large outliers. This is not trace-level proof. | Unresolved |
| Discharge curves | 80 raw versus local curve comparisons completed. Median pointwise curve RMSE 0.00266 Ah, maximum 0.08575 Ah. Raw-derived log-variance differs from frozen values by median absolute 0.03264 log units, maximum 1.10846. Local processed curves themselves replay frozen values to 4.91×10⁻¹⁰. | Fails demonstrated equivalence |
| Energy | 3,640 raw cycles integrated and compared to local CSV Wh. Mean absolute differences 0.02133 Wh charge and 0.02434 Wh discharge; maximum 3.36 and 6.34 Wh. Cell-level mean-efficiency MAE 0.00479 (0.479 percentage points). Exact raw-to-JSON provenance and cycle alignment remain unresolved. | Fails demonstrated equivalence |
| Integration sensitivity | Changing the diagnostic gap limit from 1 to 5 minutes changes no early-cycle energies in these 3,640 records. | Gap threshold not the observed cause; other conventions remain open |
| Primary external cohort | Previous 45 Attia candidates retained unchanged; no external outcome access or predictions. | Zero qualified cells |

No acceptance tolerance was fixed before inspecting these differences. Instrument calibration specifications and original JSON measurement definitions are absent. It would be unsound to set a post hoc tolerance that passes the observed results. The original raw MAT and local processed JSON-derived CSVs also represent different processing layers, so their disagreement cannot be assigned to one cause yet.

To reopen: recover the original `FastCharge` source JSON or its generating pipeline with physical identifiers and Wh definitions; prove per-cell barcode and cycle matching; establish instrument-based Wh and curve agreement limits before another comparison; then rerun the same raw reconstruction with a versioned amendment if measurement rules change. Preserve all existing external candidates. Phase 4C.2 stays sealed.
