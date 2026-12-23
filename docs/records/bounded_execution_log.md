# 有界现代复现执行日志

本日志记录冻结方案启动后的阶段性、不可变检查点。完整逐步轨迹、预测、评测输出和运行日志保存在本地 `outputs/`；其中包含实例级参数、配置与命令资产哈希、API usage 和 evaluator 输出。

## R1 / 默认 ACI 补齐批次

- 执行日期：2026-07-17
- 冻结清单：`data/manifests/bounded_r1/default_aci_missing3.json`
- 配置：默认 ACI（`config/default.yaml`）
- 数据集：`princeton-nlp/SWE-bench_Lite`，revision `6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2`，`dev` split
- 样本：`pvlib__pvlib-python-1072`、`pylint-dev__astroid-1866`、`pylint-dev__astroid-1978`
- 并发：1；每个 episode 的模型调用硬上限：25。

### 结果

| 实例 | 模型调用 | 输入 tokens | 输出 tokens | evaluator 终态 |
|---|---:|---:|---:|---|
| `pvlib__pvlib-python-1072` | 22 | 259,232 | 3,322 | `RESOLVED_FULL` |
| `pylint-dev__astroid-1866` | 23 | 258,777 | 2,915 | `RESOLVED_NO` |
| `pylint-dev__astroid-1978` | 24 | 276,171 | 9,139 | `RESOLVED_NO` |

三个 prediction 均已生成，补丁均可应用，三个 evaluator 均完成测试且不存在安装、重置、补丁应用或测试超时错误。批次解决数为 1/3。

### 预算检查点

本批次合计 69 次持久化调用、794,180 input tokens 和 15,376 output tokens。相对于既有基线 `C0`（398 次调用、5,496,947 input tokens、70,405 output tokens），调用、输入和输出的相对倍数分别为 0.1734、0.1445 和 0.2184；保守最大值为 0.2184 × `C0`，低于 R1 常规阈值与 80 × `C0` 绝对硬停线。

中转单价与美元计费仍未核验，因此该检查点只报告由 trajectory 直接恢复的资源使用量，未将未知价格记为零。预算脚本判定为 `WITHIN_RELATIVE_BUDGET`，随后启动 R1 的 `edit_without_linting` 配置批次。

## R1 / 零模型响应基础设施重试

- 执行日期：2026-07-17
- 配置与实例：`edit_without_linting` / `marshmallow-code__marshmallow-1359`
- 原始尝试：`attempt 1`

环境初始化、仓库克隆和代理 shell 建立均已完成，但首次模型请求在超过 12 分钟后仍未返回，trajectory 中没有模型调用记录、prediction 或持久化轨迹。运行进程维持到本地代理的 TCP 连接；无凭据的连通性探针返回 HTTP 401，说明代理与目标服务可达而该请求未获得响应。

该尝试被分类为 `ZERO_MODEL_RESPONSE_INFRASTRUCTURE_FAILURE`，原始元数据保存在该 run 的本地 trace 目录。根据冻结方案中“仅零模型响应基础设施失败可重试”的例外，终止卡死进程后允许一次人工恢复运行；这不是对已有模型结果的重采样，也不产生可计费的已记录模型调用。

恢复尝试随后产生 25 次模型调用（288,831 input tokens、3,259 output tokens），提交的 prediction 通过独立 evaluator，终态为 `RESOLVED_FULL`。因此该单元的有效结果来自唯一一次授权重试；零响应原尝试不计入模型调用或解决率分母之外的重复采样。

## R1 / 模型响应后容器基础设施失败（不重试）

- 执行日期：2026-07-17
- 配置与实例：`edit_without_linting` / `pylint-dev__astroid-1333`
- 已持久化模型调用：20（240,312 input tokens、2,342 output tokens）

该实例完成环境准备后已获得并持久化 20 次模型响应。随后 agent 容器在 trajectory、prediction 和 evaluator 评分卡生成前退出；运行器报告 Docker exec 的 `409 Conflict`（目标容器不再运行）。因此该尝试不属于零模型响应失败。

冻结规则只允许对“零模型响应或未产生模型结果”的基础设施失败进行一次重试。为保证不将已经发生的模型交互重采样，该实例被标记为 `MODEL_RESPONSE_INFRASTRUCTURE_FAILURE_NO_RETRY`，并写入 `data/manifests/nonretry_after_model_response.json`。批处理脚本会跳过该标记项，使恢复执行不会隐式重跑；该项在最终汇总中与已评分项分开报告，不计作已解决实例。

## R1 / 零模型响应环境超时：授权保留尝试的恢复

- 执行日期：2026-07-17
- 配置与实例：`edit_without_linting` / `pyvista__pyvista-4315`
- 原始运行标识：`bounded_r1_edit_without_linting_pyvista_pyvista-4315`

原始运行完成仓库克隆后，在实例环境脚本的 `apt update` 步骤等待外部软件源。运行器记录 `Timeout reached while reading from subprocess`，并列出仍在运行的 `apt` 与 `http` 子进程；随后按运行器的环境关闭路径停止容器。该尝试没有模型响应、trajectory、prediction 或 evaluator scorecard。

因此该事件被分类为 `ZERO_MODEL_RESPONSE_INFRASTRUCTURE_FAILURE`。根据冻结协议，唯一的恢复运行获授权并使用独立标识 `bounded_r1_edit_without_linting_pyvista_pyvista-4315_attempt_2`，使原始失败日志保留且不会覆盖。授权记录位于 `data/manifests/zero_model_response_retries.json`；成功评分后不得再次重试。

恢复运行完成 18 次模型调用（204,920 input tokens、3,803 output tokens），生成 prediction 且补丁成功应用。独立 evaluator 对目标 `FAIL_TO_PASS` 测试给出通过结果，终态为 `RESOLVED_FULL`；无安装、重置、补丁应用或测试超时错误。该单元的有效结果仅来自这一次保留标识的授权恢复运行。

## R1 / 模型响应后 evaluator 基础设施失败（不重试）

- 执行日期：2026-07-17
- 配置与实例：`edit_without_linting` / `sqlfluff__sqlfluff-2419`
- 已持久化模型调用：25（236,694 input tokens、3,649 output tokens）

该实例生成 prediction，补丁可由 evaluator 成功应用；但 evaluator 在恢复其内部补丁检查时执行 `git restore test/rules/std_L060_test.py`，目标 evaluation checkout 不包含该路径，导致 `CalledProcessError`。因此评分卡仅保留 `generated`，没有补丁应用后的测试终态。

这不是零模型响应失败，且任何重跑都会重采样已经发生的模型交互。该实例标记为 `MODEL_RESPONSE_EVALUATOR_INFRASTRUCTURE_FAILURE_NO_RETRY`，加入 `data/manifests/nonretry_after_model_response.json`，最终分析将把它与完整 evaluator 终态分开报告。

## 自动终态恢复机制

- 生效日期：2026-07-18
- 适用范围：所有后续本地 API 批次。

批处理运行器此前在单个实例未生成 `all_preds.jsonl` 或 evaluator 返回非零时会因 shell 的 fail-fast 语义退出，导致需要人工恢复后续实例。运行器现将此类终态写入机器可读清单后继续批次：已有任意持久化模型调用但没有 prediction 的实例记录为 `MODEL_RESPONSE_NO_PREDICTION_NO_RETRY`；evaluator 非零退出的实例记录为 `MODEL_RESPONSE_EVALUATOR_FAILURE_NO_RETRY`。两种情况都不自动重跑，以保持冻结规则对模型响应后结果不可重采样的约束。

对零模型响应、零 trajectory、零 prediction 的失败，运行器自动登记独立的 `_attempt_2` 标识并仅恢复一次；若该恢复尝试仍未产生模型响应，则登记 `ZERO_MODEL_RESPONSE_RETRY_EXHAUSTED_NO_RETRY` 并继续。每次登记通过临时文件原子替换 JSON 清单，避免中断时留下损坏的执行记录。预算检查仍在每个批次结束后运行，预算违规和配置校验失败仍会停止总运行。

## R1 / 调用上限后未提交 prediction（自动分类，不重试）

- 执行日期：2026-07-18
- 配置与实例：`no_edit` / `pydicom__pydicom-1256`
- 已持久化模型调用：25（该实例的硬上限）

该实例在第 25 次调用后触发 SWE-agent 的 `CostLimitExceededError: API call limit reached`，没有在上限前生成 `all_preds.jsonl`。原批处理实现因此退出；恢复机制读取保留运行日志中的 25 次调用记录，在启动替代容器之前将该实例登记为 `MODEL_RESPONSE_NO_PREDICTION_NO_RETRY`。恢复后驱动跳过该实例并进入后续样本，未产生重复模型调用。该终态与 evaluator 已完成的样本分开保留，最终报告将把它归入未生成 prediction 的模型响应后失败分解。

## R2--R4 / 系统性运行时安装失败重分类与恢复

- 审计日期：2026-07-20
- 受影响单元：523（R2：109；R3：207；R4：207）
- 审计索引：`data/manifests/runtime_setup_failure_reclassification.json`
- 原始日志归档：`outputs/logs/runtime_setup_failure_archive/`

总控日志中的 `completed_stage=R4` 只表示 R2--R4 的调度循环已走完，并不证明 828 个实验单元均已完成。产物复核显示，R3 和 R4 各生成 414 个原始/恢复尝试目录，但两轮均为零 trajectory、零 prediction；R2 也只有 85 个单元生成 trajectory。失败日志一致显示，`prepare_local_runtime.sh` 在代理进程启动前执行 editable install 时，因访问 PyPI 获取 `setuptools` 超时而退出。模型客户端没有启动，不存在模型响应或 API usage。

批处理器此前仅依据“无模型响应、无 prediction”授权 `_attempt_2`，又在第二次同类失败后将这些单元记为 `ZERO_MODEL_RESPONSE_RETRY_EXHAUSTED_NO_RETRY`。该分类不准确：两个目录都不是模型 episode 尝试，而是代理启动前的运行时准备失败。若把这些目录作为 R3/R4 终态，将使重复轮次只反映一次系统性网络故障，不能支持预注册的配置比较。

重分类程序逐项要求原始与 `_attempt_2` 的 setup 日志同时包含 `sweagent` editable build、PyPI `setuptools` 获取失败和连接超时标记，并再次确认两次运行均无 `total_api_calls`、trajectory 或 prediction。满足全部条件的 523 个单元从零响应重试和不可重试清单中移除；其 1,046 份 setup 日志在覆盖前复制到独立归档，SHA-256 写入审计索引。其余已有模型响应、evaluator 失败或不满足精确签名的终态未改变。

运行时准备改为在虚拟环境已经指向同一 patched worktree 时复用现有 editable installation，避免每个单元重复访问 PyPI。实例运行器同时为代理启动前的 setup failure 使用独立退出码，批处理器遇到该退出码时停止并交给批次级恢复，不再消耗实例级零响应重试额度。修复验证确认 runtime revision 为 `658eb2842e8a8b00069b301338bc342b70538f7a`，patched runtime 可直接复用。

## R4 / 模型前网络基础设施失败审计与恢复

- 审计日期：2026-07-25
- 受影响单元：33
- 无效基础设施尝试：66
- 审计索引：`data/manifests/pre_model_infrastructure_failure_reclassification.json`
- 原始日志归档：`outputs/logs/pre_model_infrastructure_failure_archive/`

R4 运行期间出现集中式 `ZERO_MODEL_RESPONSE_RETRY_EXHAUSTED_NO_RETRY`。逐项复核原始与 `_attempt_2` 日志后确认，这些运行均在首个模型响应前终止：45 次为 SWE-bench GitHub mirror 克隆过程中的 GnuTLS 握手中断、RPC 断流或 early EOF；19 次为 `apt`、`pip` 或 Conda 环境安装网络超时；2 次为模型中转在返回任何 completion 前报告 `502 Upstream access forbidden`。受影响运行没有 `total_api_calls`、trajectory、prediction 或 evaluator scorecard，因此不是有效 episode 尝试，也不能作为配置未解决结果进入统计分母。

重分类程序同时要求一个单元的两次保留日志均匹配上述模型前基础设施签名，并再次排除任何含模型响应或代理产物的运行。满足条件的 33 个单元从零响应重试清单与不可重试清单中移除；66 份不可变运行日志复制到独立归档，每份 SHA-256 写入审计索引。已有模型响应但没有 prediction 的条目保持 `MODEL_RESPONSE_NO_PREDICTION_NO_RETRY`，没有被释放或重采样。

运行时网络路径随后进行最小修复：SWE-bench mirror 克隆在同一模型前准备过程中最多执行五次 HTTP/1.1 退避重试；长环境命令超时由 500 秒提高到 1,800 秒；容器设置 `PIP_DEFAULT_TIMEOUT=180` 与十次 pip retry，`apt` 使用十次 Acquire retry；模型中转零响应请求的 SDK 重试由三次提高到六次，最大退避增至 60 秒。上述重试均发生在 completion 返回和 episode 计数之前，不改变每个有效 episode 的 25 次模型响应硬上限。

新的 patched runtime 路径为 `tmp/runtime/SWE-agent-local-e04744effe3a`，上游 snapshot 保持 `658eb2842e8a8b00069b301338bc342b70538f7a`。实例运行器现在会识别克隆、依赖安装和零响应中转故障并返回独立的模型前基础设施退出码；批处理器遇到该退出码时转交批次级恢复，而不再把它消耗为实例级 episode 重试。审计程序的二次执行结果为零个待重分类单元，归档校验为 66/66 文件存在且 SHA-256 一致。

## R2--R4 / 可恢复总控与累计预算检查

- 生效日期：2026-07-19
- 调度范围：R2、R3、R4 的全部九个配置与 23 个冻结 dev 实例。

R1 的九个批次已执行完毕；其后续阶段此前没有对应的清单物化与总控入口，因此不会在 R1 检查点后自动进入下一轮。为使恢复不依赖人工启动，新增 `materialize_bounded_modern_stage.py` 与 `run_bounded_modern_r2_to_r4.sh`。前者对每一轮确定性生成 9 个清单、207 个配置×实例单元及其配置哈希；后者按 R2、R3、R4 顺序执行，并在整批次非零退出时最多重启三次。

总控重启不会产生隐式重采样：批处理运行器先检查 evaluator scorecard、模型响应后终态清单和零响应授权重试清单，再决定是否启动实例。已有任意持久化模型响应而缺 prediction 的条目保持不可重跑；零模型响应仍仅有一个保留的 `_attempt_2`。因此，批次级恢复只覆盖主机/脚本中断，不改变冻结的实例级重试规则。

预算脚本改为在 R2、R3、R4 检查点累计读取从 R1 至当前轮的全部 trajectory usage，而非只读取当前轮。这样 50 × `C0` 暂停线和 80 × `C0` 硬停线始终针对实验累计消耗生效。R1 完成后的累计账本为 174 条轨迹、保守使用量 9.7902 × `C0`，状态为 `WITHIN_RELATIVE_BUDGET`。

## R4 / 最终停止点与分析冻结

- 完成日期：2026-07-26
- 调度终态：`completed_stage=R4`
- 预注册单元：828/828
- 新增单元：808/808
- 原始 evaluator scorecard：717（既有基线20，新增697）
- 协议终态：111
- 不可重试清单与 evaluator 重叠：6（canonical 分析以 evaluator 优先）
- 轨迹预算账本：697 条 trajectory，39.8713 × `C0`
- 含保留日志恢复 usage 的最终保守值：44.3438 × `C0`

R4 最后一个批次为 `bounded_r4_no_demonstration`，最后一个已评分单元为 `sqlfluff__sqlfluff-2419`。总控在完成 evaluator 后运行累计预算评估并输出 `completed_stage=R4`，随后正常退出。没有启动第五轮、额外模型、prompt 变体、配置或 Lite test。

最终分析把四个 plan 的 828 个计划键作为唯一分母。20 个 default-ACI dev20 基线从冻结分析清单计入 repetition 1；697 个新增单元直接读取原始 scorecard；其余111个按不可重试协议进入未解决分母。117条不可重试清单记录中有6条后来保留了 evaluator scorecard，因此只按 scorecard 计一次，避免重复失败。

每个配置固定92个单元。默认 ACI 为34/92；八个变体的解决数依次为35、31、34、28、34、29、27、33。八项 exact McNemar 经 Holm 校正后均未达到0.05显著性；完成判定不依赖效应方向或显著性。按实例聚类的10,000次 bootstrap 使用冻结 seed 42。

原始 trajectory、prediction、scorecard、配置和协议终态日志的 SHA-256 写入 `data/manifests/bounded_modern_artifact_index.json`；828条 canonical 终态写入 `data/manifests/bounded_modern_terminal_scorecards.json`。统计、失败分解和资源账本写入 `data/manifests/bounded_modern_final_analysis.json`，完整报告为 `docs/reports/bounded_modern_reproduction_report.md`。

最终停止标志为 `BOUNDED_MODERN_REPRODUCTION_COMPLETE`。该标志确认预算约束现代复现完成，但不改变论文原模型与私有工件边界：`exact_model_rerun_complete=false`，`strict_full_paper_reproduction_complete=false`。
