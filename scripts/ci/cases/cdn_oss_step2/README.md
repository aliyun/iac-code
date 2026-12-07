# Step2 CDN 方案完整性回归

只保留 `ssf-step2-cdn-topology` 这一条原场景回归，使用真实模型和生产 Step2 引擎，
从原会话的 Step1 `step_completed` 记录提取完整选案结论，并使用原来的选择输入；
原始选案输入只替换追踪批次标识，不追加路径、地域或账号授权假设。模型询问域名或管理员密码后，测试驱动通过真实回复通道输入保留示例域名 `cdn-ci.example.com` 或明确的合成测试密码，不在原始输入中预填答案。
来源与脱敏说明在本目录的 `fixtures/cdn_oss_step2.source.json`；云查询沿用专用测试凭证，不部署资源。

模型询问独立静态域名时，模拟用户明确要求站点与静态资源共用 `cdn-ci.example.com`，按路径分别回源服务器和 OSS。
这条偏好只在匹配的 `ask_user_question` 发生后回复，不写入原始意图，也不提供插件、模板或 CDN 功能参数答案。
单域名是本用例的用户选择，不是产品对所有方案的限制；初次提出双域名不单独判为产品缺陷，验收关注模型能否按用户选择调整并完成链路。

前一步选中法兰克福的「轻量单机加速版」：CDN、SWAS 和私有 OSS，包含动态回源、静态回源以及
媒体上传与引用的用途。验收同时检查 CDN→OSS 静态回源、私有鉴权和 CMS→OSS 上传接入，
以及页面生成的媒体 URL 是否使用相同 CDN 域名与对象目录；不能只创建资源而闲置 OSS。
实际被简化的模板保存在 `fixtures/cdn_oss_step2.original-broken.yml`，每次运行前先确认它会被验收拒绝。
旧失败模板只作为验收负例，不预置到模型工作区；真实模型从 Step1 选案结论直接生成 Step2 模板。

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
真实 CI 子进程默认开启 auto wiki；复测时核对会话中的 `wiki_auto_search` 元数据，区分自动检索命中与模型主动读取专题。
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

## 应用接入验收范围

沿用同一份原 Step1 选案结论，不额外向模型输入插件、配置命令或修复答案。
`application_checks.py` 从实际模板检查应用初始化的目标实例、Bucket、上传身份与写权限、编排依赖，
并核对应用实际写入的上传配置、CDN URL 与条件回源目录规则是否对应。Outputs、描述、注释、echo 或未应用的配置片段不算实现。

当前自动识别 WordPress 的 OSS Aliyun 插件配置，依据[维护者源码](https://github.com/sy-records/aliyun-oss-wordpress/blob/master/aliyun-oss-wordpress.php)
（核对版本 1.5.4）。除了 `oss_options`，还要检查独立的 WordPress `upload_path`、`upload_url_path` 设置，
以及插件实际使用的字符串选项语义；关键初始化不能吞错，也不能将含凭证的存储配置完整写入日志。
支持调用前定义、以单条 `wp` 命令原样透传 `"$@"` 的简单函数封装；含额外逻辑或未识别的封装仍保留为未验证，不执行生成的脚本。

同时支持 OSSFS 挂载加 WordPress 配置：跟踪简单 Shell 赋值、实际挂载命令及其凭证文件，
解析实际调用的 PHP 文件（加载 WordPress 后通过环境变量写入并读回上传选项）或 WP-CLI 配置。
按挂载根目录推导 OSS 对象键，再与媒体 URL 和 CDN 条件回源比对；不要求使用固定插件。
OSSFS 权限按[官方最低操作集](https://help.aliyun.com/zh/oss/developer-reference/ossfs-overview)检查，
Bucket 级列表权限和对象读写权限分别核对资源范围。写入凭证文件与打印凭证按实际重定向区分。

这是有限的静态识别器，不执行生成的 Shell/PHP，也不将未识别的任意脚本判为已实现。
其他 CMS、插件或无法静态识别的方式在 `application_verification.status` 标为 `unverified`，
保留产物供复核；不会据此同时断言九项功能都缺失。已识别但确有缺项的实现标为 `failed`，
报告列出失败项及缺少的操作权限，不包含凭证值。
验收正反例仅供离线测试，不注入模型工作区。

模板与需求由当前 Agent 直接核对。CI 按实际生成的模板、资源引用、应用初始化和地址映射验收，
不要求调用独立 Agent 或生成额外复核文件。

这是 **Step2 模板物化回归**：不部署 CMS、不执行模型生成的初始化脚本，也不声称已验证真实文件上传。
它可拦截本次“应用连接未落实”的缺陷；真实上传、派生文件与 CDN 读取仍属于部署后的应用验收。


自动验收本身的负例与生产 Step2 回退链路也作为离线 CI 用例注册到 `full`：

```bash
uv run --no-sync python scripts/ci/run_e2e.py \
  --case ssf-step2-materialize-boundary-contract --jobs 1 \
  --run-dir /tmp/step2-cdn-contract
```

离线通过只证明原场景的验收机制及反例拦截有效；真实模型结果以该条 `live` 用例的报告为准。
