"""Phase 4D.1 v2. Run this file to generate and execute the lock notebook."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import h5py
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT / "phase4c"))
from reconstruct_features import early_trace, discharge_curve, phase_integrals
from audit_source_batches import decode_mcos_string

DATA = PROJECT / "phase4c1b" / "original_data"
TAILS = {7, 8, 9, 15, 16}
COHORTS = (
    ("source_censored_b1", 1, "2017-05-12", 46, DATA),
    ("source_primary", 2, "2017-06-30", 48, DATA),
    ("source_censored_b3", 3, "2018-04-12", 46, DATA),
    ("external", 9, "2019-01-24", 45, PROJECT / "phase4b" / "external_data"),
)
FEATURES = ("log_variance", "mean_energy_efficiency", "median_energy_efficiency",
            "mean_coulombic_efficiency", "mean_voltage_efficiency")
SOURCE = "harmonized_source_v2_features.csv"
EXTERNAL = "harmonized_external_v2_early_features.csv"
QC = "harmonized_v2_measurement_quality_audit.csv"
ENERGY = "harmonized_v2_cycle_energy.csv"
MANIFEST = "harmonized_v2_cohort_manifest.csv"
LOCK = "pre_outcome_feature_lock_v2.json"
PROTOCOL = "HARMONIZED_TRANSFER_PROTOCOL_V2.md"


def sha256(name):
    with (HERE / name).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def identities(file, batch, number, rows):
    if number in (1, 9):
        path = (PROJECT / "phase4c1b" / "original_mat_identity.csv" if number == 1
                else PROJECT / "phase4c" / "mat_identity_metadata.csv")
        frame = pd.read_csv(path, dtype=str, keep_default_na=False)
        frame["mat_row"] = frame.mat_row.astype(int)
        if sorted(frame.mat_row) != rows:
            raise ValueError(f"Batch {number} identity rows differ from the expected MAT rows")
        return frame.set_index("mat_row").to_dict("index")
    mcos_refs = file["#subsystem#/MCOS"][:].ravel()
    result = {}
    for row in rows:
        barcode, channel = (
            decode_mcos_string(file, mcos_refs, batch[name][row, 0]).strip()
            for name in ("barcode", "channel_id")
        )
        chars = file[batch["policy_readable"][row, 0]][:].ravel()
        result[row] = dict(barcode=barcode, channel=channel, policy="".join(map(chr, chars)).strip())
    return result


def process_cell(file, batch, key):
    row = key["mat_row"]
    cycles = file[batch["cycles"][row, 0]]
    summary = file[batch["summary"][row, 0]]
    labels = np.arange(10, 101)
    early = slice(9, 100)
    reasons = []
    coverage = {}
    records = []
    if not np.array_equal(summary["cycle"][0, early], labels):
        reasons.append("missing or misaligned summary labels 10–100")
        return {}, dict(voltage_cycles_full=0), records, reasons

    charge = summary["QCharge"][0, early]
    discharge = summary["QDischarge"][0, early]
    for offset, label in enumerate(labels):
        index = int(label) - 1
        try:
            i, v, t = (early_trace(file, cycles, field, index) for field in ("I", "V", "t"))
            values = phase_integrals(t, i, v)
            if values is None:
                raise ValueError("invalid I/V/t arrays")
        except (IndexError, ValueError, KeyError, OSError) as exc:
            reasons.append(f"cycle {label} trace: {exc}")
            continue

        qc_ref, qd_ref = charge[offset], discharge[offset]
        cq = values["charge_capacity_integrated_ah"]
        dq = values["discharge_capacity_integrated_ah"]
        ec = values["charge_energy_candidate_wh"]
        ed = values["discharge_energy_candidate_wh"]
        integrated = np.array([cq, dq, ec, ed])
        valid = bool(np.all(np.isfinite(integrated) & (integrated > 0)))
        eta_e, eta_q, eta_v = (ed / ec, dq / cq, (ed / dq) / (ec / cq)) if valid else (np.nan,) * 3
        delta = abs(qd_ref - discharge[offset - 1]) if offset else np.nan
        values.update(
            key, cycle_label=int(label), charge_capacity_mat_ah=qc_ref,
            discharge_capacity_mat_ah=qd_ref,
            charge_capacity_relative_error=abs(cq - qc_ref) / qc_ref if qc_ref > 0 else np.nan,
            discharge_capacity_relative_error=abs(dq - qd_ref) / qd_ref if qd_ref > 0 else np.nan,
            valid_integrals=valid, energy_efficiency=eta_e, coulombic_efficiency=eta_q,
            voltage_efficiency=eta_v, identity_error=abs(eta_e - eta_q * eta_v),
            adjacent_discharge_capacity_change_ah=delta, qd_jump_over_0_02_ah=bool(delta > 0.02),
        )
        records.append(values)
        if label in (10, 100):
            try:
                qd = early_trace(file, cycles, "Qd", index)
                curve, status, lo, hi, points = discharge_curve(i, v, qd)
                values.update(discharge_curve_status=status, discharge_voltage_min_v=lo,
                              discharge_voltage_max_v=hi, discharge_voltage_points=points)
                if curve is None:
                    reasons.append(f"cycle {label} discharge: {status}")
                else:
                    coverage[label] = curve
            except (IndexError, ValueError, KeyError, OSError) as exc:
                reasons.append(f"cycle {label} discharge: {exc}")

    if len(records) != 91:
        reasons.append("incomplete 91-cycle energy series")
    audit = dict(voltage_cycles_full=len(coverage))
    features = {}
    if len(coverage) == 2:
        variance = np.var(coverage[100] - coverage[10])
        features["log_variance"] = float(np.log10(variance)) if variance > 0 else np.nan
    if not records:
        return features, audit, records, reasons

    df = pd.DataFrame(records)
    charge_error = df.charge_capacity_relative_error
    discharge_error = df.discharge_capacity_relative_error
    review = (charge_error > 0.05) | (discharge_error > 0.05)
    if not df.valid_integrals.all():
        reasons.append("nonpositive or nonfinite integrated Ah/Wh")
    if not np.isfinite(df[["charge_capacity_mat_ah", "discharge_capacity_mat_ah",
                           "charge_capacity_relative_error", "discharge_capacity_relative_error"]]).all().all():
        reasons.append("invalid summary Ah reconciliation")
    if not (np.isfinite(df.identity_error) & df.identity_error.le(1e-10)).all():
        reasons.append("efficiency decomposition identity failed")
    if review.any():
        reasons.append(f"held for review: {review.sum()} cycles exceed 5% Ah discrepancy")

    def cycle_list(mask):
        return "|".join(df.loc[mask, "cycle_label"].astype(str))

    audit.update(
        max_charge_capacity_relative_error=charge_error.max(),
        max_discharge_capacity_relative_error=discharge_error.max(),
        cycles_over_5pct_review=int(review.sum()), review_cycle_labels=cycle_list(review),
        gap_intervals=int(df.gap_over_one_minute_intervals.sum()),
        gap_cycle_labels=cycle_list(df.gap_over_one_minute_intervals.gt(0)),
        negative_dt_intervals=int(df.negative_dt_intervals.sum()),
        negative_dt_cycle_labels=cycle_list(df.negative_dt_intervals.gt(0)),
        duplicate_time_intervals=int(df.duplicate_time_intervals.sum()),
        nonfinite_intervals=int(df.nonfinite_intervals.sum()),
        current_sign_change_intervals=int(df.current_sign_change_intervals.sum()),
        largest_time_gap_minutes=df.largest_time_gap_minutes.max(),
        max_identity_error=df.identity_error.max(),
        qd_jump_count=int(df.qd_jump_over_0_02_ah.sum()),
        qd_jump_cycle_labels=cycle_list(df.qd_jump_over_0_02_ah),
        max_adjacent_qd_change_ah=df.adjacent_discharge_capacity_change_ah.max(),
        cycles_energy_efficiency_outside_0_to_1=int((~df.energy_efficiency.between(0, 1)).sum()),
    )
    if len(records) == 91 and df.valid_integrals.all():
        features.update(mean_energy_efficiency=df.energy_efficiency.mean(),
                        median_energy_efficiency=df.energy_efficiency.median(),
                        mean_coulombic_efficiency=df.coulombic_efficiency.mean(),
                        mean_voltage_efficiency=df.voltage_efficiency.mean())
    return features, audit, records, reasons


def compare_v1(frame, filename):
    legacy = pd.read_csv(HERE / filename, float_precision="round_trip")
    columns = ["mat_row", *FEATURES, "complete_cycles", "feature_eligible"]
    pd.testing.assert_frame_equal(frame[columns].sort_values("mat_row").reset_index(drop=True),
                                  legacy[columns].sort_values("mat_row").reset_index(drop=True),
                                  check_exact=True)
    normalized = legacy.set_index("mat_row").barcode.str.strip().str.upper().sort_index()
    pd.testing.assert_series_equal(frame.set_index("mat_row").barcode.sort_index(), normalized)


def extract():
    features, audits, energy, manifest = [], [], [], []
    for cohort, number, date, expected, directory in COHORTS:
        path = directory / f"{date}_batchdata_updated_struct_errorcorrect.mat"
        with h5py.File(path, "r") as file:
            batch = file["batch"]
            if batch["cycles"].shape[0] != expected:
                raise ValueError(f"Unexpected raw row count in batch {number}")
            rows = [row for row in range(expected) if number != 2 or row not in TAILS]
            for row, identity in identities(file, batch, number, rows).items():
                identity["barcode"] = identity["barcode"].strip().upper()
                key = dict(cohort=cohort, batch=number, batch_date=date, mat_row=row,
                           is_primary_source=number == 2, **identity)
                values, qc, cycles, reasons = process_cell(file, batch, key)
                if not key["barcode"] or not key["policy"].strip():
                    reasons.append("missing normalized barcode or readable policy")
                if not all(np.isfinite(values.get(name, np.nan)) for name in FEATURES):
                    reasons.append("missing or nonfinite early features")
                features.append(dict(key, **values, complete_cycles=len(cycles)))
                audits.append(dict(key, **qc, energy_cycles=len(cycles)))
                manifest.append(dict(key, raw_mat_file=str(path), reasons=reasons))
                energy.extend(cycles)
        print(f"{cohort}: processed {len(rows)} physical cells", flush=True)

    counts = Counter(row["barcode"] for row in manifest)
    source_barcodes = {row["barcode"] for row in manifest if row["batch"] != 9}
    external_barcodes = {row["barcode"] for row in manifest if row["batch"] == 9}
    overlap = source_barcodes & external_barcodes
    for feature, audit, member in zip(features, audits, manifest, strict=True):
        reasons = member.pop("reasons")
        barcode = member["barcode"]
        if counts[barcode] != 1:
            reasons.append("duplicate normalized physical barcode")
        if barcode in overlap:
            reasons.append("source–external barcode overlap")
        for record in (feature, audit, member):
            record.update(feature_eligible=not reasons, reasons="; ".join(reasons))

    frame = pd.DataFrame(features)
    source, external = frame.loc[frame.batch.ne(9)], frame.loc[frame.batch.eq(9)]
    compare_v1(source.loc[source.batch.eq(1)], "harmonized_source_features.csv")
    compare_v1(external, "harmonized_external_early_features.csv")
    print("Exact v1 numerical parity verified for Batch 1 and Attia.", flush=True)
    for name, data in ((SOURCE, source), (EXTERNAL, external), (QC, pd.DataFrame(audits)),
                       (ENERGY, pd.DataFrame(energy)), (MANIFEST, pd.DataFrame(manifest))):
        data.to_csv(HERE / name, index=False)
    protocol_hash = sha256(PROTOCOL)
    script_hash = sha256(Path(__file__).name)
    lock = {
        "version": 2, "phase": "4D.1", "early_mat_labels_inclusive": [10, 100],
        "source_outcomes_accessed": False, "external_outcomes_accessed": False,
        "models_fitted": False, "batch2_continuation_mat_rows_excluded": sorted(TAILS),
        "protocol_sha256": protocol_hash, "feature_script_sha256": script_hash,
        "source_features_sha256": sha256(SOURCE), "external_features_sha256": sha256(EXTERNAL),
        "sha256_by_file": {name: sha256(name) for name in
                           (PROTOCOL, Path(__file__).name, SOURCE, EXTERNAL, QC, ENERGY, MANIFEST)},
        "shared_reconstruction_sha256": sha256("../phase4c/reconstruct_features.py"),
        "eligible_barcodes_by_batch": {
            str(batch): sorted(group.loc[group.feature_eligible, "barcode"])
            for batch, group in frame.groupby("batch")
        },
    }
    (HERE / LOCK).write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    return frame, pd.DataFrame(audits)


def report(frame, audit):
    import matplotlib.pyplot as plt

    summary = (audit.assign(review_cell=audit.cycles_over_5pct_review.gt(0),
                            gap_cell=audit.gap_intervals.gt(0),
                            reset_cell=audit.negative_dt_intervals.gt(0),
                            jump_cell=audit.qd_jump_count.gt(0))
               .groupby("batch").agg(cells=("barcode", "size"), eligible=("feature_eligible", "sum"),
                                    review_cells=("review_cell", "sum"), review_cycles=("cycles_over_5pct_review", "sum"),
                                    gap_cells=("gap_cell", "sum"), gaps=("gap_intervals", "sum"),
                                    reset_cells=("reset_cell", "sum"), resets=("negative_dt_intervals", "sum"),
                                    jump_cells=("jump_cell", "sum"), jumps=("qd_jump_count", "sum")))
    print(summary.to_string())
    cols = ["max_charge_capacity_relative_error", "max_discharge_capacity_relative_error",
            "largest_time_gap_minutes", "max_adjacent_qd_change_ah", "max_identity_error"]
    print("\nBatch 2 maxima\n" + audit.loc[audit.batch.eq(2), cols].max().to_string())
    print("\nCells held\n" + audit.loc[~audit.feature_eligible, ["batch", "barcode", "reasons"]].to_string(index=False))
    print("\nLocked SHA-256\n" + json.dumps(json.loads((HERE / LOCK).read_text())["sha256_by_file"], indent=2))
    figures = HERE / "figures"
    figures.mkdir(exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, feature in zip(axes, FEATURES[:2], strict=True):
        labels, values = [], []
        for cohort, group in frame.groupby("cohort", sort=False):
            labels.append(cohort.replace("source_", "").replace("censored_", ""))
            values.append(group[feature].dropna())
        ax.boxplot(values)
        ax.set_xticks(range(1, len(labels) + 1), labels)
        ax.set_ylabel(feature.replace("_", " "))
    fig.savefig(figures / "phase4d_v2_early_feature_distributions.png", dpi=180)
    plt.close(fig)


def notebook():
    import nbformat as nbf
    from nbclient import NotebookClient

    filename = HERE / "20_harmonized_v2_protocol_and_features.ipynb"
    nb = nbf.v4.new_notebook(
        metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
        cells=[
            nbf.v4.new_markdown_cell(
                "# Phase 4D.1 v2 early feature lock\n"
                "The [amended protocol](HARMONIZED_TRANSFER_PROTOCOL_V2.md) defines the four cohorts. "
                "Extraction uses only MAT labels 10–100 and identity metadata."
            ),
            nbf.v4.new_code_cell("from harmonized_features_v2 import extract, report\nframe, audit = extract()"),
            nbf.v4.new_code_cell("report(frame, audit)"),
            nbf.v4.new_markdown_cell("![Primary early feature distributions](figures/phase4d_v2_early_feature_distributions.png)"),
        ],
    )
    NotebookClient(nb, timeout=1800, resources={"metadata": {"path": str(HERE)}}).execute()
    nbf.write(nb, filename)
    for cell in nb.cells:
        for output in cell.get("outputs", []):
            if output.output_type == "stream":
                print(output.text, end="")


if __name__ == "__main__":
    notebook()
