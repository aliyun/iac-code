# SchedulerX 任务运行治理：重试、并发、超时与告警

字段约束、默认值与输出依据 [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)；应用侧操作依据[应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)。产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)。并发上限的边界、越界与省略判断见本页「并发上限取值决策（MaxConcurrency）」，失败重试见「失败重试」，可只读所需小节。

## 何时采用

- 任务失败后需要自动重试，或需要控制同一任务的并发实例数。
- 需要判断实例并发上限的合法取值：防实例重叠、放开上限，或核实 `0`/负数/大数值/省略是否合法。
- 需要按症状定位故障（未触发、失败后没有自动重试、创建报错、输出取不到）时，检查顺序见[排查任务故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)。
- 长任务需要超时阈值，并决定超时后仅告警还是终止任务。
- 需要配置失败、无 worker、成功等通知，或调整任务优先级。
- `parallel`/`grid` 类任务需要细化子任务队列、分发、消费、子任务重试，或决定 `PageSize` 保留默认、显式调值还是不写入。
- 在已有栈上调整重试、并发、超时或告警取值时，只修改调用方明确请求的属性并保留其余既有配置；更新范围与保留规则见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。

## 依赖与准备

- 运行控制基于已定义的 `ALIYUN::SchedulerX::Job`、可用 worker 和应用分组；只改模板属性不能保证 worker 已部署或可访问。
- 告警发送依赖任务所属应用分组的通知渠道；任务级 `SendChannel` 的可用取值和格式以[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)为准。
- 高级并行/分片控制依赖所选执行方式，不要在 standalone 等非并行/网格任务上照搬 parallel/grid 调优参数。

## 并发上限取值决策（MaxConcurrency）

- **层级与合法边界（已核对）**：`MaxConcurrency` 是同一任务同时运行的实例数上限，不是 worker 数、单机线程数或子任务数；Integer、可选、允许更新。中文属性表「任务的最大并发数。取值范围：1到200」与 schema `Range` `Min 1`/`Max 200` 一致，合法取值为 `1`–`200` 的整数，端点包含在内（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。官方描述未把它限定于 `parallel`/`grid`。
- **防重叠与放开上限**：要求同一任务最多一个实例运行时取 `1`；需要更高并发只能在 `1`–`200` 内上调，`200` 是资源定义上限而非「不限并发」。官方未给表示不限的哨兵值、开关或突破 `200` 的合法写法；确有更高诉求时查官方资源文档、ROS `GetResourceType` 并与产品侧确认，未证实前不写入模板或结论。
- **越界写法与后果核实**：`0`、负数（含 `-1`）和大于 `200` 的值（如 `1000`）均越界，不能作为表达不限并发的手段；其他调度平台以 `0`/`-1` 表示不限的惯例在此不适用，也不要为表达不限并发把这些值写入资源属性、参数 `Default` 或 `AllowedValues`。模板层拦截越界可把属性外部化为 `Number` 参数并按资源 `Range` 声明 `MinValue: 1`/`MaxValue: 200`（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），只在调用方点名时写入，见下「外部化、点名与更新」。提供的摘录未说明服务端对越界值是拒绝、截断还是按默认处理，也未给错误码；以模板校验/ROS 栈事件、`GetResourceType` 的 `Range` 与控制台当前任务配置核实，不编造报错或云端结果。
- **省略时的默认与核实路径**：中文属性表只给范围、未给默认；英文 schema 摘要标注 `Defaults to 1`，官方 [CreateJob](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/developer-reference/api-schedulerx2-2019-04-30-createjob) 与 [ListJobs](https://help.aliyun.com/en/schedulerx/schedulerx-serverless/developer-reference/api-schedulerx2-2019-04-30-listjobs) 同样明确默认 `1`；已达上限（如上一实例未结束）时即使到达运行时刻也不触发新实例，不要假定排队、延迟或补触发。因此省略时按已核对默认上限 `1`，不是无并发保护或不限并发。核实实际生效值用控制台当前任务配置、[GetJobInfo](https://www.alibabacloud.com/help/en/schedulerx/schedulerx-serverless/developer-reference/api-schedulerx2-2019-04-30-getjobinfo) 返回的 `Data.JobConfigInfo.MaxConcurrency`（字符串，如 `"1"`，与 Integer 属性按数值比较）或 ListJobs 返回的 `MaxConcurrency`；排查「未触发」时结合上一实例状态，不把调度语义误判为模板错误。
- **外部化、点名与更新**：只有资源属性确实不写入才走服务默认；外部化为无 `Default` 的必填参数后仍须传值，参数用 `Number`，传入值仍须在 `1`–`200`。调用方点名时即使等于 `1` 也显式写入；未点名不主动补默认，参数约束是否写入同样按点名，见[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)。该属性允许更新，只调它属原地更新、`JobId` 与下游引用不变；既有栈未点名取值原样保留，见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。官方未说明更新对正在运行实例的即时影响，不假定会终止、排队或补触发；下一次触发行为结合上一实例状态与任务运行记录核实。
- **核实顺序**：先以资源文档或 ROS `GetResourceType` 核对 `Range` 与默认描述，再回读模板中该属性是否绑定 Job 的正确输入、外部化参数是否为 `Number` 且创建时实际传值；创建/更新后以栈事件确认下发成功，再按上文控制台/GetJobInfo/ListJobs 口径核实生效值，不凭模板缺字段推断。模板校验通过不等于云端并发行为已验证。

## 子任务并行调优与实例并发的选择

- **按目标选层级**：限制同一任务同时跑几个实例用 `MaxConcurrency`；提高一次运行内部子任务吞吐用子任务级 `ConsumerSize`/`DispatcherSize`/`QueueSize`/`PageSize`。调子任务线程或队列不放开实例并发，调实例并发不增加单机消费线程，实例重叠不是线程数不足。
- 官方摘录未给 `ConsumerSize`/`DispatcherSize`/`QueueSize` 的取值范围（约束列为空/「无」），不要套用 `MaxConcurrency` 的 `1`–`200`；需要边界时查官方资源文档或 ROS `GetResourceType`。
- `ConsumerSize`、`DispatcherSize`、`QueueSize` 分别控制子任务的单机消费线程、分发线程与队列容量。官方 ROS 摘要给出 `DispatcherSize` 默认 `5`、`QueueSize` 默认 `10000`；`ConsumerSize` 的 ROS 摘要默认值不完整，CreateJob 给出默认 `5`。只在确有吞吐或队列压力时调整并保留可回滚取值。适用口径有差异：ROS 属性描述列 `parallel`/`grid`，ListJobs 将 `MapTaskXAttrs` 列为适用于 `parallel`/`grid`/`batch`；`grid` 未出现在当前 `ExecuteMode` 枚举中，`batch` 或 `grid` 使用前核对当前 schema，不单凭一侧推断。生效值在 GetJobInfo 响应的 `MapTaskXAttrs`/`XAttrs` 核对。`PageSize`（每次拉取子任务数）的适用条件、默认值含义与省略/调值决策见[设置子任务拉取批量](knowledge://clouds/aliyun/products/schedulerx/job-subtask-pull-batch.md)。

## 失败重试

- `FailEnable`：中文属性表为「任务是否启用失败重试」，英文摘要写失败告警开关；`FailTimes`：中文为「任务的失败次数」，英文为触发告警的连续失败次数。两种口径下 `FailTimes` 都是失败计数，不是重试次数。需要失败重试时按属性表口径显式启用 `FailEnable`，再配套 `MaxAttempt`/`AttemptInterval`；官方未给 `FailEnable` 默认值，未传值不能推断已启用或已禁用，需核实实际配置。不要凭字段存在或单一描述推断重试或告警已生效，实际作用以控制台任务配置核实（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。
- `MaxAttempt`：任务失败后的最大重试次数，默认 `0`；`AttemptInterval`：任务失败重试间隔（秒），默认 `30`。开关启用后仍需显式给出业务可接受的重试次数；开启重试前先确认任务幂等，避免重复消费外部数据或重复调用付费接口。只调次数或间隔仍不重试时的逐项检查见[排查任务故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)。
- `TaskMaxAttempt`、`TaskAttemptInterval`：子任务层面的重试次数与间隔，默认均为 `0`；官方描述面向 `parallel`/`grid` 任务。任务级与子任务级重试不是同一层级，不要互相替代。

## 超时

- `Timeout`：超时阈值（秒），默认 `7200`。
- `TimeoutEnable`：是否启用超时告警；`TimeoutKillEnable`：超时后是否终止任务。仅需要告警而不希望中断时不要把 `TimeoutKillEnable` 设为 `true`；长任务要区分「允许长时间运行」与「异常卡死需要终止」。
- 设置超时前先确认任务类型与执行方式；官方摘要未给出所有模式的适用差异，完整语义以资源文档为准。

## 告警与通知

- 失败告警与失败重试不要混用：`FailEnable`/`FailTimes` 的中英文口径差异、重试判断与核实方式见上文「失败重试」。配置失败通知时仍需核对应用分组通知渠道与任务级 `SendChannel`，不能凭字段存在推断告警已生效。
- `MissWorkerEnable`：无可用 worker 时是否告警；`SuccessNoticeEnable`：是否启用成功通知。告警配置应与业务重要性匹配，不能替代 worker 健康和应用分组检查。
- `SendChannel`：告警发送渠道，`default` 表示应用分组默认渠道；其他渠道取值在本文依据中被截断，不要把局部示例当完整枚举，取值前查[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)。
- 应用侧的通知渠道与联系人在应用管理中配置，支持短信、邮件、Webhook 和电话；Job 级渠道取值仍以 Job 资源文档为准。告警启用与通知渠道是两个独立决策，启用告警后仍需确认渠道有效。
- `ContactInfo` 已被官方标记废弃，新配置不要主动使用；需要联系人或通知配置时以当前官方产品文档为准。
- `Priority`：任务优先级，官方允许值为 `1`、`5`、`10`、`15`，对应低、中、高、非常高。优先级只用于资源争用时表达业务重要性，不要用于修正调度错误。

## 官方资料

- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)
- [CreateJob API](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/developer-reference/api-schedulerx2-2019-04-30-createjob)
- [GetJobInfo API（响应元素与默认值）](https://www.alibabacloud.com/help/en/schedulerx/schedulerx-serverless/developer-reference/api-schedulerx2-2019-04-30-getjobinfo)
- [ListJobs API](https://help.aliyun.com/en/schedulerx/schedulerx-serverless/developer-reference/api-schedulerx2-2019-04-30-listjobs)
- [Job 资源文档（英文，属性描述与默认值）](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-schedulerx-job)
- [ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
