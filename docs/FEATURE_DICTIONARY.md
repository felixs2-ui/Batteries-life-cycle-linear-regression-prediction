# Feature dictionary

## Locked Phase 4D v2 study

Cycle numbers refer to retained labels in the MAT records. Both cohorts use labels 10–100 inclusive without shifting labels to match historical CSV records. [Locked v2 protocol](../Linear_Regression_comparsion/phase4d/HARMONIZED_TRANSFER_PROTOCOL_V2.md)

| Quantity | Definition |
| --- | --- |
| `log_variance` (x) | At labels 10 and 100, select the sustained negative-current discharge segment with the greatest discharge-capacity gain. Sort measured capacity by voltage, average capacities at duplicate voltages, and linearly interpolate each trace onto 1,000 equally spaced points from 2.8 to 3.5 V with full coverage and no extrapolation. Set ΔQ(V) = Q₁₀₀(V) − Q₁₀(V) in Ah and compute x = log₁₀[Var(ΔQ(V))] using population variance. |
| `mean_energy_efficiency` (e) | Arithmetic mean of the 91 per-cycle fractions ηE = E_discharge / E_charge over retained labels 10–100. |
| `median_energy_efficiency` | Median of the same 91 per-cycle energy-efficiency fractions. |
| `mean_coulombic_efficiency` | Mean of per-cycle ηQ = Q_discharge / Q_charge over the same labels. The integration uses positive charge and discharge magnitudes. |
| Charge and discharge voltages | Per-cycle charge-weighted mean terminal voltages V_charge = E_charge / Q_charge and V_discharge = E_discharge / Q_discharge, in V. |
| `mean_voltage_efficiency` | Mean of per-cycle ηV = V_discharge / V_charge over the same labels. The per-cycle identity is ηE = ηQ × ηV. |
| Lifetime L | First retained label with finite positive summary discharge capacity strictly below 0.88 Ah after a valid baseline at or above 0.88 Ah. The endpoint is right-censored at the last valid label if there is a valid baseline and no crossing. With no valid baseline, it is unresolved. |

For charge and discharge totals, convert current from C-rate to amperes by multiplying by 1.1 and time from minutes to hours by dividing by 60. Use trapezoidal integration of current for Ah and current times terminal voltage for Wh over adjacent finite same-sign measurements with positive time steps of at most one minute. Skip rests, sign changes, resets, and longer gaps. The protocol requires all 91 eligible cycles and uses no imputation. Model A regresses log₁₀(L) on x, and Model B regresses it on x and e. Both include an intercept.

## Historical screening

Phase 1 engineered 92 candidates from discharge-curve shape, capacity, internal resistance, temperature, charging duration, efficiency, and voltage. Phase 2 screened redundancies using feature definitions and retained 69 candidates. For example, ΔQ standard deviation and log-variance encode the same dispersion when computed on the same grid using the same variance convention. Historical tables reflect the original processed-data workflow. [Phase 1 feature dictionary](../Linear_Regression_comparsion/phase1/feature_dictionary.csv) · [Phase 1 feature table](../Linear_Regression_comparsion/phase1/comprehensive_battery_features.csv) · [Phase 2 reduced dictionary](../Linear_Regression_comparsion/phase2/reduced_feature_dictionary.csv) · [Phase 2 redundancy report](../Linear_Regression_comparsion/phase2/feature_redundancy_report.csv)
