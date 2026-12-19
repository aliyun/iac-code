# 设置 SchedulerX 子任务拉取批量（PageSize）

为并行/网格类任务决定每次拉取多少子任务时，先确认 `PageSize` 的适用执行方式与默认值含义，再决定省略、保留默认还是显式调值。字段依据 [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)；产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)，子任务消费、分发、队列等配套字段见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)。本页只覆盖 `PageSize` 的适用条件与取值决策；配套字段默认值、既有栈保留规则分别在治理与迁移专题，仅在同时涉及这些决策时读取。

## 何时采用

- 任务会把一批业务数据拆成多个子任务分发到 worker，需要决定每次拉取的子任务数量。
- 调用方询问「不写 `PageSize` 是不是就没有批量限制」，或把 `PageSize` 当作所有执行方式通用的参数。
- 需要在已有栈上调整每次拉取批量，并判断该改动是否触发资源替换。

## 适用条件与默认值

- 已核对：官方属性表将 `PageSize` 定义为 Integer、可选、允许更新，描述为「并行网格任务的高级配置。一次拉取子任务的默认数量为100」；英文摘要同口径：[Advanced] For `parallel` and `grid` jobs, this specifies the number of subtasks retrieved per pull. Defaults to 100（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。
- 按该定义，`PageSize` 面向 `parallel`/`grid`（并行/网格）子任务分发，不是所有 `ExecuteMode` 通用的参数。`grid` 是官方描述中的任务形态，未出现在当前 `ExecuteMode` 枚举中；涉及网格形态时先核对官方资源文档或 ROS `GetResourceType` 的实际映射，不要自行把 `grid` 填入 `ExecuteMode`，也不要凭「高级参数」字样外推到其他执行方式。枚举中的 `batch`、`sharding` 等取值未被 `PageSize` 描述点名，不要按名称相近（如分片同样拆分工作）推断适用，确认前不写入。完整枚举与任务形态选择见[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)。
- 默认值含义：适用任务省略 `PageSize` 时，服务按默认每次拉取 100 个子任务处理，不是「无限制」、不是 0、也不是「没有批量」或子任务总数上限。该默认值来自官方资源文档的 `PageSize` 描述，不是模板或 ROS 参数的默认值；若调用方显式把 `PageSize` 外部化为无 `Default` 的参数，创建栈仍须传值，不能靠不传值保留服务默认：资源属性绑定该参数引用，模板不写 `Default=100`，也不在资源属性里硬编码 `100` 代替引用；参数口径见[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)。

## 省略、保留默认与显式调值的决策

- **省略 / 保留默认**：任务确属并行/网格形态，且没有明确的业务批量要求或可核实的拉取/消费不匹配证据时，保留服务默认（不写该属性）。不要为了「显式化」而主动补 `PageSize`，也不要在 ROS 参数上编造 `Default=100`。已有栈更新时，未被点名的既有 `PageSize` 原样保留，允许更新不等于应当修改，见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。
- **省略时的核实结论**：调用方未指定 `PageSize` 时，可核实结论是「适用任务按服务默认每次拉取 100 个子任务」，不能推断为无限制或通用参数。需要确认实际生效值时，先以 ROS 栈事件确认创建/更新成功，再对照控制台当前任务配置与官方资源定义核实，不凭字段缺失推断云端行为。
- **显式调值**：仅在确认任务为并行/网格形态、且确有改变每次拉取批量的业务或运行依据时写入；调值前按下节确认任务形态与配套容量，保留可回滚取值。不承诺调大或调小带来的吞吐提升或云端效果。
- **点名即写入（即使等于默认）**：调用方明确要求写入 `PageSize` 时，即使给定取值等于服务默认 `100` 也按原值显式写入资源属性，不以「等于默认」为由省略，也不把该值改写成参数 `Default`；取值以调用方给定为准，不自行编造、圆整或替换。
- **不应写入**：已确认不是并行/网格形态（如 `standalone`）时不要照搬该高级参数；调用方未要求且无调优依据时不主动补齐。任务形态未确认时先核实，不自行补写。调用方明确点名写入或外部化 `PageSize` 时，按调用方约束落实类型与绑定（Integer 对应参数 `Number`）；这不等于确认它适用于所有 `ExecuteMode`，也不把服务默认写成参数 `Default=100`。调用方点名与形态不适用同时出现时，按调用方约束保留该属性及其绑定，并向调用方说明适用条件与待确认项；澄清冲突指说明风险并请调用方确认，不是擅自删字段、改 `ExecuteMode` 或静默改写取值。

## 调值前需确认的任务形态

- 确认 `ExecuteMode` 与 `JobType` 组合后任务确实产生并行/网格子任务分发，而不是单机或广播执行；网格映射按上文核对，不要单凭描述字样选值。执行方式只声明调度侧分发方式，不证明 worker 侧业务实现已按子任务模型处理；子任务来源与粒度需与任务负责人确认。
- 确认子任务粒度、worker 数量与单机消费能力、队列容量上限，并与 `ConsumerSize`（消费线程）、`DispatcherSize`（分发线程）、`QueueSize`（队列容量）协同判断；这些配套字段的默认值与语义见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)，避免只调 `PageSize` 而消费或队列不配套。
- 区分创建与更新：`PageSize` 允许更新，仅调整该属性属原地更新，不触发资源替换，`JobId` 与下游引用不变。既有任务把 `ExecuteMode` 改为非并行/网格形态时，`PageSize` 的官方适用条件不再满足，须随本次模式变更一并复核；该既有属性的处置按最小差异与调用方确认规则，不假定其继续生效，也不擅自删除未点名字段。最小差异与既有配置保留见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。

## 易错边界

- 把默认 100 误解为「无限制」或「通用参数」是最常见错误；省略不等于关闭批量，也不等于该参数对所有执行方式生效。
- 不要把 `PageSize` 与任务级并发 `MaxConcurrency`、子任务重试 `TaskMaxAttempt`/`TaskAttemptInterval` 混为同一层级；前者控制每次拉取数量，后者分别控制实例并发与子任务重试，见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)。
- `ConsumerSize` 的 ROS 摘要默认值不完整，CreateJob API 默认值与范围核对见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)；`PageSize` 的官方约束列为空、未给取值范围或上下限。不要补造默认值，也不要把 `MaxConcurrency` 的 `1`–`200` 或 `QueueSize` 的默认 `10000` 当作 `PageSize` 的边界。未覆盖项查官方资源文档或 ROS `GetResourceType`。
- 模板声明或校验通过不等于云端已按该批量运行；实际拉取行为以控制台配置与任务运行记录核实，不承诺未验证的吞吐或云端效果。

## 官方资料

- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
