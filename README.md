# Early-cycle battery lifetime prediction across fast-charging protocols

## Attribution & copyright notice

This project builds on the 11 files inherited from the [Severson et al. upstream repository](https://github.com/rdbraatz/data-driven-prediction-of-battery-cycle-life-before-capacity-degradation). The upstream notice makes the data-processing code available without an academic license agreement and directs requests for the original modeling code to Richard Braatz at MIT ([braatz@mit.edu](mailto:braatz@mit.edu)) for an academic license. This notice applies to the upstream materials and grants no additional rights. Original articles, figures, and supplementary material retain their respective copyright and publication terms. See [data sources, attribution, and citations](docs/DATA_AND_CITATIONS.md).

## Research question

Does average early-cycle energy efficiency add reproducible information to discharge-capacity curve log-variance when predicting lithium-ion battery cycle life, and does the added predictor improve prediction across fast-charging protocols?

Exploratory analyses of 121 Severson cells identified efficiency as a candidate. The historical test groups had already been examined during discovery, so their results are retrospective. Measurement equivalence was unresolved, which prevented transfer of the historical coefficients to Attia.

The locked Phase 4D v2 study used a common MATLAB-trace processing pipeline. It fit two ordinary least squares models for log₁₀ lifetime on 43 Severson Batch 2 cells and applied the frozen fits to 45 physically distinct Attia Batch 9 cells across nine policies. Model A uses discharge-capacity log-variance. Model B adds mean energy efficiency.

| Cycle-scale assessment | Model A RMSE | Model B RMSE | B − A and paired 95% bootstrap intervals |
| --- | ---: | ---: | --- |
| Repeated source out-of-fold | 52.72 | 70.85 | +18.12 cycles [−1.44, +47.54] |
| Frozen external transfer | 94.28 | 98.37 | +4.09 cycles [−8.29, +14.67] within policy and [−12.57, +19.47] by policy cluster |

Adding energy efficiency improved adjusted source-fit log-scale R² from 0.637 to 0.704. Both primary prediction comparisons had higher RMSE point estimates with energy efficiency, and their intervals spanned zero. The target cohort shifted substantially in both predictors. Voltage efficiency accounted for most of the between-cell variation in energy efficiency within each cohort. The study establishes a conditional source-fit association and leaves reproducible predictive improvement and cross-protocol generalization unestablished. [Phase 5 research report](Linear_Regression_comparsion/phase5/RESEARCH_REPORT_PHASE5.md)

## Repository map

| Location | Contents |
| --- | --- |
| Root upstream files | Severson loading and preprocessing notebooks, MATLAB scripts, and legacy environment specifications |
| Root exploratory files | Early feature notebooks and scripts, including `auto_logvariance_discharge.ipynb` and `build_ir_analysis.py` |
| [Phased analysis](Linear_Regression_comparsion/README.md) | Phases 1–3.5 cover feature discovery and regression. Phases 4A–4D cover external data, measurement audits, and the locked transfer analysis. Phase 5 contains the final synthesis. Phase directories hold their notebooks, scripts, tables, figures, and reports. |
| `docs/` | [Feature dictionary](docs/FEATURE_DICTIONARY.md), [reproducibility guide](docs/REPRODUCIBILITY.md), and [data and citations](docs/DATA_AND_CITATIONS.md) |
