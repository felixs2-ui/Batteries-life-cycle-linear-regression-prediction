"""Outcome-blind Phase 4B.1 audit of the official Attia Batch 9 file.

Run from any directory. This script never dereferences batch/cycle_life.
"""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import h5py
import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
RAW = HERE / "external_data" / "2019-01-24_batchdata_updated_struct_errorcorrect.mat"
SOURCE = "https://data.matr.io/1/projects/5d80e633f405260001c0b60a/batches/5dcef1fe110002c7215b2c94"
DOWNLOAD = "https://data.matr.io/1/api/v1/file/5dcef152110002c7215b2c90/download"
EXPECTED_BYTES = 2601295745
PORTAL_IDS = """8:EL150800767956 33:EL150800768020 32:EL150800767958 12:EL150800768005 36:EL150800719247 15:EL150800767943 21:EL150800769428 14:EL150800767970 46:EL150800769584 20:EL150800769461 11:EL150800770294 22:EL150800769455 29:EL150800767925 44:EL150800769468 17:EL150800767959 18:EL150800767930 1:EL150800769570 45:EL150800769426 42:EL150800769458 25:EL150800769429 27:EL150800768021 19:EL150800716817 23:EL150800769457 35:EL150800719444 48:EL150800769414 24:EL150800769471 9:EL150800767976 28:EL150800768014 47:EL150800767945 37:EL150800769645 31:EL150800768023 3:EL150800769396 26:EL150800769470 39:EL150800769574 40:EL150800769460 10:EL150800769633 34:EL150800767979 41:EL150800769604 43:EL150800769427 30:EL150800767181 13:EL150800767995 7:EL150800767966 16:EL150800767941 2:EL150800767228 6:EL150800767197 38:EL150800769644"""


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def save(name, rows):
    pd.DataFrame(rows).to_csv(HERE / name, index=False)


def main():
    assert RAW.stat().st_size == EXPECTED_BYTES, "Incomplete official file"
    save("external_download_manifest.csv", [{
        "source_url": DOWNLOAD, "source_page": SOURCE, "filename": RAW.name,
        "file_size_bytes": RAW.stat().st_size, "sha256": digest(RAW),
        "download_date_local": datetime.now(ZoneInfo("America/Chicago")).date().isoformat(), "dataset_version": "2021-06-16 portal update",
        "license": "CC BY 4.0 (official portal notice)",
        "publication": "Attia et al., Nature 2020, doi:10.1038/s41586-020-1994-5",
        "batch": "Batch9, start 2019-01-24", "original_preserved": True,
    }])
    original = pd.read_csv(PROJECT.parent / "cell_features_batch1.csv", usecols=["cell_id", "barcode"])
    original_barcodes = set(original.barcode.dropna().astype(str))
    original_ids = set(original.cell_id.astype(str))
    portal = []
    for item in PORTAL_IDS.split():
        channel, barcode = item.split(":")
        channel = int(channel)
        portal.append({
            "portal_test_id": f"2019-01-29_batch9pt2_CH48" if channel == 48 else f"2019-01-24_batch9_CH{channel}",
            "channel": channel, "portal_barcode": barcode,
            "experiment_start": "2019-01-29" if channel == 48 else "2019-01-24",
            "original_barcode_overlap": barcode in original_barcodes,
            "original_test_id_overlap": f"2019-01-24_batch9_CH{channel}" in original_ids,
            "classification": "independent portal record; MAT-row link unverified",
            "evidence": "Official Batch9 test page barcode and date; distinct from 121 local original barcodes; 45 MAT rows lack decoded row-to-channel crosswalk",
            "source_page": SOURCE,
        })
    assert len(portal) == 46 and len(set(x["portal_barcode"] for x in portal)) == 46
    save("external_cell_independence_audit.csv", portal)

    schema, quality = [], []
    with h5py.File(RAW, "r") as f:
        batch = f["batch"]
        assert batch["summary"].shape == (45, 1)
        for name, ds in batch.items():
            schema.append({"location": "batch/" + name, "shape": str(ds.shape),
                           "dtype": str(ds.dtype), "field_exists": True,
                           "meaning_verified": name in ("summary", "cycles", "policy_readable", "Vdlin"),
                           "notes": "Outcome values not opened" if name == "cycle_life" else "MATLAB object references"})
        grid = np.asarray(f[batch["Vdlin"][0, 0]]).ravel()
        schema.append({"location": "batch/Vdlin first value", "shape": str(grid.shape),
                       "dtype": str(grid.dtype), "field_exists": True, "meaning_verified": True,
                       "notes": f"Descending voltage grid {grid[0]:.3f}–{grid[-1]:.3f} V; differs from local 2.8–3.5 V grid"})
        for i in range(45):
            summary = f[batch["summary"][i, 0]]
            cycles = f[batch["cycles"][i, 0]]
            if i == 0:
                for name, ds in summary.items():
                    schema.append({"location": "summary/" + name, "shape": "per-cell variable length",
                                   "dtype": str(ds.dtype), "field_exists": True, "meaning_verified": name in ("cycle", "QCharge", "QDischarge"),
                                   "notes": "No charge/discharge energy summary fields"})
                for name, ds in cycles.items():
                    schema.append({"location": "cycles/" + name, "shape": "per-cell per-cycle references",
                                   "dtype": str(ds.dtype), "field_exists": True, "meaning_verified": name in ("V", "I", "Qd", "Qc", "Qdlin", "t"),
                                   "notes": "Time unit and phase segmentation require separate verification"})
            labels = np.asarray(summary["cycle"]).ravel()
            early = (labels >= 10) & (labels <= 100)
            qd_raw = np.asarray(summary["QDischarge"]).ravel()
            qc_raw = np.asarray(summary["QCharge"]).ravel()
            aligned = len(qd_raw) == len(labels) == len(qc_raw)
            qd = qd_raw[early] if aligned else np.array([])
            qc = qc_raw[early] if aligned else np.array([])
            early_labels = labels[early]
            curve_ok = []
            for label in (10, 100):
                positions = np.where(labels == label)[0]
                if len(positions) != 1 or int(positions[0]) >= cycles["V"].shape[0]:
                    curve_ok.append(False)
                    continue
                j = int(positions[0])
                curve_ok.append(all(f[cycles[field][j, 0]].size > 1 for field in ("I", "V", "t", "Qd", "Qdlin")))
            quality.append({
                "mat_row": i, "portal_cell_crosswalk": "unresolved", "total_summary_rows": len(labels),
                "qdischarge_rows": len(qd_raw), "qcharge_rows": len(qc_raw), "summary_lengths_aligned": aligned,
                "cycles_10_100_count": len(early_labels), "complete_10_100_labels": bool(np.array_equal(early_labels, np.arange(10, 101))),
                "duplicate_cycle_labels": int(len(labels) - len(np.unique(labels))),
                "nonpositive_or_nonfinite_Qdis_10_100": int(np.count_nonzero(~np.isfinite(qd) | (qd <= 0))) if aligned else np.nan,
                "nonpositive_or_nonfinite_Qchg_10_100": int(np.count_nonzero(~np.isfinite(qc) | (qc <= 0))) if aligned else np.nan,
                "cycle10_trace_present": bool(curve_ok[0]), "cycle100_trace_present": bool(curve_ok[1]),
                "energy_qc_status": "not verified: no energy summaries; V/I/t integration equivalence pending",
                "cycle_label_status": "portal says first inconsistent cycle removed; local index mapping not locked",
                "outcome_accessed": False,
            })
    save("external_raw_schema_audit.csv", schema)
    save("external_measurement_quality_audit.csv", quality)

    save("external_experimental_compatibility.csv", [
        {"item": "chemistry/cell", "original": "A123 APR18650M1A LFP/graphite 1.1 Ah", "external": "A123 APR18650M1A LFP/graphite 1.1 Ah", "status": "compatible", "evidence": "Official MATR project descriptions"},
        {"item": "temperature", "original": "30 C chamber", "external": "30 C chamber", "status": "compatible at setpoint", "evidence": "Official MATR project descriptions"},
        {"item": "charge policy", "original": "72 one- or two-step fast-charge policies", "external": "224 six-step fixed 10-minute policies; Batch9 uses 9", "status": "different protocol; transfer study required", "evidence": "Official MATR descriptions and frozen Phase 3 protocol"},
        {"item": "discharge", "original": "4C to 2.0 V", "external": "4C to 2.0 V (portal level)", "status": "provisionally compatible", "evidence": "Official MATR descriptions; cell schedules not crosschecked"},
        {"item": "cycle indexing", "original": "local processed cycle index 10 and 100", "external": "MAT summary starts at 1; portal reports first inconsistent cycle removed", "status": "mapping unresolved", "evidence": "MAT summary and official Batch9 notes"},
        {"item": "lifetime endpoint", "original": "first Qdis < 0.88 Ah", "external": "cycled to failure; exact stored endpoint not verified", "status": "unverified", "evidence": "Official Batch9 notes; outcome values sealed"},
        {"item": "voltage grid", "original": "1,000 points 2.8–3.5 V", "external": "stored Vdlin: 1,000 points 2.0–3.5 V", "status": "re-interpolation required", "evidence": "Local extraction notebook and MAT Vdlin"},
    ])
    save("external_feature_reproduction_audit.csv", [
        {"feature": "log_variance", "raw_fields": "cycles/V, cycles/Qd, cycles/Qdlin, batch/Vdlin", "status": "not reproduced", "reason": "External stored grid differs; exact local 2.8–3.5 V interpolation and cycle labels not verified"},
        {"feature": "energy_efficiency_mean", "raw_fields": "cycles/I, cycles/V, cycles/t", "status": "not reproduced", "reason": "No energy summary; time unit and phase segmentation/integration equivalence unverified"},
        {"feature": "energy_efficiency_median", "raw_fields": "cycles/I, cycles/V, cycles/t", "status": "not reproduced", "reason": "Same energy reconstruction gate as mean"},
        {"feature": "coulombic_efficiency_mean", "raw_fields": "summary/QDischarge, summary/QCharge", "status": "not reproduced", "reason": "Cycle label mapping and phase conventions not locked"},
        {"feature": "voltage_efficiency_mean", "raw_fields": "summary/QDischarge, summary/QCharge; cycles/I,V,t", "status": "not reproduced", "reason": "Requires verified energy integration and capacities"},
        {"feature": "seven-feature Lasso", "raw_fields": "all seven frozen fields", "status": "not reproduced", "reason": "Resistance pulse timing and other measurements not confirmed equivalent"},
    ])
    save("external_cohort_eligibility.csv", [{
        "cohort": "Attia Batch9", "class": "B", "decision": "Independent cohort prospect requiring separately specified transferability experiment",
        "physical_independence": "46 portal barcodes do not match any of 121 local barcodes; 45 MAT rows not crosswalked individually",
        "experimental_compatibility": "fails direct replication gate: six-step vs original one/two-step charging",
        "feature_reproducibility": "not established", "lifetime_endpoint": "not established",
        "usage_terms": "CC BY 4.0", "frozen_model_artifacts": "present and training coefficients reproduced",
        "outcome_values_used": False, "portal_capacity_graphs_visible_during_id_audit": True,
        "phase4b_2_allowed": False,
    }])
    artifacts = [
        PROJECT / "phase3" / "frozen_external_model_coefficients.csv",
        PROJECT / "phase3" / "frozen_training_manifest.csv",
        PROJECT / "phase4a" / "exploratory_seven_feature_coefficients.csv",
        PROJECT / "phase4a" / "exploratory_seven_feature_preprocessing.csv",
    ]
    manifest = {
        "phase": "4B.1", "decision": "B", "mat_lifetime_field_accessed": False,
        "portal_capacity_graphs_visible_during_id_audit": True,
        "external_outcome_values_extracted_or_used": False,
        "official_input": {"path": str(RAW.relative_to(HERE)), "sha256": digest(RAW), "bytes": RAW.stat().st_size},
        "model_artifacts": [{"path": str(p.relative_to(PROJECT)), "sha256": digest(p)} for p in artifacts],
        "frozen_predictors": {
            "log_variance": "log10 population variance of Qdis,100(V)-Qdis,10(V), 1000-point 2.8–3.5 V grid, Ah",
            "energy_efficiency_mean": "arithmetic mean of 91 per-cycle Edis/Echg ratios, cycles 10–100, Wh/Wh",
            "energy_efficiency_median": "median of the same 91 ratios",
        },
        "eligible_mat_cell_ids": [], "eligible_reason": "No direct validation permitted under class B gate",
        "analysis_code": {"path": "build_phase4b_1.py", "sha256": digest(Path(__file__))},
        "random_seed": None, "random_seed_reason": "No bootstrap or stochastic analysis in Phase 4B.1",
        "exclusion_rules": "No cells excluded for prediction; direct scoring is stopped for whole cohort by protocol incompatibility",
        "primary_evaluation_metric_if_future_A_cohort": "paired cycle-scale RMSE difference, two-predictor minus baseline, with battery bootstrap 95% interval",
    }
    (HERE / "analysis_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Wrote outcome-blind Phase 4B.1 audit tables.")
    print("Summary:", pd.DataFrame(quality)[["complete_10_100_labels", "cycle10_trace_present", "cycle100_trace_present"]].sum().to_dict())


if __name__ == "__main__":
    main()
