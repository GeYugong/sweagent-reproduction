# SWE-agent 公开工件审计与现代模型 ACI 复现

本仓库对论文《SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering》
（arXiv `2405.15793v3`，NeurIPS 2024）开展两条相互独立的研究：

1. 从论文源码与作者公开工件复算、审计论文结果；
2. 使用现代模型执行预算约束的 Agent-Computer Interface（ACI）配对复现实验。

本项目已经完成公开工件层与现代模型实验层，但没有使用论文当年的退役模型完成严格原样重跑。
因此，准确结论是“**SWE-agent 公开工件审计与有界现代复现完成**”，而不是“整篇论文严格复现完成”。

## 项目状态

截至 2026-07-26：

| 研究层 | 状态 | 主要证据 |
| --- | --- | --- |
| 论文公开工件审计 | **完成** | 54/54 个论文输出进入可审计终态 |
| 现代模型 ACI 复现 | **完成** | 828/828 个预注册实验单元进入 canonical 终态 |
| 现代模型完整解决 | 285/828 | 总体 `RESOLVED_FULL` 比例为 34.4% |
| 原论文模型严格重跑 | **未完成** | 0/18 个 exact 实验启动 |
| 整篇论文 strict/exact 复现 | **未完成** | 退役模型、未公开配置与私有运行工件仍不可得 |

现代实验的唯一完成标志为：

```text
BOUNDED_MODERN_REPRODUCTION_COMPLETE
```

“828/828 完成”表示所有实验单元均已得到终态；“285/828 完整解决”表示其中 285 个单元最终通过
SWE-bench evaluator。两者分别描述实验完整性和 Agent 任务解决能力，不能混为一谈。

## 现代复现设计

- 模型：`gpt-5.6-terra`
- 数据：冻结的 `SWE-bench Lite dev`
- 独立实例：23
- ACI 配置：9
- 重复次数：4
- 实验单元：`23 × 9 × 4 = 828`
- 主要结局：`RESOLVED_FULL`
- 配对统计：双侧 exact McNemar、Holm 多重校正、按实例聚类的 10,000 次 bootstrap

### 配置结果

| 配置 | 完整解决 | 解决率 |
| --- | ---: | ---: |
| Default ACI | 34/92 | 37.0% |
| Edit without linting | 35/92 | 38.0% |
| No edit | 31/92 | 33.7% |
| Iterative search | 34/92 | 37.0% |
| No search | 28/92 | 30.4% |
| Window 30 | 34/92 | 37.0% |
| Full file | 29/92 | 31.5% |
| Full history | 27/92 | 29.3% |
| No demonstration | 33/92 | 35.9% |

八个变体相对 Default ACI 的配对比较在 Holm 校正后均未达到 `α = 0.05` 的统计显著性。
本次实验没有因为结果方向追加第五次重复、新模型、新 prompt、新配置或 Lite test 样本。

详细结果见
[现代复现最终报告](docs/reports/bounded_modern_reproduction_report.md)和
[综合复现报告](docs/reports/reproduction_report.md)。

## 研究结论与声明边界

### 已完成的证据范围

本研究完成了 SWE-agent 论文公开工件审计，以及基于现代模型的预算约束 ACI 复现实验。
现代实验覆盖 9 种配置、23 个 SWE-bench Lite 开发实例和 4 次重复，共 828 个实验单元。

### 未完成的证据范围

- 论文原模型的完整重跑；
- 论文绝对性能的精确现代模型复现；
- 所有 ACI 变体等效的统计结论；
- 整篇论文全部实验的 strict/exact reproduction。

现代实验只有 23 个独立实例。四次重复有助于估计运行波动，但实例级统计功效仍有限；
不显著结果不能解释为 ACI 设计完全无效。

## 快速查看

- [文档索引](docs/README.md)
- [现代复现最终报告](docs/reports/bounded_modern_reproduction_report.md)
- [综合复现报告](docs/reports/reproduction_report.md)
- [现代单元级结果](data/derived/bounded_modern_cell_results.csv)
- [现代配置汇总](data/derived/bounded_modern_configuration_summary.csv)
- [现代配对比较](data/derived/bounded_modern_pairwise_comparisons.csv)
- [失败分类汇总](data/derived/bounded_modern_failure_summary.csv)
- [最终机器可读分析](data/manifests/bounded_modern_final_analysis.json)
- [公开工件完成审计](docs/audits/public_artifact_completion_audit.md)
- [提交证据索引](data/manifests/reproduction_evidence_index.json)

## 获取仓库

```bash
git clone --recurse-submodules \
  https://github.com/GeYugong/sweagent-reproduction.git
cd sweagent-reproduction

python -m venv .venv-analysis
# Linux/macOS: source .venv-analysis/bin/activate
# Windows PowerShell: .venv-analysis\Scripts\Activate.ps1
python -m pip install -r requirements-analysis.txt
```

仓库包含四个固定版本的上游子模块：

- `code/SWE-agent`
- `code/SWE-bench`
- `code/SWE-bench-experiments`
- `code/humanevalfix-results`

若克隆时没有使用 `--recurse-submodules`，可执行：

```bash
git submodule update --init --recursive
```

## 验证与再生成

### 公开克隆可执行的合同验证

```bash
python scripts/validate_full_reproduction_plan.py
```

该命令验证论文输出清单、公开工件完成状态、现代研究声明边界及受 Git 管理的证据记录。

### 完整现代工件验证

```bash
python scripts/validate_bounded_modern_completion.py
```

该命令还会检查 828 个 canonical 终态和 4,411 项原始工件哈希，因此需要与本次实验对应的
本地 `outputs/` 原始轨迹、预测、评分卡和终态日志。大型原始运行工件没有提交到 Git；
只有具备该原始工件集的环境才能执行完整验证。

在原始工件齐全时，可重新生成现代统计与报告：

```bash
python scripts/analyze_modern_dev20_baseline.py
python scripts/analyze_bounded_modern_reproduction.py
python scripts/audit_full_reproduction_coverage.py
```

公开工件的各条再生成链、历史 evaluator 重放和容器环境要求见
[外部复核指南](docs/protocols/external_verification_guide.md)。

## 数据与工件可用性

受 Git 管理的内容包括：

- 实验与完成协议；
- canonical 单元级结果和统计汇总；
- 失败分类与相对资源账本；
- 报告、派生 CSV、机器可读分析；
- 原始工件路径、大小和 SHA-256 索引。

以下内容默认不进入 Git：

- 大型原始 trajectories、predictions、scorecards 和 evaluator logs；
- Docker 镜像与 benchmark 缓存；
- API 凭据与本地环境文件；
- 可重新下载的官方大型工件。

因此，公开仓库能够审查方法、结果、统计和证据索引，但仅凭 Git 克隆无法重新执行全部
4,411 项原始工件字节级核验。该限制不隐藏在“复现完成”表述中。

## 版本冻结

- 论文：arXiv `2405.15793v3`
- SWE-agent：`658eb2842e8a8b00069b301338bc342b70538f7a`
- SWE-bench evaluator：`cfb20092bbbee9683176177b2f59b85f522e7f27`
- SWE-bench Lite：`81ad348adcaf3368691f4db2907f8fc97a8f7526`
- SWE-bench Full：`283547aced6224d4adbe55c678b4c9c43fe7d501`
- 现代 dev23 数据：`6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2`

这些提交用于建立可审计的时间对齐快照。上游论文没有声明唯一实现提交哈希，因此
SWE-agent 提交属于提交时间之前最后一个上游版本的研究选择，不是作者官方保证。

## 仓库结构

四个关键目录的本地说明： [冻结上游](code/README.md)、[运行输出与公开证据](outputs/README.md)、[论文快照](paper/README.md)、[本地运行补丁](patches/README.md)。

```text
.
├── artifacts/figures/    # 提交版 PDF 图表
├── code/                 # 固定版本的第三方上游子模块
├── conf/                 # 研究合同、矩阵与实验配置
├── data/manifests/       # 数据、完成状态和证据清单
├── data/derived/         # 表格与统计底层数据
├── docs/                 # 报告、审计、协议、计划与过程记录
├── logs/                 # 受 Git 管理的实验台账和摘要
├── outputs/              # 本地大型运行工件，默认不进入 Git
├── paper/                # 论文 PDF 与 arXiv 源码
├── patches/              # 独立运行副本的适配补丁
└── scripts/              # 环境、分析、验证与再生成脚本
```

## 安全与研究规范

- API 密钥只通过环境变量或未跟踪的本地密钥文件提供；
- 任何未知价格均不记录为零成本；
- 已得到模型响应的失败不会通过选择性重试被重新采样；
- 现代结果、作者公开工件和论文原模型结果使用不同证据标签；
- 正式现代实验在本地 WSL2/Docker 完成，模型推理通过 API 调用，不需要本地 GPU；
- 临时服务器目录已在本地实验完成后删除。

## 引用

引用本仓库时可使用根目录的 [`CITATION.cff`](CITATION.cff)。论文原文应同时引用：

> Yang et al. “SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering.”
> NeurIPS 2024. arXiv:2405.15793.

## 许可证

| 内容范围 | 许可证 |
| --- | --- |
| 本研究原创代码与配置 | [MIT](LICENSE) |
| 本研究原创文档、实验记录与派生统计摘要 | [CC BY 4.0](LICENSE-DOCS) |
| 第三方子模块、论文、数据与官方工件 | [各自来源条款](THIRD_PARTY_NOTICES.md) |

根许可证不改变第三方内容的版权或使用条件。具体文件范围与上游许可证状态记录在
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
