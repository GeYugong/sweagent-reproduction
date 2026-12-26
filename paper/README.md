# 论文快照与来源核验

本目录保存 SWE-agent 论文（NeurIPS 2024，arXiv `2405.15793v3`）的 [PDF](./2405.15793_SWE-agent.pdf)、[源码压缩包](./2405.15793_source.tar.gz)及[校验清单](./SHA256SUMS)。版本与材料来源见[产物溯源记录](../docs/audits/artifact_provenance.md)。

## 检查文件完整性

从仓库根目录执行以下命令，逐项检查 PDF 和源码包。

```bash
(cd paper && sha256sum -c SHA256SUMS)
```

校验通过仅说明文件字节与清单记录一致，无法证明论文结论或统计计算正确。若校验失败，请先核对文件来源与版本，保留原始校验值。

## 复核论文源码中的汇总数据

在仓库根目录执行以下命令。运行可能需要 Poppler 提供的 `pdftotext` 及分析依赖。

```bash
python scripts/reproduce_paper_source_aggregates.py
```

复核时应将源码汇总与模型实验结果分开记录。引用信息见[引用文件](../CITATION.cff)。仓库的 MIT 和 CC BY 许可不对第三方论文 PDF 或源码重新授权，使用和分发前请查阅[第三方声明](../THIRD_PARTY_NOTICES.md)。
