# SchedulerX 任务运行治理：重试、并发、超时与告警

字段约束、默认值与输出依据 [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)；应用侧操作依据[应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)。产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)。

## 何时采用

- 任务失败后需要自动重试，或需要控制同一任务的并发实例数。
- 长任务需要超时阈值，并决定超时后仅告警还是终止任务。
- 需要配置失败、无 worker、成功等通知，或调整任务优先级。
- `parallel`/`grid` 类任务需要细化子任务队列、分发、消费和子任务重试。
- 在已有栈上调整重试、并发、超时或告警取值时，只修改调用方明确请求的属性并保留其余既有配置；更新范围与保留规则见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。

## 依赖与准备

- 运行控制基于已定义的 `ALIYUN::SchedulerX::Job`、可用 worker 和应用分组；只改模板属性不能保证 worker 已部署或可访问。
- 告警发送依赖任务所属应用分组的通知渠道；任务级 `SendChannel` 的可用取值和格式以[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)为准。
- 高级并行/分片控制依赖所选执行方式；不要在 standalone 任务上照搬 parallel/grid 的调优参数。

## 重试与并发

- `MaxAttempt`：任务失败后的最大重试次数，默认 `0`；`AttemptInterval`：任务失败重试间隔（秒），默认 `30`。开启重试前先确认任务幂等，避免重复消费外部数据或重复调用付费接口。
- `TaskMaxAttempt`、`TaskAttemptInterval`：子任务层面的重试次数与间隔，默认均为 `0`；官方描述面向 `parallel`/`grid` 任务。任务级与子任务级重试不是同一层级，不要互相替代。
- `MaxConcurrency`：最大并发实例数，默认 `1`，范围 `1`–`200`。已有实例仍在运行时不触发新实例，这是调度语义，不是模板错误；它是实例并发，不是 worker 数、线程数或子任务数。
- `ConsumerSize`、`DispatcherSize`、`PageSize`、`QueueSize` 分别控制子任务的单机消费线程、分发线程、每次拉取数与队列容量，官方摘要给出 `DispatcherSize` 默认 `5`、`PageSize` 默认 `100`、`QueueSize` 默认 `10000`，`ConsumerSize` 默认值摘录不完整，使用前核对资源文档。只在确有吞吐或队列压力时调整并保留可回滚取值；这些字段面向 `parallel`/`grid`，`grid` 未出现在当前 `ExecuteMode` 枚举中，使用前核对 schema。

## 超时

- `Timeout`：超时阈值（秒），默认 `7200`。
- `TimeoutEnable`：是否启用超时告警；`TimeoutKillEnable`：超时后是否终止任务。仅需要告警而不希望中断时不要把 `TimeoutKillEnable` 设为 `true`；长任务要区分「允许长时间运行」与「异常卡死需要终止」。
- 设置超时前先确认任务类型与执行方式；官方摘要未给出所有模式的适用差异，完整语义以资源文档为准。

## 告警与通知

- `FailEnable`：是否启用失败告警；`FailTimes`：触发告警的连续失败次数。
- `MissWorkerEnable`：无可用 worker 时是否告警；`SuccessNoticeEnable`：是否启用成功通知。告警配置应与业务重要性匹配，不能替代 worker 健康和应用分组检查。
- `SendChannel`：告警发送渠道，`default` 表示应用分组默认渠道；其他渠道取值在本文依据中被截断，不要把局部示例当完整枚举，取值前查[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)。
- 应用侧的通知渠道与联系人在应用管理中配置，支持短信、邮件、Webhook 和电话；Job 级渠道取值仍以 Job 资源文档为准。告警启用与通知渠道是两个独立决策，启用告警后仍需确认渠道有效。
- `ContactInfo` 已被官方标记废弃，新配置不要主动使用；需要联系人或通知配置时以当前官方产品文档为准。
- `Priority`：任务优先级，官方允许值为 `1`、`5`、`10`、`15`，对应低、中、高、非常高。优先级只用于资源争用时表达业务重要性，不要用于修正调度错误。

## 排查顺序

1. 核对 `Namespace` 与 `GroupId` 是否属于同一命名空间，应用分组是否有可用 worker。客户端机器有健康/繁忙状态，默认不向繁忙机器下发任务；所有机器繁忙会导致任务下发失败，无 worker 优先处理接入和健康问题（[应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)）。
2. 核对 `JobType`、`ExecuteMode`、`TimeType`、`TimeExpression` 及条件必填字段；类型或时间表达式不匹配时先修正配置，再考虑重试。
3. 对「未触发」检查 `MaxConcurrency`、上一实例状态和时间表达式；对「重复执行」检查重试配置与任务幂等性。
4. 对超时和失败告警，结合 `Timeout`、`TimeoutEnable`、`TimeoutKillEnable`、`FailEnable`、`FailTimes` 判断是业务慢、任务卡死还是调度配置问题。
5. 遇到枚举冲突、截断描述或未覆盖字段，查询[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)或 ROS `GetResourceType`；无法确认时保留调用方取值并如实说明，不要臆造。

## 官方资料

- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)
- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
