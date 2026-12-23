# 文档索引

文档按用途分为五类。最终结论以报告为准；审计记录保存证据核验结果；协议说明如何执行和复核实验；计划保存研究设计与完成标准；过程记录保留阶段性观察。

## 报告

- [综合复现报告](reports/reproduction_report.md)：研究范围、主要结果、证据边界与限制。
- [有界现代复现最终报告](reports/bounded_modern_reproduction_report.md)：828 个实验单元的统计结果与终态。
- [现代模型 dev20 基线统计](reports/modern_dev20_baseline_analysis.md)：现代默认 ACI 基线分析。
- [官方实例级分析](reports/official_instance_analyses.md)：论文 A01–A10 的复算结果。

## 审计

- [官方实验工件追溯](audits/artifact_provenance.md)
- [论文与代码配置对齐](audits/config_alignment.md)
- [依赖审计](audits/dependency_audit.md)
- [环境审计](audits/environment_audit.md)
- [论文期 evaluator 重放](audits/evaluator_replay.md)
- [定性案例与 Prompt/ACI 工件审计](audits/official_qualitative_interface_audit.md)
- [论文期协议与缺失工件审计](audits/protocol_recovery_audit.md)
- [公开工件完成审计](audits/public_artifact_completion_audit.md)
- [零成本再生成审计](audits/zero_cost_regeneration_audit.md)

## 协议

- [可复现性协议](protocols/reproducibility_protocol.md)
- [外部复核协议](protocols/external_verification_guide.md)
- [本地执行方案](protocols/local_execution.md)
- [现代模型 ACI 配对实验预注册](protocols/modern_aci_reconstruction.md)

## 计划

- [全论文复现总方案](plans/full_paper_reproduction_plan.md)
- [预算约束下的完成方案](plans/bounded_reproduction_completion_plan.md)
- [研究方案](plans/research_plan.md)

## 过程记录

- [有界现代复现执行日志](records/bounded_execution_log.md)
- [SWE-bench Lite dev20 进度](records/dev20_progress.md)
- [首个真实 API 单实例结果](records/initial_api_result.md)
- [论文精读笔记](records/paper_notes.md)

完整时间线与命令记录见 [`logs/experiment_log.md`](../logs/experiment_log.md)。
