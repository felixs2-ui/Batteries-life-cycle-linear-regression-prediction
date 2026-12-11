"""Join metadata and early features; describe compatibility without outcomes."""
import hashlib
import json
from pathlib import Path

import h5py
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from reconstruct_features import RAW, early_trace, discharge_curve


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
FIG = HERE / "figures"
FIG.mkdir(exist_ok=True)


def hash_file(path):
    h = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    expected = pd.read_csv(PROJECT / "phase4b" / "external_download_manifest.csv").sha256.iloc[0]
    assert RAW.stat().st_size == 2601295745 and hash_file(RAW) == expected, "Raw file changed"
    portal = pd.read_csv(PROJECT / "phase4b" / "external_cell_independence_audit.csv")
    matlab = pd.read_csv(HERE / "mat_identity_metadata.csv", dtype={"channel": str, "barcode": str, "policy": str})
    assert len(matlab) == 45 and matlab.mat_row.is_unique
    matlab["channel_number"] = pd.to_numeric(matlab.channel, errors="coerce")
    cross = matlab.merge(portal, left_on="channel_number", right_on="channel", how="left", validate="one_to_one", suffixes=("_mat", "_portal"))
    cross["barcode_agrees"] = cross.barcode.eq(cross.portal_barcode)
    cross["physical_independence"] = np.where(
        cross.barcode_agrees & ~cross.original_barcode_overlap.fillna(True),
        "verified against local 121 by barcode, channel and official batch provenance", "unresolved")
    cross["mapping_status"] = np.where(cross.barcode_agrees, "channel and barcode agree", "unresolved channel/barcode conflict")
    portal_events = {5: "portal reports replacement attempt; exact disposition requires portal record review",
                     45: "portal reports interruption",
                     48: "portal reports successful replacement and interruption"}
    cross["portal_event_status"] = cross.channel_number.map(portal_events).fillna("no special event stated in Batch 9 summary")
    cross["source_note"] = "MATLAB metadata export uses matfile element indexing; author batch_analysis.m warns barcode assignment may be wrong; all pairs must be checked"
    cross.to_csv(HERE / "external_cell_identity_crosswalk.csv", index=False)
    missing_portal = portal.loc[~portal.channel.isin(cross.channel_number), ["portal_test_id", "channel", "portal_barcode"]]
    missing_portal.to_csv(HERE / "portal_records_absent_from_mat.csv", index=False)

    mapping = [
        {"system": "original Severson raw Arbin", "index": "raw Cycle_Index", "meaning": "0 is first discharge cycle per authors' cell_analysis.m", "evidence": "cell_analysis.m lines 44–45", "relation_to_frozen": "not directly accessible locally"},
        {"system": "original local processed CSV", "index": "cycle_index 0,1,...", "meaning": "processed cycle labels, includes anomalous cycle 0 in example", "evidence": "project1 summary_csv and curve_csv", "relation_to_frozen": "frozen labels 10 and 100 are these labels"},
        {"system": "Attia MAT summary", "index": "summary.cycle 1,2,...", "meaning": "ordinal k after code removes first and last raw cycle IDs", "evidence": "cell_analysis.m cycle_indices2=unique(Cycle_Index)(2:end-1); summary.cycle=(1:k)", "relation_to_frozen": "exact physical-cycle mapping to original local labels unresolved"},
        {"system": "Attia MAT per-cycle traces", "index": "cycles[k-1] in Python", "meaning": "k-th retained raw cycle; source discards first raw cycle and incomplete final cycle", "evidence": "cell_analysis.m loop", "relation_to_frozen": "candidate only until original local pipeline alignment verified"},
    ]
    pd.DataFrame(mapping).to_csv(HERE / "external_cycle_mapping_audit.csv", index=False)

    log = pd.read_csv(HERE / "external_logvariance_features.csv")
    energy = pd.read_csv(HERE / "external_energy_efficiency_features.csv")
    quality = pd.read_csv(HERE / "external_early_cycle_qc.csv")
    integrated = pd.read_csv(HERE / "external_energy_integration_audit.csv")
    features = cross[["mat_row", "channel_number", "barcode", "policy", "portal_test_id", "experiment_start", "mapping_status", "physical_independence"]].merge(log, on="mat_row").merge(energy, on="mat_row")
    features = features.merge(quality[["mat_row", "time_issue_cycles", "main_voltage_coverage"]], on="mat_row")
    # These are candidate numeric values only. We intentionally do not create
    # external_early_cycle_features.csv, the fully compatible model-input file.
    features.to_csv(HERE / "external_candidate_early_features.csv", index=False)
    exclusions = []
    for r in features.itertuples(index=False):
        reasons = []
        if r.mapping_status != "channel and barcode agree":
            reasons.append("identity crosswalk unresolved")
        if not r.main_voltage_coverage or not np.isfinite(r.log_variance_candidate):
            reasons.append("frozen voltage feature unavailable")
        if not r.complete_91_cycle_window:
            reasons.append("incomplete energy window")
        reasons.append("cycle-label equivalence to frozen local pipeline unverified")
        reasons.append("raw-Qd interpolation equivalence to original baseline unverified")
        reasons.append("integrated energy equivalence to original Wh summaries unverified")
        exclusions.append({"mat_row": r.mat_row, "portal_test_id": r.portal_test_id,
                           "primary_cohort_admitted": False, "reasons": "; ".join(reasons),
                           "exclusion_based_on_prediction_error": False})
    pd.DataFrame(exclusions).to_csv(HERE / "external_feature_exclusion_log.csv", index=False)

    train = pd.read_csv(PROJECT / "phase3" / "frozen_training_manifest.csv")
    components = pd.read_csv(PROJECT / "phase3" / "energy_efficiency_decomposition.csv")
    components = components.loc[components.paper_split.eq("Train"), ["cell_id", "coulombic_efficiency_mean", "voltage_efficiency_mean"]]
    train = train.merge(components, on="cell_id", validate="one_to_one")
    compare = [
        ("log_variance", "log_variance_candidate"),
        ("energy_efficiency_mean", "energy_efficiency_mean_candidate"),
        ("energy_efficiency_median", "energy_efficiency_median_candidate"),
        ("coulombic_efficiency_mean", "coulombic_efficiency_mean_candidate"),
        ("voltage_efficiency_mean", "voltage_efficiency_mean_candidate"),
    ]
    shift = []
    for old, new in compare:
        x = train[old].dropna()
        y = features[new].dropna()
        scale = x.std(ddof=1)
        shift.append({"feature": old, "training_n": len(x), "attia_candidate_n": len(y),
                      "training_mean": x.mean(), "training_median": x.median(), "training_sd": scale,
                      "attia_candidate_mean": y.mean(), "attia_candidate_median": y.median(), "attia_candidate_sd": y.std(ddof=1),
                      "mean_difference_in_training_sd": (y.mean() - x.mean()) / scale if scale > 0 else np.nan,
                      "training_min": x.min(), "training_max": x.max(),
                      "attia_below_training_min": int((y < x.min()).sum()), "attia_above_training_max": int((y > x.max()).sum()),
                      "attia_missing": int(features[new].isna().sum()),
                      "status": "candidate-only; frozen feature equivalence not established"})
    pd.DataFrame(shift).to_csv(HERE / "external_predictor_shift_candidates.csv", index=False)
    features.groupby("policy", dropna=False)[[new for _, new in compare]].agg(["count", "mean", "median", "std"]).to_csv(HERE / "external_policy_feature_distributions.csv")
    features[[new for _, new in compare]].corr().to_csv(HERE / "external_candidate_feature_correlations.csv")

    # Early-window alignment of the one anomalous-length MAT row is tested
    # against raw cycles 1–100 only. No terminal capacity is accessed.
    with h5py.File(RAW, "r") as f:
        batch = f["batch"]
        summary = f[batch["summary"][31, 0]]
        cycles = f[batch["cycles"][31, 0]]
        row31 = []
        for name, field in (("QCharge", "Qc"), ("QDischarge", "Qd")):
            early_summary = np.asarray(summary[name][0, :100])
            early_raw_max = np.array([np.nanmax(early_trace(f, cycles, field, j)) for j in range(100)])
            row31.append({"mat_row": 31, "quantity": name, "summary_length": summary[name].size,
                          "cycle_label_length": summary["cycle"].size,
                          "early_raw_cycles_compared": 100,
                          "max_early_absolute_difference_ah": float(np.max(np.abs(early_summary - early_raw_max))),
                          "early_alignment": "verified" if np.allclose(early_summary, early_raw_max, atol=1e-12) else "unresolved",
                          "full_life_alignment": "unresolved; not assessed in Phase 4C.1"})
        # Representative curves, strictly labels 10 and 100.
        curves = []
        for j in (9, 99):
            i = early_trace(f, cycles, "I", j)
            v = early_trace(f, cycles, "V", j)
            qd = early_trace(f, cycles, "Qd", j)
            curve, _, _, _, _ = discharge_curve(i, v, qd)
            curves.append(curve)
    pd.DataFrame(row31).to_csv(HERE / "row31_early_alignment_audit.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    vgrid = np.linspace(2.8, 3.5, 1000)
    axes[0].plot(vgrid, curves[0], label="cycle 10")
    axes[0].plot(vgrid, curves[1], label="cycle 100")
    axes[0].set(xlabel="Voltage (V)", ylabel="Discharge capacity (Ah)", title="MAT row 31: early discharge curves")
    axes[0].legend()
    axes[1].plot(vgrid, curves[1] - curves[0])
    axes[1].set(xlabel="Voltage (V)", ylabel="ΔQ (Ah)", title="Cycle 100 − cycle 10")
    fig.tight_layout()
    fig.savefig(FIG / "representative_early_curves.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, (old, new) in zip(axes, compare[:2]):
        ax.hist(train[old], bins=10, alpha=.6, label="Train 40")
        ax.hist(features[new].dropna(), bins=10, alpha=.6, label="Attia candidates")
        ax.set(title=old, xlabel="Feature value", ylabel="Cells")
        ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "candidate_predictor_shift.png", dpi=160)
    plt.close(fig)

    protocol = HERE / "TRANSFERABILITY_PROTOCOL.md"
    frozen = [PROJECT / "phase3" / "frozen_external_model_coefficients.csv",
              PROJECT / "phase3" / "frozen_training_manifest.csv",
              PROJECT / "phase4a" / "exploratory_seven_feature_coefficients.csv",
              PROJECT / "phase4a" / "exploratory_seven_feature_preprocessing.csv"]
    manifest = {
        "phase": "4C.0–4C.1", "decision": "Phase 4C.2 blocked",
        "raw_file": {"path": str(RAW.relative_to(PROJECT)), "sha256": expected},
        "protocol": {"path": protocol.name, "sha256": hash_file(protocol)},
        "frozen_artifacts": [{"path": str(p.relative_to(PROJECT)), "sha256": hash_file(p)} for p in frozen],
        "analysis_code": [{"path": p.name, "sha256": hash_file(p)} for p in (HERE / "extract_identity_metadata.m", HERE / "reconstruct_features.py", HERE / "finalize_audit.py", HERE / "make_notebooks.py")],
        "eligible_primary_cell_ids": [], "candidate_mat_rows": 45,
        "random_seed_reserved_for_future_outcome_analysis": 20261207,
        "evaluation_metric_reserved": "paired cycle-scale RMSE_B minus RMSE_A",
        "exclusion_rules": "identity/cycle/voltage/energy equivalence gates in TRANSFERABILITY_PROTOCOL.md; no exclusion based on prediction error",
        "outcome_exposure": "Prior portal capacity plots and two row-31 terminal capacity entries (each 0.0 Ah) incidentally viewed; no lifetime labels or errors extracted",
    }
    (HERE / "analysis_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Crosswalk agreements:", int(cross.barcode_agrees.sum()), "/ 45")
    print("Portal-only records:", len(missing_portal))
    print("Candidate features:", len(features), "Primary admitted:", 0)
    print("Row31 early alignment max difference:", max(x["max_early_absolute_difference_ah"] for x in row31))


if __name__ == "__main__":
    main()
