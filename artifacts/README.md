# 提交版工件

`figures/` 保存由分析脚本生成并提交到 Git 的 PDF 图表。对应的底层数据位于 `data/derived/`，生成状态与哈希位于 `data/manifests/`。

大型轨迹、预测、评分卡和 evaluator 日志属于本地运行工件，保存在根目录的 `outputs/`，默认不提交到 Git。
