# SchedulerX 任务运行治理：重试、并发、超时与告警

字段约束、默认值与输出依据 [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)；应用侧操作依据[应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)。产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)。

## 何时采用

- 任务失败后需要自动重试，或需要控制同一任务的并发实例数。
- 需要按症状定位故障（未触发、失败后没有自动重试、创建报错、输出取不到）时，检查顺序见[排查任务故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)。
- 长任务需要超时阈值，并决定超时后仅告警还是终止任务。
- 需要配置失败、无 worker、成功等通知，或调整任务优先级。
- `parallel`/`grid` 类任务需要细化子任务队列、分发、消费、子任务重试，或决定 `PageSize` 保留默认、显式调值还是不写入。
- 在已有栈上调整重试、并发、超时或告警取值时，只修改调用方明确请求的属性并保留其余既有配置；更新范围与保留规则见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。

## 依赖与准备

- 运行控制基于已定义的 `ALIYUN::SchedulerX::Job`、可用 worker 和应用分组；只改模板属性不能保证 worker 已部署或可访问。
- 告警发送依赖任务所属应用分组的通知渠道；任务级 `SendChannel` 的可用取值和格式以[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)为准。
- 高级并行/分片控制依赖所选执行方式；不要在 standalone 等非并行/网格任务上照搬 parallel/grid 的调优参数。

## 重试与并发

- `FailEnable`：中文属性表为「任务是否启用失败重试」，英文摘要写失败告警开关；`FailTimes`：中文为「任务的失败次数」，英文为触发告警的连续失败次数。两种口径下 `FailTimes` 都是失败计数，不是重试次数。需要失败重试时按属性表口径显式启用 `FailEnable`，再配套 `MaxAttempt`/`AttemptInterval`；官方未给 `FailEnable` 默认值，未传值不能推断已启用或已禁用，需核实实际配置。不要凭字段存在或单一描述推断重试或告警已生效，实际作用以控制台任务配置核实（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。
- `MaxAttempt`：任务失败后的最大重试次数，默认 `0`；`AttemptInterval`：任务失败重试间隔（秒），默认 `30`。开关启用后仍需显式给出业务可接受的重试次数；开启重试前先确认任务幂等，避免重复消费外部数据或重复调用付费接口。只调次数或间隔仍不重试时的逐项检查见[排查任务故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)。
- `TaskMaxAttempt`、`TaskAttemptInterval`：子任务层面的重试次数与间隔，默认均为 `0`；官方描述面向 `parallel`/`grid` 任务。任务级与子任务级重试不是同一层级，不要互相替代。
- `MaxConcurrency`：最大并发实例数，默认 `1`，范围 `1`–`200`。它是实例并发，不是 worker 数、线程数或子任务数；已有实例仍在运行时的触发/跳过行为以官方完整定义为准，排查「未触发」时结合上一实例状态与该上限核对，不把调度语义误判为模板错误。
- `ConsumerSize`、`DispatcherSize`、`QueueSize` 分别控制子任务的单机消费线程、分发线程与队列容量，官方摘要给出 `DispatcherSize` 默认 `5`、`QueueSize` 默认 `10000`，`ConsumerSize` 默认值摘录不完整，使用前核对资源文档。只在确有吞吐或队列压力时调整并保留可回滚取值；这些字段面向 `parallel`/`grid`，`grid` 未出现在当前 `ExecuteMode` 枚举中，使用前核对 schema。`PageSize`（每次拉取子任务数）的适用条件、默认值含义与省略/调值决策见[设置子任务拉取批量](knowledge://clouds/aliyun/products/schedulerx/job-subtask-pull-batch.md)。

## 超时

- `Timeout`：超时阈值（秒），默认 `7200`。
- `TimeoutEnable`：是否启用超时告警；`TimeoutKillEnable`：超时后是否终止任务。仅需要告警而不希望中断时不要把 `TimeoutKillEnable` 设为 `true`；长任务要区分「允许长时间运行」与「异常卡死需要终止」。
- 设置超时前先确认任务类型与执行方式；官方摘要未给出所有模式的适用差异，完整语义以资源文档为准。

## 告警与通知

- 失败告警与失败重试不要混用：`FailEnable`/`FailTimes` 的中英文口径差异、重试判断与核实方式见上文「重试与并发」。配置失败通知时仍需核对应用分组通知渠道与任务级 `SendChannel`，不能凭字段存在推断告警已生效。
- `MissWorkerEnable`：无可用 worker 时是否告警；`SuccessNoticeEnable`：是否启用成功通知。告警配置应与业务重要性匹配，不能替代 worker 健康和应用分组检查。
- `SendChannel`：告警发送渠道，`default` 表示应用分组默认渠道；其他渠道取值在本文依据中被截断，不要把局部示例当完整枚举，取值前查[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)。
- 应用侧的通知渠道与联系人在应用管理中配置，支持短信、邮件、Webhook 和电话；Job 级渠道取值仍以 Job 资源文档为准。告警启用与通知渠道是两个独立决策，启用告警后仍需确认渠道有效。
- `ContactInfo` 已被官方标记废弃，新配置不要主动使用；需要联系人或通知配置时以当前官方产品文档为准。
- `Priority`：任务优先级，官方允许值为 `1`、`5`、`10`、`15`，对应低、中、高、非常高。优先级只用于资源争用时表达业务重要性，不要用于修正调度错误。

## 官方资料

- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)
- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
