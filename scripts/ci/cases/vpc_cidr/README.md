# Step1 VPC / VSwitch 网段回归

复用原场景的地域、CPU/内存、系统、系统盘和公网要求，仅补充要求候选详情列出网段，使关系检查可实际覆盖。通过生产 Step1、真实模型和只读云查询生成候选；不预填答案、不修改模型结果，不选择方案或进入部署。

本用例通过本目录的 `case.json` 统一注册为 `ssf-step1-vpc-cidr`，纳入 `live`、`live-readonly` 和 `all`。共享 CI 入口运行示例：

```sh
uv run python scripts/ci/run_e2e.py \
  --suite live-readonly --case ssf-step1-vpc-cidr \
  --credential-source-dir /path/to/test-config \
  --cloud-credential-helper /path/to/cloud-credential-helper \
  --text-model deepseek-v4.1-flash-1017 --jobs 1 --retries 0 \
  --run-dir /tmp/vpc-cidr-check
```

本目录的 `run.py` 也可单独运行，自动选择本用例并委托共享 CI 入口。云查询使用专用测试身份，凭证由 helper 临时生成。

Auto Wiki 必须开启；是否检索或读取 VPC 知识作为诊断记录，以各候选实际网段的父子包含及交换机互不重叠判定结果。交换机描述中对已识别父网段的引用不当成另一交换机网段，多个不同子网仍按歧义处理。未返回明确网段属于本次回归未覆盖，不空判通过；多 VPC 归属不明也不能任意交叉匹配放行。原始不相容组合保留为离线反例；合法主网段、附加网段及与父网段同大小的合法组合保留为正例。范围仅为候选规划，不声称已验证云资源创建。

按候选接口必填的 `product` 识别 VPC / 交换机，兼容明确的 ROS 类型；合并实际展示的 `purpose` 和 `recommended_spec` 读取网段。可选的规划字段 `resource_type` 不作为识别网络的唯一依据。本用例不将候选清单当成已生成的 ROS 模板，也不声称已验证模板类型。

离线验收检查：`uv run pytest -q tests/scripts/cases/vpc_cidr/test_checks.py`。多模型验收分别固定每个模型运行，每次 `--retries 0`，使用各次原始 `ci-result.json`，不把一次模型池分配当作全模型覆盖。
