# Internal Resistance 与循环寿命：本次结果

共 121 颗物理电芯，主训练组 40 颗，排除 0 颗。
主模型只在 Train 组拟合，IR 单位为 mΩ：

`log10(life) = 2.64098 -0.36081 × log_variance -0.06381 × IR100`

## 不同 cycle 的内阻与 log10(life) 的相关性

| 内阻特征 | Pearson r | Spearman rho |
|---|---:|---:|
| ir_10_mohm | -0.490 | -0.641 |
| ir_20_mohm | -0.477 | -0.617 |
| ir_50_mohm | -0.443 | -0.579 |
| ir_100_mohm | -0.453 | -0.597 |
| delta_ir_100_10_mohm | +0.203 | +0.073 |

IR100 在全体电芯中与寿命呈中等负相关。ΔIR100−10 的 Pearson 相关较弱，
Spearman 相关接近零，尚不能说明存在稳定的单调关系。
这些是探索性相关；未作多重比较校正，不据此选择最佳 cycle。

## 加入内阻后是否改善预测？

| 评估组 | 模型 | R² (log) | RMSE (cycles) | MAE (cycles) |
|---|---|---:|---:|---:|
| Train 5-fold OOF | log_variance | 0.791 | 114.4 | 98.6 |
| Prim. Test | log_variance | 0.837 | 156.9 | 110.8 |
| Sec. test | log_variance | 0.599 | 205.8 | 137.1 |
| Train 5-fold OOF | log_variance + IR100 (primary) | 0.856 | 109.2 | 80.5 |
| Prim. Test | log_variance + IR100 (primary) | 0.839 | 155.0 | 104.0 |
| Sec. test | log_variance + IR100 (primary) | 0.158 | 267.7 | 230.2 |
| Train 5-fold OOF | log_variance + delta IR (exploratory) | 0.756 | 120.3 | 104.3 |
| Prim. Test | log_variance + delta IR (exploratory) | 0.847 | 154.0 | 108.3 |
| Sec. test | log_variance + delta IR (exploratory) | 0.597 | 208.8 | 137.8 |
| Prim. Test | Train median baseline | -0.161 | 442.3 | 248.5 |
| Sec. test | Train median baseline | -5.863 | 592.8 | 508.5 |

加入 IR100 后，主测试组改善很小，第二测试组误差明显增大。
训练组折外验证的改善并没有稳定转化为两个测试组的改善。
ΔIR 对照也没有显示稳定的误差下降。
因此 IR 可以作为第二个变量进行建模，但当前数据不支持“加入 IR 能稳定提高泛化能力”。

IR100 与 log10(life) 的 Pearson r 在 Train、Prim. Test、Sec. test 中分别为
-0.377、
-0.189、
+0.238。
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
