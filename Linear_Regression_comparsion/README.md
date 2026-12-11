# Battery cycle-life regression project

Research files are organized by phase. Run notebooks from their own phase folder, in numerical order. Each phase reads earlier phase outputs through relative paths and writes results into its own folder.

| Phase | Notebooks | Main outputs |
|---|---|---|
| [Phase 1](phase1/) | `01`–`03` | Comprehensive features, feature dictionary, baseline/model comparison, [report](phase1/RESEARCH_REPORT.md) |
| [Phase 2](phase2/) | `04`–`05` | Reduced feature pool, selection/shift analyses, [report](phase2/RESEARCH_REPORT_PHASE2.md) |
| [Phase 3](phase3/) | `06`–`08` | Efficiency decomposition, quality audit, robust models, [report](phase3/RESEARCH_REPORT_PHASE3.md), [validation protocol](phase3/EXTERNAL_VALIDATION_PROTOCOL.md) |
| [Phase 3.5](phase3_5/) | `09` | Ridge/Lasso lambda search, multicollinearity and stability, [report](phase3_5/RESEARCH_REPORT_PHASE3_5.md) |
| [Phase 4A](phase4a/) | `10` | Independent dataset identification, feature/provenance audit, [report](phase4a/RESEARCH_REPORT_PHASE4A.md), [protocol amendment](phase4a/EXTERNAL_VALIDATION_PROTOCOL_AMENDMENT.md) |
| [Phase 4B.1](phase4b/) | `11` | Official Attia Batch 9 acquisition and outcome-blind eligibility audit, [readiness decision](phase4b/EXTERNAL_VALIDATION_READINESS.md), [report](phase4b/RESEARCH_REPORT_PHASE4B_1.md). Direct frozen-model scoring stopped at class B. |

Each folder contains its phase's `.py` implementation, generated CSVs, executed notebooks and `figures/`. The source `summary_csv/`, `curve_csv/`, original notebooks and original feature files remain one level above this directory, under `project1/`.

To execute a notebook programmatically, set the working directory to that notebook's phase folder. For example, from `phase2/`:

```powershell
python -c "import nbformat,nbclient; p='04_feature_selection_refinement.ipynb'; n=nbformat.read(p,as_version=4); nbclient.NotebookClient(n,timeout=7200,kernel_name='python3').execute(); nbformat.write(n,p)"
```

The `build_*.py` scripts generate notebook templates and overwrite saved notebook outputs. Use them only when intentionally regenerating the notebooks, then execute the resulting notebooks again.
