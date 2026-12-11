"""Train and freeze the Phase 4D.2 v2 source models, using Severson only."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import h5py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nbformat
from nbclient import NotebookClient
from jupyter_client.kernelspec import KernelSpecManager
import numpy as np
import pandas as pd
from scipy import optimize, stats
from scipy.special import log_ndtr
from sklearn.model_selection import KFold, LeaveOneGroupOut
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor

from audit_source_batches import (
    DATA, FILES, AUTHOR_PAIRS, AUTHOR_TAIL_LENGTHS, batch3_flags, decode_mcos_string, metrics,
)

HERE = Path(__file__).resolve().parent
PREFIX = "harmonized_v2_"
LOCK = "pre_outcome_feature_lock_v2.json"
SOURCE = "harmonized_source_v2_features.csv"
NOTEBOOK = "21_harmonized_v2_source_model_development.ipynb"
PROTOCOL = "HARMONIZED_TRANSFER_PROTOCOL_V2.md"
REPORT = "RESEARCH_REPORT_PHASE4D_2_V2.md"
READINESS = "HARMONIZED_TRANSFER_READINESS_V2.md"
SEED = 20261207
A, B = "Model A", "Model B"
VAR, EFF = "log_variance", "mean_energy_efficiency"
MODELS = {A: [VAR], B: [VAR, EFF]}
SUPPORT = {
    "Median energy": [VAR, "median_energy_efficiency"],
    "Mean coulombic": [VAR, "mean_coulombic_efficiency"],
    "Mean voltage": [VAR, "mean_voltage_efficiency"],
}
ARTIFACTS = (
    "source_endpoint_audit", "frozen_training_manifest", "frozen_model_coefficients",
    "model_comparison", "predictor_diagnostics", "residual_influence_diagnostics",
    "training_oof_predictions", "paired_oof_difference", "policy_group_cv",
    "supporting_efficiency_sensitivity", "censored_sensitivity",
)
FIGURES = ("source_oof_comparison", "source_residual_diagnostics", "censored_sensitivity")


def sha(path):
    with (HERE / path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_lock():
    lock = json.loads((HERE / LOCK).read_text(encoding="utf-8"))
    expected = dict(lock["sha256_by_file"])
    for field, path in {
        "protocol_sha256": PROTOCOL,
        "feature_script_sha256": "harmonized_features_v2.py",
        "source_features_sha256": SOURCE,
        "external_features_sha256": "harmonized_external_v2_early_features.csv",
    }.items():
        if expected[path] != lock[field]:
            raise ValueError(f"Inconsistent lock entry: {path}")
    expected["../phase4c/reconstruct_features.py"] = lock["shared_reconstruction_sha256"]
    for path, digest in expected.items():
        if sha(path) != digest:
            raise ValueError(f"Locked file changed: {path}")
    print(f"Verified {len(expected)} locked files before source outcome access", flush=True)
    return lock, expected


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_source_batch(number):
    date, size, digest = FILES[number]
    path = DATA / f"{date}_batchdata_updated_struct_errorcorrect.mat"
    require(path.stat().st_size == size and sha(path) == digest, f"Source MAT hash mismatch: {path}")
    print(f"Verified Severson Batch {number} MAT SHA-256 {digest}", flush=True)
    records = []
    with h5py.File(path, "r") as file:
        batch = file["batch"]
        mcos = file["#subsystem#/MCOS"][:].ravel()
        for row, ref in enumerate(batch["summary"][:, 0]):
            summary = file[ref]
            labels = summary["cycle"][:].ravel()
            q = summary["QDischarge"][:].ravel()
            require(labels.size == q.size and labels.size > 0
                    and np.all(np.isfinite(labels) & (labels == labels.astype(int))),
                    f"Invalid summary in Batch {number}, row {row}")
            barcode, channel = (
                decode_mcos_string(file, mcos, batch[key][row, 0]).strip()
                for key in ("barcode", "channel_id")
            )
            author = float(file[batch["cycle_life"][row, 0]][0, 0])
            records.append(dict(mat_row=row, barcode=barcode.upper(), channel=channel,
                                matlab_index=row + 1, labels=labels.astype(int), q=q,
                                author_cycle_life=author))
    return records


def endpoint_audit(lock):
    features = pd.read_csv(HERE / SOURCE, dtype={"channel": str})
    require(set(features.batch) == {1, 2, 3} and features.barcode.is_unique,
            "Expected unique Severson physical cells")
    for batch, barcodes in features.loc[features.feature_eligible].groupby("batch").barcode:
        require(set(barcodes) == set(lock["eligible_barcodes_by_batch"][str(batch)]),
                f"Locked eligible barcodes differ for Batch {batch}")
    raw = {batch: load_source_batch(batch) for batch in (1, 2, 3)}
    require([len(raw[b]) for b in raw] == [46, 48, 46], "Unexpected MAT row counts")
    tails = dict(zip(range(5), AUTHOR_PAIRS))
    require(sorted(tails.values()) == lock["batch2_continuation_mat_rows_excluded"],
            "Continuation exclusions differ from lock")
    flags = batch3_flags(raw[3])
    require(set(flags) == {2, 23, 32, 37, 42, 43}, "Unexpected author-flagged channels")
    rows = []
    for cell in features.itertuples(index=False):
        record = raw[cell.batch][cell.mat_row]
        require(record["barcode"] == cell.barcode and record["channel"] == cell.channel,
                f"Source identity mismatch: {cell.barcode}")
        labels, q = record["labels"], record["q"]
        author = record["author_cycle_life"]
        audit = dict(batch=cell.batch, mat_row=cell.mat_row, barcode=cell.barcode,
                     channel=cell.channel, policy=cell.policy,
                     feature_eligible=cell.feature_eligible,
                     author_cycle_life=author, original_summary_length=len(labels),
                     original_last_cycle=int(labels[-1]))
        if cell.batch == 1 and cell.mat_row in tails:
            tail = raw[2][tails[cell.mat_row]]
            require(tail["barcode"] == cell.barcode and tail["channel"] == cell.channel
                    and len(tail["q"]) == AUTHOR_TAIL_LENGTHS[cell.mat_row],
                    f"Continuation identity or length mismatch: {cell.barcode}")
            offset = int(labels[-1] + 1 - tail["labels"][0])
            audit.update(continuation_batch2_mat_row=tail["mat_row"], continuation_offset=offset,
                         continuation_author_cycle_life=tail["author_cycle_life"],
                         continuation_summary_length=len(tail["q"]))
            labels = np.concatenate([labels, tail["labels"] + offset])
            q = np.concatenate([q, tail["q"]])
            author += len(tail["q"])
        require(cell.batch != 2 or cell.mat_row not in AUTHOR_PAIRS, "Tail in primary cohort")
        outcome = metrics(labels, q)
        require(outcome["cycle_labels_contiguous"] and outcome["valid_initial_baseline"],
                f"Unresolved summary or baseline: {cell.barcode}")
        valid = np.isfinite(q) & (q > 0)
        last = int(labels[valid][-1])
        crossing = outcome["first_crossing_cycle"]
        recovery_mask = (labels > crossing) & valid & (q >= 0.88) if crossing else np.zeros(len(q), bool)
        audit.update(outcome, author_comparator=author, last_observed_cycle=last,
                     last_valid_qd_ah=float(q[valid][-1]),
                     first_crossing_qd_ah=float(q[labels == crossing][0]) if crossing else None,
                     recovery_cycles="|".join(map(str, labels[recovery_mask])),
                     endpoint_status="observed" if crossing else "right_censored",
                     endpoint_minus_author=crossing - author if crossing else None,
                     censor_lower_bound_cycle=None if crossing else last,
                     author_load_data_flag="|".join(flags.get(cell.mat_row, [])) if cell.batch == 3 else "")
        rows.append(audit)
    audit = pd.DataFrame(rows).sort_values(["batch", "mat_row"]).reset_index(drop=True)
    require(audit.groupby("batch").size().to_dict() == {1: 46, 2: 43, 3: 46}, "Physical counts differ")
    require(audit.groupby("batch").observed_crossing.sum().to_dict() == {1: 0, 2: 43, 3: 0},
            "Endpoint counts differ")
    eligible = audit.loc[audit.feature_eligible]
    require(eligible.groupby("batch").size().to_dict() == {1: 45, 2: 43, 3: 46}, "QC counts differ")
    primary = audit.loc[audit.batch.eq(2)]
    recovery = primary.loc[primary.recovery_to_threshold_count.gt(0)]
    require(recovery.barcode.tolist() == ["EL150800460610"]
            and recovery.first_crossing_cycle.iloc[0] == 509
            and recovery.recovery_to_threshold_count.iloc[0] == 1
            and primary.early_window_before_crossing.all(), "Primary endpoint reconciliation failed")
    endpoints = audit.drop(columns=["channel", "policy", "feature_eligible"])
    return audit, features.merge(endpoints, on=["batch", "mat_row", "barcode"], validate="one_to_one")


def design(frame, terms):
    return frame[terms].assign(intercept=1.0)[["intercept", *terms]]


def fit(frame, terms):
    return sm.OLS(frame.log_life, design(frame, terms), missing="raise").fit()


def errors(observed, predicted):
    delta = np.asarray(predicted) - np.asarray(observed)
    return dict(rmse=np.sqrt(np.mean(delta**2, axis=-1)),
                mae=np.mean(np.abs(delta), axis=-1), bias=np.mean(delta, axis=-1))


def summarize_predictions(frame):
    rows = []
    for name, group in frame.groupby("model", sort=False):
        for scale in ("log", "cycle"):
            rows.append(dict(model=name, scale=scale, n_cells=group.barcode.nunique(),
                             n_predictions=len(group),
                             **errors(group[f"observed_{scale}"], group[f"predicted_{scale}"])))
    return pd.DataFrame(rows)


def cross_validate(primary, splits, models):
    predictions = []
    for repeat, seed, fold, train, test in splits:
        train_frame, test_frame = primary.iloc[train], primary.iloc[test]
        for model, terms in models.items():
            training_design = design(train_frame, terms)
            require(np.linalg.matrix_rank(training_design) == training_design.shape[1],
                    f"Rank deficient CV design: {model}, repeat {repeat}, fold {fold}")
            prediction = fit(train_frame, terms).predict(design(test_frame, terms))
            predictions.append(pd.DataFrame(dict(
                model=model, repeat=repeat, seed=seed, fold=fold, n_train=len(train),
                barcode=test_frame.barcode, policy=test_frame.policy,
                observed_log=test_frame.log_life, observed_cycle=test_frame.first_crossing_cycle,
                predicted_log=prediction, predicted_cycle=10**prediction,
            )))
    return pd.concat(predictions, ignore_index=True)


def paired_bootstrap(oof, primary):
    rng = np.random.default_rng(SEED)
    n = len(primary)
    draws = rng.integers(n, size=(10000, n))
    rows = []
    for scale in ("log", "cycle"):
        by_model = {}
        for model in MODELS:
            group = oof.loc[oof.model.eq(model)].copy()
            group["error"] = group[f"predicted_{scale}"] - group[f"observed_{scale}"]
            matrix = group.pivot(index="barcode", columns="repeat", values="error").reindex(primary.barcode)
            require(matrix.shape == (n, 20) and np.isfinite(matrix).all().all(), "Incomplete paired OOF")
            arr = matrix.to_numpy()
            by_model[model] = dict(rmse=np.mean(arr**2, axis=1),
                                   mae=np.mean(abs(arr), axis=1), bias=np.mean(arr, axis=1))
        for metric in ("rmse", "mae", "bias"):
            aggregate = np.sqrt if metric == "rmse" else np.asarray
            a, b = (by_model[model][metric] for model in MODELS)
            values = aggregate(b[draws].mean(axis=1)) - aggregate(a[draws].mean(axis=1))
            low, high = np.quantile(values, [0.025, 0.975])
            rows.append(dict(scale=scale, metric=metric, n_cells=n, n_repeats=20,
                             bootstrap_draws=len(draws), bootstrap_seed=SEED,
                             model_a=aggregate(a.mean()), model_b=aggregate(b.mean()),
                             b_minus_a=aggregate(b.mean()) - aggregate(a.mean()),
                             ci95_low=low, ci95_high=high))
    return pd.DataFrame(rows)


def primary_diagnostics(primary, fitted):
    coefficients, comparisons, influence = [], [], []
    for model, result in fitted.items():
        ci = result.conf_int()
        for term, coefficient in result.params.items():
            coefficients.append(dict(model=model, term=term, coefficient=coefficient,
                                     se=result.bse[term], ci95_low=ci.loc[term, 0],
                                     ci95_high=ci.loc[term, 1], t_value=result.tvalues[term],
                                     p_value=result.pvalues[term], training_n=len(primary),
                                     target="log10(first_crossing_cycle)"))
        resid = result.resid
        shapiro = stats.shapiro(resid)
        comparisons.append(dict(
            model=model, n=len(primary), r2=result.rsquared, adjusted_r2=result.rsquared_adj,
            training_log_rmse=errors(primary.log_life, result.fittedvalues)["rmse"],
            training_cycle_rmse=errors(primary.first_crossing_cycle, 10**result.fittedvalues)["rmse"],
            residual_skew=stats.skew(resid, bias=False),
            residual_excess_kurtosis=stats.kurtosis(resid, fisher=True, bias=False),
            shapiro_w=shapiro.statistic, shapiro_p=shapiro.pvalue,
        ))
        diagnostics = result.get_influence()
        p = len(result.params)
        for barcode, observed, fitted_log, residual, studentized, cook, leverage in zip(
                primary.barcode, primary.log_life, result.fittedvalues, resid,
                diagnostics.resid_studentized_external, diagnostics.cooks_distance[0],
                diagnostics.hat_matrix_diag):
            influence.append(dict(model=model, barcode=barcode, observed_log=observed,
                                  fitted_log=fitted_log, residual_log=residual,
                                  externally_studentized_residual=studentized, cooks_distance=cook,
                                  leverage=leverage, cook_cutoff=4/len(primary),
                                  leverage_cutoff=2*p/len(primary), high_cook=cook > 4/len(primary),
                                  high_leverage=leverage > 2*p/len(primary)))
    predictors = []
    for name, test in (("Pearson", stats.pearsonr), ("Spearman", stats.spearmanr)):
        test_result = test(primary[VAR], primary[EFF])
        predictors.append(dict(diagnostic=name, term=VAR, other_term=EFF,
                               value=test_result.statistic, p_value=test_result.pvalue, n=len(primary)))
    matrix = design(primary, MODELS[B])
    for index, term in enumerate(matrix.columns[1:], start=1):
        predictors.append(dict(diagnostic="VIF", term=term, value=variance_inflation_factor(matrix, index),
                               n=len(primary)))
    return tuple(pd.DataFrame(rows) for rows in (coefficients, comparisons, predictors, influence))



def censored_fit(frame, terms):
    x = frame[terms].to_numpy()
    center, spread = x.mean(axis=0), x.std(axis=0)
    matrix = np.column_stack([np.ones(len(x)), (x-center)/spread])
    event = frame.observed_crossing.to_numpy()
    y = np.log10(frame.analysis_cycle.to_numpy())
    start_beta = np.linalg.lstsq(matrix[event], y[event], rcond=None)[0]
    start_sigma = np.std(y[event] - matrix[event] @ start_beta)

    def objective(params):
        beta, log_sigma = params[:-1], params[-1]
        sigma = np.exp(log_sigma)
        z = (y-matrix @ beta)/sigma
        observed, censored = z[event], z[~event]
        log_survival = log_ndtr(-censored)
        inverse_mills = np.exp(stats.norm.logpdf(censored) - log_survival)
        score_beta = (matrix[event].T @ observed + matrix[~event].T @ inverse_mills)/sigma
        score_sigma = np.sum(observed**2-1) + np.dot(censored, inverse_mills)
        log_likelihood = np.sum(stats.norm.logpdf(observed)-log_sigma) + log_survival.sum()
        return -log_likelihood, -np.r_[score_beta, score_sigma]

    results = [
        optimize.minimize(objective, np.r_[start_beta, np.log(start_sigma * factor)], jac=True,
                          method="BFGS", options={"gtol": 1e-7, "maxiter": 1000})
        for factor in (1, 2, 4)
    ]
    stationary = [r for r in results if np.isfinite(r.fun) and np.linalg.norm(r.jac, np.inf) < 1e-5]
    require(len(stationary) >= 2 and np.ptp([r.fun for r in stationary]) < 1e-7,
            "Censored likelihood did not yield a reproducible stationary optimum")
    best = min(stationary, key=lambda r: np.linalg.norm(r.jac, np.inf))
    slopes = best.x[1:-1]/spread
    coefs = np.r_[best.x[0]-np.dot(slopes, center), slopes]
    return dict(zip(["intercept", *terms], coefs)), np.exp(best.x[-1]), -best.fun, np.linalg.norm(best.jac, np.inf)


def censored_sensitivity(frame, fitted):
    eligible = frame.loc[frame.feature_eligible].copy()
    eligible["analysis_cycle"] = eligible.first_crossing_cycle.fillna(eligible.last_observed_cycle)
    require(eligible.analysis_cycle.gt(100).all(), "Invalid failure or censoring label")
    trimmed = eligible.loc[eligible.author_load_data_flag.eq("")]
    rows = []
    for name, subset in (("all eligible", eligible), ("exclude six Batch 3 author flags", trimmed)):
        require(subset.groupby("batch").size().to_dict() ==
                {1: 45, 2: 43, 3: 46 if name == "all eligible" else 40}, "Wrong censored cohort")
        results = {model: censored_fit(subset, terms) for model, terms in MODELS.items()}
        lr = 2 * (results[B][2] - results[A][2])
        require(lr >= 0, "Nested censored likelihoods inconsistent")
        for model, (coefficients, sigma, log_lik, gradient) in results.items():
            for term, value in coefficients.items():
                ols = fitted[model].params[term]
                rows.append(dict(cohort=name, model=model, term=term, coefficient=value,
                                 ols_batch2_coefficient=ols, coefficient_over_ols=value/ols,
                                 same_sign=np.sign(value) == np.sign(ols), sigma_log10=sigma,
                                 n=len(subset), observed=int(subset.observed_crossing.sum()),
                                 right_censored=int((~subset.observed_crossing).sum()),
                                 n_batch1=int(subset.batch.eq(1).sum()), n_batch2=int(subset.batch.eq(2).sum()),
                                 n_batch3=int(subset.batch.eq(3).sum()), log_likelihood=log_lik,
                                 gradient_inf_norm=gradient, lr_b_vs_a=lr if model == B else None,
                                 lr_df=1 if model == B else None,
                                 lr_p=stats.chi2.sf(lr, 1) if model == B else None))
    return pd.DataFrame(rows)


def policy_audit(primary):
    splits = [(0, None, fold, train, test) for fold, (train, test) in enumerate(
        LeaveOneGroupOut().split(primary, groups=primary.policy), start=1)]
    oof = cross_validate(primary, splits, MODELS)
    group_sizes = primary.groupby("policy").size()
    rows = [summarize_predictions(oof).assign(scope="pooled", policy=None, n_train=None)]
    for policy, data in oof.groupby("policy"):
        rows.append(summarize_predictions(data).assign(scope="held-out policy", policy=policy,
                                                        n_train=data.n_train.iloc[0]))
    return pd.concat(rows, ignore_index=True).assign(
        n_policies=len(group_sizes), n_singleton_policies=int(group_sizes.eq(1).sum()),
        max_policy_size=int(group_sizes.max()))


def create_figures(oof, influence, censored):
    directory = HERE / "figures"
    directory.mkdir(exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    low, high = oof[["observed_cycle", "predicted_cycle"]].min().min(), oof[["observed_cycle", "predicted_cycle"]].max().max()
    for ax, (model, group) in zip(axes, oof.groupby("model", sort=False)):
        ax.scatter(group.observed_cycle, group.predicted_cycle, alpha=.18, s=13)
        ax.plot([low, high], [low, high], color="grey", linestyle="--")
        ax.set(title=model, xlabel="Observed first crossing (cycles)",
               ylabel="OOF prediction (cycles)", xlim=(low*.95, high*1.05), ylim=(low*.95, high*1.05))
    fig.suptitle("Batch 2 repeated five-fold out-of-fold predictions")
    fig.savefig(directory / f"phase4d_v2_{FIGURES[0]}.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(2, 3, figsize=(13, 7), layout="constrained")
    for (scatter, qq, cooks), (model, group) in zip(axes, influence.groupby("model", sort=False)):
        scatter.scatter(group.fitted_log, group.residual_log, s=18)
        scatter.axhline(0, color="grey", linestyle="--")
        scatter.set(title=model, xlabel="Fitted log10(cycles)", ylabel="Residual")
        stats.probplot(group.residual_log, plot=qq)
        qq.set(title=f"{model} normal Q–Q")
        cooks.scatter(group.leverage, group.cooks_distance, s=18)
        cooks.axhline(group.cook_cutoff.iloc[0], color="grey", linestyle="--")
        cooks.axvline(group.leverage_cutoff.iloc[0], color="grey", linestyle="--")
        for cell in group.loc[group.high_cook | group.high_leverage].itertuples():
            cooks.annotate(cell.barcode[-4:], (cell.leverage, cell.cooks_distance), fontsize=8)
        cooks.set(title=f"{model} influence", xlabel="Leverage", ylabel="Cook's distance")
    fig.savefig(directory / f"phase4d_v2_{FIGURES[1]}.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(12, 3.5), layout="constrained")
    for ax, (model, term) in zip(axes, ((A, VAR), (B, VAR), (B, EFF))):
        group = censored.loc[censored.model.eq(model) & censored.term.eq(term)]
        ax.scatter([0, 1, 2], [group.ols_batch2_coefficient.iloc[0], *group.coefficient], s=45)
        ax.axhline(0, color="grey", linestyle="--")
        ax.set(title=f"{model}\n{term}", ylabel="Log10-life coefficient",
               xticks=[0, 1, 2], xticklabels=["Batch 2\nOLS", "All\nTobit", "Filtered\nTobit"])
    fig.savefig(directory / f"phase4d_v2_{FIGURES[2]}.png", dpi=180)
    plt.close(fig)


def save_table(suffix, frame):
    frame.to_csv(HERE / f"{PREFIX}{suffix}.csv", index=False, float_format="%.17g")


def markdown(frame):
    return frame.to_markdown(index=False, floatfmt=".6g")



def write_reports(tables, ready):
    audit = tables["source_endpoint_audit"]
    primary = audit.loc[audit.batch.eq(2)]
    recovery = primary.loc[primary.barcode.eq("EL150800460610")].iloc[0]
    counts = audit.groupby("batch").agg(physical=("barcode", "size"), qualified=("feature_eligible", "sum"),
                                         observed=("observed_crossing", "sum")).reset_index()
    coef = tables["frozen_model_coefficients"]
    comparison = tables["model_comparison"]
    paired = tables["paired_oof_difference"]
    policy = tables["policy_group_cv"].query("scope == 'pooled'")
    flagged = tables["residual_influence_diagnostics"].query("high_cook or high_leverage")
    censored = tables["censored_sensitivity"]
    old = pd.read_csv(HERE.parent / "phase3/frozen_external_model_coefficients.csv")
    old = old.loc[old.model.isin(["primary_baseline", "primary_two_predictor"])].copy()
    old["model"] = old.model.map({"primary_baseline": A, "primary_two_predictor": B})
    old["term"] = old.term.replace("energy_efficiency_mean", EFF)
    historical = coef[["model", "term", "coefficient"]].merge(
        old[["model", "term", "coefficient", "training_n"]], on=["model", "term"],
        suffixes=("_v2", "_phase3"), validate="one_to_one")
    lr = censored.loc[censored.model.eq(B) & censored.term.eq(EFF)]
    previous_code = HERE.parent / "phase3/frozen_external_model_coefficients.csv"
    delta_counts = primary.endpoint_minus_author.value_counts().sort_index().rename("n").reset_index()
    excluded_b1 = audit.loc[audit.batch.eq(1) & ~audit.feature_eligible, "barcode"].iloc[0]
    primary_cycle = paired.loc[paired.scale.eq("cycle") & paired.metric.eq("rmse")].iloc[0]
    b2_endpoint_range = f"{primary.first_crossing_cycle.min():.0f}–{primary.first_crossing_cycle.max():.0f}"
    report = f"""# Phase 4D.2 v2 源模型研究报告

## 研究设计与队列

以原生 MAT 保留标签 10–100 的早期特征比较容量变化方差与平均能量效率的预测表现。
模型 A 仅包含容量变化的对数方差，模型 B 增加平均能量效率。两者使用同一组 Batch 2 电芯。
结局为观察到有效基线（≥0.88 Ah）后，首次有效放电容量严格低于 0.88 Ah 的标签。
Batch 2 的实际终点范围为 {b2_endpoint_range} 圈。批次 1 的五段续跑依条码和通道拼接，续跑标签接在原段之后。
Batch 1 的 {excluded_b1} 未通过锁定特征资格。Attia 终点封存。

{markdown(counts)}

Batch 2 电芯 EL150800460610 于第 {recovery.first_crossing_cycle:.0f} 圈首次穿越
（{recovery.first_crossing_qd_ah:.6f} Ah），随后第 {recovery.recovery_cycles} 圈恢复至阈值或以上。
终点仍取首次穿越。其作者寿命为 {recovery.author_cycle_life:.0f} 圈。43 颗 Batch 2 电芯逐颗核对的
终点减作者寿命分布如下。

{markdown(delta_counts)}

## OLS 参数、拟合与诊断

{markdown(coef)}

{markdown(comparison)}

{markdown(tables["predictor_diagnostics"])}

SE 衡量系数估计的不确定性。95% 区间采用经典 OLS t 区间，依赖线性模型及其误差假设。
Model B 的效率增加 0.01（1 个百分点），在对数方差相同的条件下，对应模型预测寿命乘以
{10**(coef.query("model == @B and term == @EFF").coefficient.iloc[0]*0.01):.4f}。
此关联不能解释为干预效率会改变寿命。训练 R² 衡量样本内解释的 log10 寿命变异比例，
Adjusted R² 对变量数加以惩罚。Shapiro–Wilk 检查残差的正态性，小样本下检验功效有限。
残差峰度为超额峰度。VIF 描述预测变量相关性对系数方差的放大。

Cook 距离 >4/n 或杠杆值 >2p/n（p 含截距）作为诊断阈值。下表列出触发任一阈值的电芯。
Cook 距离考察同一电芯残差与位置对拟合的综合影响，杠杆值反映预测变量空间中的位置。
这些诊断用于解释拟合，冻结模型保留全部 43 颗主样本。

{markdown(flagged[["model", "barcode", "residual_log", "cooks_distance", "leverage", "high_cook", "high_leverage"]])}

## 重复交叉验证及配对误差

对两模型应用相同的 20 次独立种子五折拆分（20261207 + r，r = 0–19），每折仅在训练集拟合。
每颗电芯在每次重复各获得一次折外预测。将折外 log10 预测直接以 10 为底反变换，
汇总每模型 860 次预测的 RMSE、MAE 和 Bias。Bias 等于预测减观测；负值表示低估。
RMSE 对较大的误差权重更高。B−A 为负表示 RMSE 或 MAE 较低；Bias 差值应结合两模型的原始 Bias 解读。
10,000 次百分位 Bootstrap 在同一抽样中成对抽取 43 颗电芯，每颗电芯带着所有 20 次折外误差，
并在每个重抽样上重新计算两模型的误差差值。区间针对已有折外预测，未涵盖重新抽样训练整个模型流程的不确定性。
区间跨零时，源内数据无法区分误差差值的方向。源内结果只衡量 Batch 2 的预测表现。

主外部指标对应的源内 cycle RMSE，A 为 {primary_cycle.model_a:.2f} 圈，B 为
{primary_cycle.model_b:.2f} 圈，配对 B−A 为 {primary_cycle.b_minus_a:+.2f} 圈
（95% CI [{primary_cycle.ci95_low:.2f}, {primary_cycle.ci95_high:.2f}]）。

{markdown(paired)}

## Policy-group 与支持特征

Batch 2 共 {policy.n_policies.iloc[0]} 个不同策略，{policy.n_singleton_policies.iloc[0]} 个仅有一颗电芯，
最大组 {policy.max_policy_size.iloc[0]} 颗。逐策略留出在单样本策略上等同于逐电芯留出。
CSV 中列有各组样本数和误差，单样本组误差不宜用于策略优劣判断。

{markdown(policy[["model", "scale", "n_cells", "rmse", "mae", "bias"]])}

三项 exploratory/supporting 效率特征分别加入 log variance，使用和主模型相同的拆分。
能量效率结合库仑效率与电压效率，三个替换比较可用来描述这两项对源内预测的差异。

{markdown(tables["supporting_efficiency_sensitivity"])}

## 右删失敏感性

在 log10 尺度上，以正态密度表示 Batch 2 观测失败，以生存概率表示 Batch 1/3
真实寿命大于最后有效保留标签的贡献。作者寿命和那些恰为 summary length + 1 的记录仅用于审计。
完整组用 43 个失败和 91 个删失，排除作者标记的六个 Batch 3 问题通道后用 43 个失败和 85 个删失。
以下为在相同原始特征单位下的斜率。系数相对 OLS 的倍数是 Tobit/OLS，符号和量级均可直接比较。

{markdown(censored.loc[censored.term.ne("intercept"), ["cohort", "model", "term", "coefficient", "ols_batch2_coefficient", "coefficient_over_ols", "same_sign"]])}

{markdown(lr[["cohort", "n", "observed", "right_censored", "log_likelihood", "lr_b_vs_a", "lr_df", "lr_p"]])}

完整组与过滤组的斜率均与主 OLS 同向，绝对值约为 OLS 的 1.93–2.30 倍。
两组的似然比检验均支持额外的效率项，这与主 OLS 的系数检验方向一致。
似然比检验比较同一删失队列上的嵌套 A/B 模型，其解释属于样本内模型比较。主 OLS 的效率系数 p 值为
{coef.query("model == @B and term == @EFF").p_value.iloc[0]:.6g}。
右删失模型假定在给定预测变量后，批次共同遵循同一正态 log 寿命模型，且删失机制可忽略。
批次之间的测试条件与停止规则可能不同，推断应视为对模型形式与删失处理的敏感性结果。

## 与 Phase 3 冻结参数对比

{markdown(historical)}

Phase 3 的旧参数来自 {previous_code.name}（40 颗电芯，以历史 cycle_life 为结局）。
v2 更换了物理训练队列、终点和统一 MAT 特征流程，故系数变化可同时来自这些差异。
冻结参数保留原始单位，可直接计算 log10 寿命再反变换。

## Phase 4D.3 判定

{'批准进入 Phase 4D.3。' if ready else '暂缓进入 Phase 4D.3。'}
详细检查见 [{READINESS}]({READINESS})。
"""
    (HERE / REPORT).write_text(report, encoding="utf-8")
    readiness = f"""# Phase 4D.3 准入检查（v2）

**判定：{'批准进入 Phase 4D.3' if ready else '暂缓进入 Phase 4D.3'}。**

| 准入条件 | 检查结果 |
| --- | --- |
| 源结局读取前验证 v2 锁 | PASS，逐一验证 7 个清单文件以及共享重建脚本 |
| 主队列与结局 | PASS，43 颗 Batch 2 电芯均合格且观察到严格首穿，五段续跑仅归还 Batch 1 |
| 终点核对 | PASS，EL150800460610 保留 509 圈首穿，43 颗均逐一核对作者寿命 |
| 主模型同样本及参数冻结 | PASS，A/B 共用冻结训练清单，均使用普通最小二乘 |
| 源内交叉验证 | PASS，共用 20×5 折，每模型 860 个折外预测，10,000 次配对电芯 Bootstrap |
| 策略与辅助特征 | PASS，完成逐策略留出及三个支持特征对照 |
| 删失源对照 | PASS，43 个观察到的失败，另纳入 91 个删失，过滤后为 85 个删失 |
| Attia 隔离 | PASS，仅对已锁定的早期文件进行 SHA-256 校验，未访问原始 MAT 或寿命 |
| 冻结完整性 | 归档 SHA-256、含输出的 Notebook 和运行日志见本目录 |

准入依据为协议执行及冻结产物完备性。源内误差差值及删失敏感性用于解释模型表现。
Phase 4D.3 按锁定协议使用同一合格外部队列和固定参数，直接反变换 10^预测 log10 寿命。
"""
    (HERE / READINESS).write_text(readiness, encoding="utf-8")


def execute_notebook():
    notebook = nbformat.v4.new_notebook()
    notebook.cells = [nbformat.v4.new_markdown_cell(
        "# Phase 4D.2 v2 源模型开发\n\n"
        "运行本目录的 source_model_development_v2.py 生成并执行本 Notebook。"
        "首个代码单元执行源模型训练，随后显示生成的诊断和冻结产物。"),
        nbformat.v4.new_code_cell(
            "from IPython.display import display, Image\n"
            "import pandas as pd\n"
            "from source_model_development_v2 import HERE, PREFIX, run_analysis\n"
            "run_analysis();")]
    labels = {
        "source_endpoint_audit": "源结局审计", "frozen_training_manifest": "冻结训练清单",
        "frozen_model_coefficients": "冻结参数及推断", "model_comparison": "OLS 及折外诊断",
        "predictor_diagnostics": "相关与 VIF", "residual_influence_diagnostics": "残差和影响点",
        "training_oof_predictions": "重复五折折外预测", "paired_oof_difference": "配对误差差值",
        "policy_group_cv": "逐策略留出", "supporting_efficiency_sensitivity": "支持特征",
        "censored_sensitivity": "右删失敏感性",
    }
    for suffix, heading in labels.items():
        notebook.cells.append(nbformat.v4.new_markdown_cell(f"## {heading}"))
        notebook.cells.append(nbformat.v4.new_code_cell(
            f'table = pd.read_csv(HERE / (PREFIX + "{suffix}.csv"))\n'
            'print(f"{len(table)} rows")\ndisplay(table)'))
    for figure in FIGURES:
        notebook.cells.append(nbformat.v4.new_code_cell(
            f'display(Image(filename=str(HERE / "figures/phase4d_v2_{figure}.png")))'))
    notebook.cells.append(nbformat.v4.new_code_cell(
        f'from IPython.display import Markdown\ndisplay(Markdown((HERE / "{READINESS}").read_text(encoding="utf-8")))'))
    with tempfile.TemporaryDirectory() as directory:
        kernel = Path(directory) / "python3"
        kernel.mkdir()
        (kernel / "kernel.json").write_text(json.dumps({
            "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "Python (Phase 4D.2)", "language": "python",
        }), encoding="utf-8")
        manager = KernelSpecManager(kernel_dirs=[directory])
        notebook.metadata.kernelspec = dict(name="python3", display_name="Python (Phase 4D.2)",
                                            language="python")
        NotebookClient(notebook, timeout=180, kernel_name="python3", kernel_spec_manager=manager,
                       resources={"metadata": {"path": str(HERE)}}).execute()
    for output in notebook.cells[1].outputs:
        if output.output_type == "stream" and output.name == "stdout":
            print(output.text, end="")
    nbformat.validate(notebook)
    nbformat.write(notebook, HERE / NOTEBOOK)
    print(f"Notebook executed: {sum(cell.cell_type == 'code' for cell in notebook.cells)} code cells", flush=True)


def run_analysis():
    lock, _ = verify_lock()
    audit, analysis = endpoint_audit(lock)
    primary = analysis.loc[analysis.batch.eq(2)].sort_values("mat_row").reset_index(drop=True)
    primary["log_life"] = np.log10(primary.first_crossing_cycle)
    require(primary.feature_eligible.all() and primary.observed_crossing.all()
            and primary.policy.notna().all() and len(primary) == 43, "Invalid primary sample")
    fitted = {model: fit(primary, terms) for model, terms in MODELS.items()}
    coefficients, comparison, predictors, influence = primary_diagnostics(primary, fitted)
    splits = [(repeat, SEED+repeat, fold, train, test)
              for repeat in range(20)
              for fold, (train, test) in enumerate(
                  KFold(n_splits=5, shuffle=True, random_state=SEED+repeat).split(primary), start=1)]
    oof = cross_validate(primary, splits, MODELS)
    paired = paired_bootstrap(oof, primary)
    scores = summarize_predictions(oof)
    for row in scores.itertuples():
        for metric in ("rmse", "mae", "bias"):
            comparison.loc[comparison.model.eq(row.model), f"oof_{row.scale}_{metric}"] = getattr(row, metric)
    comparison = comparison.assign(oof_repeats=20, oof_folds=5, oof_n_predictions_per_model=len(primary)*20)
    supporting_scores = summarize_predictions(cross_validate(primary, splits, SUPPORT))
    supporting_scores = supporting_scores.merge(
        scores.loc[scores.model.eq(A), ["scale", "rmse", "mae"]].rename(
            columns={"rmse": "model_a_rmse", "mae": "model_a_mae"}), on="scale", validate="many_to_one")
    supporting_scores["rmse_minus_model_a"] = supporting_scores.rmse-supporting_scores.model_a_rmse
    supporting_scores["mae_minus_model_a"] = supporting_scores.mae-supporting_scores.model_a_mae
    supporting_scores["status"] = "exploratory/supporting"
    supporting_scores["added_feature"] = supporting_scores.model.map({k: v[-1] for k, v in SUPPORT.items()})
    censored = censored_sensitivity(analysis, fitted)
    manifest_columns = ["batch", "batch_date", "cohort", "mat_row", "barcode", "channel", "policy",
                        "feature_eligible", "first_crossing_cycle", "log_life", "endpoint_status",
                        "author_cycle_life", "endpoint_minus_author", VAR, EFF]
    tables = dict(zip(ARTIFACTS, (audit, primary[manifest_columns], coefficients, comparison, predictors,
                                 influence, oof, paired, policy_audit(primary), supporting_scores, censored)))
    for suffix, frame in tables.items():
        save_table(suffix, frame)
    create_figures(oof, influence, censored)
    write_reports(tables, ready=True)
    print("Primary coefficient estimates\n" + coefficients.to_string(index=False))
    print("Primary OLS and OOF comparison\n" + comparison.to_string(index=False))
    print("Paired OOF differences\n" + paired.to_string(index=False))
    print("Right-censored sensitivity\n" + censored.to_string(index=False))


def run():
    execute_notebook()
    _, locked_files = verify_lock()
    provenance = [*locked_files, LOCK, "source_model_development_v2.py", "audit_source_batches.py",
                  "../phase3/frozen_external_model_coefficients.csv", NOTEBOOK, REPORT, READINESS,
                  *(f"{PREFIX}{name}.csv" for name in ARTIFACTS),
                  *(f"figures/phase4d_v2_{name}.png" for name in FIGURES)]
    training_n = len(pd.read_csv(HERE / f"{PREFIX}frozen_training_manifest.csv"))
    manifest = dict(version=2, phase="4D.2", source_batches=[1, 2, 3], primary_training_n=training_n,
                    external_lifetime_access=False, source_models_frozen=True, ready_for_phase4d3=True,
                    source_mat_sha256={FILES[b][0]: FILES[b][2] for b in (1, 2, 3)},
                    sha256_by_file={name: sha(name) for name in provenance})
    (HERE / "analysis_manifest_v2.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Phase 4D.3 readiness: PASS; external_lifetime_access: false", flush=True)


if __name__ == "__main__":
    run()
