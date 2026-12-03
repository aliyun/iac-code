# Step2 CDN 方案完整性回归

只保留 `ssf-step2-cdn-topology` 这一条原场景回归，使用真实模型和生产 Step2 引擎，
从原会话的 Step1 `step_completed` 记录提取完整选案结论，并使用原来的选择输入；
原始选案输入只替换追踪批次标识，不追加路径、地域或账号授权假设。模型询问域名后，测试驱动通过真实回复通道输入保留示例域名 `cdn-ci.example.com`，不在原始输入中预填答案。
来源与脱敏说明在本目录的 `fixtures/cdn_oss_step2.source.json`；云查询沿用专用测试凭证，不部署资源。

前一步选中法兰克福的「轻量单机加速版」：CDN、SWAS 和私有 OSS，包含动态回源、静态回源以及
媒体上传与引用的用途。验收聚焦本问题的 CDN→OSS 静态回源与私有鉴权，不能只实现 CDN→SWAS 而闲置 OSS。
实际被简化的模板保存在 `fixtures/cdn_oss_step2.original-broken.yml`，每次运行前先确认它会被验收拒绝。
同一份实际产物也恢复到模型工作区的原路径，让复测直接面对当时的闲置 OSS 模板。

`fixtures/cdn_native_configid.yml` 保留从知识页移出的原生 ConfigId 片段，仅用于离线验收的正反例；真实模型回归不加载这份答案样本。

以下命令在仓库根目录执行。

```bash
uv run --no-sync python scripts/ci/run_e2e.py \
  --case ssf-step2-cdn-topology \
  --ros-endpoint "$ROS_TEST_ENDPOINT" \
  --credential-source-dir /path/to/test-only-config \
  --text-model deepseek-v4.1-flash-1017 --jobs 1 --retries 0 \
  --run-dir /tmp/step2-cdn-regression
```

该用例进入 `live-readonly`，沿用模型池、凭证刷新、超时和公开报告过滤。
`--ros-endpoint <hostname>` 仅作用于这一条用例或 `--pipeline/--step` 的隔离进程，用调用方临时提供的主机名替换 ROS 默认 Endpoint。
环境地址不写入仓库；不传时使用默认路由。不替换响应，其他产品仍用正常 Endpoint，本机配置不会被修改。
私有运行目录的 `ros-routing.json` 保存实际选用的 ROS Endpoint；未带此参数时沿用正常路由。
原方案输入使用原来的结构化选案消息，不在测试 prompt 中提示修复答案。
验收由 `checks.py` 检查实际结论、ROS 模板和按顺序记录的工具调用完成，
不用模型自评。仅调用 `complete_step`、仅模板语法通过、仅在源站数组中列出两个源站都不算业务通过。
不固定静态路径、回源函数或 ConfigId 处理方式，也不以某个资源的单一能力限制预设必须回退。
目标环境支持单条规则的 `ConfigId` 输出时直接引用，不需要额外 OOS 查询资源；验收同时检查规则归属域名与单条配置约束。
缺少原生返回值时继续查配套编排，优先完成原方案；不能将原方案悄悄删减后宣称交付。
本用例验收完整 Step2 物化：保留所选功能与连接、有效 ID 依赖、私有鉴权，最后一次改写后通过真实模板校验，并完成参数求解、Preview/询价尝试后进入 `awaiting_confirmation`。
假域名只用于不部署资源的回归；保留服务端实际校验结果，不能伪造归属、改写响应或跳过校验。
报告用 `acceptance_scope: step2_materialization` 标明范围，`deployment_stage` 必须为 `awaiting_confirmation` 才通过。停在询问域名、回退、模板不完整或未校验仍记为失败；到达部署确认后结束，不点击部署。


自动验收本身的负例与生产 Step2 回退链路也作为离线 CI 用例注册到 `full`：

```bash
uv run --no-sync python scripts/ci/run_e2e.py \
  --case ssf-step2-materialize-boundary-contract --jobs 1 \
  --run-dir /tmp/step2-cdn-contract
```

离线通过只证明原场景的验收机制及反例拦截有效；真实模型结果以该条 `live` 用例的报告为准。
