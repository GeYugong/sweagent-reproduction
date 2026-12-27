# 第三方内容与许可证边界

本文件记录仓库根许可证不覆盖的第三方内容。根目录 `LICENSE` 仅授权本研究原创软件，
`LICENSE-DOCS` 仅授权本研究原创文档、实验记录和派生统计摘要。

## 上游代码子模块

| 路径 | 来源 | 仓库内许可证状态 | 处理方式 |
| --- | --- | --- | --- |
| `code/SWE-agent` | [`SWE-agent/SWE-agent`](https://github.com/SWE-agent/SWE-agent) | MIT | 保留上游 `LICENSE`，不由根许可证重新授权 |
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


## 核对来源版本

上游子模块 URL 见 [`.gitmodules`](.gitmodules)。复核具体快照时，以当前研究提交记录的 gitlink
为准，而不是上游默认分支、最新许可证页面或 GitHub 展示的更新时间：

```bash
git ls-tree HEAD code/SWE-agent code/SWE-bench code/SWE-bench-experiments code/humanevalfix-results
git submodule status --recursive
```

引用本研究的机器可读元数据见 [`CITATION.cff`](CITATION.cff)，其中同时记录原始 SWE-agent 论文的
引用。论文引用和许可证是不同事项；引用不意味着额外的使用或再分发授权。
