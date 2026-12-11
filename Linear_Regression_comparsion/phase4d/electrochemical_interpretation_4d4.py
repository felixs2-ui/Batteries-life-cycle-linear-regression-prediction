"""Reproduce Phase 4D.4 using only locked upstream tables."""
import hashlib
import json
import platform
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
KEY = ["batch", "mat_row", "barcode", "policy"]
E, Q, V = ["mean_" + kind + "_efficiency" for kind in ("energy", "coulombic", "voltage")]
CHG, DIS, GAP = "mean_charge_voltage_v", "mean_discharge_voltage_v", "mean_voltage_gap_v"
X, Y = "log_variance", "observed_log10"
FEATURES = [E, V, Q, CHG, DIS]
DIAGNOSTIC = "post-hoc descriptive diagnostic"
LEGACY = "../phase3/phase3_cycle_efficiency.csv"
TABLES = [
    "harmonized_v2_efficiency_decomposition_summary.csv",
    "harmonized_v2_domain_shift_analysis.csv",
    "harmonized_v2_policy_electrochemistry.csv",
    "harmonized_v2_residual_efficiency_diagnostics.csv",
]
FIGURES = ["figures/phase4d_v2_" + name + ".png" for name in (
    "efficiency_decomposition_shift", "policy_electrochemistry", "residual_diagnostic_4d4"
)]
NOTEBOOK = "23_harmonized_v2_electrochemical_interpretation.ipynb"
REPORT = "RESEARCH_REPORT_PHASE4D_4_V2.md"
LOG = "electrochemical_interpretation_4d4_run.log"


def sha(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def verify_upstream():
    earlier = "analysis_manifest_v2.json"
    later = "analysis_manifest_v2_phase4d3.json"
    m2, m3 = [json.loads((ROOT / name).read_text(encoding="utf-8"))
              for name in (earlier, later)]
    # Check every recorded artifact, including files referenced outside phase4d.
    expected = {}
    for mapping in (m2["sha256_by_file"], m3["upstream_sha256_by_file"],
                    m3["sha256_by_file"]):
        for name, digest in mapping.items():
            if name in expected and expected[name] != digest:
                raise ValueError(f"Upstream manifests disagree on {name}")
            expected[name] = digest
    for name, digest in expected.items():
        if sha(name) != digest:
            raise ValueError(f"Upstream SHA-256 mismatch for {name}")
    return expected | {later: sha(later), LEGACY: sha(LEGACY)}


def read(name):
    return pd.read_csv(ROOT / name)


def summarize_cycles():
    cohort = read("harmonized_v2_cohort_manifest.csv")
    eligible = cohort.loc[cohort.feature_eligible, KEY]
    cycles = read("harmonized_v2_cycle_energy.csv").merge(
        eligible, on=KEY, validate="many_to_one")
    pairs = ["charge_capacity_integrated_ah", "discharge_capacity_integrated_ah",
             "charge_energy_candidate_wh", "discharge_energy_candidate_wh"]
    qc, qd, ec, ed = (cycles[col] for col in pairs)
    if not cycles.valid_integrals.all() or not np.isfinite(cycles[pairs]).all().all() or not (
        cycles[pairs] > 0
    ).all().all():
        raise ValueError("Eligible cell with invalid cycle integrals")
    cycles = cycles.assign(**{E: ed / ec, Q: qd / qc, CHG: ec / qc, DIS: ed / qd})
    cycles[V] = cycles[DIS] / cycles[CHG]
    cycles[GAP] = cycles[CHG] - cycles[DIS]
    for name, original in [(E, "energy_efficiency"), (Q, "coulombic_efficiency"),
                           (V, "voltage_efficiency")]:
        np.testing.assert_allclose(cycles[name], cycles[original], atol=1e-12, rtol=0)
    cycles["identity_abs_error"] = (cycles[E] - cycles[Q] * cycles[V]).abs()
    if cycles.identity_abs_error.max() > 1e-10:
        raise ValueError("Energy-efficiency identity does not reconcile")
    groups = cycles.groupby(KEY)
    for _, group in groups:
        if sorted(group.cycle_label) != list(range(10, 101)):
            raise ValueError("Eligible cell without exactly cycles 10–100")
    cell = groups[FEATURES + [GAP]].mean()
    cell["n_cycles"] = groups.size()
    cell["n_eta_q_gt_one"] = cycles[Q].gt(1).groupby([cycles[k] for k in KEY]).sum()
    cell["max_eta_q"] = groups[Q].max()
    cell["max_identity_abs_error"] = groups.identity_abs_error.max()
    cell["cycle_qv_population_covariance"] = cell[E] - cell[Q] * cell[V]
    cell = cell.reset_index()
    if cell.groupby("batch").size().to_dict() != {1: 45, 2: 43, 3: 46, 9: 45}:
        raise ValueError("Unexpected cohort counts")
    all_features = pd.concat([read("harmonized_source_v2_features.csv"),
                              read("harmonized_external_v2_early_features.csv")])
    all_features = all_features.loc[all_features.feature_eligible, KEY + [X, E, V, Q]]
    cell = cell.merge(all_features, on=KEY, validate="one_to_one", suffixes=("", "_locked"))
    for name in [E, V, Q]:
        np.testing.assert_allclose(cell[name], cell.pop(name + "_locked"), atol=1e-12, rtol=0)
    train = read("harmonized_v2_frozen_training_manifest.csv")
    predictions = read("harmonized_v2_external_predictions.csv")
    source = cell.loc[cell.batch.eq(2)].merge(
        train[KEY + [X, E, "log_life", "first_crossing_cycle"]], on=KEY,
        validate="one_to_one", suffixes=("", "_locked")).rename(columns={"log_life": Y})
    external = cell.loc[cell.batch.eq(9)].merge(
        predictions[KEY + [X, E, Y, "first_crossing_cycle", "predicted_log10_A",
                           "predicted_log10_B", "predicted_cycles_A", "predicted_cycles_B",
                           "cycle_error_A", "cycle_error_B", "log_variance_domain"]],
        on=KEY, validate="one_to_one", suffixes=("", "_locked"))
    if len(cell) != 179 or len(source) != 43 or len(external) != 45 or not predictions.evaluation_eligible.all():
        raise ValueError("Cell identity or frozen evaluation eligibility mismatch")
    for frame in [source, external]:
        for name in [X, E]:
            np.testing.assert_allclose(frame[name], frame.pop(name + "_locked"), atol=1e-12, rtol=0)
    cell = cell.merge(pd.concat([source, external])[KEY + [Y, "first_crossing_cycle"]],
                      on=KEY, how="left", validate="one_to_one")
    return cell, source, external


def variance_decomposition(group):
    # Expand the product of cell-level means around their cohort means.
    q, v = group[Q], group[V]
    dq, dv = q - q.mean(), v - v.mean()
    terms = pd.DataFrame({
        "q_linear": v.mean() * dq,
        "v_linear": q.mean() * dv,
        "qv_interaction": dq * dv,
        "within_cycle_qv_covariance": group.cycle_qv_population_covariance,
    })
    np.testing.assert_allclose(terms.sum(axis=1) + q.mean() * v.mean(), group[E], atol=1e-14)
    var_e = group[E].var()
    row = {"energy_variance": var_e}
    for name in terms:
        row[f"{name}_variance"] = terms[name].var()
        row[f"{name}_variance_share"] = terms[name].cov(group[E]) / var_e
    np.testing.assert_allclose(sum(row[f"{name}_variance_share"] for name in terms), 1)
    for i, left in enumerate(terms):
        for right in terms.columns[i + 1:]:
            row[f"twice_cov_{left}__{right}"] = 2 * terms[left].cov(terms[right])
    for name in FEATURES:
        for target in [E, X, Y]:
            if name != target:
                row[f"pearson_{name}__{target}"] = group[name].corr(group[target])
    return row


def decomposition_table(cell, source, external):
    batches = cell.groupby("batch").agg(
        n_cells=(Q, "size"), n_cycles=("n_cycles", "sum"),
        n_eta_q_gt_one=("n_eta_q_gt_one", "sum"), max_eta_q=("max_eta_q", "max"),
        max_identity_abs_error=("max_identity_abs_error", "max")).reset_index()
    legacy = read(LEGACY).coulombic_efficiency.dropna()
    legacy_row = pd.DataFrame([{"batch": np.nan, "n_cells": np.nan,
                               "n_cycles": len(legacy), "n_eta_q_gt_one": legacy.gt(1).sum(),
                               "max_eta_q": legacy.max()}])
    cohort = pd.concat([batches, legacy_row], ignore_index=True)
    cohort["row_type"] = ["batch"] * len(batches) + ["phase3_old_json"]
    contrast = pd.DataFrame([{"batch": frame.batch.iloc[0], "row_type": "variance_decomposition",
                              "n_cells": len(frame), **variance_decomposition(frame)}
                             for frame in [source, external]])
    table = pd.concat([cell.assign(row_type="cell", n_cells=1), cohort, contrast], ignore_index=True)
    table["eta_q_gt_one_fraction"] = table.n_eta_q_gt_one / table.n_cycles
    return table


def frozen_contrasts(source, external):
    coef = read("harmonized_v2_frozen_model_coefficients.csv").pivot(
        index="term", columns="model", values="coefficient")
    dx = coef.loc[X, "Model B"] - coef.loc[X, "Model A"]
    be = coef.loc[E, "Model B"]
    external["centered_log_delta_x"] = dx * (external[X] - source[X].mean())
    external["centered_log_delta_energy"] = be * (external[E] - source[E].mean())
    offset = coef.loc["intercept", "Model B"] - coef.loc["intercept", "Model A"]
    offset += dx * source[X].mean() + be * source[E].mean()
    external["log_delta_B_minus_A"] = external.predicted_log10_B - external.predicted_log10_A
    np.testing.assert_allclose(external.log_delta_B_minus_A,
                               offset + external.centered_log_delta_x + external.centered_log_delta_energy,
                               atol=1e-12)
    external["cycle_prediction_delta_B_minus_A"] = external.predicted_cycles_B - external.predicted_cycles_A
    external["residual_A_observed_minus_predicted"] = external[Y] - external.predicted_log10_A
    for model in ["A", "B"]:
        np.testing.assert_allclose(external[f"predicted_cycles_{model}"] - external.first_crossing_cycle,
                                   external[f"cycle_error_{model}"], atol=1e-10)


def error_summary(frame):
    row = {}
    for model in ["A", "B"]:
        error = frame[f"cycle_error_{model}"]
        row.update({f"cycle_bias_{model}": error.mean(), f"cycle_rmse_{model}": np.sqrt((error**2).mean()),
                    f"cycle_sse_{model}": (error**2).sum()})
    for metric in ["cycle_rmse", "cycle_sse", "cycle_bias"]:
        row[metric + "_B_minus_A"] = row[f"{metric}_B"] - row[f"{metric}_A"]
    return row


def domain_table(source, external):
    rows = []
    for name in [X, *FEATURES, GAP, Y]:
        s, e = source[name], external[name]
        lo, hi = s.min(), s.max()
        rows.append({"row_type": "marginal", "feature": name, "source_n": len(s), "external_n": len(e),
                     "source_mean": s.mean(), "source_sd": s.std(), "source_min": lo, "source_max": hi,
                     "external_mean": e.mean(), "external_sd": e.std(), "external_min": e.min(),
                     "external_max": e.max(), "mean_shift": e.mean() - s.mean(),
                     "shift_in_source_sd": (e.mean() - s.mean()) / s.std(),
                     "external_below_source_min": e.lt(lo).sum(), "external_above_source_max": e.gt(hi).sum()})
    dimensions = [X, E]
    s, e = source[dimensions], external[dimensions]
    inverse_cov = np.linalg.inv(s.cov().to_numpy())

    def distances(centered):
        return np.sqrt(np.einsum("ij,jk,ik->i", centered, inverse_cov, centered))

    s_distance = distances((s - s.mean()).to_numpy())
    e_distance = distances((e - s.mean()).to_numpy())
    outside = ((e < s.min()) | (e > s.max())).any(axis=1)
    rows.append({"row_type": "joint", "feature": f"{X} + {E}",
                 "source_n": len(s), "external_n": len(e),
                 "centroid_mahalanobis_distance": distances((e.mean() - s.mean()).to_numpy()[None, :])[0],
                 "source_max_mahalanobis_distance": s_distance.max(),
                 "external_mean_mahalanobis_distance": e_distance.mean(),
                 "external_max_mahalanobis_distance": e_distance.max(),
                 "external_beyond_source_max_mahalanobis": (e_distance > s_distance.max()).sum(),
                 "external_outside_source_rectangle": outside.sum()})
    contrasts = ["centered_log_delta_x", "centered_log_delta_energy", "log_delta_B_minus_A",
                 "cycle_prediction_delta_B_minus_A"]
    for name, group in [("all", external), *external.groupby("log_variance_domain")]:
        rows.append({"row_type": DIAGNOSTIC, "feature": name, "external_n": len(group),
                     **error_summary(group), **group[contrasts].mean().to_dict()})
    return pd.DataFrame(rows)


def policy_table(external):
    rows = []
    cell_fields = [*FEATURES, GAP, X, "centered_log_delta_x", "centered_log_delta_energy",
                   "log_delta_B_minus_A", "cycle_prediction_delta_B_minus_A"]
    for policy, group in external.groupby("policy"):
        life = group.first_crossing_cycle
        longest = group.loc[life.idxmax()]
        rows.append({"analysis": DIAGNOSTIC, "policy": policy, "n": len(group),
                     "life_mean": life.mean(), "life_min": life.min(), "life_max": life.max(),
                     **group[cell_fields].mean().to_dict(), **error_summary(group),
                     "min_cycle_error_B": group.cycle_error_B.min(),
                     **{f"longest_cell_{col}": longest[col] for col in
                        ["mat_row", "first_crossing_cycle", "predicted_cycles_A", "predicted_cycles_B",
                         "cycle_error_A", "cycle_error_B", *cell_fields]}})
    table = pd.DataFrame(rows)
    if len(table) != 9 or not table.n.eq(5).all():
        raise ValueError("Unexpected Attia policy counts")
    old = read("harmonized_v2_external_policy_metrics.csv")
    locked = old.loc[old.metric.eq("cycle_rmse")].set_index("policy").loc[table.policy]
    np.testing.assert_allclose(table[["cycle_rmse_A", "cycle_rmse_B"]], locked[["model_A", "model_B"]])
    return table


def residual_table(external):
    response = "residual_A_observed_minus_predicted"
    columns = FEATURES + [response]
    between = external.groupby("policy")[columns].mean()
    within = external[columns] - external.groupby("policy")[columns].transform("mean")
    rows = []
    for scope, policy, frame in [
        ("pooled_cells", "", external), ("within_policy_centered", "", within),
        ("between_policy_means", "", between),
        *(("individual_policy", name, group) for name, group in external.groupby("policy")),
    ]:
        for name in FEATURES:
            rows.append({"analysis": DIAGNOSTIC, "scope": scope, "policy": policy, "feature": name,
                         "response": response, "n_points": len(frame),
                         "n_policies": 1 if policy else len(between),
                         "pearson_r": frame[name].corr(frame[response]),
                         "spearman_r": frame[name].rank().corr(frame[response].rank())})
    return pd.DataFrame(rows)


def plot_results(source, external, decomposition, shift, policies, residuals):
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    source_color, external_color = "#275a84", "#bc5530"
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4), layout="constrained")
    ax = axes[0]
    for frame, label, color in [(source, "Severson B2", source_color), (external, "Attia B9", external_color)]:
        ax.scatter(frame[X], frame[E], label=label, alpha=.75, color=color, s=22)
    ax.add_patch(Rectangle((source[X].min(), source[E].min()), source[X].max()-source[X].min(),
                           source[E].max()-source[E].min(), fill=False, linestyle="--", edgecolor=source_color))
    ax.set(xlabel="Discharge-capacity log variance", ylabel="Mean energy efficiency",
           title="Frozen feature space")
    ax.legend(frameon=False)
    ax = axes[1]
    contrasts = decomposition.loc[decomposition.row_type.eq("variance_decomposition")]
    positions = np.arange(4)
    for i, (_, row) in enumerate(contrasts.iterrows()):
        values = [row[f"{term}_variance_share"] for term in
                  ["v_linear", "q_linear", "qv_interaction", "within_cycle_qv_covariance"]]
        ax.bar(positions + (i - .5) * .34, 100 * np.array(values), width=.34,
               color=[source_color, external_color][i])
    ax.set_xticks(positions, ["Voltage", "Charge", "Product\ninteraction", "Within-cell\ncovariance"])
    ax.set(ylabel="Share of energy-efficiency variance (%)", title="Signed covariance allocation")
    ax.axhline(0, color=".4", lw=.7)
    ax = axes[2]
    marg = shift.loc[shift.row_type.eq("marginal")]
    ax.barh(["log variance", "Energy eff.", "Voltage eff.", "Coulombic eff.",
             "Charge V", "Discharge V", "Voltage gap", "log life"],
            marg.shift_in_source_sd, color=external_color)
    ax.axvline(0, color=".4", lw=.7)
    ax.invert_yaxis()
    ax.set(xlabel="Attia − Severson (source SD)", title="Marginal distribution shifts")
    fig.savefig(ROOT / FIGURES[0], dpi=170)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(15, 5.4), sharey=True, layout="constrained")
    y = np.arange(len(policies))
    axes[0].errorbar(policies.life_mean, y,
                     xerr=[policies.life_mean-policies.life_min, policies.life_max-policies.life_mean],
                     fmt="o", color=source_color, capsize=3)
    axes[0].set(xlabel="Observed life (cycles)", title="Mean and range")
    axes[0].set_yticks(y, policies.policy)
    axes[0].invert_yaxis()
    for name, label, color in [(CHG, "Charge", external_color),
                               (DIS, "Discharge", source_color)]:
        centered_mv = 1000 * (policies[name] - policies[name].mean())
        axes[1].scatter(centered_mv, y, label=label, color=color)
    axes[1].axvline(0, color=".4", lw=.7)
    axes[1].set(xlabel="Difference from branch mean (mV)", title="Integrated voltage")
    axes[1].legend(frameon=False)
    delta = policies.cycle_rmse_B_minus_A
    axes[2].barh(y, delta, color=np.where(delta > 0, external_color, source_color))
    axes[2].axvline(0, color=".4", lw=.7)
    axes[2].set(xlabel="B − A cycle RMSE", title="Frozen predictions")
    fig.suptitle("Attia policy comparisons | post-hoc descriptive diagnostic")
    fig.savefig(ROOT / FIGURES[1], dpi=170)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.7), layout="constrained")
    response = "residual_A_observed_minus_predicted"
    for (_, group), color in zip(external.groupby("policy"), plt.get_cmap("tab10").colors):
        axes[0].scatter(group[E], group[response], s=24, color=color)
        axes[0].scatter(group[E].mean(), group[response].mean(), marker="D",
                        s=46, color=color, edgecolor="black", linewidth=.6)
        axes[1].scatter(group[E]-group[E].mean(), group[response]-group[response].mean(),
                        s=24, color=color)
    axes[0].set(xlabel="Mean energy efficiency", ylabel="Observed − A (log10 cycles)",
                title="Raw cells and policy means (diamonds)")
    axes[1].set(xlabel="Energy efficiency − policy mean", ylabel="Residual − policy mean",
                title="Policy-centered cells")
    ax = axes[2]
    for i, scope in enumerate(["pooled_cells", "within_policy_centered", "between_policy_means"]):
        selected = residuals.loc[residuals.scope.eq(scope)].set_index("feature").loc[FEATURES]
        ax.barh(np.arange(len(FEATURES)) + (i-1)*.24, selected.pearson_r, height=.24,
                label=["Pooled", "Within", "Between"][i])
    ax.set_yticks(range(len(FEATURES)), ["Energy eff.", "Voltage eff.", "Coulombic eff.",
                                       "Charge V", "Discharge V"])
    ax.invert_yaxis()
    ax.axvline(0, color=".4", lw=.7)
    ax.set(xlabel="Pearson r", xlim=(-1, 1), title="Correlation with A residual")
    ax.legend(frameon=False)
    fig.suptitle("Post-hoc descriptive diagnostic | Attia frozen Model A")
    fig.savefig(ROOT / FIGURES[2], dpi=170)
    plt.close(fig)


def analyze():
    hashes = verify_upstream()
    cell, source, external = summarize_cycles()
    frozen_contrasts(source, external)
    decomposition = decomposition_table(cell, source, external)
    shift = domain_table(source, external)
    policies = policy_table(external)
    residuals = residual_table(external)
    all_errors = error_summary(external)
    locked = read("harmonized_v2_external_metrics_summary.csv").set_index("metric")
    for metric in ["cycle_rmse", "cycle_bias"]:
        np.testing.assert_allclose([all_errors[f"{metric}_A"], all_errors[f"{metric}_B"]],
                                   locked.loc[metric, ["model_A", "model_B"]].astype(float))
    return hashes, source, external, [decomposition, shift, policies, residuals]


def main():
    hashes, source, external, tables = analyze()
    for name, frame in zip(TABLES, tables):
        frame.to_csv(ROOT / name, index=False, float_format="%.17g")
    plot_results(source, external, *tables)
    expected = hashes.copy()
    if verify_upstream() != expected:
        raise ValueError("Upstream changed during the run")
    decomposition, shift, policies, residuals = tables
    lines = [
        f"Python {platform.python_version()} | NumPy {np.__version__} | pandas {pd.__version__} | matplotlib {matplotlib.__version__}",
        f"Matched {len(hashes)-2} manifest-pinned SHA-256 hashes before and after analysis; also verified stability of the Phase 4D.3 manifest and legacy comparison input.",
        "Matched frozen features and Phase 4D.3 overall and policy errors; model fitting count = 0.",
        "Eligible cells by batch = 45 / 43 / 46 / 45; exactly 91 cycles per cell.",
        f"Maximum cycle identity error = {decomposition.max_identity_abs_error.max():.3g}",
        "\nCOULOMBIC INTEGRATION AUDIT",
        decomposition.loc[decomposition.row_type.isin(["batch", "phase3_old_json"]),
                          ["row_type", "batch", "n_cycles", "n_eta_q_gt_one",
                           "eta_q_gt_one_fraction", "max_eta_q"]].to_string(index=False),
        "\nMARGINAL SHIFTS",
        shift.loc[shift.row_type.eq("marginal"), ["feature", "source_mean", "external_mean",
                                                 "shift_in_source_sd"]].to_string(index=False),
        "\nFROZEN EXTERNAL ERRORS | POST-HOC DESCRIPTIVE DIAGNOSTIC",
        shift.loc[shift.row_type.eq(DIAGNOSTIC), ["feature", "external_n", "cycle_rmse_A",
            "cycle_rmse_B", "cycle_bias_A", "cycle_bias_B", "log_delta_B_minus_A"]].to_string(index=False),
        "\nPOLICIES | POST-HOC DESCRIPTIVE DIAGNOSTIC",
        policies[["policy", "life_mean", "cycle_rmse_A", "cycle_rmse_B",
                  "cycle_rmse_B_minus_A", "cycle_sse_B_minus_A"]].to_string(index=False),
        "\nRESIDUAL CORRELATIONS | POST-HOC DESCRIPTIVE DIAGNOSTIC",
        residuals.loc[residuals.scope.ne("individual_policy")].pivot(
            index="feature", columns="scope", values="pearson_r").to_string(),
        "\nWrote four Phase 4D.4 CSV tables and three figures.",
    ]
    (ROOT / LOG).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def write_manifest():
    """Seal the complete delivery after the notebook has been executed."""
    upstream = verify_upstream()
    outputs = [Path(__file__).name, LOG, *TABLES, *FIGURES, NOTEBOOK, REPORT]
    manifest = {"version": 2, "phase": "4D.4",
                "diagnostic_status": DIAGNOSTIC, "external_refitting": False,
                "cycle_labels_inclusive": [10, 100],
                "cohort_n": {"1": 45, "2": 43, "3": 46, "9": 45},
                "upstream_manifest_paths": ["analysis_manifest_v2.json", "analysis_manifest_v2_phase4d3.json"],
                "legacy_input_hash_basis": "inventoried at execution; historical comparison only",
                "upstream_sha256_by_file": upstream,
                "sha256_by_file": {name: sha(name) for name in outputs}}
    (ROOT / "analysis_manifest_v2_phase4d4.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
