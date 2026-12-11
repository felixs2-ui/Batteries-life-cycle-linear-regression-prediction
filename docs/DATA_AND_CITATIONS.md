# Data, attribution, and citations

## Data access

| Cohort | Official source | Download used in the archive |
| --- | --- | --- |
| Severson et al. (2019), Batches 1–3 | [MATR portal](https://data.matr.io/1/) and [Severson project](https://data.matr.io/1/projects/5c48dd2bc625d700019f3204) | The archive used the [bsebench-org Hugging Face mirror](https://huggingface.co/datasets/bsebench-org/severson-2019-raw) of the named release. |
| Attia et al. (2020), Batch 9 | [MATR portal](https://data.matr.io/1/), [Attia project](https://data.matr.io/1/projects/5d80e633f405260001c0b60a), and [Batch 9 record](https://data.matr.io/1/projects/5d80e633f405260001c0b60a/batches/5dcef1fe110002c7215b2c94) | [Official Batch 9 MAT download](https://data.matr.io/1/api/v1/file/5dcef152110002c7215b2c90/download) |

The archived Batch 9 filename is `2019-01-24_batchdata_updated_struct_errorcorrect.mat`. Phase 4B.1 records the official portal's CC BY 4.0 notice and the June 16, 2021 correction. The reports and manifests record URLs, sizes, and SHA-256 checksums. [Phase 4B.1 report](../Linear_Regression_comparsion/phase4b/RESEARCH_REPORT_PHASE4B_1.md) · [Batch 9 download manifest](../Linear_Regression_comparsion/phase4b/external_download_manifest.csv)

Phase 4C.1B records that its earlier request to the Severson project page returned an unavailable resource and that the 2017-05-12 Batch 1 file came from the public mirror. The later Batch 2 and 3 audit used the same mirror. Follow the original project's terms and check the mirror's terms before use or redistribution. The archive did not independently verify the mirror's terms. [Phase 4C.1B report](../Linear_Regression_comparsion/phase4c1b/RESEARCH_REPORT_PHASE4C_1B.md) · [Batch 1 manifest](../Linear_Regression_comparsion/phase4c1b/original_raw_download_manifest.csv) · [Batch 2 and 3 manifest](../Linear_Regression_comparsion/phase4d/source_batch23_download_manifest.csv)

## Copyright and redistribution

- [Repository ignore rules](../.gitignore) keep large raw `.mat` files and intermediate `curve_csv/` and `summary_csv/` historical data exports local. Download raw data from the sources above and follow the applicable dataset terms. The curve and summary exports contain third-party measurement content, and the original JSON conversion inputs were unavailable during the Phase 4C.1B provenance audit.
- The same rules exclude the locally saved Severson article PDF. The original publications, figures, and supplementary materials retain their applicable rights. Use the DOI links below for the authoritative articles.
- The 11 entries inherited from `origin/master` are `.gitignore`, `BuildPkl_Batch1.ipynb`, `BuildPkl_Batch2.ipynb`, `BuildPkl_Batch3.ipynb`, `EC_dQdV.m`, `EC_dVdQ.m`, `Figure4_mac.m`, `Load Data.ipynb`, `LoadData.m`, `README.md`, and `requirements.txt`. The original notice makes data-processing code available without an academic license agreement. Contact Richard Braatz at MIT ([braatz@mit.edu](mailto:braatz@mit.edu)) to obtain access to the original modeling code under its academic license. [Upstream repository](https://github.com/rdbraatz/data-driven-prediction-of-battery-cycle-life-before-capacity-degradation)
- Phase 4C's `source_code/` holds third-party MATLAB reference files from the authors' BMS-autoanalysis project. Phase 4C and 4C.1B use the authors' batch assembly, cycle labeling, interpolation, and stored-unit conventions as references. Their local MATLAB identity exports read metadata from the source MAT files. Preserve the authors' attribution and check the upstream terms for reuse. The references establish stored MAT conventions, while equivalence to the historical processed CSV pipeline remains unresolved. [BMS-autoanalysis](https://github.com/chueh-ermon/BMS-autoanalysis) · [Phase 4C audit](../Linear_Regression_comparsion/phase4c/RESEARCH_REPORT_PHASE4C_1.md) · [Phase 4C.1B audit](../Linear_Regression_comparsion/phase4c1b/RESEARCH_REPORT_PHASE4C_1B.md)

## References

1. Severson, K. A., Attia, P. M., Jin, N., et al. (2019). Data-driven prediction of battery cycle life before capacity degradation. *Nature Energy*, 4, 383–391. [DOI 10.1038/s41560-019-0356-8](https://doi.org/10.1038/s41560-019-0356-8)
2. Attia, P. M., Grover, A., Jin, N., et al. (2020). Closed-loop optimization of fast-charging protocols for batteries with machine learning. *Nature*, 578, 397–402. [DOI 10.1038/s41586-020-1994-5](https://doi.org/10.1038/s41586-020-1994-5)
3. Dreyer, W., Jamnik, J., Guhlke, C., Huth, R., Moškon, J., & Gaberšček, M. (2010). The thermodynamic origin of hysteresis in insertion batteries. *Nature Materials*, 9, 448–453. [DOI 10.1038/nmat2730](https://doi.org/10.1038/nmat2730)
4. Hoerl, A. E., & Kennard, R. W. (1970). Ridge regression: Biased estimation for nonorthogonal problems. *Technometrics*, 12(1), 55–67. [DOI 10.1080/00401706.1970.10488634](https://doi.org/10.1080/00401706.1970.10488634)
5. Tibshirani, R. (1996). Regression shrinkage and selection via the Lasso. *Journal of the Royal Statistical Society: Series B*, 58(1), 267–288. [DOI 10.1111/j.2517-6161.1996.tb02080.x](https://doi.org/10.1111/j.2517-6161.1996.tb02080.x)
