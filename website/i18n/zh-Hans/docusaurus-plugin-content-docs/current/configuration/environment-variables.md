---
title: 环境变量
description: 所有支持的环境变量及优先级规则。
---

# 环境变量

桌面版和 Web 可直接在设置中完成配置，无需环境变量。以下变量用于 CI、服务和启动时覆盖。命令行启动的配置优先级为：

```text
CLI 参数 > 环境变量 > 配置文件
```

环境变量适用于 CI/CD 流水线、容器场景，以及无需编辑配置文件的一次性覆盖。

## LLM 配置

| 变量 | 说明 |
|---|---|
| `IAC_CODE_PROVIDER` | 模型提供商名称（大小写不敏感）。有效值：`DashScope`、`DashScope Token Plan`、`OpenAI`、`Anthropic`、`DeepSeek`、`Gemini`、`Azure OpenAI`、`ModelScope`、`Kimi CN`、`Kimi Intl`、`MiniMax CN`、`MiniMax Intl`、`ZhiPu CN`、`ZhiPu Intl`、`Volcengine CN`、`SiliconFlow CN`、`SiliconFlow Intl`、`Aliyun CodingPlan`、`Aliyun CodingPlan Intl`、`ZhiPu CN CodingPlan`、`ZhiPu Intl CodingPlan`、`Volcengine CodingPlan`、`OpenAPI Compatible`、`Anthropic Compatible`、`OpenRouter`、`Ollama`、`LM Studio` |
| `IAC_CODE_MODEL` | 模型名称 |
| `IAC_CODE_BASE_URL` | 当前激活 Provider 的 API 端点覆盖；优先于配置文件中的 `apiBase` 和内置默认 URL |
| `IAC_CODE_API_KEY` | 提供商 API Key；覆盖 `.credentials.yml` 中活跃提供商的密钥 |

详见 [LLM 提供商](./llm-providers.md)。

## 阿里云凭证

| 变量 | 说明 |
|---|---|
| `ALIBABA_CLOUD_ACCESS_KEY_ID` | AccessKey ID |
| `ALIBABA_CLOUD_ACCESS_KEY_SECRET` | AccessKey Secret |
| `ALIBABA_CLOUD_SECURITY_TOKEN` | STS token；设置后凭证模式切换为 STS |
| `ALIBABA_CLOUD_REGION_ID` | 默认地域 |
| `ALIBABA_CLOUD_ECS_METADATA` | 可选的 ECS RAM 角色名称；仅在模式已配置为 `EcsRamRole` 且未保存角色名称时使用，不会自行选择认证模式 |
| `ALIBABA_CLOUD_ECS_METADATA_DISABLED` | 设为 `true` 可禁用 ECS 实例元数据凭证 |
| `ALIBABA_CLOUD_IMDSV1_DISABLED` | 设为 `true` 可要求使用 IMDSv2，并禁止回退到 IMDSv1 |

ECS 元数据相关变量仅在凭证模式已配置为 `EcsRamRole` 后生效。IaC Code 中保存的角色名称优先于 `ALIBABA_CLOUD_ECS_METADATA`；两者均未设置时，会通过 IMDS 自动发现角色名称。

详见 [阿里云凭证](./alibaba-cloud-credentials.md)。

## 遥测

| 变量 | 说明 |
|---|---|
| `IAC_CODE_DISABLE_NONESSENTIAL_TRAFFIC` | 设为 `1` / `true` / `yes` / `on` 可禁用非必要遥测流量 |
| `DISABLE_TELEMETRY` | 设为 `1` / `true` / `yes` / `on` 可禁用全部遥测 |
| `IAC_CODE_TELEMETRY_ENDPOINT` | OTLP 基础端点；各信号端点默认使用此值 |
| `IAC_CODE_TELEMETRY_TRACES_ENDPOINT` | 覆盖 traces 端点 |
| `IAC_CODE_TELEMETRY_METRICS_ENDPOINT` | 覆盖 metrics 端点 |
| `IAC_CODE_TELEMETRY_LOGS_ENDPOINT` | 覆盖 logs 端点 |
| `IAC_CODE_TELEMETRY_HEADERS` | 自定义 OTLP 请求头（JSON 或 key=value 格式） |
| `IAC_CODE_CHANNEL` | 稳定、低基数的遥测来源渠道（默认：`unknown`），例如 `ros_official` 或 `partner_acme` |

## 其他

| 变量 | 说明 |
|---|---|
| `IAC_CODE_CONFIG_DIR` | 覆盖运行时配置目录（默认 `~/.iac-code/`）；支持 `~` 和 `$VAR` 展开。所有持久化产物（凭证、设置、历史、projects、image-cache、skills、telemetry 等）均会跟随该目录 |
| `IAC_CODE_LOG_DIR` | 覆盖本地启动/调试日志目录（默认 `<config-dir>/logs/`）；支持 `~` 和 `$VAR` 展开。权限审计记录遵循 session layout，不会被此变量移动 |
| `IAC_CODE_PERMISSION_AUDIT_INCLUDE_TOOL_INPUT` | 覆盖 `permissions.audit.include_tool_input`；设为 `1` / `true` / `yes` / `on` 时，在权限审计记录中包含仅保留形态的工具输入，使用类型/长度/指纹而不是业务原文，并对非白名单字段名使用指纹 |
| `IAC_CODE_ENV` | 部署环境标签（默认：`production`） |
| `IAC_CODE_TENANT_ID` | 遥测租户标识；如未以 `iac_tenant_` 开头则自动添加前缀 |
| `IAC_CODE_GIT_BASH_PATH` | Windows 下 Git Bash `bash.exe` 的路径（不在 PATH 中时使用） |
| `IAC_CODE_A2A_PUSH_KEYRING` | 由环境管理的 A2A 加密推送密钥环（JSON 格式） |
| `IAC_CODE_A2A_EXTREME_PERFORMANCE` | A2A 性能模式，默认开启。设为 `0`、`false`、`no`、`off` 或 `disabled` 可关闭。Linux 下将自动循环 GC 改为每 10 秒检查当前进程 RSS：达到 2GiB 后优先在空闲时回收，两次回收至少间隔 30 秒。较小的容器内存上限会降低阈值；内存压力过高时可在请求期间回收。无法监测内存时保留原 GC 行为。 |
| `IAC_CODE_A2A_STARTUP_WARMUP` | 仅用于 A2A Server。在接收请求前预加载模型 SDK 模块、内置技能和静态规则，默认开启。设为 `0`、`false`、`no`、`off` 或 `disabled` 可关闭。不会创建会话或调用云接口。设置 `IAC_CODE_WIKI_AUTO_SEARCH=1` 后，启动时还会加载发布包中的 Wiki 索引并解压正文快照。 |
| `IAC_CODE_A2A_RESOURCE_SELECTOR_ENABLED` | 仅用于 A2A Server。设为 `1`、`true`、`yes` 或 `on`（不区分大小写）时启用资源选择器能力发布和注册。未设置、空值或其他值均为关闭；默认关闭 |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | 标准 OpenTelemetry 端点；设置后启用 OTLP 导出 |
| `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT` | 在 span 上捕获 GenAI 消息/工具内容：`SPAN_ONLY`、`EVENT_ONLY`、`SPAN_AND_EVENT` |


## 会话备份

| 变量 | 说明 |
|---|---|
| `IAC_CODE_CONFIG_BACKUP_DIR` | 可选的会话备份目录，支持 `~` 和 `$VAR` 展开，在 Windows 上也支持 `%VAR%` 展开。PowerShell 中请传入具体路径，或在启动 `iac-code` 前让 shell 展开 `$env:VAR`。在 sandbox 部署中通常指向 OSS 挂载路径，但必须独立于 `IAC_CODE_CONFIG_DIR` 和任何 session 源目录且不能互相重叠，并且关键检查点需要足够低延迟。UNC 路径、映射盘和 OSS 挂载路径必须保留 `.backup-lock` 文件锁、原子替换和文件元数据语义，才能支持增量镜像；活动 session 源目录、备份根目录和镜像 session 路径都应避免符号链接、junction 或 reparse point 祖先路径。启用后，检查点会把每个 v2 会话按原目录结构镜像到 `<backup>/projects/<project>/<session_id>/`；`.backup-state.json` 和 `.backup-lock` 只保留在本地，不会复制。普通对话轮次结束备份使用 `normal_turn_end` 且不阻塞响应；只有 `critical=true` 检查点失败才会阻塞发布。共享 A2A task/context 索引可以单独挂载。 |
| `IAC_CODE_CONFIG_BACKUP_TMP_DIR` | `iac-code a2a` 可选的本地临时备份目录，必须同时配置 `IAC_CODE_CONFIG_BACKUP_DIR`。A2A 备份只阻塞到本地不可变快照 `<session_id>_vX` 完成，随后由独立进程按版本顺序复制到最终备份目录，成功后删除本地快照。两个目录必须是互不重叠的绝对路径，且临时目录必须位于 `IAC_CODE_CONFIG_DIR` 之外。其他运行模式忽略此配置。 |
