# Project 1 — Phase 4C.1B original measurement reconstruction

## Result

**Phase 4C.2 remains blocked.** Original Batch 1 current/voltage/time traces were recovered and analyzed for the 40 training-channel matches. They do not establish that the frozen local JSON-derived features and the Attia features have equivalent measurement definitions. No external lifetime labels, external predictions, model errors, or refitting were accessed or calculated.

## Recovery and provenance

The local `convert Json to csv.ipynb` points to `project1/FastCharge/*.json`, but that directory is absent. The locally available `summary_csv` and `curve_csv` retain measured Wh and processed discharge curves without their generating JSON records. A search of the local project and common Downloads/Documents data directories found no original raw Severson MAT. The official [MATR project](https://data.matr.io/1/projects/5c48dd2bc625d700019f3204) is the original source; its prior direct page request returned an unavailable resource. The 2017-05-12 Batch 1 file was acquired from a [public mirror](https://huggingface.co/datasets/bsebench-org/severson-2019-raw) of the named official release. It is 3,025,320,241 bytes with SHA-256 `9d928ab978f0e3c70b31cb833a749fedd35094d01af76475d69b40aa3497f5ba`. The local D: drive had about 19.3 GB free before downloading. See the inventory and download manifest. The mirror's usage terms were not independently verified; the official project terms govern use.

The MAT has 46 rows and per-cycle I/V/t/Q traces. Its summaries have capacity, temperature, resistance and charge time, **not charge/discharge Wh**. The [authors' preprocessing code](https://github.com/chueh-ermon/BMS-autoanalysis/blob/master/cell_analysis.m) documents raw amperes divided by 1.1 to store current as C rate and raw seconds divided by 60 to store time in minutes; the same transformation covers the 2017 Batch 1 and 2019 Attia dates. It drops the first and unfinished final raw cycle IDs and relabels retained cycles. This establishes MAT-file unit semantics but not equivalence to the unavailable JSON conversion pipeline.

## Cell and cycle matching

The MATLAB identity export decoded channels, barcodes and policies for all 46 rows. All **40** frozen training cell IDs have a unique channel-number match; the source JSON barcodes are unavailable, so these remain candidate physical matches. For each cell, the script compared the first 100 MAT discharge-capacity summary values against local summaries under three neighboring offsets, without using lifetime outcomes. The smallest RMSE suggests one candidate pattern for **32** cells and another for **8**; the median best RMSE is **0.00194 Ah**. Several cells are much worse, including one at **0.18181 Ah**. The table records the candidate formula and every cell. Capacity closeness alone cannot prove a shared physical cycle ID, so the 10–100 window remains unresolved.

## Discharge curves and log variance

The same main negative-current discharge extraction and 2.8–3.5 V, 1,000-point linear interpolation used for Attia was applied to candidate original raw cycles. All 40 cells yielded cycle-10 and cycle-100 comparisons under the capacity-based candidate alignment. The median raw-versus-local curve RMSE is **0.00266 Ah**; the largest is **0.08575 Ah**. The raw-derived log-variance differs from the frozen value by median absolute **0.03264** log units and maximum **1.10846**. In contrast, recomputing the statistic from the *local processed* curves matches frozen values to at most **4.91×10⁻¹⁰**. This pinpoints a mismatch between raw MAT reconstruction and local processed curves or their identities/indices; it does not identify which transformation caused it.

![Representative original raw and processed discharge curves](figures/representative_raw_vs_processed.png)

## Energy agreement

For all **3,640** candidate early cycles (40 × 91), the script integrated charge and discharge power by trapezoids. It converts stored C rate to amperes and stored minutes to hours; it excludes nonpositive time differences, rests, current-sign transitions and gaps over one minute. It compared each result to the corresponding local CSV Wh summary under the candidate capacity alignment. Across cycles, charge-energy mean signed error is **+0.00340 Wh**, mean absolute error **0.02133 Wh**, and RMSE **0.06619 Wh**. Discharge-energy mean signed error is **+0.01994 Wh**, mean absolute error **0.02434 Wh**, and RMSE **0.11462 Wh**. Maximum absolute errors of **3.36 Wh** and **6.34 Wh** reveal outlying cycle mismatches. Cell-level mean energy efficiency differs by **+0.00443** on average and **0.00479** mean absolute (0.479 percentage points); the largest signed difference is **+0.02101**. A ratio may look close even when charge and discharge energies share biases, so both energies are reported. These are diagnostic comparisons, not proven same-cycle, same-measurement agreement.

![Charge energy identity-line comparison](figures/charge_energy_agreement.png)

![Discharge energy identity-line comparison](figures/discharge_energy_agreement.png)

![Energy Bland–Altman plots](figures/energy_bland_altman.png)

Using a five-minute rather than one-minute gap ceiling changes **zero** of the 3,640 reconstructed early cycles. This diagnostic does not validate the chosen threshold in general or settle resistance-pulse handling. The primary Phase 4C candidates remain untouched; no protocol amendment was applied.

The `original_policy_energy_bias.csv` audit groups signed energy differences across the **23** readable policies represented among the matched training channels. These are descriptive because policy groups have few cells and the raw-to-local identity and cycle mapping remain provisional.

## Measurement criteria and frozen-model sensitivity

No instrument accuracy specification or defensible agreement tolerance was available before these comparisons. We therefore make **no equivalence pass claim**, regardless of high correlation or typical errors. Future criteria must separately bound curve shape, charge Wh, discharge Wh and efficiency bias, and account for the effect on the frozen model. They must be fixed before retesting the corrected pipeline.

The archived two-predictor energy coefficient is **8.091617266735117**. An efficiency error of 0.001 changes its log10-lifetime input by 0.00809 and its implied cycle-scale output by about **1.88%**; an error of 0.005 implies about **9.77%**. These are model-input sensitivity calculations, **not Attia predictions**. The script also tabulates log-variance perturbations using the archived coefficient −0.28304783412782414. The observed original reconstruction differences could materially affect a later A-versus-B comparison, so the gate cannot be waived.

## Readiness and limits

The original raw file was recovered, but its lack of Wh fields and the missing original JSON source prevent a verified raw-to-local measurement chain. Cycle-number and physical barcode matching remain incomplete; curve and energy discrepancies are not within any prespecified instrument-based tolerance. Consequently the **45 Attia feature rows remain candidates, zero qualify for the common primary-model cohort, and Phase 4C.2 is blocked**. Recovering the JSON source or its generation pipeline is the next evidence step. A separate analysis of MAT-derived predictors within both cohorts could be designed, but would be a new research design, not a silent substitute for the frozen validation.

The prior portal capacity plots and two incidentally displayed terminal 0.0 Ah values remain disclosed in the Phase 4C protocol. No new external outcome access occurred here. Executed notebooks 15–17, source scripts, audit CSVs, figures, and `analysis_manifest.json` document this work.
