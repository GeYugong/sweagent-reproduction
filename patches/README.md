# SWE-agent 本地运行补丁

[本地 API 补丁](./sweagent_local_api.patch)涉及上游的 `models.py`、`swe_env.py` 和 `utils.py`，处理容器代理、现代模型注册与调用上限，以及已撤回依赖的兼容问题。原始子模块保持固定提交。

## 仅检查补丁适用性

确认 SWE-agent 子模块已初始化后，从仓库根目录执行以下命令。第二条命令只检查能否应用补丁。

```bash
python scripts/verify_paper_snapshot.py
git -C code/SWE-agent apply --check ../../patches/sweagent_local_api.patch
```

## 准备独立运行环境

先按[本地执行指南](../docs/protocols/local_execution.md)准备依赖，再从仓库根目录运行[准备脚本](../scripts/prepare_local_runtime.sh)。此操作会修改运行环境，并可能安装软件包。

```bash
bash scripts/prepare_local_runtime.sh
```

脚本以源码仓库的 `HEAD` 为基准，在 Git 忽略的 `tmp/runtime/SWE-agent-local-{patch_id}` 下创建分离头指针的工作树。它检查补丁的正向与反向适用性，仅在适用时打补丁，并复用可编辑安装或通过 `$HOME/.local/bin/uv` 将其安装到 `$HOME/.venvs/sweagent-paper`。

实验设置见[现代 ACI 变体配置](../conf/modern_aci/variants.yaml)。请勿提交凭据，上游许可见[第三方声明](../THIRD_PARTY_NOTICES.md)。
