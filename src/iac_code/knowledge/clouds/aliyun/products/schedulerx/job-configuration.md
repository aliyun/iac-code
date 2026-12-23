# 创建 SchedulerX 任务与调度配置

字段约束、条件必填与输出依据 [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)；被截断的官方描述只作为线索，不当作完整枚举。产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)。本页是新建或调整 Job 的首选专题，覆盖必填项、属性类型、条件配套与输出；读取顺序与停止条件见该入口。

## 何时采用

- 已有命名空间和应用分组，需要创建或调整一个 SchedulerX 任务。
- 需要确定任务类型、执行方式和触发时间，并判断哪些条件必填属性必须同时写入。
- 需要区分「任务实例」与「子任务」的配置层次，避免把运行治理字段写到错误层级。
- 需要在已有 ROS 栈中迁移或改造任务：改挂应用分组或命名空间、更换任务类型，或仅调整执行方式与调度时间；该场景按[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)处理。
- 创建或更新报错、栈成功但任务未创建、属性误绑、输出取不到等症状驱动的检查顺序见[排查任务故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)。

## 依赖与准备

- `ALIYUN::SchedulerX::Job` 必填属性已按官方定义核对：`ExecuteMode`、`GroupId`、`JobType`、`Name`、`Namespace` 均为 String，`TimeType` 为 integer；输出属性为 `JobId`。
- 命名空间与应用分组先于任务确定；仅在需要选择、创建、复用或核对归属资源时，读[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。
- 任务载体（Java 类、脚本、HTTP 服务等）应已由目标应用分组中的 worker 提供；模板结构合法不证明这些业务对象已存在。
- 字段全集、条件必填和当前枚举以[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)为准。本库已标注「官方完整枚举」「已核对」的类型、必填项、枚举与条件配套直接采用，无需在线复核同一结论；仅未覆盖、截断或冲突且影响本次结论的字段查官方资源文档或 ROS `GetResourceType`。官方来源不可达时，使用已核对结论并附官方链接，如实说明来源不可达，不凭记忆补全未覆盖字段。

## 任务形态选择

- `JobType` 决定任务运行形态；官方完整枚举、`go`/`golang` 区分与来源任务同名映射见[开源框架任务接入与 JobType 选择](knowledge://clouds/aliyun/products/schedulerx/job-framework-selection.md)。选择前用[产品文档](https://help.aliyun.com/zh/schedulerx/)核对每个取值的准确语义，不要只按名称猜测。
- `ExecuteMode` 决定实例分发方式，官方完整取值枚举为 `standalone`、`broadcast`、`parallel`、`batch`、`sharding`；单机执行、广播、子任务分发或分片处理对应不同取值，各取值的准确语义以官方资源文档为准（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。`parallel`/`grid` 类任务的子任务分发、队列与子任务重试属于运行治理，见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)。`PageSize` 的适用条件与省略/调值决策见[设置子任务拉取批量](knowledge://clouds/aliyun/products/schedulerx/job-subtask-pull-batch.md)。
- `TimeType` 是 integer，不是字符串。官方完整取值枚举及语义：`1` cron、`3` fixed_rate、`4` second_delay、`5` one_time、`100` api、`-1` none（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。
- `TimeExpression` 为字符串，取值随 `TimeType` 变化。常见配套关系：cron 使用标准 cron 表达式，fixed_rate 使用秒数，second_delay 使用 1–60 秒，one_time 使用 `yyyy-MM-dd HH:mm:ss` 或毫秒 Unix 时间戳，api 无需填写；完整定义以官方资源文档为准。
- `Calendar` 可为 cron 任务指定自定义日历，取值是日历名称（String），不是启用开关；不要把无关的业务开关参数绑定到它，开关取值会被当作日历名称。`DataOffset` 是 cron 任务的时间偏移（秒）；`Timezone` 用于任务时区。只在需要改变时间语义时显式设置。
- `Parameters` 用于传入业务参数，不要用它承载凭据；安全传递敏感值前先核对当前 ROS 与产品支持的安全机制。

## 条件配套

- `JobType=java` 时 `ClassName` 必填，值为任务接口的全限定类名。
- `Content`：`python`、`shell`、`k8s` 任务为脚本内容；`go` 任务的内容是包含 `jobName` 的 JSON 字符串，名称应与已注册任务一致。其他任务类型的完整内容格式以官方资源文档为准。
- `XAttrs`：官方描述称 `k8s` 任务必填；常见示例为 job 任务 `{"resource":"job"}`、shell 任务 `{"image":"busybox","resource":"shell"}`，这不是完整枚举，使用前核对官方完整定义。
- `NamespaceSource` 只在特定第三方集成场景需要，未确认场景时不要主动填写。

## 配置迁移与既有资源保护

本页只覆盖新建任务时的配置判断。已有 ROS 栈中任务的原地更新与迁移决策、允许更新字段与必须保留的既有配置的区分、最小差异保留规则及 `JobId` 下游引用影响，见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)；更新请求不要按本页的创建规则补齐或重写既有配置。

## 易错边界

- 分清取值限制的来源：`AllowedValues` 只写入调用方明确列出的取值限制；`ExecuteMode`、`JobType`、`TimeType`、`Priority` 的官方枚举和 `MaxConcurrency` 1–200 等范围是资源层属性约束，用于选值与类型核对，不构成参数白名单。调用方未点名时不给参数写 `AllowedValues`，也不补 `MinValue`/`MaxValue`；点名时逐项原样写入。
- 按[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)为参数设置已核实的 `AssociationProperty`、`Label` 和分组。涉及参数联动时核对 `AssociationPropertyMetadata`，敏感参数设置 `NoEcho: true`。调用方明确限定字段时，同时检查顶层 `Metadata` 和参数内的声明。参数语法见[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，不要为套用元数据改变资源属性类型。
- `TimeType` 必须写 integer；cron 是 `1`，不是字符串 `"cron"`。经参数传入时参数 `Type` 用 `Number`。
- `ALIYUN::SchedulerX::Job` 的创建输出仅 `JobId`；栈内同时声明 Namespace/AppGroup 或需核对归属时，跨资源输出与同栈依赖选择见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。不要把 Namespace/AppGroup 的输入或输出误绑到 Job 的相近属性。
- Job 的资源键与引用目标须同源：调用方已给业务名或资源键时按其约束核对，不把产品类型短名 `Job`、属性名或输出名误当资源键；`Fn::GetAtt` 第一项、`Condition` 挂载的资源键与输出引用指向同一 Job 资源。参数命名按调用方给定约束，未给定时不套用其他资源的输入前缀（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）。
- 输出取 Job 已核实的 `JobId`（`Fn::GetAtt`），不能用输入参数、资源自身 `Ref` 或其他资源输出代替；仅在需要条件输出时设置输出条件，输出说明按交付要求填写（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。
- 用户未要求时不要主动补齐可选字段或默认值；用户明确指定的任务形态、版本或规格必须显式写入，即使等于服务默认值。
- 参数类型按属性在资源定义中的类型匹配，不按取值外观判断。以下常见 Job 属性已按官方属性表核对，文档不可达时据此对照，不凭记忆猜测：String：`ClassName`、`Content`、`Description`、`Parameters`、`TimeExpression`、`Calendar`、`Timezone`、`SendChannel`、`NamespaceSource`（`Calendar` 不是布尔；`Parameters` 即使承载 JSON 文本仍是 String）；Boolean：`FailEnable`、`MissWorkerEnable`、`SuccessNoticeEnable`、`TimeoutEnable`、`TimeoutKillEnable`，经参数绑定时用 `Boolean`；integer：`TimeType`、`AttemptInterval`、`ConsumerSize`、`DataOffset`、`DispatcherSize`、`FailTimes`、`MaxAttempt`、`MaxConcurrency`、`PageSize`、`Priority`、`QueueSize`、`TaskAttemptInterval`、`TaskMaxAttempt`、`Timeout`，经参数绑定时用 `Number`；map/List：`XAttrs` 是 map（对象）、`ContactInfo` 是 List（长度最大 10），经参数绑定时用 `Json`，不要因内容形似文本而写成 `String`。「对象及列表用 Json」只适用于定义本身为 map/List 的属性；反向也不要因 String 内容形似 JSON 文本而写成 `Json`，不要为套用 `NoEcho` 等元数据规则改动参数类型——类型只由资源定义决定（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。
- 属性类型与取值枚举是两个维度：`SendChannel` 在中文属性表与英文摘要中都是 String（单值字符串，不是列表），渠道取值描述被截断只影响可选取值，不影响类型结论；`Content`、`XAttrs`、`ConsumerSize` 等描述或默认值被截断时同理。本页已按官方属性表核对的类型可直接采用，只在需要未覆盖取值或两侧描述冲突时查询（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。
- 资源层枚举（`ExecuteMode`、`JobType`、`TimeType`、`Priority`）与范围约束（如 `MaxConcurrency` 1–200）以官方资源定义为准；描述中出现但枚举未列的取值（如 `k8s`、`grid`）不要加入枚举。枚举与描述差异（`ExecuteMode` 未列 `grid` 而子任务高级字段提及 parallel/grid、`JobType` 与 `Content`/`XAttrs` 的 `k8s` 字样）见[开源框架任务接入与 JobType 选择](knowledge://clouds/aliyun/products/schedulerx/job-framework-selection.md)；涉及这类差异先查官方资源文档或 `GetResourceType`，不要单凭一侧推断。
- 资源属性必填性与参数必填性分层：Job 属性表中只有「依赖与准备」列出的 6 个属性必填，其余可选；可选属性外部化后是否必传由调用方决定。调用方要求「必填参数/必传/无默认值」时，全部外部化输入（含可选属性与 `Json` 参数）逐项不写 `Default`，不补写未点名的 `Required`，复核时逐项检查无 `Default`；`Required` 只影响前端、不改变参数验证的通用语义见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)的「参数与输出」。不要为可选属性编造默认值或空值，空字符串、空列表、空对象会作为实际取值下发并改变任务行为（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

## 官方资料

- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
- [ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- [资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)
