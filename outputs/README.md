# 本地输出与公开证据

`evaluation/`、`figures/`、`logs/`、`patches/`、`results/` 和 `traces/` 各自仅跟踪 `.gitkeep`。本地生成的 `summary/` 也可能未纳入版本控制。原始文件由 `.gitignore` 排除，公开克隆中的空目录无法反映实验完成情况。

## 从公开材料核验

先查阅[公开派生表](../data/derived/)，再对照[产物索引](../data/manifests/bounded_modern_artifact_index.json)和[最终分析清单](../data/manifests/bounded_modern_final_analysis.json)。核对时请区分规范记录覆盖数 `828/828` 与任务解决数 `285/828`。原始模型精确复现计数为 `0/18`。

在仓库根目录执行公开材料契约检查。此命令不会调用模型或启动实验。

```bash
python scripts/validate_full_reproduction_plan.py
```

## 核验完整产物

完整校验需要原始的 4,411 份产物。具备这些文件后，可在仓库根目录执行以下命令。

```bash
python scripts/validate_bounded_modern_completion.py
```

仅有公开克隆时，出现原始文件缺失提示符合预期。两种检查的证据范围见[外部核验指南](../docs/protocols/external_verification_guide.md)。
