"""Build and execute the internal-resistance regression notebook using a local kernel."""
from pathlib import Path
import nbformat as nbf
from jupyter_client import KernelManager

ROOT = Path(__file__).resolve().parent
cells = []

def md(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip()))

def code(text):
    cells.append(nbf.v4.new_code_cell(text.strip()))

md(r"""
# Multiple linear regression: internal resistance

在原有 `log_variance → log10(cycle_life)` 模型上加入第二个自变量。

**主模型预先指定为**：
\[
\log_{10}(L)=\beta_0+\beta_1\log_{10}(\mathrm{Var}(Q_{100}-Q_{10}))+\beta_2 IR_{100}.
\]

同时探索 `ΔIR = IR100 − IR10`。负值合法，不对 ΔIR 取对数。
`IR100` 和 `ΔIR` 分别作为第二个变量，不同时加入主模型。
内阻来自 summary 的 `dc_internal_resistance`，图表和模型使用 mΩ（原值乘 1000）。
cycle 指 CSV 中的 `cycle_index`，按标签取值，不按行号取值，也不额外平移编号。

使用已有 `cell_features_batch1.csv` 的物理电芯、寿命标签及 `paper_split`。
只用 cycle 10–100 的内阻构造特征；保留原 CSV，不重新定义寿命。
主结果采用已有 Train / Prim. Test / Sec. test 划分；另给出与旧 notebook 一致的随机划分。
所有模型使用相同电芯和相同划分。测试集仅作评估，不据此选择内阻特征。
""")
code(r"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display
from scipy.stats import pearsonr, spearmanr
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, cross_val_predict, train_test_split
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
import statsmodels.api as sm

project_dir = Path.cwd()
if not (project_dir / 'cell_features_batch1.csv').exists():
    project_dir = project_dir / 'project1'
output_dir = project_dir / 'ir_regression_results'
output_dir.mkdir(exist_ok=True)
df = pd.read_csv(project_dir / 'cell_features_batch1.csv')
assert df['cell_id'].is_unique and df['barcode'].is_unique
assert set(df['paper_split']) == {'Train', 'Prim. Test', 'Sec. test'}
print('Input physical cells:', len(df))
display(df['paper_split'].value_counts().rename('n').to_frame())
""")
md("""
## 1. Extract early-cycle resistance

非有限值、零和负内阻作为缺失值处理；不插值、不用后期数值补齐早期数据。
导出缺失审计。跨电芯相关性每颗电芯贡献一个点；同一电芯多圈记录不当作独立样本。
""")
code(r"""
records, trajectories = [], []
for row in df.itertuples(index=False):
    path = project_dir / 'summary_csv' / f'{row.cell_id}_structure_summary.csv'
    summary = pd.read_csv(path, usecols=['cycle_index', 'dc_internal_resistance'])
    assert summary['cycle_index'].is_unique, f'Duplicate cycle labels: {row.cell_id}'
    ir = summary.set_index('cycle_index')['dc_internal_resistance'].sort_index()
    ir = ir.where(np.isfinite(ir) & ir.gt(0)) * 1000
    record = {'cell_id': row.cell_id}
    for cycle in [10, 20, 50, 100]:
        record[f'ir_{cycle}_mohm'] = ir.get(cycle, np.nan)
    record['delta_ir_100_10_mohm'] = record['ir_100_mohm'] - record['ir_10_mohm']
    early = ir.loc[(ir.index >= 10) & (ir.index <= 100)]
    early = early.reindex(range(10, 101))
    trajectories.append(early.rename(row.cell_id))
    records.append(record)

data = df.merge(pd.DataFrame(records), on='cell_id', validate='one_to_one')
ir_by_cycle = pd.DataFrame(trajectories)
ir_by_cycle.index.name = 'cell_id'
required = ['log_variance', 'cycle_life', 'ir_100_mohm', 'delta_ir_100_10_mohm']
data[required] = data[required].replace([np.inf, -np.inf], np.nan)
audit = data[['cell_id', 'barcode', 'paper_split']].copy()
audit['missing_required'] = data[required].apply(
    lambda row: ', '.join(row.index[row.isna()]), axis=1)
audit['invalid_lifetime'] = data['cycle_life'].le(100) | data['cycle_life'].isna()
audit['included'] = audit['missing_required'].eq('') & ~audit['invalid_lifetime']
audit.to_csv(output_dir / 'data_audit.csv', index=False)
data = data.loc[audit['included']].copy().set_index('cell_id')
data['log_cycle_life'] = np.log10(data['cycle_life'])
ir_by_cycle = ir_by_cycle.reindex(data.index)
data.to_csv(output_dir / 'cell_features_with_ir.csv')
print(f'Included: {len(data)}; excluded: {(~audit.included).sum()}')
display(data[['ir_10_mohm', 'ir_100_mohm', 'delta_ir_100_10_mohm']].describe())
""")
md("""
## 2. Correlation with cycle life

分别计算 Pearson（线性相关）及 Spearman（单调相关），同时报告原始寿命和 log10 寿命。
Train、两个测试组和全部电芯分别报告，以观察组间差异。
相关性和 p 值是探索性描述；多个 cycle 的 p 值未做多重比较校正，不用于挑选模型变量。
""")
code(r"""
ir_features = ['ir_10_mohm', 'ir_20_mohm', 'ir_50_mohm', 'ir_100_mohm',
               'delta_ir_100_10_mohm']
def correlation_record(x, y):
    valid = np.isfinite(x) & np.isfinite(y)
    x, y = np.asarray(x)[valid], np.asarray(y)[valid]
    if len(x) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return dict(n=len(x), pearson_r=np.nan, pearson_p=np.nan,
                    spearman_rho=np.nan, spearman_p=np.nan)
    r, p = pearsonr(x, y)
    rho, sp = spearmanr(x, y)
    return dict(n=len(x), pearson_r=r, pearson_p=p, spearman_rho=rho, spearman_p=sp)

correlations = []
for group in ['All', 'Train', 'Prim. Test', 'Sec. test']:
    subset = data if group == 'All' else data.loc[data['paper_split'].eq(group)]
    for feature in ir_features:
        for target in ['cycle_life', 'log_cycle_life']:
            correlations.append(dict(group=group, feature=feature, target=target,
                **correlation_record(subset[feature], subset[target])))
correlations = pd.DataFrame(correlations)
correlations.to_csv(output_dir / 'ir_lifetime_correlations.csv', index=False)
display(correlations.query("group == 'All'").round(4))

fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout='constrained')
for ax, feature in zip(axes, ['ir_100_mohm', 'delta_ir_100_10_mohm']):
    for group, subset in data.groupby('paper_split'):
        ax.scatter(subset[feature], subset['log_cycle_life'], label=group, alpha=.7, s=25)
    r = correlation_record(data[feature], data['log_cycle_life'])['pearson_r']
    ax.set(xlabel=feature.replace('_', ' '), ylabel='log10(cycle life)',
           title=f'All cells: Pearson r = {r:+.3f}')
    ax.legend(fontsize=8)
fig.savefig(output_dir / 'ir_vs_lifetime.png', dpi=160)
plt.show()
""")
md("""
## 3. What does “different cycle” mean?

上图回答“不同电芯在某一 cycle 的内阻与最终寿命是否相关”。下图进一步区分：

* 左图：对 cycle 10–100 中每个 cycle，计算跨电芯 `IR(k)` 与 `log10(life)` 的相关性。
* 右图：每颗电芯内部，cycle 编号与内阻的 Spearman 相关性。每颗电芯单独计算，
  不把重复测量合并后计算总体 p 值。时间自相关意味着这些 rho 仅作轨迹描述。

仅观察前 100 圈，不能据此推断内阻在整个寿命中始终单调变化，也不能作因果解释。
""")
code(r"""
cycle_correlations = []
for group in ['All', 'Train', 'Prim. Test', 'Sec. test']:
    subset = data if group == 'All' else data.loc[data['paper_split'].eq(group)]
    for cycle in ir_by_cycle.columns:
        cycle_correlations.append(dict(group=group, cycle_index=cycle,
            **correlation_record(ir_by_cycle.loc[subset.index, cycle], subset['log_cycle_life'])))
cycle_correlations = pd.DataFrame(cycle_correlations)
cycle_correlations.to_csv(output_dir / 'ir_correlation_by_cycle.csv', index=False)
within = pd.DataFrame([
    dict(cell_id=cell_id, **correlation_record(series.index.to_numpy(dtype=float), series.to_numpy()))
    for cell_id, series in ir_by_cycle.iterrows()
]).rename(columns={'pearson_p': 'pearson_p_naive', 'spearman_p': 'spearman_p_naive'})
# Drop naive p values: successive cycles are not independent observations.
within = within.drop(columns=['pearson_p_naive', 'spearman_p_naive'])
within.to_csv(output_dir / 'within_cell_ir_cycle_correlations.csv', index=False)
fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout='constrained')
for group, subset in cycle_correlations.groupby('group'):
    axes[0].plot(subset['cycle_index'], subset['pearson_r'], label=group)
axes[0].set(xlabel='Cycle index', ylabel='Pearson r: IR(k) vs log10(life)', ylim=(-1, 1))
axes[0].legend(fontsize=8)
axes[1].hist(within['spearman_rho'].dropna(), bins=16, edgecolor='white')
axes[1].set(xlabel='Within-cell Spearman rho: cycle vs IR (10-100)', ylabel='Cell count')
fig.savefig(output_dir / 'ir_cycle_correlations.png', dpi=160)
plt.show()
display(within[['n', 'pearson_r', 'spearman_rho']].describe())
""")
md("""
## 4. Fair comparison of prediction models

主模型的两个变量固定为 `log_variance + IR100`。
`log_variance + ΔIR` 是预先列出的探索性对照。每个模型只在训练电芯上拟合。
R² 同时标出 log 尺度及 cycle 尺度；RMSE、MAE 用反变换后的 cycle 数计算。
`10**prediction` 未作反变换偏差修正。寿命中位数基线仅从训练集计算。

5 折交叉验证仅在 Train 组进行，每颗电芯只产生一次折外预测；汇总折外 R² / RMSE / MAE。
额外的随机 80/20 划分沿用旧 notebook 的 `random_state=42`，只作为另一种评估条件，
不可与 paper split 的数字直接混作改善幅度。数据缺少论文中的部分电芯，本结果并非完整论文复现。
""")
code(r"""
feature_sets = {
    'log_variance': ['log_variance'],
    'log_variance + IR100 (primary)': ['log_variance', 'ir_100_mohm'],
    'log_variance + delta IR (exploratory)': ['log_variance', 'delta_ir_100_10_mohm'],
}
train_ids = data.index[data['paper_split'].eq('Train')]
train_y = data.loc[train_ids, 'log_cycle_life']
metric_rows, prediction_rows, fitted_models = [], [], {}

def evaluate(protocol, group, name, ids, pred_log):
    actual = data.loc[ids, 'cycle_life'].to_numpy()
    actual_log = data.loc[ids, 'log_cycle_life'].to_numpy()
    predicted = 10.0 ** np.asarray(pred_log)
    metric_rows.append(dict(protocol=protocol, group=group, model=name, n=len(ids),
        r2_log=r2_score(actual_log, pred_log), r2_cycles=r2_score(actual, predicted),
        rmse_cycles=np.sqrt(mean_squared_error(actual, predicted)),
        mae_cycles=mean_absolute_error(actual, predicted)))
    for cell_id, y, yhat in zip(ids, actual, predicted):
        prediction_rows.append(dict(protocol=protocol, group=group, model=name,
            cell_id=cell_id, actual_cycles=y, predicted_cycles=yhat, residual_cycles=y-yhat))

cv = KFold(n_splits=5, shuffle=True, random_state=42)
for name, features in feature_sets.items():
    model = LinearRegression().fit(data.loc[train_ids, features], train_y)
    fitted_models[name] = model
    cv_pred = cross_val_predict(LinearRegression(), data.loc[train_ids, features], train_y, cv=cv)
    evaluate('paper split', 'Train 5-fold OOF', name, train_ids, cv_pred)
    for group in ['Prim. Test', 'Sec. test']:
        ids = data.index[data['paper_split'].eq(group)]
        evaluate('paper split', group, name, ids, model.predict(data.loc[ids, features]))

median_train = data.loc[train_ids, 'cycle_life'].median()
for group in ['Prim. Test', 'Sec. test']:
    ids = data.index[data['paper_split'].eq(group)]
    evaluate('paper split', group, 'Train median baseline', ids,
             np.full(len(ids), np.log10(median_train)))

random_train, random_test = train_test_split(data.index, test_size=.2, random_state=42)
for name, features in feature_sets.items():
    model = LinearRegression().fit(data.loc[random_train, features], data.loc[random_train, 'log_cycle_life'])
    evaluate('random 80/20 seed 42', 'Test', name, random_test, model.predict(data.loc[random_test, features]))
evaluate('random 80/20 seed 42', 'Test', 'Train median baseline', random_test,
         np.full(len(random_test), np.log10(data.loc[random_train, 'cycle_life'].median())))

metrics = pd.DataFrame(metric_rows)
predictions = pd.DataFrame(prediction_rows)
metrics.to_csv(output_dir / 'model_metrics.csv', index=False)
predictions.to_csv(output_dir / 'predictions.csv', index=False)
split_manifest = data[['barcode', 'paper_split']].copy()
split_manifest['random_seed42_split'] = np.where(split_manifest.index.isin(random_train), 'Train', 'Test')
split_manifest.to_csv(output_dir / 'split_manifest.csv')
display(metrics.round(4))
""")
md("""
## 5. Interpret the second variable conditional on log_variance

以下系数和 HC3 稳健标准误只使用 Train 电芯。IR100 系数表示在固定 log_variance 后，
内阻每增加 1 mΩ 时 log10(life) 的变化；`10**beta_IR` 是模型给出的寿命倍数。
单变量相关性强不保证加入后改善测试误差；应比较相同测试电芯上的预测结果。
置信区间及 p 值依赖回归假设，不能证明因果关系。
""")
code(r"""
primary_name = 'log_variance + IR100 (primary)'
primary_features = feature_sets[primary_name]
ols = sm.OLS(train_y, sm.add_constant(data.loc[train_ids, primary_features])).fit(cov_type='HC3')
ci = ols.conf_int()
coefficient_table = pd.DataFrame({'coefficient': ols.params, 'HC3_std_error': ols.bse,
    'p_value': ols.pvalues, 'CI95_lower': ci[0], 'CI95_upper': ci[1]})
coefficient_table.to_csv(output_dir / 'primary_train_coefficients.csv')
display(coefficient_table)
print('Predicted life multiplier per +1 mOhm (fixed log_variance):', 10 ** ols.params['ir_100_mohm'])
print('Training predictor correlation:')
display(data.loc[train_ids, primary_features].corr())

fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), layout='constrained')
for ax, group in zip(axes, ['Prim. Test', 'Sec. test']):
    subset = predictions.query("protocol == 'paper split' and group == @group")
    for name in ['log_variance', primary_name]:
        points = subset.loc[subset['model'].eq(name)]
        ax.scatter(points['actual_cycles'], points['predicted_cycles'], label=name, alpha=.65, s=24)
    limit = subset[['actual_cycles', 'predicted_cycles']].to_numpy().max() * 1.05
    ax.plot([0, limit], [0, limit], 'k--', lw=1)
    ax.set(xlabel='Observed cycle life', ylabel='Predicted cycle life', title=group,
           xlim=(0, limit), ylim=(0, limit), aspect='equal')
    ax.legend(fontsize=7)
fig.savefig(output_dir / 'model_predictions.png', dpi=160)
plt.show()
display(predictions.query("protocol == 'paper split' and model == @primary_name and group != 'Train 5-fold OOF'")
        .assign(absolute_error=lambda x: x.residual_cycles.abs())
        .sort_values('absolute_error', ascending=False).head(10))
""")
md("""
## 6. Reading the results

* 比较 `model_metrics.csv` 同一组的 baseline 与 primary 行，才是加入 IR100 的增益。
* `delta_ir_100_10_mohm` 回答早期内阻变化量是否有信息；它与单个 cycle 的内阻水平是不同问题。
* 相关性按 split 分组可见其是否依赖电芯群体；全体相关性不会自动转化成跨组泛化能力。
* 多个 cycle 的相关性曲线仅作探索；若未来据此挑选 cycle，需要训练集内嵌套验证或新的独立测试集。
* 内阻本身与 cycle 编号的关系来自单颗电芯内的重复测量，不能与跨电芯的寿命相关性混为一谈。

所有结果在 `ir_regression_results/`。源特征表与其他 notebook 保持原样。
""")
code(r"""
from IPython.display import Markdown

all_corr = correlations.query("group == 'All' and target == 'log_cycle_life'").set_index('feature')
corr_lines = ['| 内阻特征 | Pearson r | Spearman rho |', '|---|---:|---:|']
for feature in ir_features:
    row = all_corr.loc[feature]
    corr_lines.append(f'| {feature} | {row.pearson_r:+.3f} | {row.spearman_rho:+.3f} |')
metric_lines = ['| 评估组 | 模型 | R² (log) | RMSE (cycles) | MAE (cycles) |',
                '|---|---|---:|---:|---:|']
for row in metrics.query("protocol == 'paper split'").itertuples(index=False):
    metric_lines.append(f'| {row.group} | {row.model} | {row.r2_log:.3f} | {row.rmse_cycles:.1f} | {row.mae_cycles:.1f} |')
report = f'''# Internal Resistance 与循环寿命：本次结果

共 {len(data)} 颗物理电芯，主训练组 {len(train_ids)} 颗，排除 {(~audit.included).sum()} 颗。
主模型只在 Train 组拟合，IR 单位为 mΩ：

`log10(life) = {ols.params['const']:.5f} {ols.params['log_variance']:+.5f} × log_variance {ols.params['ir_100_mohm']:+.5f} × IR100`

## 不同 cycle 的内阻与 log10(life) 的相关性

{chr(10).join(corr_lines)}

IR100 在全体电芯中与寿命呈中等负相关。ΔIR100−10 的 Pearson 相关较弱，
Spearman 相关接近零，尚不能说明存在稳定的单调关系。
这些是探索性相关；未作多重比较校正，不据此选择最佳 cycle。

## 加入内阻后是否改善预测？

{chr(10).join(metric_lines)}

加入 IR100 后，主测试组改善很小，第二测试组误差明显增大。
训练组折外验证的改善并没有稳定转化为两个测试组的改善。
ΔIR 对照也没有显示稳定的误差下降。
因此 IR 可以作为第二个变量进行建模，但当前数据不支持“加入 IR 能稳定提高泛化能力”。

IR100 与 log10(life) 的 Pearson r 在 Train、Prim. Test、Sec. test 中分别为
{correlations.query("group == 'Train' and feature == 'ir_100_mohm' and target == 'log_cycle_life'").iloc[0].pearson_r:+.3f}、
{correlations.query("group == 'Prim. Test' and feature == 'ir_100_mohm' and target == 'log_cycle_life'").iloc[0].pearson_r:+.3f}、
{correlations.query("group == 'Sec. test' and feature == 'ir_100_mohm' and target == 'log_cycle_life'").iloc[0].pearson_r:+.3f}。
相关方向在组间不一致，提示这段关系可能受组别或实验条件影响；仅凭这些结果不能确定原因。

## cycle 编号与内阻本身的关系

每颗电芯分别计算 cycle 10–100 内的 cycle 编号与 IR 的相关性，结果见
`within_cell_ir_cycle_correlations.csv` 和 `ir_cycle_correlations.png`。
电芯轨迹并不全都同向变化；这些相关系数描述早期轨迹，不能推出整个寿命中的变化规律。
重复测量有时间相关性，未将所有 cycle 作为相互独立样本计算显著性。

## 文件及复现

- `Multi Linear Regression.ipynb`：完整代码和已执行输出。
- `cell_features_with_ir.csv`：按物理电芯合并的新特征，原始特征表未改动。
- `ir_lifetime_correlations.csv`：原始寿命、log 寿命和分组的 Pearson / Spearman 结果。
- `ir_correlation_by_cycle.csv`：cycle 10–100 的相关性曲线数据。
- `model_metrics.csv`、`predictions.csv`、`split_manifest.csv`：指标、逐电芯预测和划分。
- `data_audit.csv`、`primary_train_coefficients.csv`：数据审计和训练系数。

所有数值由本地数据重新计算。只有数据中现存的电芯，不是完整论文复现。
随机 80/20 对照只用于延续旧 notebook 的评估条件，不与 paper split 混合比较。
任何后续基于本轮测试结果的模型调整，都需要新的独立评估。
'''
(output_dir / 'analysis_summary_zh.md').write_text(report, encoding='utf-8')
display(Markdown(report))

# Verify aligned sample counts, finite predictions, and a complete audit.
assert len(audit) == len(df)
assert predictions[['actual_cycles', 'predicted_cycles']].apply(np.isfinite).all().all()
assert metrics.query("protocol == 'paper split' and group == 'Prim. Test'")['n'].eq(41).all()
assert metrics.query("protocol == 'paper split' and group == 'Sec. test'")['n'].eq(40).all()
print('Validation passed: unique cells, complete audit, finite predictions, aligned test groups.')
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={
    'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
    'language_info': {'name': 'python', 'version': '3.13'},
})
path = ROOT / 'Multi Linear Regression.ipynb'
nbf.write(nb, path)

def execute_notebook():
    km = KernelManager(kernel_name='python3')
    km.start_kernel(cwd=str(ROOT))
    client = km.client()
    client.start_channels()
    try:
        client.wait_for_ready(timeout=90)
        for number, cell in enumerate(nb.cells):
            if cell.cell_type != 'code':
                continue
            msg_id = client.execute(cell.source)
            while True:
                msg = client.get_iopub_msg(timeout=180)
                if msg.get('parent_header', {}).get('msg_id') != msg_id:
                    continue
                kind, content = msg['msg_type'], msg['content']
                if kind == 'status' and content['execution_state'] == 'idle':
                    break
                if kind == 'execute_input':
                    cell.execution_count = content['execution_count']
                elif kind == 'stream':
                    cell.outputs.append(nbf.v4.new_output('stream', name=content['name'], text=content['text']))
                elif kind in ('display_data', 'execute_result'):
                    kwargs = dict(data=content['data'], metadata=content.get('metadata', {}))
                    if kind == 'execute_result':
                        kwargs['execution_count'] = content['execution_count']
                    cell.outputs.append(nbf.v4.new_output(kind, **kwargs))
                elif kind == 'error':
                    cell.outputs.append(nbf.v4.new_output('error', ename=content['ename'],
                        evalue=content['evalue'], traceback=content['traceback']))
                    nbf.write(nb, path)
                    raise RuntimeError('\n'.join(content['traceback']))
            print(f'Executed cell {number}', flush=True)
        nbf.validate(nb)
        nbf.write(nb, path)
    finally:
        client.stop_channels()
        km.shutdown_kernel(now=True)

if __name__ == '__main__':
    execute_notebook()
    print(path)
