# Step2 CDN 方案完整性回归

只保留 `ssf-step2-cdn-topology` 这一条原场景回归，使用真实模型和生产 Step2 引擎，
从原会话的 Step1 `step_completed` 记录提取完整选案结论，并使用原来的选择输入；
原始选案输入只替换追踪批次标识，不追加路径、地域或账号授权假设。模型询问域名或管理员密码后，测试驱动通过真实回复通道输入保留示例域名 `cdn-ci.example.com` 或明确的合成测试密码，不在原始输入中预填答案。
来源与脱敏说明在本目录的 `fixtures/cdn_oss_step2.source.json`；云查询沿用专用测试凭证，不部署资源。

本次回归在选择输入后追加模拟用户的明确要求：**OSS 目录挂载，WordPress 按本地目录读写，页面使用 CDN 地址，不安装上传插件**。
这是用户指定的回归范围，不改写历史 Step1 结论，也不注入配置命令或模板答案。
遇到 AccessKey 或上传插件追问时，runner 通过真实问题回复通道重申挂载要求及由部署配置挂载身份。
若到部署确认仍明确使用上传插件，再通过同一 Step2 的真实用户续聊纠正一次；原始结果与模板保留在 `before-mount-guidance/`。
未识别的挂载写法不等于没有挂载，不触发纠正。最终实现按下述两层评审验收，不无限重试、不批准部署。

模型追问 HTTPS 证书时，模拟用户选择已有 CAS 证书并给出合成名称。只做模板预览，保留 HTTPS，不上传证书或私钥。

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
优先由 `checks.py` 与 `application_checks.py` 检查实际结论、ROS 模板和有序工具调用；
业务检查未过时交给独立评测 Agent 复核，不采用生成会话的自评。
仅调用 `complete_step`、仅模板语法通过、仅在源站数组中列出两个源站都不算业务通过。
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

本用例要求识别出 OSSFS 挂载和 WordPress 配置；上传插件替代挂载不能通过。
通用静态识别器另保留 WordPress 的 OSS Aliyun 插件正反例，依据[维护者源码](https://github.com/sy-records/aliyun-oss-wordpress/blob/master/aliyun-oss-wordpress.php)
（核对版本 1.5.4）。除了 `oss_options`，还要检查非空的核心 `upload_path` 及生效媒体 URL；
媒体 URL 可显式配置，也可由标准目录与正确的 `siteurl` 默认生成，不要求插件 JSON 重复保存该地址。
同时核对插件实际使用的字符串选项语义；关键初始化不能吞错，也不能将含凭证的存储配置完整写入日志。
支持 WP-CLI 绝对路径调用及调用前定义、原样透传 `"$@"` 的简单函数封装，包括事先赋值且未改写的可执行路径变量与 `php` 调用；含额外逻辑或未识别的封装仍保留为未验证，不执行生成的脚本。

OSSFS 挂载加 WordPress 配置检查会跟踪简单 Shell 赋值、实际挂载命令及其凭证文件，
解析实际调用的 PHP 文件（加载 WordPress 后通过环境变量写入并读回上传选项）或 WP-CLI 配置。
按挂载根目录推导 OSS 对象键，再与媒体 URL 和 CDN 条件回源比对；不要求使用固定插件。
运行时通过 `dirname` 或条件分支确定的安装目录按来源保留为符号；只比较同一来源下的相对路径，不执行查找命令或猜测实际目录。目录重赋值会产生新的来源，未绑定变量和跨来源关系仍不能自动通过。
支持已知 `wp` 与全局选项组成的未加引号命令变量（例如 `$WP option update ...`），以及实际按 Shell 分词的未加引号参数变量，保留引用语义；不对未知命令或歧义作用域递归求值。
媒体地址区分实际的 `wp config set WP_SITEURL` 常量与普通 Shell 变量；默认媒体 URL 仍须与同一 CDN 和 OSS 对象前缀对应。
OSSFS 权限按[官方最低操作集](https://help.aliyun.com/zh/oss/developer-reference/ossfs-overview)检查，
Bucket 级列表权限和对象读写权限分别核对资源范围。写入凭证文件与打印凭证按实际重定向区分。
权限资源不能仅以 `ValidatePolicy` 通过作为有效授权依据。测试账号中对独立临时 RAM 用户与私有空 Bucket 的实际 `GetBucketInfo` 对照：`acs:oss:*:*:bucket` 返回 200，只省略 region 或同时省略 region/账号字段均持续返回 403；`ValidatePolicy` 却接受只省略 region 的写法。因此保留权限资源的严格匹配。

这是有限的静态识别器，不执行生成的 Shell/PHP，也不将未识别的任意脚本判为已实现。
无法静态识别的方式在 runner 的 `application_verification.status` 标为 `unverified`，
保留产物并转交独立 Agent；不会据此同时断言九项功能都缺失。已识别但确有缺项的实现标为 `failed`，
报告列出失败项及缺少的操作权限，不包含凭证值。
验收正反例仅供离线测试，不注入模型工作区。

## Runner 优先，独立 Agent 回退

- runner 全部通过：直接通过，不调用评测 Agent。
- 未到部署确认、未在最后一次改写后校验模板、擅自部署或执行证据不完整等确定性流程失败：直接失败，Agent 不能覆盖。
- 其他业务检查未过：`review.py` 复用现有 `AgentLoop`，在全新上下文中读取原选案、用户要求、实际模板与执行记录。仅可读取显式列出的评测产物、提交结构化结论；没有 Shell、云 API、文件修改或部署工具。
- Agent 按拓扑、挂载、授权、初始化顺序、媒体 URL、CDN 路径映射、脚本正确性和凭证处理核对核心需求，按 P0/P1/P2 分级。P0 是有证据的严重安全或数据损失风险，P1 是核心需求缺失或正常目标环境下主链路明确无法工作；这两级阻塞。P2 是不影响当前核心链路的局部瑕疵、边界环境风险或额外验证不足，只记录，不阻塞，也不累计升级。
- 每项记录状态、级别及原文件行号证据，由工具提取原文并计算结论。完整读取需求和模板，执行记录按需补查，不重复逐条核验 runner 已确认的流程事实。核心链路连贯但缺少部署后验证，至多作为 unverified/P2；核心连接本身无法成立的 unverified/P1 仍不算通过。评审超时、未读完需求/模板或缺少有效结论不能按 P2 放行。

评测在 CI 生成完成后运行，不改变生产 Step2，也不把评测意见注入生成会话。
DashScope 默认评测模型为 `glm-5.3-prime`，评审 effort 固定为 `high`，独立于用例生成的 `low`；可在该用例脚本传 `--review-model` 覆盖模型，不自动切换模型。私有评审结果记录实际配置的模型与 effort。
每次回退最多 12 个 Agent 回合、240 秒。私有 `reviews/agent-*/` 保存 runner 原始检查、评测输入与 Agent 分项依据；
根结果保存最终 `review_method`，`runner_review` 和 `agent_review` 分别保留两层结论，公开报告展示方法、状态及阻塞项/P2 建议项数量，不公开产物原文。
Agent 通过时，最终应用结论采用 Agent 评审结果，原静态识别诊断仍留在 `runner_review.application_verification`。

生成 Agent 仍直接核对自己的模板与需求；独立 Agent 仅用于 CI 评测回退。

这是 **Step2 模板物化回归**：不部署 CMS、不执行模型生成的初始化脚本，也不声称已验证真实文件上传。
它可拦截本次“应用连接未落实”的缺陷；真实上传、派生文件与 CDN 读取仍属于部署后的应用验收。


自动验收本身的负例与生产 Step2 回退链路也作为离线 CI 用例注册到 `full`：

```bash
uv run --no-sync python scripts/ci/run_e2e.py \
  --case ssf-step2-materialize-boundary-contract --jobs 1 \
  --run-dir /tmp/step2-cdn-contract
```

离线通过只证明原场景的验收机制及反例拦截有效；真实模型结果以该条 `live` 用例的报告为准。
