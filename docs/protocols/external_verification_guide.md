# 外部复核协议

## 复核范围

本协议界定第三方在不访问实验账户、API 密钥和本地大型缓存时可从公开仓库复核的内容，
并记录依赖本次实验原始运行工件的验证范围。

## 复核层级

### 层级一：公开仓库审阅

公开克隆可以直接审阅：

- 冻结的论文、代码和数据 revision；
- 54 项论文输出清单及其证据类型；
- 828 个现代实验单元的 canonical 结果表；
- 配置汇总、配对比较、失败分类和相对资源统计；
- 完成协议、停止规则、报告和提交证据索引。

建立分析环境：

```bash
git clone --recurse-submodules \
  https://github.com/GeYugong/sweagent-reproduction.git
cd sweagent-reproduction
python -m venv .venv-analysis
```

激活虚拟环境后安装依赖：

```bash
python -m pip install -r requirements-analysis.txt
python scripts/validate_full_reproduction_plan.py
```

`validate_full_reproduction_plan.py` 不调用模型 API，也不会启动新的实验批次。

### 层级二：公开工件再生成

论文源码聚合、作者公开实例分析、定性案例和 evaluator 重放使用固定上游子模块与清单。
各生成链的入口如下：

```bash
python scripts/reproduce_paper_source_aggregates.py
python scripts/reproduce_official_instance_analyses.py
python scripts/reproduce_official_qualitative_interface.py
python scripts/replay_official_evaluator.py
```

这些脚本的完整运行仍可能需要：

- Poppler/`pdftotext`；
- WSL2 或 Linux；
- Docker 与历史 SWE-bench 评测依赖；
- 按清单下载的作者公开大型工件。

具体版本和已经验证的环境见：

- `docs/audits/environment_audit.md`
- `docs/audits/evaluator_replay.md`
- `docs/audits/artifact_provenance.md`
- `docs/audits/zero_cost_regeneration_audit.md`

公开工件再生成不会替代论文原模型推理。

### 层级三：现代实验完整核验

现代实验完整核验需要本次运行保留的本地原始工件：

```bash
python scripts/validate_bounded_modern_completion.py
```

验证范围包括：

- 828/828 个 canonical 终态；
- 9 个配置各 92 个单元；
- 8 项预注册配对比较；
- 4,411 项 trajectories、predictions、scorecards 和终态日志哈希；
- 相对资源预算与完成标志。

大型原始工件位于本地 `outputs/`，默认受 `.gitignore` 排除。公开 Git 仓库保存路径、大小、
SHA-256、canonical 结果与统计，但不保存这些大型文件本身。没有原始工件集时，完整验证器
预期会报告缺失文件；这不应被解释为公开克隆包含全部原始证据。

## 统计再生成

原始工件齐全时，按以下顺序重新生成现代分析：

```bash
python scripts/analyze_modern_dev20_baseline.py
python scripts/analyze_bounded_modern_reproduction.py
python scripts/audit_full_reproduction_coverage.py
python scripts/validate_bounded_modern_completion.py
python scripts/validate_full_reproduction_plan.py
```

主要统计约定：

- 主要结局：`RESOLVED_FULL`
- 双侧 exact McNemar
- 八项比较的 Holm 校正
- 以实例为 cluster、保留四次重复的 10,000 次 bootstrap
- 固定 bootstrap seed：42

## 脚本执行边界

验证与分析脚本的执行范围不包括：

- 调用付费模型 API；
- 从环境文件读取并上传密钥；
- 启动额外重复或新增配置；
- 将现代模型结果标记为论文原模型结果；
- 把未知美元价格记为零。

任何重新运行模型的计划都应先冻结模型标识、端点、实例清单、重试协议和预算上限。

## 结果边界

公开证据形成的研究结论为：

论文公开工件审计和预算约束的现代模型 ACI 复现已经完成。

公开证据未形成以下研究结论：

论文当年的精确模型、全部未公开配置和私有运行工件已经被严格原样复现。

完整限制与威胁见 `docs/reports/reproduction_report.md` 第 10 节。
