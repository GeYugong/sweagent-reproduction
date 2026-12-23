# SWE-agent 有界现代复现最终报告

## 研究范围与完成边界

本研究完成了冻结 SWE-agent 快照上的九配置、23 个 SWE-bench Lite dev 实例、四重复配对实验，共 828 个预注册单元。主要结局为 `RESOLVED_FULL`。本报告支持“公开工件与预算约束的现代模型 ACI 研究复现完成”，不支持“论文原模型严格复现完成”；论文使用的退役模型、未公开配置和私有运行工件仍构成 exact reproduction 的边界。

唯一完成标志为：

`BOUNDED_MODERN_REPRODUCTION_COMPLETE`

## 数据完整性

- 预注册实验单元：828/828；
- 既有默认 ACI 基线：20；
- 新增、带原始 evaluator scorecard 的单元：697；
- 按冻结不可重试协议登记的终态：111；
- 总 canonical evaluator/协议终态：828；
- 原始轨迹：717 份；
- 原始 predictions：717 份；
- 原始 evaluator scorecards：717 份；
- 协议终态日志：111 份；
- 工件路径—哈希根：`9fca4e2c3f7c8985c3218d486fee95e3024e679ac0d385569f11fd0f67b50bd9`。

117 条不可重试清单记录中，有 6 条同时存在 evaluator scorecard；canonical 分析以 evaluator scorecard 为优先，只计一次。其余 111 条按预注册协议进入92单元配置分母并计为未解决，不因基础设施或格式失败而从分母中删除。

## 配置结果

| 配置 | RESOLVED_FULL | 解决率 | evaluator scorecards | 协议终态 |
|---|---:|---:|---:|---:|
| default_aci | 34/92 | 37.0% | 86 | 6 |
| edit_without_linting | 35/92 | 38.0% | 84 | 8 |
| no_edit | 31/92 | 33.7% | 81 | 11 |
| iterative_search | 34/92 | 37.0% | 81 | 11 |
| no_search | 28/92 | 30.4% | 79 | 13 |
| window_30 | 34/92 | 37.0% | 81 | 11 |
| full_file | 29/92 | 31.5% | 73 | 19 |
| full_history | 27/92 | 29.3% | 68 | 24 |
| no_demonstration | 33/92 | 35.9% | 84 | 8 |

## 预注册配对检验

每个变体与默认 ACI 按“实例 × repetition”形成92个二元配对。p 值为双侧 exact McNemar；八个主要比较使用 Holm family-wise 校正。效应区间使用按实例聚类的10,000次 bootstrap，四个 repetition 始终保留在同一 cluster 内，随机种子为42。

| 变体 | 解决率差 | 95% cluster-bootstrap CI | 变体胜/默认胜 | 原始 p | Holm p | 0.05显著 |
|---|---:|---:|---:|---:|---:|---:|
| edit_without_linting | +1.1% | [-4.3%, +6.5%] | 8/7 | 1 | 1 | 否 |
| no_edit | -3.3% | [-13.0%, +6.5%] | 7/10 | 0.6291 | 1 | 否 |
| iterative_search | +0.0% | [-7.6%, +6.5%] | 8/8 | 1 | 1 | 否 |
| no_search | -6.5% | [-15.2%, +1.1%] | 8/14 | 0.2863 | 1 | 否 |
| window_30 | +0.0% | [-6.5%, +5.4%] | 8/8 | 1 | 1 | 否 |
| full_file | -5.4% | [-12.0%, +0.0%] | 8/13 | 0.3833 | 1 | 否 |
| full_history | -7.6% | [-15.2%, +0.0%] | 9/16 | 0.2295 | 1 | 否 |
| no_demonstration | -1.1% | [-8.7%, +6.5%] | 7/8 | 1 | 1 | 否 |

完成判定与效应方向或统计显著性无关；没有因结果追加第五轮、模型、prompt、配置或 Lite test 样本。

## 失败与终态分解

| 分类 | 单元数 |
|---|---:|
| MODEL_RESPONSE_EVALUATOR_FAILURE_NO_RETRY | 5 |
| MODEL_RESPONSE_EVALUATOR_INFRASTRUCTURE_FAILURE_NO_RETRY | 1 |
| MODEL_RESPONSE_INFRASTRUCTURE_FAILURE_NO_RETRY | 1 |
| MODEL_RESPONSE_NO_PREDICTION_NO_RETRY | 68 |
| NOT_GENERATED | 97 |
| PATCH_APPLY_FAILED | 69 |
| RESOLVED_FULL | 285 |
| RESOLVED_NO | 220 |
| RESOLVED_PARTIAL | 40 |
| ZERO_MODEL_RESPONSE_RETRY_EXHAUSTED_NO_RETRY | 42 |

`MODEL_RESPONSE_NO_PREDICTION_NO_RETRY` 等模型响应后失败未重试，以避免对已发生模型交互重采样。`ZERO_MODEL_RESPONSE_RETRY_EXHAUSTED_NO_RETRY` 只在原始运行和唯一一次保留重试均未得到模型响应时登记。原始与恢复日志均保留在本地工件索引中。

## 资源与预算

新808单元可从 trajectory 或保留日志恢复的资源使用量为：

- API 调用：16,314；
- input tokens：243,755,414；
- output tokens：3,097,085；
- 相对 `C0` 倍数：调用 40.9899、输入 44.3438、输出 43.9896；
- 保守最大值：44.3438 × `C0`；
- trajectory-only 检查点：39.8713 × `C0`。

保守使用量低于80 × `C0` 的绝对硬停线，也低于50 × `C0` 的常规预算线。中转端点的美元单价与失败请求计价未获得可核验账单，因此美元成本保持“未知”，未被写成0。

## 可复现工件

- `data/manifests/bounded_modern_terminal_scorecards.json`：828条 canonical 终态；
- `data/manifests/bounded_modern_artifact_index.json`：原始轨迹、prediction、scorecard、失败日志和配置哈希；
- `data/manifests/bounded_modern_final_analysis.json`：统计、预算与完成判定；
- `data/manifests/bounded_modern_cost_failure_ledger.json`：usage、预算、重试与失败台账；
- `data/derived/bounded_modern_cell_results.csv`：单元级结果；
- `data/derived/bounded_modern_configuration_summary.csv`：配置汇总；
- `data/derived/bounded_modern_pairwise_comparisons.csv`：McNemar、Holm和cluster bootstrap；
- `data/derived/bounded_modern_failure_summary.csv`：失败分解。

## 最终结论

公开论文工件保持54/54可审计终态，八个单因素 ACI 的静态与运行时验证保持8/8。现代模型实验的828个预注册单元已全部进入 canonical 终态，配对统计、失败分解、资源账本与工件哈希均已生成。因此预算约束的现代复现达到停止点。

论文原模型重跑与严格整篇论文复现仍为 false：

- `modern_replication_complete=true`；
- `exact_model_rerun_complete=false`；
- `strict_full_paper_reproduction_complete=false`。
