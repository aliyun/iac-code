# 部署 Helm 应用与排查配置变更

返回[容器服务 Kubernetes 版（ACK / CS）主参考](knowledge://clouds/aliyun/products/cs/cs.md)。本页说明 `ALIYUN::CS::ApplicationDeployment` 的采用条件、依赖、配置变更决策与常见故障排查；完整属性定义按[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-applicationdeployment)核对。

## 何时采用与能力分工

- 需要经 ROS 栈按 Helm Chart 地址向目标 ACK 集群部署应用时使用本类型。它是创建型部署资源，执行应用部署，不是集群、节点池或只读查询资源，也不是只保存编排对象。
- `Type` 官方取值仅 `helm`（AllowedValues 只有这一个取值），本类型不是任意 Kubernetes YAML 的部署入口，不要填 `yaml` 等取值，也不要推断其他部署类型。需要把 YAML 编排内容保存为 ACK 模板对象时用 `ALIYUN::ACK::Template`（见[管理 ACK 应用编排模板](knowledge://clouds/aliyun/products/cs/ack-orchestration-template.md)）：该类型只保存编排对象、不部署应用；需要部署裸 YAML 工作负载时另行选择支持该形态的部署方式。保存编排内容与真正部署应用是两个决策，不能互相替代。

## 依赖与属性绑定判断

- `ClusterId` 的来源二选一：同栈新建集群时直接引用集群资源或其 `ClusterId` 返回值，即形成隐式依赖；部署到既有集群时经参数传入集群 ID，不重复声明集群资源，不对模板外资源写 `DependsOn`，也不要为“再确认一次”添加集群查询数据源。
- 必填属性共五个：`ClusterId`、`ChartUrl`、`Namespace`、`Name`、`Type`（取值 `helm`）；可选属性仅 `Values`（Map）。`ChartUrl` 是 Chart 请求地址，由调用方提供，官方要求为有效 URL 且部署时 Chart 包可获取，不要替调用方编造 Chart 地址；官方 schema 对 `Name` 与 `Namespace` 标注 3~64 个字符的长度约束；目标 `Namespace` 须在目标集群中可用，部署前先确认。`Type` 虽然只有 `helm` 一个取值，仍是必填属性，必须显式绑定，取值唯一不豁免必填；经参数传入还是写固定值服从调用方的明确要求——调用方要求外部输入逐项经无默认值的必填参数传入时，五个必填属性（含 `Type`）都要逐项绑定，取值限制用参数的 `AllowedValues`（仅 `helm`）表达，不要因取值唯一而省略该输入或擅自改为硬编码。
- 属性的官方类型决定对应参数的类型：五个必填属性官方类型均为 String，经参数传入时对应参数声明为 `String`，`ChartUrl` 虽是地址也不要猜成 `Json` 或列表；只有 Map 的 `Values` 对应 `Json`。补齐未解析的参数类型时按目标属性的官方类型逐项对应，不要沿用相邻参数或另一资源属性的类型。
- `Values` 承载 Helm 自定义值，官方说明部署时转换为 YAML 文本。直接传 Map；经参数传入时参数类型声明为 `Json`，不要声明为 `String` 再自行拼 YAML 文本，也不要把已序列化的 YAML 字符串当作该 Map 传入。仅在业务明确需要自定义值时写入；调用方未提供自定义值时省略该属性，五个必填属性即可发起部署，不要替调用方虚构该输入，也不要把可选属性变成必填外部输入。
- 调用方明确限定只使用其指定字段时，参数定义保持最小字段集（`Type`、不设 `Default`、按指定取值限制写 `AllowedValues`），不要自行追加 `Description`、`Label`、`Required` 等展示类元数据。ROS 参数的必填语义由不设 `Default` 表达——未定义默认值且创建栈时未传值即报错；`Required` 仅是控制台表单的前端展示提示，不参与参数验证，写 `Required: true` 不能使参数变为必填（见 [ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 自定义值可能含敏感配置：经参数传入并按需控制回显，注意控制模板与输出的共享范围，不硬编码。
- 逐个属性核对引用目标与业务含义一致：`ChartUrl`、`ClusterId` 等业务属性只绑定对应的业务参数或引用，确认没有误用另一资源或另一用途的输入；不要把“是否执行部署”这类控制开关误绑进业务属性，控制类开关应通过 ROS `Conditions` 控制资源与输出的启用，而不是写入属性值；用条件控制是否部署时，部署资源与引用其 `TaskId` 的输出绑定同一个启用条件，优先复用模板中已声明的条件，资源挂在取反或不一致的条件上会出现开关已打开却不创建资源、输出引用未创建资源的矛盾。
- 按主参考的明确绑定规则，调用方给出的资源逻辑 ID、参数名与输出引用表达式不得因资源类型名而擅改；本资源下游输出只有 `Fn::GetAtt TaskId` 一种取法，调整命名时逐项同步核对由逻辑 ID 派生的参数名、`Fn::GetAtt` 目标与输出名，避免资源已改名而参数和输出仍指向旧声明。

## 配置变更决策：全部属性不允许更新

官方属性表将 `ClusterId`、`ChartUrl`、`Namespace`、`Name`、`Type`、`Values` 六个属性全部标注为不允许更新。这是本类型最重要的选型约束：

- 调整 Chart 地址（换 Chart 或版本）或自定义 values 不能按“原地更新”设计。变更前先按不可更新约束核对栈更新对该资源的处理方式与 ROS 更新规则，确认修改会触发什么行为，并评估对集群中既有应用的影响（如重新部署带来的中断与应用状态变化），再决定变更方式与窗口；不要假设修改 `Values` 会原地平滑升级应用，也不要假设 ROS 会执行 Helm 式的滚动升级。
- 不可更新属性上的修改不保证在已部署应用上生效，也不能默认栈会平滑替换；把可能的删除重建、更新失败与运行中工作负载的连续性纳入方案评估，而不是假设改参数即可完成升级。
- 改写 `Name` 或 `Namespace` 来迁移应用不是对同一资源的更新，等于指向另一个应用对象，不能借此“绕过”更新限制。
- 需要频繁迭代 Chart 版本或自定义值的场景，在选型阶段就要把不可更新约束计入，先按官方 schema 与真实栈更新行为确认本资源能否承载该流程；不要把本类型当成可持续原地调参的 Helm 发布管理器，也不要套用其他支持原地升级的发布资源的经验。
- 官方摘录只标注“不允许更新”，未描述具体更新或替换行为；实际行为以 ROS 对该 schema 的执行为准，不在模板阶段预设结论。

## 返回值与部署结果判定

- `Fn::GetAtt` 仅返回 `TaskId`（应用部署的任务 ID），本类型没有其他返回属性。不要臆造返回属性，也不要套用集群、节点池或数据源的返回列表；`TaskId` 只能取自资源实际返回值，不能用输入参数替代。取回方式只有 `Fn::GetAtt`，用 `Ref` 引用资源自身不是 `TaskId` 的替代写法；`Fn::GetAtt` 的目标必须是模板中实际声明的该资源逻辑 ID，资源改名后输出未同步是输出引用错误的常见根因。出现类型或输出错误时，按目标类型逐一核对创建资源与只读查询各自支持的返回属性。
- `TaskId` 只是任务标识，不代表部署成功，更不代表应用运行健康。不要把取得 `TaskId` 或栈事件成功当作部署完成的验收条件；部署后需结合任务执行情况与真实集群环境（应用发布状态、工作负载运行状况）确认结果，可经[kubeconfig 获取路径](knowledge://clouds/aliyun/products/cs/cluster-access-and-authorization.md)连接集群核实。
- 集群资源（如 `ALIYUN::CS::ManagedKubernetesCluster`）返回的 `TaskId` 是集群创建任务标识，与本资源的应用部署任务标识语义不同，不能互相解释。

## 常见故障排查

- 部署失败或参数报错：逐项核对输入——`Type` 是否为 `helm`、`ClusterId` 是否指向预期的可用集群（不要误用其他资源的 ID 或输出）、`Namespace` 在目标集群是否可用、`Name`/`Namespace` 是否满足长度约束、`ChartUrl` 是否为有效且可访问的 Chart 包地址、`Values` 是否为对象且与 Chart 的取值结构匹配；再按 `TaskId` 到真实环境查部署任务的执行结果与报错。
- 同名应用冲突：官方 schema 与文档摘录未列出“忽略同名”或“跳过已存在”类开关，这不等于完整 schema 没有此类能力。遇冲突先按官方资源定义核对是否存在对应参数，不要套用其他 Helm 应用资源或组件安装类资源的忽略参数经验，也不据摘录断言产品缺少该能力；核对期间评估重复部署对既有同名应用的影响，确认无此开关后从应用名称、命名空间与既有 release 的归属排查，而不是虚构属性重试。
- 栈更新失败或行为不符预期：回到上文不可更新约束，核对变更是否被误设计成原地更新、栈更新计划对该资源的处理方式，而不是反复微调属性值重试。
- 输出引用报错或取不到任务 ID：按上文返回值规则核对 `Fn::GetAtt` 目标逻辑 ID 与属性名，常见根因是资源改名后输出未同步、或误用 `Ref` 资源自身/输入参数替代。
- 开关打开却没有部署任务，或输出报条件/引用错误：核对部署资源与其输出的 `Condition` 是否指向同一个启用条件，以及控制开关是否被误绑进 `ChartUrl` 等业务属性；条件不一致时资源不会创建，输出取 `TaskId` 也就无从谈起。
- 误判部署已成功：区分“任务已提交”（有 `TaskId`）与“应用已就绪”，到真实环境确认运行状态。

## 官方来源

- `ALIYUN::CS::ApplicationDeployment` 资源文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-applicationdeployment
- ROS 模板 Parameters 参数语法（`Default` 必填语义与 `Required` 仅前端展示）：https://help.aliyun.com/zh/ros/user-guide/overview-10
- `ROS/GetResourceType` 资源元数据：https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype
- ACK 产品入口：https://help.aliyun.com/zh/ack/
