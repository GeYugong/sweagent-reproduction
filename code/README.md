# 冻结的上游代码

本目录以 Git 子模块保存论文审计所用的上游快照。研究者可先查阅[子模块来源](../.gitmodules)和[研究配置](../conf/study.yaml)，再核对提交。

| 子模块 | 固定提交 |
| --- | --- |
| SWE-agent | `658eb2842e8a8b00069b301338bc342b70538f7a` |
| SWE-bench | `cfb20092bbbee9683176177b2f59b85f522e7f27` |
| SWE-bench-experiments | `2f15350cd32becc4569e0d826361048555b605c0` |
| humanevalfix-results | `bbd565c9035f873ba5ee2c1bd1d65c5ee2d85d1a` |

## 初始化与核验

在仓库根目录依次执行以下命令。

```bash
git submodule update --init --recursive
git submodule status --recursive
python scripts/verify_paper_snapshot.py
```

将状态输出中的提交逐一与上表比对。最后一条命令核验本地 SWE-agent 的提交和预期的历史默认配置，不检查论文 PDF。若提交不符，请先排查本地改动，避免直接覆盖工作区。

为保留可追溯的审计基线，请勿跟踪 `master` 或修改冻结的子模块。进一步核验步骤见[外部核验指南](../docs/protocols/external_verification_guide.md)，上游许可与署名见[第三方声明](../THIRD_PARTY_NOTICES.md)。
