# Phase 4C early-feature definitions

All external values here are **candidate measurements**, never model inputs certified as equivalent to the original training features. The scripts read external cycles 10–100 only. `batch/cycle_life`, later capacity trajectories, and prediction errors are outside this phase.

| Field | Formula and units | Source | Compatibility status |
| --- | --- | --- | --- |
| `log_variance_candidate` | `log10(var_pop(Qd100(V) - Qd10(V)))`, with Qd in Ah, on the fixed 1,000-point 2.8–3.5 V grid | Raw main discharge segments, HDF5 `cycles` | Numeric reconstruction; original raw-curve interpolation equivalence and physical cycle mapping unresolved |
| `charge_energy_wh`, `discharge_energy_wh` | Sum of `0.5*(V_i*I_i+V_{i+1}*I_{i+1})*(t_{i+1}-t_i)/60`, with time in minutes and current in A (`I` stored as C rate × 1.1 A); discharge sign reversed | Raw early `I`, `V`, `t` | Internal charge-balance checks pass; original Wh measurement equivalence unverified |
| `charge_capacity_integrated_ah`, `discharge_capacity_integrated_ah` | Same sign-separated trapezoidal integration of current, without V | Raw early `I`, `t` | Compared with early MAT capacity summaries; this is an internal check only |
| `coulombic_efficiency_candidate` | `Qdis/Qchg`, dimensionless | Integrated capacities | Candidate |
| `voltage_efficiency_candidate` | `(Edis/Qdis)/(Echg/Qchg)`, dimensionless | Integrated energy and capacity | Candidate |
| `energy_efficiency_candidate` | `Edis/Echg = eta_Q*eta_V`, dimensionless | Integrated energy | Candidate |
| `energy_efficiency_mean_candidate` and `energy_efficiency_median_candidate` | Mean and median across all 91 cycles labeled 10–100; no missing-cycle imputation | Per-cycle candidates | Original window-label and Wh equivalence unresolved |

Integration uses adjacent finite pairs of the same current sign with positive time difference no more than one minute. Zero-current rests, phase boundaries, timestamp resets, and larger gaps are not bridged. The one-minute threshold was chosen after inspecting early time traces, without consulting lifetime outcomes. Unusual feature values are flagged and retained. `reconstruct_features.py` contains the exact filters and coverage checks.
