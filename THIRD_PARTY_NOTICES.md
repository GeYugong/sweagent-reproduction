# 第三方内容与许可证边界

本文件记录仓库根许可证不覆盖的第三方内容。根目录 `LICENSE` 仅授权本研究原创软件，
`LICENSE-DOCS` 仅授权本研究原创文档、实验记录和派生统计摘要。

## 上游代码子模块

| 路径 | 来源 | 仓库内许可证状态 | 处理方式 |
| --- | --- | --- | --- |
| `code/SWE-agent` | `princeton-nlp/SWE-agent` | MIT | 保留上游 `LICENSE`，不由根许可证重新授权 |
| `code/SWE-bench` | `SWE-bench/SWE-bench` | MIT | 保留上游 `LICENSE`，不由根许可证重新授权 |
| `code/SWE-bench-experiments` | `SWE-bench/experiments` | 固定快照未包含根许可证文件 | 不由本仓库授予额外权利 |
| `code/humanevalfix-results` | `SWE-bench/humanevalfix-results` | 固定快照未包含根许可证文件 | 不由本仓库授予额外权利 |

子模块是独立 Git 仓库。其版权、许可证、商标和使用条件以对应上游版本为准。

## 论文

`paper/` 保存的论文 PDF、arXiv 源码包及其校验记录用于研究审计。论文正文、图表和源码的
版权仍归原作者或相应权利人所有，并受 arXiv 提交许可、出版协议及其他适用条款约束。
MIT 和 CC BY 4.0 均不覆盖这些文件。

## 数据集与作者工件

SWE-bench、HumanEvalFix、原始 GitHub 仓库内容、作者公开 trajectories、predictions、
evaluation logs、模型输出和其他官方工件均受其来源条款约束。本仓库的清单、哈希、统计和
审计文字可以属于原创研究材料，但不会改变底层文件的权利状态。

## 原创内容范围

在不含第三方内容的前提下：

- `LICENSE`（MIT）适用于本研究原创的分析、验证、环境与实验辅助代码，以及原创配置；
- `LICENSE-DOCS`（CC BY 4.0）适用于 README、`docs/`、原创实验记录和原创派生统计摘要；
- `data/manifests/` 中的原创结构、注释和审计结论适用 CC BY 4.0，嵌入或引用的第三方事实、
  标识符和来源内容仍遵循其原始条款。

文件来源存在疑义时，不推定根许可证授予了第三方内容的复制、修改或再分发权利。
