# SchedulerX 任务配置迁移与既有配置保护

在已有 ROS 栈中调整 `ALIYUN::SchedulerX::Job` 时，先区分「允许更新的字段」与「必须保留的既有配置」，再执行最小差异编辑。属性可更新性依据 [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)属性表的「允许更新」列。产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)；任务形态与条件配套见[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)。

## 何时采用

- 用户请求在已有栈上原地调整任务的个别可更新属性，如调度时间（`TimeType`/`TimeExpression`）或重试次数（`MaxAttempt`）。
- 变更涉及不允许更新的属性，需要判断属迁移而非原地更新，并与调用方确认方案。
- 调用方明确改绑某属性的输入引用、要求改造既有模板草稿，或要求资源与输出按既有条件启用。
- 修改后出现创建报错、资源未创建或输出异常时，按[排查任务故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)定位原因，再决定是否继续最小差异修改。

## 依赖与准备

- 修改对象是调用方模板中已声明的 `ALIYUN::SchedulerX::Job`，以调用方提供的原始模板为唯一基线；缺少基线时先向调用方索取当前模板，不凭记忆重建。
- 任务归属（`Namespace`、`GroupId`）与 worker 可用性不因本次编辑改变，归属依赖与复用选择见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)；同一模板按环境切换命名空间来源时，先读[按环境复用或条件创建命名空间](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)。

## 允许更新不等于应当修改

- **不允许更新**：`GroupId`、`JobType`、`Namespace`、`NamespaceSource`。改挂应用分组或命名空间、更换任务类型、变更命名空间来源都属于迁移，直接修改模板中这些取值并期待原地更新生效是错误做法。
- **允许更新**：`ExecuteMode`、`Name`、`TimeType`、`TimeExpression`，以及重试、并发、超时、告警等多数可选属性（如 `MaxAttempt`、`AttemptInterval`、`MaxConcurrency`、`Timeout`、`FailEnable`）。本文未逐项覆盖的属性以官方属性表当前「允许更新」列为准，证据不全时查官方文档或 ROS `GetResourceType`，不要按「多数属性允许更新」推断个别字段，也不要按属性是否必填或控制台能否编辑来推断可更新性。
- 「允许更新」只说明修改该属性不会触发资源替换，不构成修改授权：允许变更的字段不等于本次要变更的字段，未被本次请求点名的既有属性，无论是否允许更新，都属于必须原样保留的既有配置。
- **直接调用 UpdateJob API 不同于 ROS 栈最小差异更新**：官方 [UpdateJob](https://help.aliyun.com/en/schedulerx/schedulerx-serverless/developer-reference/api-schedulerx2-2019-04-30-updatejob) 提示，更新定时任务时对应参数的原有配置不会自动保留，须先调用 `GetJobInfo` 取得目标既有配置，再按实际需求配置参数。只改 `MaxConcurrency`、重试或告警等字段时，也不要只传被改字段而假定其余配置自动保留；ROS 栈更新仍按本页最小差异规则保护模板既有属性。

## 最小差异编辑规则

最常见的失败是为了改一个属性重写整份模板：即使新模板合法、能通过创建校验，未请求的既有配置也会随之丢失，云端行为跟着改变（如重试、并发限制或告警配置消失）。

- **只改被请求属性**：仅修改本次明确请求的属性的取值或绑定及其必要配套，不重写、不重新生成整份模板，也不按新风格重排既有内容。
- **未请求的既有属性**：属性名、取值与绑定表达式（`Ref`、`Fn::GetAtt`）逐字保留；不删除、不改名、不重排、不合并可选配置，不把直接取值改成参数引用或反向改动，不主动补服务默认值或「补齐」可选字段，默认值只在调用方明确给出时写入。
- **其他资源、参数与输出**：模板中其他资源（如 `ALIYUN::SchedulerX::Namespace`、`ALIYUN::SchedulerX::AppGroup`）、`Parameters` 定义（命名、类型、默认值、元数据）、`Outputs`、`Conditions` 及其他模板段的定义、命名、顺序与取值原样保留，包括看似未被引用的参数与输出；不改名逻辑 ID 或参数，不为「整理结构」顺手清理或调整结构，除非本次请求明确涉及。
- **条件复用与改绑**：调用方要求资源或输出按某个既有条件启用（包括用「某参数取某值时启用」的业务语义描述）时，先核对模板 `Conditions` 中各条件的定义，按定义的语义而非条件名匹配请求的启用条件，选出匹配的既有条件名；即使被点名资源或输出当前绑定的是另一个条件，也只把它们的 `Condition` 改绑为该条件——这属于被请求的变更，不受「其他资源、参数与输出原样保留」规则限制。`Conditions` 定义本身与未被点名资源、输出的条件绑定一律不动，不改写既有条件定义，也不新造等价条件。
- **必要配套仅限请求直接引起的部分**：改 `TimeType` 时同步 `TimeExpression` 与条件必填项（见[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)）；改 `ExecuteMode` 时复核并行/分片类治理字段是否仍适用（见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)）。超出请求范围的连带调整先与调用方确认，不自行扩大变更面。
- **既有属性基线与查询顺序**：以调用方已写入的属性名与绑定为基线，只核对本次变更涉及的属性；本知识库已给出的必填项、条件配套与「允许更新」结论可直接采用并引用官方来源，不为逐一复核既有属性而在线检索字段全集，也不据此增删既有属性。官方来源临时不可达不等于 API 不受支持；对未覆盖的属性保留调用方原值，使用已核对结论并附官方链接，如实说明来源不可达，不凭记忆补全。
- **废弃属性不等于删除**：`ContactInfo` 等被官方标记废弃的属性，「新配置不要主动使用」只约束新建写入；既有模板中已存在的该属性不要据此删除，是否清理由调用方明确决定。
- **调用方明确改绑输入时**：只把被点名属性的引用替换为调用方指定的输入，原参数定义与命名、其余属性的绑定与取值原样保留，被替换下来的旧参数也不要删除；逐属性核对引用目标确属本资源的输入，不要把命名空间或分组资源的输入误绑到任务的相近属性上。

## JobId 与下游引用的影响

- 只改「允许更新」属性的原地更新不触发资源替换，`JobId` 对应的任务及其 `Fn::GetAtt` 引用、栈输出与外部系统引用不受影响，无需调整。
- **涉及不允许更新属性时的决策顺序**：先与调用方确认变更方案和旧任务处置（保留、停用或删除），例如新建任务再下线旧任务，方案未确认前不要动手改写模板；再评估对既有任务及其输出的影响。
- 替换任务资源会产生新的 `JobId`：逐项列出引用 `JobId` 的位置（下游 `Fn::GetAtt` 引用、栈输出与外部系统），说明哪些引用会随替换变化、需要同步调整；旧任务的触发与告警链路也要在方案中明确。
- 不臆测替换后的云端结果（如旧任务是否自动下线、新任务是否立即接管调度）；以 ROS 栈事件与官方文档可核实的行为为准，方案未经调用方确认不执行替换。
- 更换任务类型（如 java 改 shell）按迁移处理，并按新类型重配 `ClassName`、`Content`、`XAttrs` 等条件必填项，而不是期待原地切换。
- 保护既有共享资源：不得为任务迁移擅自重建或改动既有应用分组与命名空间；`Namespace` 与 `GroupId` 是对既有对象的引用，复用与同栈创建的选择及分组改动影响范围见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。命名空间自身作为变更对象时的描述更新与名称/UID 迁移决策见[命名空间配置迁移与既有资源保护](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)；分组自身哪些属性可原地更新、改绑前核对什么见[排查应用分组故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)。

## 官方资料

- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [UpdateJob API](https://help.aliyun.com/en/schedulerx/schedulerx-serverless/developer-reference/api-schedulerx2-2019-04-30-updatejob)
- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
