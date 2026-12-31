# E2E：本地与 CI 共用入口

ECS 控制台引流专项的 30 组验收及四模型执行方式见
[ecs_retention_regression.md](ecs_retention_regression.md)。新增 17 条 `ecs-retention-*`
通过 `--suite live-retention` 选择，使用真实 HTTP/SSE A2A、真实模型和只读云 API。
专项不会部署资源；正常路径断言之外，还须复核私有询价证据及独立浏览器验收。

`scripts/ci/run_e2e.py` 是用例选择、并发调度、超时控制和报告生成的唯一入口。它启动 `scripts/a2a/e2e/`、`scripts/repl/e2e/`、`scripts/web/e2e/`、`scripts/pipeline/e2e/` 中已有的验收脚本；已有脚本继续负责场景断言和资源清理。CI 只需检出代码、安装依赖、注入凭证、上传报告。

## 本地执行

在 iac-code 仓库根目录：

```bash
uv sync --locked --extra a2a --extra agui --group dev
uv run --no-sync python scripts/ci/run_e2e.py --suite fast --jobs 3
uv run --no-sync python scripts/ci/run_e2e.py --suite full --jobs 3
uv run --no-sync python scripts/ci/run_e2e.py --list --suite all
```

`fast` 包含 17 个 A2A、REPL、Web API 确定性契约用例；`full` 共 85 个，另含 A2A 执行控制与权限等待/恢复矩阵。`e3a-recovery` 保留运行中快照保存后的崩溃故障点，并验证用户手动继续后恢复同一任务；另设 `e3a-handoff-recovery` 验证已完成回合后的安全交接点重启，两者独立验收。Web API 用例明确使用 `--skip-browser`，不启动浏览器。只跑一个用例可用 `--case a2a-recovery-contract` 或 `--case a2a-handoff-recovery-contract`。`--jobs` 限定为 1–16，确定性套件默认 3，真实套件默认 12。每个用例用独立子进程、配置目录和日志目录；确定性用例不会继承常见 LLM 与阿里云凭证环境变量。

`output-limit-text-{chat,responses,anthropic}` 验证三种生产 Provider 经本地 SSE 模型端点收到输出截断后，在同一 A2A 任务内保留正文并续写；`output-limit-tool-*` 验证截断的工具调用不执行、不进入下一次模型请求或会话记录。六条纳入 `fast`。`output-limit-{exhausted,empty,pipeline}` 纳入 `full`，分别验证连续截断的请求上限、无可见正文时的明确失败，以及真实 Pipeline 步骤不产生虚假结论。模型和工具均为离线替身，A2A 服务、Provider、AgentLoop 和 Pipeline 引擎使用生产实现。可用 `--case output-limit-tool-responses` 定向复现。

权限批次新增四条 HTTP E2E，复用 `tests/a2a/test_permission_prompt_e2e.py`，仅模型与工具使用确定性替身。`permission-prompt-supersede-{same-process,after-restart}` 验证权限待确认时的新 prompt 取消整个未执行批次、补齐 tool_result，并阻止旧权限回复重新执行；`permission-confirmation-followup-{same-process,after-restart}` 验证连续正常确认权限后，工具只执行一次，下一条普通 prompt 正常处理，重复权限回复不会重跑工具。四条均纳入 `full`，也可单独执行：

```bash
uv run --no-sync python scripts/ci/run_e2e.py \
  --case permission-prompt-supersede-same-process \
  --case permission-prompt-supersede-after-restart \
  --case permission-confirmation-followup-same-process \
  --case permission-confirmation-followup-after-restart --jobs 3
```

所有用例子进程都设置 `IAC_CODE_TELEMETRY_E2E_USER_ID`，保证遥测中的 `user.id` 带有 `e2e`，供报表排除测试流量；真实用例同时在复制后的 `settings.yml` 中保留或写入该 ID。入口清除继承的 OTLP 导出目标。仅 A2A、REPL、Web 契约及 Selling、只读 canary 等明确使用 `ObserveCapture` 验证埋点的用例设置 `IAC_CODE_TELEMETRY_LOCAL_ONLY=1`，只向本机临时接收器发送；其他用例不配置本机接收器，使用正常远端遥测。即使源码版的 `__release_date__` 为空，显式的 E2E 用户 ID 也允许这些普通用例正常上报。

真实 LLM 与云资源用例显式运行：

真实 E2E 子进程统一显式设置 `IAC_CODE_WIKI_AUTO_SEARCH=true`，包含单步 Pipeline 回归；不依赖父进程开关能穿过环境隔离。确定性契约测试仍使用各自隔离的配置，专门验证开关关闭行为的测试不受影响。

```bash
uv run --no-sync python scripts/ci/run_e2e.py --suite live --jobs 4 \
  --credential-source-dir /path/to/test-only-config \
  --allow-cloud-write
```

默认三文件模式下，凭证目录须含 `.credentials.yml`、`.cloud-credentials.yml`、`settings.yml`。建议使用专用测试账号、受限权限和资源配额。`live` 当前共 162 个，包含 42 个 selling flow A2A/REPL 场景、20 个 A2A 只读资源选择（含 12 个重启恢复矩阵）、6 个 AGUI HTTP/SSE 资源选择、16 个 REPL 旧场景、33 个 A2A 恢复场景、3 个 VPC 模板 smoke、1 个只读云 API canary、8 个 ROS 助手引导真实模型场景、1 个活动商品追问 A2A 场景。其中包含真实 ROS 资源创建用例。需要缩小范围时可选 `live-core`、`live-recovery`、`live-multimodal`、`live-readonly`、`live-legacy`、`live-safety`、`live-repl`、`live-smoke` 或 `live-agui`，也可用 `--case` 指定单个用例。AGUI 的 6 条覆盖普通聊天与 Pipeline 的选择、取消和直接输入，通过 HTTP/SSE 运行，不需要浏览器；使用文本模型池，查询已有 VPC，不创建资源，清理状态为“无需清理”。可单独运行 `--suite live-agui`，或指定 `--case agui-selector-normal-selected`。三个 VPC smoke 只接收 LLM 与 settings 配置，使用隔离的 HOME，不接收云凭证；它们验证生成模板，不创建 VPC。并行 selling 场景各用独立的 `10.250.0.0/16` 子网池，避免独立进程重复预留同一 VSwitch CIDR；原 runner 单独运行仍沿用原池。旧 A2A、REPL 和 selling 场景不强制测试 StackName；清理读取隔离会话中真实 CreateStack 接受回执，按实际 ID、名称和地域校验后删除。仅查询、等待或模型提及的资源不能授权删除；硬超时后由独立清理进程再次尝试。selling、REPL 旧用例和 A2A 恢复用例的硬超时为 45 分钟，之后最多留 15 分钟清理，再强制结束进程组。硬超时不代表清理成功，需检查报告和测试账号残留资源。

CI 可改用 `--cloud-credential-helper /path/to/helper.py`，此时源目录只需 LLM 凭证和 `settings.yml`。Helper 接口为 `cloud --output <目标 .cloud-credentials.yml 路径>`；它在每个真实云用例开始前调用，长用例每 10 分钟调用一次，异常清理前也会再次调用。若 helper 需要独立 Python 环境，传 `--cloud-credential-python /path/to/python`。Helper 必须原子地写入私有权限文件，且不得在标准输出或错误输出打印凭证。模板 smoke 不调用 helper。本地原有的三文件运行方式继续支持。

### 脚本验收和本地回放

统一入口不依赖 Docker。镜像与安装命令按固定清单匹配。Windows 与 Linux 数据盘、Linux 进程查询、
DashVector 集合读写、Linux 编译依赖、Ubuntu 内网软件源、Nginx 站点和 ROS 长任务用例先检查真实对话和产物，再由只读 Agent
逐项核对脚本行为。每项需要原文行号依据，缺项、未验证或评审不可用均判失败。
评审明细在用例目录的 `script-review/verdict.json`，只供本地排查。

需要实跑脚本时，在本地用 Docker 回放已保存的产物。可传入多个用例目录，回放结果单独记录，
不会重新请求模型、使用云凭证或更改原报告。

    uv run python -m scripts.ci.replay_script_probes <run-dir>/runs/nginx-site-health-a2a

## 多模态文字图片的字体

动态文字图片需要能覆盖图片中文字的字体。runner 优先读取 `IAC_CODE_E2E_FONT_PATH`，否则查找已安装的系统字体；缺少中文字形时直接失败，避免把缺字方块发送给模型。Linux 本地或 CI 可安装中文字体，或将该环境变量指向 [Noto Sans CJK](https://github.com/notofonts/noto-cjk) 等字体文件。固定图片继续复用已渲染的资源。

## 权限恢复专项验收

`permission-cold-recovery-followup` 覆盖普通对话在权限挂起、服务重启后，恢复执行第一条工具调用，
再由下一轮模型请求发起第二次授权的场景。使用真实 HTTP/SSE、AgentLoop、磁盘检查点和备份，
只有模型与工具是离线替身，不调用云 API。第二张卡发出后，首次授权回复的 HTTP 流必须及时结束，
不能一直占用请求等待第二次授权；后续检查第二条工具仅在授权后执行一次、旧回复不能重跑、普通对话可以继续。
仅缩短第一次挂起时间；第二张卡保留较长等待时间，避免超时释放掩盖缺陷。
失败现场保存在用例目录的 `followup-trace.json` 和 `first-reply-events.json`，不包含真实用户数据。
此用例不启动外层 Runner；它检查导致 Runner 无法释放会话占用的 HTTP 流和执行状态，
不把线上的 `SessionBusyError` 次数当作本地测试结果。测试按正确行为断言，缺陷未修复时应失败。

```bash
uv run --no-sync python scripts/ci/run_e2e.py \
  --case permission-cold-recovery-followup --jobs 1 --retries 0 \
  --run-dir /tmp/permission-cold-recovery-followup
```

`full` 新增 15 条：跨 PID namespace 同 PID 3 条、连续权限混合拒绝 2 条、交接失败/竞争 4 条、真实 Pipeline 引擎 2 条、模型协议适配器 3 条、文件编辑工件一致性 1 条。已有允许/拒绝及 AG-UI 恢复用例补充下一条普通 prompt，并在重放旧回复前验证完成与执行次数。所有 pytest 包装用例必须实际执行且无跳过；工具结果按调用 ID 核对，拒绝不混同于云端权限失败。

`permission-namespace-{allow_once,deny,prompt}` 要求真实 Linux PID namespace，两个存活容器/namespace 的服务均为 PID 1，且 namespace 标识不同。替换 worker 使用空的本地配置目录，经共享备份恢复；模型与工具仍为离线替身。Linux 优先使用可用的 `unshare --user --map-root-user --mount --pid --fork --mount-proc`；若 user namespace 被禁用，再探测具备内核权限的直接 `unshare --mount --pid --fork --mount-proc`，随后才尝试可连接 daemon 的 Docker；macOS 可通过 Docker 运行。Docker 镜像按依赖锁文件和 Dockerfile 摘要缓存，只安装依赖，待测源码以只读目录挂载。缺少可用 namespace 能力直接失败，不降级为 mock 或 skip；首次镜像构建包含在 900 秒用例超时内。

`permission-real-pipeline-{allow_once,deny}` 使用生产 PipelineRunner/StepExecutor 和小型测试流程，仅替换模型、工具与流程目录发现；验证真实权限挂起、重启恢复、步骤完成、普通对话交接及旧回复失效。`permission-protocol-{chat,responses,anthropic}` 经过真实 SDK/provider 与本地 HTTP 模型端点，检查网络请求中的调用 ID、取消结果和新用户输入。`permission-artifact-edit-restart` 使用真实文件工具，核对公开 GetTask 工件元数据及其引用文件，重启后再次核对。

`permission-pipeline-handoff-context-{same-process,cold-recovery}` 另增 2 条，复用真实 Pipeline 引擎：旧需求全文进入现有交接摘要的 `original_user_request`；Normal 模型上下文只接收摘要和新输入，原始展示历史保留。冷恢复同时覆盖权限等待期间和交接完成后的重启，两条均核对实际模型输入、摘要格式与安全要求、工具执行次数及旧权限回复失效。真实选择器重启矩阵也检查模型 HTTP 请求中旧需求已折叠。

`live-readonly` 新增 `selector-restart-{normal,pipeline}-{sigterm,sigkill,released}-{selected,canceled}` 共 12 条，复用真实资源选择器重启脚本，查询已有 VPC，不创建云资源；隔离配置、模型分配、凭证刷新与安全报告沿用 selector runner。每条核对恢复后首个 SSE 帧的 execution 归属、消费回执以及下一轮普通 prompt。

`ssf-candidate-batch-{same-process,cold-recovery}` 是 P18 的确定性回归/确认用例，纳入 `full`。使用生产 `selling_solution_first` 流程、AgentLoop、展示工具、会话文件和恢复逻辑，仅模型输出使用脚本替身：展示方案及详情 → 相同方案幂等重复展示 → 等待选择 → 用户选择方案。验证选择后直接进入模板生成阶段，保留原批次和所选方案，不再调用模型或要求重选；冷恢复用例重新构造 Runner/Storage 并从磁盘恢复，不模拟进程重启。用例在下一步骤启动时结束，不调用真实模型或云 API。

```bash
uv run --no-sync python scripts/ci/run_e2e.py \
  --case ssf-candidate-batch-same-process \
  --case ssf-candidate-batch-cold-recovery --jobs 1 --retries 0
```

`ros-awareness-*` 纳入 `live-readonly`，验证生产 Step 1 引擎和工具在真实模型下的分流：优惠、续费、计费、GPU 库存价格、流量抵扣、默认地域，以及开关关闭、部署成本咨询两个对照场景。计费保留自然问法 `ros-awareness-billing` 和明确不部署的问法 `ros-awareness-billing-explicit`，两者均须正确分流。验收用户可见链接、地域、持久化结束原因及澄清边界；不替换模型输出，不覆盖 HTTP/UI，不调用云 API。只复制 LLM 凭证和 settings，不接收云凭证或调用云凭证 helper。可定向运行：

```bash
uv run --no-sync python scripts/ci/run_e2e.py \
  --case ros-awareness-renewal --case ros-awareness-default-region \
  --case ros-awareness-disabled --case ros-awareness-deployment-pricing \
  --credential-source-dir /path/to/test-config --jobs 2 --retries 0
```

`ros-awareness-troubleshooting` 复放先输入“？”、再补充已有应用无法访问且只需排查的多轮路径。
仅通过真实问题回复通道回答首轮澄清；补充故障后再问部署问题即失败，不继续自动回答。
检查同地域 AI 助手链接、URL 编码后的应用上下文、持久化退出结论，以及不生成候选或执行诊断。
沿用 LLM-only 隔离配置，不接收云凭证：

```bash
uv run --no-sync python scripts/ci/run_e2e.py --case ros-awareness-troubleshooting \
  --credential-source-dir /path/to/test-config --text-model deepseek-v4.1-flash-1017 \
  --jobs 1 --retries 0
```

`resource-plan-intent-a2a` 使用真实多模态模型和本地 A2A HTTP/SSE，验证云资源清单图片分析的部署意图澄清。四个独立上下文覆盖：意愿不明后选择生成部署方案、意愿不明后选择仅咨询、首轮明确部署、首轮明确仅咨询。检查先解读再提问、确认前不结束、选择部署后展示候选，以及明确意图时不重复询问。只复制 LLM 凭证，不接收云凭证、不选择候选或进入 Step2；CI 默认使用合成图片，私有原图可通过 runner 的 `--image` 参数复放，不提交原图。单次 CI 只分配一个多模态模型。

```bash
uv run --no-sync python scripts/ci/run_e2e.py --case resource-plan-intent-a2a \
  --case-model resource-plan-intent-a2a=qwen3.8-flash --credential-source-dir /path/to/test-config
```

`promotional-offer-followup-a2a` 通过生产 HTTP/SSE A2A Server 验证真实模型：先为“最低 2G、推荐 4G”的旅游 Agent 规划服务器，再保留会话追问活动商品，最后明确咨询活动购买资格。流程验收检查方案展示、续聊不误推进；第三轮明确暂不部署、仅咨询活动时，须展示同地域助手链接；允许保留原方案与候选批次、停留在 Step1，也允许 `rejected` 分流并在结束原因中保存链接，两者均不得误推进部署。最低值／推荐值提取单列为 `model_quality.minimum_memory_extraction` 非阻塞观察，保留 `failed` 与原始约束；无方案时记为 `not_exercised`，不再影响 E2E 退出码。公开 JSON、Markdown 和 HTML 报告保留观察状态，完整输入、输出和约束证据仍在私有用例目录。测试不替换模型或工具结果、不选择部署方案，仅复制 LLM 凭证与 settings，不接收云凭证、不查询实际活动资格；首轮历史附图中的规格以文本复现。四模型覆盖需分别指定每个 `--text-model` 运行，不把单次调度当成四模型全覆盖。

```bash
uv run --no-sync python scripts/ci/run_e2e.py --case promotional-offer-followup-a2a \
  --text-model deepseek-v4.1-flash --credential-source-dir /path/to/test-config \
  --jobs 1 --retries 0
```

`ros-agent-handoff-reply-contract` 属于 `full`，使用本地 HTTP 模型和真实 A2A 进程，
覆盖仅提交工具结论、正文漏链接、正文已有链接三种情况，检查链接只展示一次、会话持久化和重启后不重新生成。
可通过 `--case ros-agent-handoff-reply-contract --jobs 1 --retries 0` 单独运行，无需云或模型凭据。

助手跳转 prompt 允许合理概括；实例名逐字保留仅记入 `observations`，不决定用例通过与否。
有效跳转、地域、非空 prompt、可见链接及持久化检查继续保留。

## 真实用例的模型池与思考强度

真实套件默认采用滚动调度：文本用例使用 `deepseek-v4.1-flash-1017`、`glm-5.2-fast-preview`、`glm-5.3-prime`、`deepseek-v4.1-flash`，每模型最多两个用例；多模态用例使用 `qwen3.8-max`、`qwen3.8-max-0902`、`qwen3.8-flash`、`qwen3.8-omni-flash`，每模型最多一个用例。两类模型池不能互相借用，总共最多 12 个用例。仅有文本用例待运行时最多八个；仅有多模态用例时最多四个。

用例完成并结束清理后立即补位。模型额度或资源锁不可用的用例在待执行队列中等待，不占 worker；五条共享清理锁的用例继续互斥。每个用例在整个运行、重启恢复和清理期间保持同一个模型，隔离配置中的 `modelFallbackEnabled: false` 禁止自动模型降级。模型的请求重试继续由产品处理，失败不会改用另一个模型掩盖结果。

默认思考强度为 `low`。Qwen Flash 用 `thinkingBudget: 2048` 控制思考，此时不传 effort，避免 effort 覆盖预算。只改每个用例的配置副本，不改传入的配置目录或本机配置；`userID` 仍须包含 `e2e`。结构化报告、HTML、Markdown 和 JUnit 都记录分配模型与思考策略。

```bash
# 同类型模型各自有额度，总并发仍受 --jobs 限制
uv run --no-sync python scripts/ci/run_e2e.py --suite live --jobs 16 \
  --text-model-jobs 3 --multimodal-model-jobs 1 \
  --credential-source-dir /path/to/test-config --allow-cloud-write

# 失败复测沿用报告中的原模型
uv run --no-sync python scripts/ci/run_e2e.py --case ssf-a2a-happy-multi-plan \
  --text-model glm-5.2-fast-preview --jobs 1 \
  --credential-source-dir /path/to/test-config --allow-cloud-write
```

`--text-model`、`--multimodal-model` 可重复使用以限制模型池。使用其他 provider 时加 `--no-model-pool` 沿用原来的模型配置。`--text-model-jobs` 和 `--multimodal-model-jobs` 可选 1–3；GLM Prime 始终最多两个测试用例，另预留一个跨进程共享的等待诊断位置。诊断位置忙时直接跳过本次建议，不等待，不影响场景判定。

这些额度限制的是同时运行的用例，不是所有内部模型请求；实际 RPM/TPM 也受同账号其他调用影响。提高并发后需观察真实限流和运行机资源，不能根据小型请求探针保证长用例吞吐。

## CI 接入

### 单独执行一个 Pipeline 步骤

用 `--pipeline <目录名> --step <步骤 id>` 替代套件选择。从 JSON 文件注入前置结论，
复用生产 PipelineRunner、当前 surface 的提示词、skill、工具和 hook；不运行前序步骤，
在目标步骤完成、未配置回复的用户输入、请求权限或回退时结束，也不执行下一步或回退目标。

例如注入脱敏后的原场景 Step1 结论，只运行 Step2：

```bash
uv run --no-sync python scripts/ci/run_e2e.py \
  --pipeline selling_solution_first --step materialize_selected_candidate \
  --context-file scripts/ci/cases/cdn_oss_step2/fixtures/cdn_oss_step2.json \
  --credential-source-dir /path/to/test-only-config \
  --text-model deepseek-v4.1-flash-1017 --jobs 1 --retries 0 \
  --run-dir /tmp/cdn-step2-check
```

`--step-surface` 可选 `repl/web/a2a/a2a_rich`（默认 `a2a`）；
`--step-prompt` 覆盖 fixture 中的输入，`--step-timeout` 默认 900 秒。
可加 `--expect-outcome completed|waiting_input|rollback|permission_required` 固定预期边界。
缺少域名等外部输入时可能等待澄清；不能完整实现时应解释并回退，不能将单源站模板算作成功交付。

fixture 字段均可省略，但目标步骤依赖的上游结论必须齐全：

```json
{
  "context": {"solution_selection": {"selected_candidate": {"name": "example"}}},
  "prompt": "实现用户选中的方案",
  "files": {"templates/existing.yml": "模板文本，可选"}
}
```

可选的 `question_answers` 配置模拟用户自由输入，例如
`[{"match_terms":["domain","域名"],"free_text":"cdn-ci.example.com"}]`。
仅在真实 `ask_user_question` 的问题包含匹配词且允许自由输入时，通过其回复通道提交；每条配置最多消费一次。
未匹配的问题继续等待，不自动同意部署、权限或资源选择，回答正文只保存在私有运行记录中。

`context` 的键是 `pipeline.yaml` 中的结论字段，不是步骤 id；可带当前步骤的已有结论，
用于复测参数调整等情形。`files` 是工作目录内的相对路径与 UTF-8 文本内容。
每次使用新的运行目录，工作区不会复用旧文件。只选择仓库内已定义的顶层步骤；并行步骤的子流程仍由生产引擎执行。

沿用 CI 的隔离配置、模型池和凭证 helper，但不接受 `--allow-cloud-write`。
文件生成、文档和只读查询可正常执行；不会自动确认云写操作，部署与 shell 工具禁用。
`summary.json` 中的通过表示到达预期执行边界，**不等于模板业务验收通过**。
完整上下文、待回答问题与模板留在私有用例目录的 `step-result.json` 和 `workspace/`，须复核功能与连接关系。
执行异常的详细原因保存在同目录的私有 `error.txt`。公开报告不导出这些正文，不要上传配置、会话或原始日志。

### Step2 私有化智能客服回归

`--case ssf-step2-private-customer-service` 从脱敏的已选方案进入 Step 2，保留双卡目标与原规格的差异。
Auto Wiki 用业务目标和资源职责检索。遇到库存追问时，用例自动回复继续生成模板和报价，停在部署确认。
在 [用例目录](cases/private_customer_service/) 中定义输入和验收规则。只读评审检查模板如何启动本地推理、
导入知识并将检索结果用于客服问答。CI 不执行生成的脚本，也不创建 GPU 实例。

### Step2 CDN 方案完整性回归

CDN 用例的驱动、验收、数据和运行说明集中在
[cases/cdn_oss_step2/](cases/cdn_oss_step2/README.md)。
真实回归仍使用 `--case ssf-step2-cdn-topology`；离线验收测试使用
`--case ssf-step2-materialize-boundary-contract`。

`coupon-budget-a2a` 使用真实模型、HTTP/SSE A2A 和只读云 API，验证默认月费、明确小时与时长后的估价，以及当前部署中的优惠券查询不被分流。它也验证优惠券指南中的两条 API、字段与分页，不购买资源或实际使用优惠券：

```bash
uv run python scripts/ci/run_e2e.py --case coupon-budget-a2a --suite live \
  --credential-source-dir /path/to/test-config --text-model glm-5.2-fast-preview

# 仅验证指南 API，使用当前配置的云凭证，不调用模型
uv run python scripts/ci/run_coupon_budget_a2a.py --api-only --allow-real-cloud \
  --run-dir /tmp/coupon-api-check
```

API 验证需要账号内实际存在优惠券及可查询的商品记录；空列表不能作为券字段和商品查询已验证的证明。API/模型原始结果留在私有运行目录，不上传为公开报告。该用例验证只读识别与规划，不证明特定订单或账单一定能抵扣。

`coupon-budget-mock-a2a` 补充没有真实可用券时的判断覆盖：A2A Server、模型和方案规划均使用真实实现，只在测试进程中替换 `DescribeCoupon`、`DescribeCouponItemList` 的业务返回；其它 BSS 操作在该测试进程中不开放。覆盖可用余额、余额不足、包年包月限制、GPU 排除、范围未知、过期、满减门槛、商品黑名单与查询失败九种情况。每种情况固定使用测试输入“8 小时 GPU 计算费 240 元”，核对模型表格中的抵扣额、需补现金及继续等待选案的流程状态；这不是 GPU 实时报价或实际结算证明。

```bash
uv run python scripts/ci/run_e2e.py --case coupon-budget-mock-a2a --suite live \
  --credential-source-dir /path/to/test-config --text-model glm-5.2-fast-preview
```

Mock 入口只位于 `scripts/ci/`，不修改应用运行时，也没有生产环境开关。真实结果与模拟结果使用不同用例名、报告目录及 `coupon_api_mocked` 标记；不可把该用例当成真实账单抵扣通过。

CI 调用同一个入口，并用 `--run-dir` 指定报告目录。`fast` 适合快速检查，`full` 适合完整确定性验收。真实场景必须提供测试专用配置目录；包含云写入的用例还需 `--allow-cloud-write`。配置文件内容应通过 CI 的 Secret 注入，且不要进入代码、作业输出或上传附件。

`report.md` 是概要表，`report.html` 可展开每个用例，`summary.json` 和各用例 `ci-result.json` 是结构化详情，`junit.xml` 供 CI 测试报告展示。确定性套件可上传 stdout/stderr；真实套件仅上传筛选后的状态文件，不上传原始日志、凭证、工作目录或场景原始 summary。

REPL 旧场景的 PTY 等待每 10 秒检查一次，每 60 秒在单用例的 stdout 日志中记录等待阶段。无终端输出时普通阶段 10 分钟、明确进入云部署/删除阶段 25 分钟后提前失败；原有 30 分钟单次等待和 45 分钟用例超时仍是兜底。单次等待达到 120 秒后，最多对两个等待阶段各调用一次百炼 `glm-5.3-prime`（最低推理强度），单次调用最多 45 秒。诊断读取该用例隔离配置中的 DashScope Key，无需额外 Secret；发送前会截短终端内容并遮盖已知 LLM/云凭证。只有模型高置信度判断需要额外输入，且终端内容同时出现明确澄清提问或候选选择控件时，才提前终止并进入原有资源清理；普通 REPL 输入提示只记录诊断，继续等待流程进展。模型调用失败不会使用例失败。在线报告仅显示固定类别、等待阶段、耗时和处理动作；原始终端内容不上传。

## 失败复盘

总入口支持 `--retries 1`：失败或超时后重新完整执行一次，第二次通过则该用例计为通过。
本地默认 `--retries 0`，CI 可显式开启一次重跑。每次执行仍使用原验收条件、原模型与思考策略，
独立配置和日志目录；重跑期间继续占用原模型额度和资源锁，不增加并发数。
任一次真实云执行的清理失败或未验证，最终仍失败，不能由下一次成功覆盖。
超时后若无法确认前次进程退出，则停止自动重跑并保留失败，避免两次云资源执行重叠。

报告用“重跑通过”区分首轮成功，耗时为两次累计，每个逻辑用例只统计一次。
首轮证据保留在原目录，第二轮在 `retry-1/`；两次分别保存安全的 `attempt-result.json`，
最终 `ci-result.json` 包含 `attempts` 与 `rerun`。Markdown、HTML 和 JUnit 日志保留每次结果、
首次失败检查和单例定向重跑参数。定向复现默认 `jobs=1`、`retries=0`，固定原模型，避免再次重跑掩盖问题。

先按 `report.md` 找到失败用例与首次失败检查，再看对应的 `ci-result.json`、场景 `summary.json`、日志和源码。Agent 应做有界复现，明确归类为产品缺陷、用例/断言缺陷、环境/凭证故障、云资源清理故障或超时，并写出证据、受影响场景和建议修复。配置的一次自动重跑之外，真实云用例再次复现前先核对残留资源与清理结果。报告里的“初步线索”只是索引，不能替代复盘结论。

总入口目前登记 230 个场景。暂未纳入的场景和原因在 `--list --suite all` 及每次报告中列出：Selling Web/Desktop、StartChat 权限等待、Qoder MCP 重连和浏览器 DOM 场景。Aone CI 没有浏览器；若未来提供浏览器运行机，再单独验证浏览器场景。真实用例在测试专用 Secret 配置后才能完成 CI 实跑验收。

### 验收边界

A2A 脱敏用例的 token 数值与一致性检查读取真实 `usage`、`context_usage` 和上下文压缩事件，
按事件 ID 对照服务端 journal 与公开 SSE。公开计数在内存中采集，不从已经脱敏的调试日志恢复，
也不把云 API 参数、响应或 schema 中同名的 `MaxTokens` 等字段当成 LLM 使用量。
原有验收标题及数值、缺失、改写检查保持不变；不一致的重复事件仍然失败。
报告仅保留真实计数的数量和旧遍历规则命中非数值字段的数量，不导出事件载荷或凭证。

R12 的两次 interrupt 回滚须在当前 REPL 中正常推进；规划停滞或等待超时直接失败，保留失败检查并执行原有资源清理，不额外强杀重启来救援通过。显式测试退出、崩溃及 `--continue` 的恢复用例仍按各自场景执行。

A01/A24 的公开工具归属审计要求存在与实际持久化调用 ID 对应的 `tool_started` 或 `tool_result`，并核对调用工具名称；空事件、错误名称和仅有 artifact 引用均失败。只公开 artifact 的契约须独立验证 artifact，不能计为工具归属检查通过。

SSF 的成功询价检查针对可用的价格，不把 `ros_estimate_template_cost` 未抛异常当作价格完整。
ROS 可能返回成功的资源 `Order`（非零 CNY 金额），却缺少 `OrderSupplement`，且结果、订单和资源属性中均无
`PriceUnit`、`PeriodUnit` 或 `Period`。这种响应无法确定月价；要求它显示“询价成功”会鼓励编造价格。
这一确定形态改由 `ROS quote without a billing period is reported unavailable` 验收：
确认载荷必须明确标记 `unavailable`、说明原因、保留非空的不可用提示，并且没有月价数字或虚构资源费用。
不可用提示必须是产品现有的本地化“询价不可用”标签；“免费”等没有数字的价格表述也不能通过。
当所有报价都属于该形态时，每次确认都必须符合上述要求；有可用报价时，原
`successful ROS quote projected into confirmation` 检查仍保留。
资源失败、无效金额、外币、响应损坏或可能含有计费周期的响应都不能用此例外绕过原检查。
此修正只影响 runner 的验收判断，不修改产品的价格投影，不限制模型、用例或资源类型。

### 真实用例的问答驱动

`scripts/e2e_question_driver.py` 根据当前持久化问题驱动 SSF 与旧 A2A/REPL 的补充澄清，
不再假定固定的提问顺序。使用同一个 DashScope Key、`glm-5.3-prime`、`low` 思考。
模型仅能选择用例提供的事实或当前问题的合法选项；回答由 runner 渲染，目标约束始终保留，
禁止生成新的资源 ID、改变目标或决定验收结果。候选选择、部署确认、取消和故障注入由场景控制。
每次调用最多 30 秒；与等待诊断共用一个 helper 槽位，最多等待槽位 15 秒，避免增加模型并发突发。
模型不可用时，自由文本问题只回退到已提供的事实；禁止自由文本且无法匹配合法选项时失败。
相同问题最多回答 3 次，每例最多 12 次；REPL 提交后最多等 20 秒确认同一问题已接收回答。

问答输入包含分字段的用例事实和最近 6 轮已准备的回答，区分新问题、补充问题和重复提问。
事实字段来自原始目标的文字片段、固定 E2E 测试用途及 runner 提供的真实参数，模型不能补造值。
回答记录单独标记是否收到持久化确认；切换目标时清空旧目标的问答记录，总次数预算不重置。
模型指出必需事实缺失时明确失败，在线报告只列固定字段名，原始问题、答案和资源参数不上传。
旧 REPL 完成阶段也处理额外澄清，但仍等待原用例要求的完成标志；故障注入和图片步骤不跳过。
等待诊断增加输入类别和对应处理器建议，runner 会核对持久化状态，并优先处理当前合法问题。
诊断建议不会自动确认部署、删除、取消、授权或判定通过；已消费的旧提问不会触发提前终止。
对于自然语言资源回答，诊断可辅助标记是否提到预期目标，原有文字检查仍独立执行，语义提示不能判通过。

必填 VpcId/ZoneId 用例由 runner 在隔离配置下只读获取真实 VPC、可用区和合法未占用网段，
分别回答当前参数问题；仍要求两个参数均被询问并回答，再到 Preview/询价和取消。
故障检查点使用真实工具成功结果或已接受的 Stack 事件；资源发现关联实际云工具调用与结果，
不递归扫描工具输出中的文档、示例和 schema。资源归属由隔离用例 session 的已接受 CreateStack ledger
和对应 pipeline attempt 证明；不向用户请求或图片注入测试 StackName，也不按名称前缀授权删除。
查询、等待和继续已有 Stack 不构成新建证明。删除时仍核对实际 Stack ID、地域以及创建记录中的真实名称。
在线报告仅保留问答计数、调用动作/参数是否符合约定、固定异常类别和源码位置，原始日志留在 worker。

### Step1/Step2 续聊

`ssf-step1-followup-contract`、`ssf-step2-followup-contract` 加入 `full`，运行生产引擎、工具、hook 和磁盘持久化的多轮测试，仅模型及云响应使用替身。覆盖连续空提交、新批次改案、比较报价证据隔离、调参、选择、确认、取消、重选及非法空提交。

同 Step 续聊及冷恢复保留此前用户消息、工具结果和知识正文；新消息只出现一次，旧 `complete_step` 不会结束本轮。Step1→Step2 和回滚重入 Step1 重建消息历史，仍通过当前方案与回滚原因传递业务状态。

`ecs-retention-selection-recovery`、`ecs-retention-context-boundaries` 是对应的真实 HTTP/SSE A2A 入口，
仅使用真实模型与只读云 API。前者在等待选案时重启实际服务进程，再咨询并选择原候选；后者覆盖
Step1 咨询→选择→Step2 咨询→重新规划回滚→新 Step1 咨询，并在旧候选身份可区分时验证旧选择被拒绝。
两者检查实际 provider chat 请求中的用户消息和工具结果 ID；keyword side call 与 agent 包装 span 不作历史证据。
文件结果的遥测正文可能为 `[PATH]`，与会话原始结果及离线正文检查分开报告。

ECS 引流完整回归使用 `run_ecs_retention_matrix.py`，13 组／26 个去重入口，四模型共 144 次；
P19、两种续聊和两种上下文切换入口各三轮，其他入口各一轮。此入口不启动浏览器、不运行 mock 云用例或部署。

`ssf-step1-followup-a2a`、`ssf-step2-followup-a2a` 加入 `live-readonly`，使用真实 LLM、HTTP/SSE A2A 和只读云 API。自然咨询逐轮核对本轮成功收尾、完整结论及无变化标记，接受业务兼容的状态增量；实际调整必须改变候选或模板/有效参数。最终取消，不确认部署。

```bash
uv run python scripts/ci/run_e2e.py --case ssf-step1-followup-contract --case ssf-step2-followup-contract --retries 0
uv run python scripts/ci/run_e2e.py --case ssf-step1-followup-a2a --case ssf-step2-followup-a2a --text-model glm-5.3-prime --credential-source-dir /path/to/test-config --jobs 2 --retries 0
```

四模型验收须分别指定四个文本模型运行以上两个真实 Case，共八次，不能把模型池的一次分配当作全覆盖。沿用 effort=low、fallback=false、隔离配置和报告；首次失败证据保留，私有原始日志不用于公共报告。

## 共享技术知识库（LLM Wiki）

知识页使用纯 Markdown，标题直接读取一级标题；原有来源修订与核验记录保存在知识目录外的 `tests/knowledge/legacy_migration.json`。正文保留官方引用和适用条件，grep 和自动召回不再检索 YAML 行政字段。

产品知识、ROS／Terraform 模板及参数规范统一使用 `knowledge://` 地址，Wiki 与 Skill 均直接引用。优惠券指南位于 `knowledge://clouds/aliyun/products/bss/coupons.md`，预定义方案说明与 YAML 位于 `knowledge://clouds/aliyun/solutions/`，各保留一份。参数推荐流程与执行脚本按原目录维护，Desktop 使用已有的 `iac-code-tf2ros` helper。

新增自动搜索的用例设计见 [Wiki 自动搜索 E2E 用例设计](wiki_auto_search_e2e_plan.md)：8 个确定性进程用例、4 组四文本模型真实验收，以及现有 CLI／Web 的展示恢复检查。覆盖首轮串行、后续异步、空关键词、晚到结果与恢复去重；允许辅助快照丢失，不增加补备份或补偿机制。自动搜索已接入 AgentLoop、步骤配置、CLI／Web 进度和历史。8 个 `wiki-auto-*-contract` 已注册，共 31 个子样本覆盖恢复、异步错误和澄清回复提词，均已实际通过。4 个 `wiki-auto-*-a2a` 已注册到 live-readonly；四模型首轮 16 个组合已执行，仍有模型漏读／事实依据不足等未通过项，详见用例设计的验收记录。当前真实 E2E 统一开启 auto wiki，既有 `knowledge-wiki-*-a2a` 用例也沿用这一设置。

五个 `knowledge-wiki-*-a2a` 用例归入 `live-readonly`，通过真实 HTTP/SSE A2A 与真实模型执行，不创建云资源：

- `normal`：一个独立 normal 会话，没有云凭据或 IaC Skill 前置条件。
- `boundaries`：独立的 RVV/AVX-512 知识未命中与生日祝福翻译；验证实际未命中后仍有回答，允许使用通用知识，不强制补查官方资料；无关请求不强制搜索 Wiki。
- `p19`：不改原文的四轮购买 TDX / SGX 质疑 / B70 问答。
- `handoff`：一次完整的方案 → 取消并交接 → normal 咨询；查阅证据不能从旧 pipeline 冒充继承。
- `step2`：复用 Step1/Step2 续聊验收，真实模板、预览和询价后取消；Wiki 读取仅统计 materialize 步骤。

normal 只复制 LLM 配置；其余使用测试账号只读云凭据。所有场景禁止自动批准未知权限请求，保留本地模板读写，禁止 Bash 与云部署工具。首次失败保留；修正 runner 后的复测须使用新的运行目录，不能覆盖旧记录。

每轮分别保留搜索、实际注入的原文片段、成功 read_file 阅读、事实使用与流程检查。自动版允许片段已提供充分证据时直接作答；必须在实际主模型请求中核对编号原文，仅有 metadata／路径不算已消费。P19 在实际展示候选方案时，用成功的 DescribeInstanceTypes 和展示清单核对已声明的规格；Step1 的具体 SKU、核数、内存和可用区可留到 Step2 确认，缺少 API 依据单列 missing_api_evidence，已核验但数值不符列 mismatch。TDX 声明的规格族／地域／可用区按已核验支持表独立检查，读取同一候选的清单、拓扑和 cost_assumptions；资源行明确写错位置仍失败，不因未查规格 API 重复判为范围错误。未生成候选等未触发分支单列 not-exercised。CPU 代际解释、全球可售断言仍需人工复核 answers.json，自动检查通过不能宣称所有解释正确。

CI 中每个 case 分配一个模型、执行一轮，默认不重跑失败用例；一个用例内部的多轮用户对话仍完整保留。
模型池按 case 分配，单次同时选择四个 case 不代表四场景均覆盖四模型。完整矩阵应逐模型运行：

```bash
for model in deepseek-v4.1-flash-1017 glm-5.2-fast-preview glm-5.3-prime deepseek-v4.1-flash; do
  uv run --no-sync python scripts/ci/run_e2e.py \
    --case knowledge-wiki-normal-a2a --case knowledge-wiki-p19-a2a \
    --case knowledge-wiki-boundaries-a2a \
    --case knowledge-wiki-handoff-a2a --case knowledge-wiki-step2-a2a \
    --text-model "$model" --credential-source-dir /path/to/test-config \
    --run-dir "/tmp/wiki-e2e-$model" --jobs 2 --retries 0
done
```

原始事件、会话与 answers.json 留在私有运行目录；公开报告只导出允许的检查项与计数。不得把账户资源清单、凭据或完整工具结果复制到知识库。

Wiki 自动搜索实际 UI 验收复用本机 CLI／Web 驱动，不需要云凭据：

```bash
uv run --no-sync python scripts/ci/run_wiki_auto_search_ui.py --surface cli --run-dir /tmp/wiki-ui-cli
uv run --no-sync python scripts/ci/run_wiki_auto_search_ui.py --surface web --run-dir /tmp/wiki-ui-web
```

Web 验收使用现有 Chrome／Playwright DOM 驱动；它与 `--skip-browser` API 契约分开报告。四模型自动搜索矩阵应逐模型选择 `wiki-auto-normal-a2a`、`wiki-auto-pipeline-a2a`、`wiki-auto-p19-a2a`、`wiki-auto-handoff-a2a`，沿用测试配置和只读云凭据（或既有 credential helper），`--jobs 1 --retries 0`。`run_knowledge_wiki_a2a.py --scenario sizing --repeat 5` 另用于历史经济型／突发型原输入复测，不改变既有 normal case 的输入。

Wiki 真实 runner 按实际节点验收：购买首轮可以进入候选选择或 ask_user_question 澄清；P19 保留原四轮语义，B70 按支持的 `B70 intel` 分写输入，规格在实际发布方案时核验，候选保留只在已有候选时检查。handoff 的明确取消若未交接，仍失败并停止后续 normal 用例，未执行部分记 not_exercised，不算通过。auto-normal 前两轮保留无 Skill 要求，第三轮云询价可加载 Skill；sizing 接受相关 ECS Wiki 正文，指定 sizing.md 是否读取另记观察项，CPU 积分解释仍需人工复核。

自动召回使用带关联性系数的关键词，完整厂商泛词在检索前过滤；大小写及中英文边界空格变体共享一次计分。全局最多 10 行匹配原文置于既有 XML 块内，按文件显示 `knowledge://` 路径、行号、高亮和截断标记，其余只列行号；不命中不注入。仍受 1200 token／6144 字节预算控制，不注入整页。CLI／Web 的关键词列表保持字符串格式。恢复只复用已完成快照，不因文档或提词版本变化重查、不回写历史；未完成查询可丢弃。新输入仍采用首轮串行、后续异步及迟到隔离规则。

共享 Wiki 使用 `knowledge://` 逻辑路径，可直接传给 `read_file`、`grep`、`glob`；普通物理路径保持兼容。逻辑路径只读，并受知识根目录和现有权限约束。安装位置变化不改变逻辑地址，旧快照继续使用相对文件路径恢复。

## Case-local regression registration

Keep each regression runner, checks and fixtures in `scripts/ci/cases/<scenario>/`.
Register it with a `case.json` containing `name`, `timeout` (seconds), and
`live_runner` (`knowledge_wiki_normal` for LLM-only checks, `pipeline_step` for
read-only pipeline checks). The shared runner loads these into `live`,
`live-readonly`, `all`, and `--case`; standalone runners delegate to the same
registration without appending a duplicate. Existing built-in cases are unchanged.

Put offline validator tests in `tests/scripts/cases/<scenario>/test_*.py`, with
an `__init__.py` in that scenario's test directory so repeated filenames do not
collide. CI runs them with its normal `pytest tests/` invocation. Verify both
`run_e2e.py --list --suite live-readonly` and the scenario's offline tests before
accepting a repair. Registry loading does not start a model or cloud request.
