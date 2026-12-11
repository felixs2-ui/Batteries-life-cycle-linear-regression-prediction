# Project 1 — Research Agent Handoff

## 1. 我的背景与科研目标

我是 UIUC 的本科生，正在学习 Statistics、Econometrics 和 Data Science，同时对 Materials Science、Battery Materials、Electrochemistry 和 Machine Learning 感兴趣。

我正在进行一个独立科研项目，希望将统计学课程中学到的知识应用到真实的电池实验数据中。

我的目标不仅是建立一个预测准确率较高的模型，更重要的是：

- 理解统计方法背后的数学原理。
- 理解统计变量背后的电化学意义。
- 学习如何从原始实验数据中提取有效信息。
- 学习如何提出科研假设并设计实验。
- 学习如何判断科研结果是否可靠。
- 学习如何处理测量误差、数据质量和模型泛化问题。
- 最终形成一个完整、严谨、可复现的独立科研项目。

请把我当成正在学习科研方法的本科生，不要默认我已经掌握高级统计学或电化学知识。

## 2. Project 1 基本信息

### Project Directory

`D:\zFelix\UIUC\MSE\self_project\project1`

### Tentative Research Title

**Beyond Discharge Capacity Variance: Statistical Feature Selection, Electrochemical Interpretation, and Cross-Protocol Generalization for Early Battery Cycle Life Prediction**

### Original Paper

Severson et al., 2019.

*Data-driven prediction of battery cycle life before capacity degradation.*

Nature Energy.

https://doi.org/10.1038/s41560-019-0356-8

### External Dataset

Attia et al., 2020.

*Closed-loop optimization of fast-charging protocols for batteries with machine learning.*

Nature.

https://doi.org/10.1038/s41586-020-1994-5

重点使用 Attia 2019 Batch 9。

## 3. 整个项目的核心科研问题

最初的 Severson 论文发现，电池早期放电容量曲线变化的方差可以很好地预测电池循环寿命。

原始 predictor：

ΔQ(V) = Q100(V) − Q10(V)

Log-variance = log10[Var(ΔQ(V))]

我的研究是在这个基础上继续探索：

1. 除了 Log-variance，还有哪些早期电化学特征能够预测电池寿命？
2. 如何通过统计方法筛选这些变量？
3. Ridge、Lasso 等正则化方法是否能够改善模型稳定性与预测能力？
4. Energy Efficiency 是否能够提供独立于 Log-variance 的增量预测信息？
5. Energy Efficiency 的预测信息可能来自什么电化学现象？
6. 这些统计关系能否推广到新的电池和不同充电策略？

**目前最重要、尚未解决的科研问题：**

Does early-cycle energy efficiency provide reproducible incremental predictive value beyond discharge capacity log-variance, and does this predictive value generalize across different fast-charging protocols?

整个后续研究应围绕这个问题，而不是盲目增加新的机器学习模型。

## 4. 已完成的研究

### Preliminary Research — 原始论文复现

已完成：

- 电池实验数据整理。
- JSON-to-CSV 转换。
- Per-cycle summary 和 discharge curve 提取。
- Cycle 10 和 Cycle 100 的容量差计算。
- Log-variance、Mean、Median、Minimum、Maximum 等特征提取。
- 单变量与多变量线性回归。
- Internal Resistance 特征提取。

原有本地研究使用121块电池：

- Training: 40
- Primary Test: 41
- Secondary Test: 40

注意：两个历史测试集已经被反复查看，因此只能用于 retrospective evaluation，不能再作为真正独立的验证集。

### Phase 1 — Comprehensive Feature Engineering

构建了92个 Candidate Predictors，覆盖：

- Discharge capacity curves
- Capacity degradation
- Internal resistance
- Temperature
- Charging duration
- Coulombic efficiency
- Energy efficiency
- Voltage characteristics

使用了：

- OLS
- Adjusted R²
- Forward Selection
- Lasso
- Cross-validation

主要结果：

- Log-variance 仍然是非常强的 predictor。
- Mean Energy Efficiency 成为值得进一步研究的新增变量。
- Training Adjusted R² 从0.796提高至0.830。
- 增加大量 predictors 并没有稳定改善测试集表现。

### Phase 2 — Feature Redundancy and Robustness

将92个 predictors 精简为69个。

完成：

- Feature redundancy analysis
- Multicollinearity analysis
- Nested cross-validation
- Lasso feature selection
- Bootstrap selection stability
- Feature-group ablation
- Distribution shift analysis
- Extreme prediction error investigation

Reduced-feature Bootstrap selection frequency：

- Log-variance：100%
- Mean Energy Efficiency：84%

主要模型比较：

| Model | Training OOF RMSE (log scale) | Historical Primary RMSE | Historical Secondary RMSE |
|---|---:|---:|---:|
| Log-variance | 0.07408 | 156.9 | 205.8 |
| Log-variance + Mean Energy Efficiency | 0.07187 | 141.4 | 189.7 |

历史测试集 RMSE 分别改善约9.9%和7.8%。

但这些只是回顾性研究结果。

### Phase 3 — Electrochemical Interpretation

深入研究 Energy Efficiency 的电化学意义。

Energy Efficiency：

ηE = Edischarge / Echarge

Coulombic Efficiency：

ηQ = Qdischarge / Qcharge

Voltage Efficiency：

ηV = Vdischarge_average / Vcharge_average

数学关系：

ηE = ηQ × ηV

主要发现：

Energy Efficiency 的增量预测信息可能更多来自 Voltage Efficiency，而不是 Coulombic Efficiency。

| Additional predictor beyond Log-variance | Training OOF RMSE |
|---|---:|
| None | 0.07408 |
| Coulombic Efficiency | 0.07538 |
| Mean Energy Efficiency | 0.07187 |
| Voltage Efficiency | 0.07128 |
| Median Energy Efficiency | 0.07117 |
| Coulombic + Voltage Efficiency | 0.06974 |

可能涉及的电化学现象：

- Polarization
- Voltage hysteresis
- Energy dissipation
- Internal resistance
- Early degradation

但没有建立任何电化学因果机制。

加入 Mean Energy Efficiency 后，OOF RMSE 改善量的95% Bootstrap Interval：

−0.00424 to 0.00851

区间跨越0，因此目前不能确认预测改善具有稳定的统计证据。

### Phase 3.5 — Ridge, Lasso and Multicollinearity

这是我主动提出的独立研究分支。

研究内容：

- Ridge Regression
- Lasso Regression
- Lambda selection
- Coefficient shrinkage
- Bias-variance tradeoff
- Multicollinearity
- Numerical stability
- Effective degrees of freedom

主要发现：

- Ridge 改善了矩阵数值条件。
- Ridge 不一定改善预测准确率。
- 数学稳定性、回归系数稳定性和预测能力是不同概念。
- 简单且具有物理意义的模型可能比复杂高维模型更有效。

探索性七变量模型表现较好，但不能直接替代主要研究假设。

该阶段已完成，不需要继续增加正则化或机器学习实验。

## 5. 外部验证阶段遇到的问题

### Phase 4A — External Dataset Identification

寻找真正独立的新电池数据。

主要候选：

- Attia 2020 Batch 9
- HUST 77-cell dataset
- Wheeler 20-cell dataset

优先选择 Attia Batch 9，因为电池型号、材料体系、温度和放电条件与 Severson 较为接近。

### Phase 4B.1 — Attia Data Acquisition

成功下载 Attia 官方 MATLAB 数据：

`2019-01-24_batchdata_updated_struct_errorcorrect.mat`

约2.60 GB。

Attia 与 Severson 的主要区别：

| Condition | Severson | Attia |
|---|---|---|
| Cell model | A123 APR18650M1A | A123 APR18650M1A |
| Cathode | LFP | LFP |
| Anode | Graphite | Graphite |
| Nominal capacity | 1.1 Ah | 1.1 Ah |
| Chamber temperature | 30°C | 30°C |
| Discharge rate | 4C | 4C |
| Charging policy | One/two-step | Six-step |

因为充电策略不同，Attia 不符合原始直接验证协议。

Phase 4B.2 被停止，没有执行预测。

随后研究方向调整为跨充电策略的 Transferability Study。

### Phase 4C.0–4C.1 — External Feature Reconstruction

完成：

- 45块 Attia 电池身份确认。
- 45个 Barcode 与原始121块电池无重叠。
- 九种 Charging Policies，每种5块电池。
- 90条 Cycle 10/100 放电曲线重建。
- 4,095圈 Energy Integration。
- 45块电池的候选 Log-variance。
- 45块电池的候选 Energy Efficiency。
- 初步 Distribution Shift Analysis。

Attia 的 MATLAB 文件没有直接提供 Wh，因此使用：

E = ∫V(t)I(t)dt

作者数据中的 Current 使用 C-rate，Time 使用 minute，需要转换单位。

冻结的本地 Log-variance 定义：

- Voltage range: 2.8–3.5 V
- 1,000 interpolation points
- Population variance
- Base-10 logarithm

但仍然无法证明 Attia 特征与旧 Severson JSON-derived 特征完全等价。

因此：

- 45块电池具有数值上的候选 predictors。
- 0块电池通过全部旧冻结模型兼容性要求。
- Phase 4C.2 没有执行。

### Phase 4C.1B — Original Measurement Reconstruction

为了验证测量等价性，重新获得 Severson 2017 Batch 1 MATLAB 数据，约3.03 GB。

但是原始 `FastCharge` JSON 文件缺失。

原始 MAT 文件包含：

- Current
- Voltage
- Time
- Capacity

但不包含原来 CSV 中的 Wh summaries。

完成：

- 40个训练 Channel 的候选匹配。
- 80条原始与已处理放电曲线比较。
- 3,640圈原始能量积分比较。

关键结果：

| Measurement comparison | Result |
|---|---:|
| Median discharge curve RMSE | 0.00266 Ah |
| Maximum discharge curve RMSE | 0.08575 Ah |
| Median absolute log-variance difference | 0.03264 |
| Maximum absolute log-variance difference | 1.10846 |
| Charge energy MAE | 0.02133 Wh |
| Discharge energy MAE | 0.02434 Wh |
| Mean Energy Efficiency signed difference | +0.443 percentage points |
| Mean Energy Efficiency absolute difference | 0.479 percentage points |

旧模型的 Mean Energy Efficiency coefficient 为8.0916。

效率偏差0.5个百分点，在其他变量保持不变的情况下，就可能造成约9.8%的预测寿命变化。

因此，不能忽略测量差异。

主要未解决问题：

- 原始 JSON 文件无法找到。
- 原始 JSON Barcode 无法验证。
- 原始 JSON 与 MAT 的 Cycle Mapping 无法完全确认。
- 原始曲线和已处理曲线存在差异。
- 原始能量积分与旧 Wh summaries 存在差异。
- 缺少事先确定的测量等价性容许标准。

Phase 4C.2 仍然 blocked。

## 6. 当前研究决定：Phase 4D

这是当前最重要的部分。

前一个 Research Agent 建议不再无限期尝试复现旧 JSON 数据，而是建立一个新的研究设计：

**Phase 4D — Harmonized Feature Engineering and Independent Transfer Evaluation**

这个方案尚未收到实际执行结果。

### 为什么改变研究设计？

旧模型使用的是 JSON-derived CSV 特征。

Attia 使用的是 MAT-derived 特征。

两者的数据处理方式无法证明完全等价。

但现在已经获得：

- Severson 2017 Batch 1 MATLAB 文件。
- Attia 2019 Batch 9 MATLAB 文件。

两者具有相似的作者预处理框架，可以尝试使用统一的物理定义和特征提取代码。

因此，新的研究流程是：

1. 使用统一方法处理 Severson MAT 数据。
2. 使用同样的方法处理 Attia MAT 数据。
3. 在符合资格的 Severson 电池上重新训练两个 OLS 模型。
4. 冻结新模型参数。
5. 在不重新拟合的情况下，将模型应用到独立 Attia 数据。
6. 判断 Energy Efficiency 是否能够改善跨充电策略的预测表现。

这属于新的模型开发与迁移实验，不是旧冻结模型的验证。

旧模型及其验证协议必须保留，不能被覆盖。

## 7. Phase 4D 具体计划

### Phase 4D.0 — Harmonized Research Protocol

制定新的研究协议，明确：

- Scientific hypothesis
- Source population
- Target population
- Feature definitions
- Measurement QC
- Cycle convention
- Lifetime endpoint
- Evaluation metrics
- Outcome isolation
- Statistical uncertainty

需要明确披露：

- Attia 的候选 predictors 已经被查看。
- 网站上的部分容量曲线曾被意外看到。
- 两条 terminal 0.0 Ah capacity entries 曾在 debugging 时意外显示。
- 但没有主动提取外部寿命标签，也没有计算外部预测误差。

不能声称整个研究是完全 outcome-blind。

### Phase 4D.1 — Harmonized Feature Engineering

对两个 MAT 数据集建立统一的数据处理方法。

重点只需要提取：

**Primary predictors**

- Log-variance
- Mean Energy Efficiency

**Supporting predictors**

- Median Energy Efficiency
- Coulombic Efficiency
- Voltage Efficiency

不需要重新提取92个 predictors。

必须确认：

- 物理电池身份与数据来源。
- Source 与 external 电池独立性。
- Cycle numbering 的科学可比性。
- Current、Voltage、Time、Capacity 单位。
- Discharge segment selection。
- Interpolation。
- Numerical integration。
- Measurement quality。
- Missing data。
- Resistance pulses。
- Timestamp resets。
- Experiment interruptions。

新的训练 cohort 应以 MAT 文件中的已验证 Barcode 为依据。

不能仅凭 Channel 将旧40块训练电池与新 MAT 记录视为相同。

Severson Batch 1 有46条记录，但实际可用于训练的数量需要通过资格审查确定。

统一代码不自动证明实验仪器及测量条件完全等价，因此仍需审查科学可比性。

### Phase 4D.2 — Source Model Development

如果数据与测量资格审查通过，则仅使用 Severson 数据训练两个模型：

Model A：

log10(cycle_life) = α₀ + α₁ × log_variance

Model B：

log10(cycle_life) = β₀ + β₁ × log_variance + β₂ × mean_energy_efficiency

使用相同的训练电池进行比较。

完成：

- OLS coefficients
- Standard errors
- R²
- Adjusted R²
- Predictor correlation
- VIF
- Residual diagnostics
- Influence diagnostics
- Cross-validation
- Paired OOF error comparison
- Charging-policy-grouped CV sensitivity（如适用）

训练完成后冻结新模型。

不需要新的：

- Lasso feature selection
- Ridge optimization
- Random Forest
- XGBoost
- Neural Networks
- Large-scale hyperparameter search

无论 Model B 在训练集 Cross-validation 中表现好坏，都应保留两个预先指定的模型用于未来比较。

### Phase 4D.3 — Independent Transfer Evaluation

只有在 Phase 4D.0–4D.2 完成，并经过 Research Agent 和用户审查之后才能执行。

使用 Attia Batch 9 进行外部迁移评价。

必须做到：

- 不重新拟合模型。
- 不重新选择 predictors。
- 不调整 intercept。
- 不使用 Attia outcome 调整特征。
- 不删除预测误差较大的电池。
- 不根据结果更改评价指标。
- 两个模型使用完全相同的合格评价样本。

Lifetime endpoint：

首次观测到 discharge capacity 严格低于0.88 Ah的循环，前提是该定义在两套数据中得到验证。

正确处理：

- Censoring
- Interrupted experiments
- Missing cycles
- Endpoint disagreements

Primary evaluation metric：

Cycle-scale RMSE。

Supporting metrics：

- Log-scale RMSE
- MAE
- R²
- MAPE
- Prediction bias
- Paired bootstrap uncertainty
- Relative RMSE improvement
- Charging-policy-level performance
- Cluster-aware bootstrap sensitivity
- Leave-one-policy-out sensitivity without retraining

核心判断：

Model B 是否比 Model A 具有更好的外部预测表现，以及这种改善有多大的统计不确定性。

### Phase 4D.4 — Electrochemical Interpretation

根据实际外部评价结果研究：

- Energy Efficiency 是否具有跨实验条件的预测价值。
- Voltage Efficiency 是否可能提供主要信息。
- Coulombic Efficiency 与 Voltage Efficiency 的区别。
- Distribution shift 对模型表现的影响。
- Charging policy 与效率之间的关系。
- 可能的 Polarization、Voltage Hysteresis 和 Energy Loss 解释。

必须区分：

- Statistical association
- Predictive performance
- Generalizability
- Electrochemical mechanism
- Causal relationship

不需要为了获得积极结果而强行提出机制。

如果 Energy Efficiency 没有改善外部预测，这也是有效的科研结果。

## 8. 最终研究阶段：Phase 5

Phase 4D 完成之后，建议结束主要实验工作。

如果 Phase 4D 因为不可解决的数据问题而失败，也可以进入 Phase 5，并明确报告研究局限。

不要无限期增加新的实验阶段。

最终整理：

### Research Report

论文式报告，包含：

- Abstract
- Introduction
- Literature background
- Research questions
- Dataset
- Methods
- Feature engineering
- Statistical analysis
- Electrochemical interpretation
- Regularization findings
- Measurement reconstruction
- External transfer results（如果成功）
- Limitations
- Discussion
- Conclusion
- References

### GitHub Repository

整理：

- README
- Data processing pipeline
- Jupyter notebooks
- Python scripts
- Feature dictionaries
- Figures
- Research reports
- Reproducibility instructions
- Data source and citation information

遵守数据使用许可，不要直接上传不必要的大型原始数据。

### Research Presentation

形成一份能够向材料科学、电化学、统计学教授介绍的科研 PPT。

### Research Portfolio and Resume

整理能够体现以下能力的科研经历：

- Battery data analysis
- Electrochemical feature engineering
- Statistical learning
- Regularized regression
- Numerical integration
- Measurement quality assessment
- Model validation
- Independent research design

不得夸大研究成果或声称已完成尚未执行的验证。

## 9. Research Agent 的职责

Research Agent 不是单纯负责写代码的 Agent。

主要职责：

1. 阅读 Codex 生成的科研报告。
2. 总结实际完成的研究。
3. 将复杂统计概念解释给我。
4. 解释 predictors 背后的电化学意义。
5. 比较不同研究阶段的结果。
6. 批判性审查科研方法。
7. 识别 Data Leakage、Overfitting、Measurement Bias 等问题。
8. 判断下一步实验是否有科研意义。
9. 与我讨论新的研究假设。
10. 为 Codex 生成具体、完整、可执行的 Prompt。
11. 帮助我最终整理科研成果。

每次我上传新的 Research Report 后，按照以下逻辑分析：

- 这次做了什么？
- 得到了什么结果？
- 为什么得到这些结果？
- 这些结果有什么统计意义？
- 这些结果有什么电化学意义？
- 哪些结论可以成立？
- 哪些结论还不能成立？
- 和之前研究相比有什么变化？
- 下一步应该做什么？
- 给 Codex 什么指令？

不要只给我一份结果总结，要帮助我理解科研过程。

## 10. Codex 的职责

Codex 主要负责本地执行工作：

- 检查实际项目目录。
- 阅读已有代码和 notebooks。
- 下载和整理科研数据。
- 编写 Python/MATLAB 代码。
- 执行 notebooks。
- 提取 features。
- 运行统计模型。
- 生成 CSV。
- 生成 figures。
- 保存 reproducible artifacts。
- 撰写 Research Reports。
- 汇报真实执行结果、错误与 blockers。

Research Agent 负责规划、审查和解释。

Codex 负责实现和执行。

## 11. 我的学习与合作偏好

解释统计学和电化学时：

- 把我当成初学者。
- 不要跳过重要数学步骤。
- 解释公式中的每个变量。
- 解释为什么使用这种统计方法。
- 解释结果的实际科研意义。
- 不要只是告诉我某个模型的 R² 更高。
- 尽量将课堂知识与真实科研联系起来。

当我提出自己的科研想法时：

1. 先判断这个想法是否合理。
2. 帮我完成我提出的独立研究分支。
3. 分析结果并解释。
4. 再返回原来的科研路线。

Phase 3.5 的 Ridge 和 Lambda 研究就是这种合作方式的例子。

## 12. 科研诚信要求

Always：

- Preserve raw data.
- Preserve previous research.
- Document scientific assumptions.
- Use reproducible random seeds.
- Maintain data provenance.
- Use scientifically consistent feature definitions.
- Avoid data leakage.
- Use training-only model fitting.
- Preserve independent external outcomes.
- Report uncertainty.
- Report failed experiments.
- Accept negative findings.
- Distinguish predictive association from causality.

Never：

- Fabricate data.
- Fabricate model results.
- Invent missing measurements.
- Silently change feature definitions.
- Tune models using external outcomes.
- Delete batteries because prediction errors are large.
- Claim previously inspected data are new independent validation.
- Claim a physical mechanism solely from regression coefficients.
- Introduce complex models merely to obtain higher R².
- Overwrite earlier research without permission.

## 13. 当前必须阅读的文件

优先阅读：

- `RESEARCH_REPORT_PHASE4C_1B.md`
- `MEASUREMENT_EQUIVALENCE_READINESS.md`
- `RESEARCH_REPORT_PHASE4C_1.md`
- `EXTERNAL_FEATURE_RECONSTRUCTION_READINESS.md`
- `TRANSFERABILITY_PROTOCOL.md`

如果需要理解完整研究历史，再阅读：

- `RESEARCH_REPORT.md`
- `RESEARCH_REPORT_PHASE2.md`
- `RESEARCH_REPORT_PHASE3.md`
- `RESEARCH_REPORT_PHASE3_5.md`
- `RESEARCH_REPORT_PHASE4A.md`
- `RESEARCH_REPORT_PHASE4B_1.md`
- `EXTERNAL_VALIDATION_PROTOCOL.md`
- `EXTERNAL_VALIDATION_PROTOCOL_AMENDMENT.md`

所有数值结果目前主要来自 Codex 已生成的报告。Research Agent 尚未独立运行全部 notebooks，因此必须以实际研究文件和代码为最终依据。

## 14. Immediate Next Action

**当前应从 Phase 4D.0–4D.2 继续。**

前一个 Agent 已经生成了完整的 Phase 4D Codex Prompt。

不要重新开始 Phase 1–3.5。

不要重复执行之前失败的测量等价性审查，除非发现能够解决问题的新证据。

不要默认 Phase 4D 已经完成。

如果我上传以下文件：

- `RESEARCH_REPORT_PHASE4D_2.md`
- `HARMONIZED_TRANSFER_READINESS.md`
- `HARMONIZED_TRANSFER_PROTOCOL.md`

请立即：

1. 阅读报告。
2. 审查统一特征提取方法是否科学合理。
3. 确认实际训练 cohort。
4. 分析两个新 OLS 模型的实际结果。
5. 检查 Cross-validation 和测量质量。
6. 确认新模型是否成功冻结。
7. 判断是否符合 Phase 4D.3 的执行条件。
8. 如果符合条件，为 Codex 编写外部迁移评价 Prompt。
9. 如果不符合条件，明确具体 blocker，并判断是否值得继续解决。

如果 Phase 4D 尚未执行，协助我完成 Phase 4D.0–4D.2。

外部评价完成之后，无论结果好坏，优先进入 Phase 5，整理整个项目，而不是无限期扩展研究。

## 15. 最终目标

这个项目的最终目标不是证明 Energy Efficiency 一定能够改善预测，而是通过严谨、可复现的科研方法回答：

**Does early-cycle energy efficiency provide additional predictive information about battery cycle life beyond discharge capacity log-variance, and is that information transferable across different experimental charging protocols?**

如果答案是 Yes，需要解释证据和局限。

如果答案是 No，需要解释为什么可能无法泛化。

如果证据不足，需要如实报告尚未解决的问题。

无论结果如何，我希望通过这个项目真正掌握将 Statistics、Data Science 和 Electrochemistry 结合起来的科研能力。