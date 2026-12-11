"""Outcome-free reconstruction candidates from cycles 10–100 only.

No code path dereferences batch/cycle_life or reads capacity after cycle 100.
Candidate values are not authorized frozen-model inputs until equivalence gates pass.
"""
from pathlib import Path

import h5py
import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
RAW = PROJECT / "phase4b" / "external_data" / "2019-01-24_batchdata_updated_struct_errorcorrect.mat"
GRID = np.linspace(2.8, 3.5, 1000)


def early_trace(file, cycles, field, index):
    """Read exactly one early-cycle field, never a full-life trajectory."""
    return np.asarray(file[cycles[field][index, 0]]).ravel().astype(float)


def main_discharge(i, qd):
    """Find the contiguous negative-current segment with greatest Qd gain."""
    negative = i < -0.01  # C-rate; rest noise is not discharge
    boundaries = np.flatnonzero(np.diff(np.r_[False, negative, False]))
    runs = [(int(a), int(b)) for a, b in zip(boundaries[::2], boundaries[1::2]) if b - a >= 3]
    if not runs:
        return None
    return max(runs, key=lambda ab: qd[ab[1] - 1] - qd[ab[0]])


def discharge_curve(i, v, qd):
    run = main_discharge(i, qd)
    if run is None:
        return None, "no sustained negative-current segment", np.nan, np.nan, 0
    a, b = run
    voltage, capacity = v[a:b], qd[a:b]
    valid = np.isfinite(voltage) & np.isfinite(capacity)
    voltage, capacity = voltage[valid], capacity[valid]
    if len(voltage) < 3:
        return None, "fewer than 3 finite discharge points", np.nan, np.nan, len(voltage)
    order = np.argsort(voltage, kind="stable")
    voltage, capacity = voltage[order], capacity[order]
    unique, inverse = np.unique(voltage, return_inverse=True)
    means = np.bincount(inverse, weights=capacity) / np.bincount(inverse)
    lo, hi = float(unique[0]), float(unique[-1])
    if lo > GRID[0] or hi < GRID[-1]:
        return None, "measured discharge voltage does not cover 2.8–3.5 V", lo, hi, len(unique)
    return np.interp(GRID, unique, means), "candidate raw-Qd linear interpolation", lo, hi, len(unique)


def phase_integrals(t, i, v):
    """Trapezoids for adjacent same-sign samples, with t in minutes and I in C-rate.

    Authors' cell_analysis.m divides raw A by 1.1 and raw seconds by 60.
    Thus I*1.1 is amperes, and dt/60 is hours.
    """
    if not (len(t) == len(i) == len(v)) or len(t) < 3:
        return None
    finite = np.isfinite(t) & np.isfinite(i) & np.isfinite(v)
    dt = np.diff(t)
    # Ordinary sampling in this file is about 0.084 min (5 s). A gap over
    # 1 min is not integrated across: 46 early traces contain multi-day
    # interruption jumps, which otherwise create impossible energies.
    good = finite[:-1] & finite[1:] & (dt > 0) & (dt <= 1.0)
    charge = good & (i[:-1] > 0) & (i[1:] > 0)
    discharge = good & (i[:-1] < 0) & (i[1:] < 0)
    dt_h = dt / 60.0
    current_a = i * 1.1
    power_w = current_a * v
    q_charge = float(np.sum((current_a[:-1] + current_a[1:]) / 2 * dt_h * charge))
    q_discharge = float(-np.sum((current_a[:-1] + current_a[1:]) / 2 * dt_h * discharge))
    e_charge = float(np.sum((power_w[:-1] + power_w[1:]) / 2 * dt_h * charge))
    e_discharge = float(-np.sum((power_w[:-1] + power_w[1:]) / 2 * dt_h * discharge))
    return {
        "charge_capacity_integrated_ah": q_charge,
        "discharge_capacity_integrated_ah": q_discharge,
        "charge_energy_candidate_wh": e_charge,
        "discharge_energy_candidate_wh": e_discharge,
        "negative_dt_intervals": int(np.count_nonzero(dt < 0)),
        "duplicate_time_intervals": int(np.count_nonzero(dt == 0)),
        "gap_over_one_minute_intervals": int(np.count_nonzero(dt > 1.0)),
        "nonfinite_intervals": int(np.count_nonzero(~(finite[:-1] & finite[1:]))),
        "largest_time_gap_minutes": float(np.nanmax(dt)) if len(dt) else np.nan,
        "current_sign_change_intervals": int(np.count_nonzero(good & (np.sign(i[:-1]) != np.sign(i[1:])))),
        "charge_intervals": int(np.count_nonzero(charge)),
        "discharge_intervals": int(np.count_nonzero(discharge)),
    }


def local_reproduction():
    """Replay the 1,000-point local calculation on all original Train curves."""
    train = pd.read_csv(PROJECT / "phase3" / "frozen_training_manifest.csv")
    out = []
    for row in train.itertuples(index=False):
        path = PROJECT.parent / "curve_csv" / f"{row.cell_id}_structure_curves.csv"
        parts = []
        for chunk in pd.read_csv(path, usecols=["cycle_index", "step_type", "voltage", "discharge_capacity"], chunksize=100000):
            match = chunk[chunk.cycle_index.isin((10, 100)) & chunk.step_type.eq("discharge")]
            if len(match):
                parts.append(match)
            if chunk.cycle_index.max() > 100:
                break
        frame = pd.concat(parts, ignore_index=True)
        curves = {}
        for label in (10, 100):
            part = frame[frame.cycle_index.eq(label)].sort_values("voltage")
            # The source notebook uses already aligned values directly.
            curves[label] = part.discharge_capacity.to_numpy()
        if len(curves[10]) == len(curves[100]) == 1000:
            value = float(np.log10(np.var(curves[100] - curves[10], ddof=0)))
        else:
            value = np.nan
        out.append({"cell_id": row.cell_id, "stored_log_variance": row.log_variance,
                    "replayed_log_variance": value, "absolute_difference": abs(value - row.log_variance),
                    "curve_source": str(path.relative_to(PROJECT.parent)),
                    "method": "exact original notebook: aligned 1000-value Qd difference, ddof=0, log10"})
    pd.DataFrame(out).to_csv(HERE / "logvariance_reproduction_audit.csv", index=False)


def main():
    local_reproduction()
    log_rows, cover_rows, energy_rows, audit_rows, quality_rows = [], [], [], [], []
    with h5py.File(RAW, "r") as file:
        batch = file["batch"]
        assert batch["summary"].shape == (45, 1)
        for row in range(45):
            summary = file[batch["summary"][row, 0]]
            cycles = file[batch["cycles"][row, 0]]
            # Read only the first 100 labels and capacity values. The file may
            # hold many more rows, but none is accessed by this workflow.
            labels = np.asarray(summary["cycle"][0, :100]).astype(int)
            qcharge = np.asarray(summary["QCharge"][0, :100]).astype(float)
            qdischarge = np.asarray(summary["QDischarge"][0, :100]).astype(float)
            complete = np.array_equal(labels, np.arange(1, 101))
            curves = {}
            for label in (10, 100):
                j = label - 1
                i = early_trace(file, cycles, "I", j)
                v = early_trace(file, cycles, "V", j)
                qd = early_trace(file, cycles, "Qd", j)
                curve, reason, lo, hi, count = discharge_curve(i, v, qd)
                curves[label] = curve
                cover_rows.append({"mat_row": row, "cycle_label": label, "raw_voltage_min_v": lo,
                                   "raw_voltage_max_v": hi, "unique_main_discharge_points": count,
                                   "full_2p8_3p5_coverage": curve is not None, "status": reason})
            if complete and curves[10] is not None and curves[100] is not None:
                variance = float(np.var(curves[100] - curves[10], ddof=0))
                logvar = float(np.log10(variance)) if np.isfinite(variance) and variance > 0 else np.nan
                reason = "candidate; raw-Qd method and cycle equivalence require original-data validation"
            else:
                logvar = np.nan
                reason = "incomplete early labels or voltage support"
            log_rows.append({"mat_row": row, "log_variance_candidate": logvar,
                             "candidate_method": "linear interpolation of main negative-current raw Qd(V); 1000 points 2.8–3.5 V; ddof=0; log10",
                             "frozen_equivalence": "unverified", "reason": reason})

            for label in range(10, 101):
                j = label - 1
                t = early_trace(file, cycles, "t", j)
                i = early_trace(file, cycles, "I", j)
                v = early_trace(file, cycles, "V", j)
                qc = early_trace(file, cycles, "Qc", j)
                qd = early_trace(file, cycles, "Qd", j)
                integrals = phase_integrals(t, i, v)
                record = {"mat_row": row, "cycle_label": label,
                          "reported_qcharge_ah": float(qcharge[j]), "reported_qdischarge_ah": float(qdischarge[j]),
                          "raw_qcharge_max_ah": float(np.nanmax(qc)), "raw_qdischarge_max_ah": float(np.nanmax(qd))}
                if integrals is None:
                    record.update({"charge_energy_candidate_wh": np.nan, "discharge_energy_candidate_wh": np.nan})
                else:
                    record.update(integrals)
                ec, ed = record["charge_energy_candidate_wh"], record["discharge_energy_candidate_wh"]
                record["energy_efficiency_candidate"] = ed / ec if ec > 0 and ed > 0 else np.nan
                record["coulombic_efficiency"] = qdischarge[j] / qcharge[j] if qcharge[j] > 0 and qdischarge[j] > 0 else np.nan
                record["voltage_efficiency_candidate"] = (ed / qdischarge[j]) / (ec / qcharge[j]) if ec > 0 and ed > 0 and qcharge[j] > 0 and qdischarge[j] > 0 else np.nan
                record["identity_abs_error"] = abs(record["energy_efficiency_candidate"] - record["coulombic_efficiency"] * record["voltage_efficiency_candidate"]) if np.isfinite(record["voltage_efficiency_candidate"]) else np.nan
                record["charge_capacity_rel_difference"] = (record.get("charge_capacity_integrated_ah", np.nan) - qcharge[j]) / qcharge[j] if qcharge[j] > 0 else np.nan
                record["discharge_capacity_rel_difference"] = (record.get("discharge_capacity_integrated_ah", np.nan) - qdischarge[j]) / qdischarge[j] if qdischarge[j] > 0 else np.nan
                energy_rows.append(record)

    log = pd.DataFrame(log_rows)
    cover = pd.DataFrame(cover_rows)
    energy = pd.DataFrame(energy_rows)
    log.to_csv(HERE / "external_logvariance_features.csv", index=False)
    cover.to_csv(HERE / "external_voltage_coverage_audit.csv", index=False)
    energy.to_csv(HERE / "external_cycle_energy_reconstruction.csv", index=False)
    for row, group in energy.groupby("mat_row"):
        ratios = group.energy_efficiency_candidate.to_numpy()
        charge_ok = (group.charge_energy_candidate_wh > 0).all()
        discharge_ok = (group.discharge_energy_candidate_wh > 0).all()
        capacity_ok = (group.reported_qcharge_ah > 0).all() and (group.reported_qdischarge_ah > 0).all()
        audit_rows.append({
            "mat_row": row, "cycles": len(group), "all_positive_energy": bool(charge_ok and discharge_ok),
            "all_positive_capacity": bool(capacity_ok),
            "max_abs_charge_capacity_relative_difference": float(group.charge_capacity_rel_difference.abs().max()),
            "max_abs_discharge_capacity_relative_difference": float(group.discharge_capacity_rel_difference.abs().max()),
            "median_abs_charge_capacity_relative_difference": float(group.charge_capacity_rel_difference.abs().median()),
            "median_abs_discharge_capacity_relative_difference": float(group.discharge_capacity_rel_difference.abs().median()),
            "nonmonotonic_time_intervals": int(group.negative_dt_intervals.sum()),
            "duplicate_time_intervals": int(group.duplicate_time_intervals.sum()),
            "gap_over_one_minute_intervals": int(group.gap_over_one_minute_intervals.sum()),
            "max_time_gap_minutes": float(group.largest_time_gap_minutes.max()),
            "max_efficiency_identity_error": float(group.identity_abs_error.max()),
            "energy_equivalence_to_original_wh": "unverified: original raw time/current traces absent locally",
        })
        quality_rows.append({
            "mat_row": row, "cycles_10_100": len(group),
            "nonpositive_or_missing_energy_cycles": int((~np.isfinite(ratios) | (ratios <= 0)).sum()),
            "efficiency_flag_cycles": int(((ratios <= 0) | (ratios > 1.05)).sum()),
            "coulombic_flag_cycles": int(((group.coulombic_efficiency <= 0) | (group.coulombic_efficiency > 1.2)).sum()),
            "time_issue_cycles": int(((group.negative_dt_intervals > 0) | (group.duplicate_time_intervals > 0) | (group.gap_over_one_minute_intervals > 0)).sum()),
            "main_voltage_coverage": bool(cover.loc[cover.mat_row.eq(row), "full_2p8_3p5_coverage"].all()),
            "source_pause_code": "unavailable in MAT struct",
            "frozen_energy_equivalence": "unverified",
        })
    pd.DataFrame(audit_rows).to_csv(HERE / "external_energy_integration_audit.csv", index=False)
    pd.DataFrame(quality_rows).to_csv(HERE / "external_early_cycle_qc.csv", index=False)
    feature_rows = []
    for row, group in energy.groupby("mat_row"):
        all_valid = len(group) == 91 and group.energy_efficiency_candidate.notna().all()
        feature_rows.append({
            "mat_row": row, "energy_efficiency_mean_candidate": float(group.energy_efficiency_candidate.mean()) if all_valid else np.nan,
            "energy_efficiency_median_candidate": float(group.energy_efficiency_candidate.median()) if all_valid else np.nan,
            "coulombic_efficiency_mean_candidate": float(group.coulombic_efficiency.mean()) if all_valid else np.nan,
            "voltage_efficiency_mean_candidate": float(group.voltage_efficiency_candidate.mean()) if all_valid else np.nan,
            "complete_91_cycle_window": all_valid, "frozen_energy_equivalence": "unverified",
        })
    pd.DataFrame(feature_rows).to_csv(HERE / "external_energy_efficiency_features.csv", index=False)
    print("Reconstructed outcome-free candidate features for 45 MAT rows.")
    print("Voltage coverage:", int(cover.full_2p8_3p5_coverage.sum()), "/ 90 early curves")
    print("Finite candidate log variance:", int(log.log_variance_candidate.notna().sum()))
    print("Complete candidate energy windows:", sum(x["complete_91_cycle_window"] for x in feature_rows))


if __name__ == "__main__":
    main()
