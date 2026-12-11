"""Phase 4D.3. Read-only endpoint audit and frozen external prediction."""
from pathlib import Path
import hashlib
import json
import time

import h5py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nbformat as nbf
from nbclient import NotebookClient
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
MAT = ROOT.parent / "phase4b/external_data/2019-01-24_batchdata_updated_struct_errorcorrect.mat"
CROSSWALK = ROOT.parent / "phase4c/external_cell_identity_crosswalk.csv"
SCRIPT = Path(__file__).name
LOCK = "pre_outcome_feature_lock_v2.json"
FEATURES = "harmonized_external_v2_early_features.csv"
TRAIN = "harmonized_v2_frozen_training_manifest.csv"
COEFS = "harmonized_v2_frozen_model_coefficients.csv"
PREVIOUS = "analysis_manifest_v2.json"
PROTOCOL = "HARMONIZED_TRANSFER_PROTOCOL_V2.md"
MANIFEST = "analysis_manifest_v2_phase4d3.json"
REPORT = "RESEARCH_REPORT_PHASE4D_3_V2.md"
NOTEBOOK = "22_harmonized_v2_external_transfer_evaluation.ipynb"
LOG = "external_transfer_evaluation_v2_run.log"
TABLES = {key: f"harmonized_v2_external_{key}.csv" for key in (
    "endpoint_audit", "predictions", "metrics_summary", "paired_bootstrap",
    "policy_metrics", "lopo_sensitivity")}
FIGURES = {key: f"figures/phase4d_v2_external_{key}.png" for key in (
    "predictions", "policy_rmse", "error_distribution")}
SEED = 20261207
DRAWS = 10000
THRESHOLD = 0.88
TERMS = ["log_variance", "mean_energy_efficiency"]
MODELS = ["A", "B"]


def sha(path):
    with (ROOT / path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def check_inputs():
    anchor = "bbd9601eb9fdddf282a68ce0844a1fe2b916052113c856be77a0d90df04b07ec"
    require(sha(PREVIOUS) == anchor, f"Frozen manifest digest mismatch: {PREVIOUS}")
    old = json.loads((ROOT / PREVIOUS).read_text(encoding="utf-8-sig"))
    require(old["ready_for_phase4d3"] and old["source_models_frozen"]
            and not old["external_lifetime_access"], "Unexpected Phase 4D.2 state")
    hashes = {name: old["sha256_by_file"][name]
              for name in (PROTOCOL, LOCK, FEATURES, TRAIN, COEFS)}
    hashes[PREVIOUS] = anchor
    for name, expected in hashes.items():
        require(sha(name) == expected, f"Frozen input digest mismatch: {name}")
    lock = json.loads((ROOT / LOCK).read_text(encoding="utf-8-sig"))
    require(lock["external_features_sha256"] == hashes[FEATURES]
            and lock["protocol_sha256"] == hashes[PROTOCOL]
            and not lock["external_outcomes_accessed"], "Early lock disagrees with manifest")
    return hashes


def read(name):
    return pd.read_csv(ROOT / name, float_precision="round_trip")


def indices_text(values):
    return ";".join(str(int(value)) for value in values)


def alignment(file, refs, labels, capacity):
    info = dict(alignment="equal lengths and ordered integer labels",
                trace_max_comparisons=0, trace_max_max_abs_difference_ah=np.nan,
                one_entry_offset_mismatches=np.nan, one_extra_alignment_candidates="",
                unmatched_summary_index=np.nan, unmatched_summary_capacity_ah=np.nan)
    if (not len(labels) or not np.isfinite(labels).all()
            or not (labels == np.floor(labels)).all() or labels[0] < 1
            or not (np.diff(labels) > 0).all() or len(refs) != len(labels)):
        info["alignment"] = "unresolved: invalid labels or trace count differs"
        return None, info
    if len(capacity) == len(labels):
        return capacity, info
    if len(capacity) != len(labels) + 1:
        info["alignment"] = "unresolved: unsupported capacity length mismatch"
        return None, info

    maxima = np.array([np.max(trace[np.isfinite(trace)], initial=-np.inf)
                       for ref in refs for trace in [file[ref][:]]])
    prefix = capacity[:-1] == maxima
    suffix = capacity[1:] == maxima
    candidates = np.flatnonzero(np.r_[True, np.logical_and.accumulate(prefix)]
                                & np.r_[np.logical_and.accumulate(suffix[::-1])[::-1], True])
    info.update(trace_max_comparisons=len(maxima),
                trace_max_max_abs_difference_ah=float(np.max(np.abs(capacity[:-1] - maxima))),
                one_entry_offset_mismatches=int((~suffix).sum()),
                one_extra_alignment_candidates=indices_text(candidates))
    if len(candidates) != 1 or candidates[0] != len(labels) or capacity[-1] != 0:
        info["alignment"] = "unresolved: no unique trace-verified trailing zero"
        return None, info
    info.update(alignment="unique exact trace-max match with unlabeled terminal zero",
                unmatched_summary_index=int(candidates[0]), unmatched_summary_capacity_ah=0.0)
    return capacity[:-1], info


def endpoints(features):
    identity = pd.read_csv(CROSSWALK).set_index("mat_row")
    results = []
    with h5py.File(MAT, "r") as file:
        batch = file["batch"]
        require(batch["summary"].shape == (45, 1), "Unexpected MAT cohort size")
        for cell in features.itertuples(index=False):
            row = cell.mat_row
            meta = identity.loc[row]
            require((meta.barcode, int(meta.channel_mat), meta.policy)
                    == (cell.barcode, int(cell.channel), cell.policy), f"Crosswalk mismatch at row {row}")
            summary = file[batch["summary"][row, 0]]
            cycle = file[batch["cycles"][row, 0]]
            labels = summary["cycle"][:].ravel()
            capacity = summary["QDischarge"][:].ravel()
            refs = cycle["Qd"][:].ravel()
            q, evidence = alignment(file, refs, labels, capacity)
            result = dict(mat_row=row, barcode=cell.barcode, channel=cell.channel, policy=cell.policy,
                          feature_eligible=cell.feature_eligible, portal_event=meta.portal_event_status,
                          n_cycle_labels=len(labels), n_summary_qdischarge=len(capacity),
                          n_qd_traces=len(refs), raw_zero_summary_indices=indices_text(np.flatnonzero(capacity == 0)),
                          raw_invalid_count=int((~np.isfinite(capacity) | (capacity <= 0)).sum()),
                          endpoint_status="unresolved", endpoint_reason=evidence["alignment"],
                          first_baseline_cycle=np.nan, first_crossing_cycle=np.nan, crossing_capacity_ah=np.nan,
                          preceding_valid_cycle=np.nan, preceding_valid_capacity_ah=np.nan,
                          last_valid_cycle=np.nan, censor_cycle=np.nan, recovery_cycles="",
                          missing_cycle_labels="", zero_capacity_labels="", invalid_capacity_labels="",
                          first_cycle_zero=np.nan, terminal_labeled_zero=np.nan, author_cycle_life=np.nan,
                          endpoint_minus_author=np.nan, **evidence)
            if q is not None:
                labels = labels.astype(int)
                valid = np.isfinite(q) & (q > 0)
                baseline = np.flatnonzero(valid & (q >= THRESHOLD))
                last_valid = labels[valid][-1] if valid.any() else np.nan
                result.update(missing_cycle_labels=indices_text(
                                  np.setdiff1d(np.arange(1, labels[-1] + 1), labels)),
                              zero_capacity_labels=indices_text(labels[q == 0]),
                              invalid_capacity_labels=indices_text(labels[~valid]),
                              first_cycle_zero=bool(labels[0] == 1 and q[0] == 0),
                              terminal_labeled_zero=bool(q[-1] == 0), last_valid_cycle=last_valid,
                              endpoint_reason="no valid baseline")
                if len(baseline):
                    start = baseline[0]
                    result["first_baseline_cycle"] = labels[start]
                    hits = np.flatnonzero(valid & (q < THRESHOLD) & (np.arange(len(q)) > start))
                    if len(hits):
                        hit = hits[0]
                        previous = np.flatnonzero(valid[:hit])[-1]
                        result.update(endpoint_status="observed", endpoint_reason="first strict crossing after baseline",
                                      first_crossing_cycle=labels[hit], crossing_capacity_ah=q[hit],
                                      preceding_valid_cycle=labels[previous], preceding_valid_capacity_ah=q[previous],
                                      recovery_cycles=indices_text(labels[
                                          valid & (q >= THRESHOLD) & (np.arange(len(q)) > hit)]))
                    else:
                        result.update(endpoint_status="right_censored", endpoint_reason="baseline without crossing",
                                      censor_cycle=last_valid)
            author = float(file[batch["cycle_life"][row, 0]][:].item())
            result["author_cycle_life"] = author
            result["endpoint_minus_author"] = result["first_crossing_cycle"] - author
            result["evaluation_eligible"] = bool(cell.feature_eligible and result["endpoint_status"] == "observed")
            results.append(result)
    return pd.DataFrame(results)


def predict(features, audit, training, coefficients):
    pred = features.merge(audit[["mat_row", "endpoint_status", "evaluation_eligible", "first_crossing_cycle"]],
                          on="mat_row", validate="one_to_one")
    bounds = training[TERMS].agg(["min", "max"])
    for term in TERMS:
        low, high = bounds[term]
        pred[f"training_min_{term}"] = low
        pred[f"training_max_{term}"] = high
        pred[f"{term}_domain"] = np.select([pred[term] < low, pred[term] > high],
                                         ["below", "above"], default="within range")
    pred["model_A_domain"] = np.where(pred[f"{TERMS[0]}_domain"] == "within range",
                                      "within range", "extrapolation")
    pred["model_B_domain"] = np.where(
        (pred[[f"{term}_domain" for term in TERMS]] == "within range").all(axis=1),
        "within range", "extrapolation")
    pred["observed_log10"] = np.log10(pred.first_crossing_cycle)
    for model, terms in zip(MODELS, [TERMS[:1], TERMS]):
        params = coefficients.loc[coefficients.model == f"Model {model}"].set_index("term").coefficient
        require(set(params.index) == {"intercept", *terms} and params.index.is_unique,
                f"Unexpected frozen terms for Model {model}")
        log = np.full(len(pred), params["intercept"])
        for term in terms:
            log += params[term] * pred[term].to_numpy()
        require(np.isfinite(10 ** log).all(), f"Nonfinite frozen prediction for Model {model}")
        pred[f"predicted_log10_{model}"] = log
        pred[f"predicted_cycles_{model}"] = 10 ** log
        pred[f"cycle_error_{model}"] = pred[f"predicted_cycles_{model}"] - pred.first_crossing_cycle
        pred[f"log_error_{model}"] = log - pred.observed_log10
    pred["abs_cycle_error_B_minus_A"] = pred.cycle_error_B.abs() - pred.cycle_error_A.abs()
    return pred


def scores(values):
    """Aggregate across the final axis (individual cells)."""
    y, log_y, a, b, log_a, log_b = values

    def scale(obs, estimate, name):
        error = estimate - obs
        mse = np.mean(error ** 2, axis=-1)
        variance = np.var(obs, axis=-1)
        ratio = np.divide(mse, variance, out=np.full_like(mse, np.nan), where=variance > 0)
        return {f"{name}_rmse": np.sqrt(mse), f"{name}_mae": np.mean(abs(error), axis=-1),
                f"{name}_r2": 1 - ratio, f"{name}_bias": np.mean(error, axis=-1)}

    def model(cycle, log):
        return {**scale(y, cycle, "cycle"), **scale(log_y, log, "log"),
                "mape_pct": 100 * np.mean(abs((cycle - y) / y), axis=-1)}

    a_scores, b_scores = model(a, log_a), model(b, log_b)
    differences = {name: b_scores[name] - estimate for name, estimate in a_scores.items()}
    differences["relative_cycle_rmse_improvement"] = -differences["cycle_rmse"] / a_scores["cycle_rmse"]
    return a_scores, b_scores, differences


def summary(values):
    a, b, delta = scores(values)
    return pd.DataFrame([dict(metric=name, model_A=a.get(name), model_B=b.get(name), comparison=value)
                         for name, value in delta.items()])


def bootstrap(values, groups, point):
    rng = np.random.default_rng(SEED)
    battery_index = np.concatenate([rng.choice(group, (DRAWS, len(group))) for group in groups], axis=1)
    rng = np.random.default_rng(SEED)
    policies = rng.integers(len(groups), size=(DRAWS, len(groups)))
    if len({len(group) for group in groups}) == 1:
        cluster_index = np.stack(groups)[policies].reshape(DRAWS, -1)
        cluster = scores(values[:, cluster_index])[2]
    else:
        draws = [scores(values[:, np.concatenate([groups[i] for i in row])])[2] for row in policies]
        cluster = {key: np.array([draw[key] for draw in draws]) for key in point.metric}
    battery = scores(values[:, battery_index])[2]
    point_estimates = point.set_index("metric").comparison
    output = []
    for method, draws in [("paired_battery_within_policy", battery), ("paired_policy_cluster", cluster)]:
        for metric, values in draws.items():
            valid = np.isfinite(values)
            low, high = np.percentile(values[valid], [2.5, 97.5]) if valid.any() else (np.nan, np.nan)
            output.append(dict(method=method, metric=metric, estimate=point_estimates.at[metric],
                               ci95_low=low, ci95_high=high, draws=DRAWS, finite_draws=int(valid.sum()), seed=SEED))
    return pd.DataFrame(output)



def plot_outputs(scored, policies, boot):
    plt.style.use("seaborn-v0_8-whitegrid")
    colors = plt.get_cmap("tab10").colors
    fig, axes = plt.subplots(2, 2, figsize=(12, 9))
    limits = scored[["first_crossing_cycle", "predicted_cycles_A", "predicted_cycles_B"]].to_numpy()
    limits = [limits.min() * 0.94, limits.max() * 1.04]
    for col, model in enumerate(MODELS):
        scatter, residual = axes[:, col]
        for color, (policy, group) in zip(colors, scored.groupby("policy", sort=True)):
            scatter.scatter(group.first_crossing_cycle, group[f"predicted_cycles_{model}"],
                            color=color, label=policy, alpha=.85)
            residual.scatter(group.first_crossing_cycle, group[f"cycle_error_{model}"], color=color, alpha=.85)
        scatter.plot(limits, limits, "--", color=".35")
        scatter.set(xlim=limits, ylim=limits, title=f"Model {model}", ylabel="Predicted cycles")
        scatter.set_aspect("equal", adjustable="box")
        residual.axhline(0, ls="--", color=".35")
        residual.set(xlabel="Observed cycles", ylabel="Predicted minus observed cycles")
    residual_min = min(axis.get_ylim()[0] for axis in axes[1])
    residual_max = max(axis.get_ylim()[1] for axis in axes[1])
    for axis in axes[1]:
        axis.set_ylim(residual_min, residual_max)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncols=3, title="MAT charging policy")
    fig.suptitle("Attia Batch 9 • Frozen predictions and residuals")
    fig.tight_layout(rect=(0, .12, 1, .96))
    fig.savefig(ROOT / FIGURES["predictions"], dpi=170)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(13, 6), sharey=True)
    for ax, metric, subtitle in zip(axes, ["cycle_rmse", "cycle_mae"], ["RMSE", "MAE"]):
        table = policies[policies.metric == metric]
        pos = np.arange(len(table))
        ax.barh(pos - .18, table.model_A, height=.34, label="Model A", color="#315882")
        ax.barh(pos + .18, table.model_B, height=.34, label="Model B", color="#c46b42")
        ax.set(yticks=pos, yticklabels=[f"{p} ({n})" for p, n in zip(table.policy, table.n)],
               xlabel=f"{subtitle} (cycles)")
    axes[0].invert_yaxis()
    axes[0].set_ylabel("MAT charging policy (cells)")
    axes[1].legend()
    fig.suptitle("Attia Batch 9 • Absolute error by charging policy")
    fig.tight_layout()
    fig.savefig(ROOT / FIGURES["policy_rmse"], dpi=170)
    plt.close(fig)

    fig, axes = plt.subplots(2, 1, figsize=(10, 7))
    axes[0].hist(scored.abs_cycle_error_B_minus_A, bins="auto", color="#315882")
    axes[0].axvline(0, ls="--", color=".35")
    axes[0].set(xlabel="Per-cell absolute error difference |eB| − |eA| (cycles)", ylabel="Cells")
    ci = boot[boot.metric.isin(["cycle_rmse", "cycle_mae"])]
    labels = []
    for idx, record in enumerate(ci.itertuples(index=False)):
        axes[1].hlines(idx, record.ci95_low, record.ci95_high, color="#c46b42", lw=2)
        axes[1].scatter(record.estimate, idx, color="#315882", zorder=3)
        method = "Stratified cells" if "battery" in record.method else "Policy clusters"
        labels.append(f"{record.metric.split('_')[-1].upper()} • {method}")
    axes[1].axvline(0, ls="--", color=".35")
    axes[1].set(yticks=range(len(labels)), yticklabels=labels,
                xlabel="Aggregate B − A and 95% percentile interval (cycles)")
    fig.tight_layout()
    fig.savefig(ROOT / FIGURES["error_distribution"], dpi=170)
    plt.close(fig)


def markdown_table(frame):
    names = list(frame.columns)
    lines = ["| " + " | ".join(names) + " |", "| " + " | ".join(["---"] * len(names)) + " |"]
    for row in frame.itertuples(index=False, name=None):
        cells = [("" if pd.isna(v) else f"{v:.6g}" if isinstance(v, float) else str(v)).replace("|", r"\|")
                 for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def report(audit, scored, metrics, boot, policy, lopo):
    index = metrics.set_index("metric")
    rmse = index.loc["cycle_rmse"]
    relative = index.at["relative_cycle_rmse_improvement", "comparison"]
    primary = boot[boot.metric == "cycle_rmse"].set_index("method")
    cell = primary.loc["paired_battery_within_policy"]
    cluster = primary.loc["paired_policy_cluster"]
    row31 = audit.set_index("mat_row").loc[31]
    mismatch = audit[audit.n_cycle_labels != audit.n_summary_qdischarge]
    recovery = audit[audit.recovery_cycles != ""]
    policy_rmse = policy[policy.metric == "cycle_rmse"]
    lopo_rmse = lopo[lopo.metric == "cycle_rmse"]
    lopo_d = lopo_rmse.comparison
    author_delta = audit.endpoint_minus_author.dropna()
    domain_a = (scored.model_A_domain == "extrapolation").sum()
    domain_b = (scored.model_B_domain == "extrapolation").sum()
    zero_rows = audit.loc[audit.raw_invalid_count > 0, "mat_row"].tolist()
    direction = "lower" if rmse.comparison < 0 else "higher" if rmse.comparison > 0 else "equal"
    cross_zero = "includes zero" if cell.ci95_low <= 0 <= cell.ci95_high else "excludes zero"
    cluster_zero = "includes zero" if cluster.ci95_low <= 0 <= cluster.ci95_high else "excludes zero"
    text = f"""# Phase 4D.3 v2 | Attia Batch 9 external transfer

## Result

Cycle RMSE was **{rmse.model_A:.2f} cycles for A** and **{rmse.model_B:.2f} cycles for B**.
B had {direction} RMSE in this cohort (B − A **{rmse.comparison:+.2f} cycles**, relative improvement
**{relative:+.2%}**). The paired, policy-stratified battery bootstrap 95% interval was
**[{cell.ci95_low:+.2f}, {cell.ci95_high:+.2f}] cycles** and {cross_zero}.
The policy-cluster interval was **[{cluster.ci95_low:+.2f}, {cluster.ci95_high:+.2f}] cycles**
and {cluster_zero}.

## Endpoint audit

The cohort contains {len(audit)} MAT rows and {int(audit.feature_eligible.sum())} eligible early feature
records. Both models evaluated the same {len(scored)} observed cells.
There were {(audit.endpoint_status == 'right_censored').sum()} right-censored and
{(audit.endpoint_status == 'unresolved').sum()} unresolved endpoints. The protocol endpoint was the
first finite positive summary capacity strictly below 0.88 Ah after a valid capacity at or above
0.88 Ah. Labels remained MAT-native. A recovery above threshold preserves the first crossing.
The author lifetime served as an audit reference. The protocol endpoint matched it for
{(author_delta == 0).sum()} cells, with differences spanning {author_delta.min():+.0f} to
{author_delta.max():+.0f} cycles among observed endpoints.

Mismatched label and summary lengths occurred at zero-based MAT rows {mismatch.mat_row.tolist()}.
For row 31, all {row31.trace_max_comparisons} labeled capacities matched their paired trace maxima
exactly (max absolute difference {row31.trace_max_max_abs_difference_ah:g} Ah). A one-entry
leading offset disagreed at {row31.one_entry_offset_mismatches} positions. The unique extra entry
is the unlabeled 0.0 Ah at summary index {row31.unmatched_summary_index:.0f} (zero-based).
The first crossing was retained label {row31.first_crossing_cycle:.0f}
({row31.crossing_capacity_ah:.8f} Ah). The preceding valid capacity was
{row31.preceding_valid_capacity_ah:.8f} Ah at label {row31.preceding_valid_cycle:.0f}.
The author value was {row31.author_cycle_life:.0f}.

Raw zero or invalid capacities occurred at rows {zero_rows}. There were
{int(audit.first_cycle_zero.eq(True).sum())} first-cycle zeros and
{int((audit.missing_cycle_labels != '').sum())} cells with gaps in retained labels.
Post-crossing recoveries were recorded for {len(recovery)} cells. Interruption and replacement
information in the table comes from the archived Phase 4C.1 portal crosswalk. The MAT retained
label sequence cannot independently establish wall-clock continuity. Channels 45 and 48 are
the documented interrupted records. They crossed at retained labels 1056 and 872 and returned
above threshold on their next retained cycles. The author lifetimes of 1166 and 1089 coincide
with later below-threshold observations. The strict first-crossing rule retains both cells and
uses their earlier crossings. This choice follows the endpoint protocol regardless of either
model's error.

{markdown_table(audit[['mat_row','barcode','channel','n_cycle_labels','n_summary_qdischarge','n_qd_traces',
 'raw_zero_summary_indices','invalid_capacity_labels','missing_cycle_labels','first_crossing_cycle',
 'crossing_capacity_ah','recovery_cycles','endpoint_status','author_cycle_life','endpoint_minus_author','portal_event']])}

## Absolute accuracy and incremental value

The frozen 43-cell Batch 2 models were applied directly on the log10 scale and converted with
10 raised to the predicted log10 lifetime. Cycle RMSE emphasizes larger misses. Cycle MAE reports
the mean absolute miss in cycles. Bias averages signed prediction errors, so opposite errors
can cancel. Negative bias indicates underprediction. MAPE is mean absolute percent error.
Log errors describe multiplicative misses, so 0.1 log10 units corresponds to a factor of about
1.26. R² evaluates predictions against the observed cohort mean and may be negative on external data.

The comparison column is B − A except relative RMSE improvement, which is (A − B)/A as a fraction.
For error metrics smaller values indicate better accuracy, for R² larger values indicate better
accuracy, and for bias proximity to zero indicates better average calibration. Prediction bias
is reported on both scales. B reduced cycle MAE and MAPE, while its larger cycle RMSE reflects
the influence of large errors. The paired intervals for both RMSE and MAE include zero on both
scales. The bias differences favor a downward shift in predictions with B in both bootstrap
designs. A's cycle bias was already negative, so that shift increased mean underprediction.

{markdown_table(metrics)}

{domain_a} evaluated cells had log variance outside the Batch 2 training min–max interval and
{domain_b} were outside at least one of Model B's two marginal intervals. These flags describe
marginal predictor range and cannot establish joint support. Every otherwise eligible cell
contributes to evaluation regardless of domain flag or error magnitude.

![Observed vs predicted and signed residuals]({FIGURES['predictions']})

## Paired uncertainty

Each battery draw resamples cells with replacement inside each fixed policy, preserving policy
sizes and keeping observed lifetime and both predictions together. Each cluster draw resamples
nine whole policies with replacement, keeping all cells from each selected policy. Both analyses
use {DRAWS:,} draws and seed {SEED}. The endpoints are the 2.5th and 97.5th percentiles of the
resampled differences. An interval spanning zero leaves both directions compatible with this
resampling analysis. Nine clusters provide limited information about policy-to-policy variation,
so the cluster interval is a sensitivity analysis with potentially unstable coverage.
These intervals condition on the frozen models and do not describe source fitting uncertainty.

{markdown_table(boot)}

![Cell-level error differences and bootstrap intervals]({FIGURES['error_distribution']})

## Policy and leave-one-policy-out sensitivity

Among the nine policies, B had lower cycle RMSE in {(policy_rmse.comparison < 0).sum()}
and higher cycle RMSE in {(policy_rmse.comparison > 0).sum()}. Each policy contains only a small
number of cells. In leave-one-policy-out (LOPO), frozen predictions were evaluated on the other
eight policies. B − A cycle RMSE ranged from {lopo_d.min():+.2f} cycles
(omitting {lopo_rmse.loc[lopo_d.idxmin(), 'omitted_policy']}) to {lopo_d.max():+.2f} cycles
(omitting {lopo_rmse.loc[lopo_d.idxmax(), 'omitted_policy']}). The overall RMSE ordering
{'held in all nine omissions' if (np.sign(lopo_d) == np.sign(rmse.comparison)).all() else 'changed under at least one omission'}.
Specifically, the ordering reversed when omitting either of the two policies where B had
higher cycle RMSE. Thus the pooled ordering is sensitive to policy composition even though
B had lower cycle RMSE within seven policies. The study compares predictive accuracy and
cannot establish causal policy effects.

![Per-policy cycle RMSE and MAE]({FIGURES['policy_rmse']})

### Policy metrics

{markdown_table(policy)}

### LOPO metrics

{markdown_table(lopo)}

## Cell-level predictions and domain flags

{markdown_table(scored[['mat_row','barcode','policy','first_crossing_cycle','predicted_cycles_A',
 'predicted_cycles_B','cycle_error_A','cycle_error_B','abs_cycle_error_B_minus_A',
 'log_variance_domain','mean_energy_efficiency_domain','model_A_domain','model_B_domain']])}

The companion CSVs preserve full numeric precision, including each frozen log prediction,
domain bounds and endpoint audit evidence.
"""
    (ROOT / REPORT).write_text(text, encoding="utf-8")


def notebook():
    views = {
        "Endpoint audit": """audit = load('endpoint_audit')
display(audit)
display(audit.loc[audit.mat_row == 31].T)
display(audit.endpoint_status.value_counts())""",
        "Frozen predictions and training-domain flags": """predictions = load('predictions')
display(predictions)
display(Image(filename=FIGURES['predictions']))""",
        "Overall accuracy and paired uncertainty": """display(load('metrics_summary'))
display(load('paired_bootstrap'))
display(Image(filename=FIGURES['error_distribution']))""",
        "Policy and leave-one-policy-out sensitivity": """display(load('policy_metrics'))
display(load('lopo_sensitivity'))
display(Image(filename=FIGURES['policy_rmse']))""",
    }
    cells = [nbf.v4.new_markdown_cell(
        "# Attia Batch 9 external evaluation\n"
        "Run the frozen Phase 4D.3 computation and inspect its outputs. The analysis verifies the "
        "locked hashes before opening the MAT, predicts from frozen coefficients, and evaluates "
        "both models on the same cells. The primary comparison is cycle RMSE."),
        nbf.v4.new_code_cell(
            "import sys\n"
            "sys.dont_write_bytecode = True\n"
            "from IPython.display import Image, display\n"
            "from external_transfer_evaluation_v2 import run_analysis, read, TABLES, FIGURES\n"
            "run_analysis()\n"
            "def load(key):\n"
            "    return read(TABLES[key])")]
    for title, code in views.items():
        cells.extend([nbf.v4.new_markdown_cell(f"## {title}"), nbf.v4.new_code_cell(code)])
    data = nbf.v4.new_notebook(cells=cells, metadata={
        "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
    NotebookClient(data, timeout=300, resources={"metadata": {"path": str(ROOT)}}).execute()
    nbf.write(data, ROOT / NOTEBOOK)


def run_analysis():
    hashes = check_inputs()
    features, training, coefficients = (read(path) for path in (FEATURES, TRAIN, COEFS))
    require(len(features) == 45 and features.feature_eligible.eq(True).all()
            and features.barcode.is_unique and sorted(features.mat_row) == list(range(45))
            and features.batch.eq(9).all() and features.groupby("policy").size().eq(5).all()
            and features.policy.nunique() == 9, "Unexpected locked external cohort")
    require(len(training) == 43 and training.batch.eq(2).all() and training.barcode.is_unique
            and training.endpoint_status.eq("observed").all() and training.feature_eligible.eq(True).all()
            and not set(training.barcode) & set(features.barcode), "Unexpected frozen training cohort")
    require(np.isfinite(features[TERMS]).all().all() and np.isfinite(training[TERMS]).all().all()
            and np.isfinite(coefficients.coefficient).all() and coefficients.training_n.eq(43).all(),
            "Invalid frozen predictors or coefficients")

    audit = endpoints(features)
    predictions = predict(features, audit, training, coefficients)
    scored = predictions.loc[predictions.evaluation_eligible].reset_index(drop=True)
    anchored_policies = sorted(features.policy.unique())
    groups = [np.flatnonzero(scored.policy.to_numpy() == policy) for policy in anchored_policies]
    require(all(len(group) > 0 for group in groups), "At least one policy has no observed endpoint")
    columns = ["first_crossing_cycle", "observed_log10", "predicted_cycles_A", "predicted_cycles_B",
               "predicted_log10_A", "predicted_log10_B"]
    values = scored[columns].to_numpy().T
    metrics = summary(values)
    metrics.insert(0, "n", len(scored))
    boot = bootstrap(values, groups, metrics)
    policy_metrics, lopo_metrics = [], []
    for policy, group in zip(anchored_policies, groups):
        policy_metrics.append(summary(values[:, group]).assign(policy=policy, n=len(group)))
        kept = scored.policy.ne(policy).to_numpy()
        lopo_metrics.append(summary(values[:, kept]).assign(omitted_policy=policy, n=int(kept.sum())))
    policy = pd.concat(policy_metrics, ignore_index=True)
    lopo = pd.concat(lopo_metrics, ignore_index=True)
    for key, table in zip(TABLES, [audit, predictions, metrics, boot, policy, lopo]):
        table.to_csv(ROOT / TABLES[key], index=False, float_format="%.17g")
    (ROOT / "figures").mkdir(exist_ok=True)
    plot_outputs(scored, policy, boot)
    report(audit, scored, metrics, boot, policy, lopo)
    print(f"Verified {len(hashes)} upstream hashes before read-only MAT access.")
    print(f"Audited {len(audit)} cells: {audit.endpoint_status.value_counts().to_dict()}")
    print(audit.loc[audit.mat_row == 31].T.to_string(header=False))
    print("\nOverall metrics\n" + metrics.to_string(index=False))
    print("\nBootstrap intervals\n" + boot.to_string(index=False))
    print("\nPolicy cycle RMSE\n" + policy[policy.metric == "cycle_rmse"].to_string(index=False))
    print("\nLOPO cycle RMSE\n" + lopo[lopo.metric == "cycle_rmse"].to_string(index=False))
    return hashes


def main():
    start = time.perf_counter()
    # The notebook executes the analysis itself; capture that run rather than duplicating access.
    hashes = check_inputs()
    notebook()
    executed = nbf.read(ROOT / NOTEBOOK, as_version=4)
    code = [cell for cell in executed.cells if cell.cell_type == "code"]
    require(all(cell.execution_count is not None for cell in code), "Incomplete notebook execution")
    streams = [out.text for out in code[0].outputs if out.output_type == "stream"]
    require(check_inputs() == hashes, "Upstream hashes changed during execution")
    log = ("".join(streams) + f"\nExecuted {len(code)} notebook code cells successfully.\n"
           f"Rechecked all {len(hashes)} upstream SHA-256 digests.\n"
           f"Elapsed seconds: {time.perf_counter() - start:.2f}\n")
    (ROOT / LOG).write_text(log, encoding="utf-8")
    artifacts = [SCRIPT, *TABLES.values(), *FIGURES.values(), NOTEBOOK, REPORT, LOG]
    manifest = dict(version=2, phase="4D.3", external_lifetime_access=True, external_refitting=False,
                    upstream_sha256_by_file=hashes, attia_mat_sha256=sha(MAT),
                    portal_crosswalk_sha256=sha(CROSSWALK), bootstrap_seed=SEED, bootstrap_draws=DRAWS,
                    sha256_by_file={path: sha(path) for path in artifacts})
    (ROOT / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(log)


if __name__ == "__main__":
    main()

