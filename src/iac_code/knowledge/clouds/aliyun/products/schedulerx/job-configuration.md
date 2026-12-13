# 创建 SchedulerX 任务与调度配置

字段约束、条件必填与输出依据 [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)；被截断的官方描述只作为线索，不当作完整枚举。

## 何时采用

- 已有命名空间和应用分组，需要创建或调整一个 SchedulerX 任务。
- 需要确定任务类型、执行方式和触发时间，并判断哪些条件必填属性必须同时写入。
- 需要区分「任务实例」与「子任务」的配置层次，避免把运行治理字段写到错误层级。

## 依赖与准备

- `ALIYUN::SchedulerX::Job` 的 `ExecuteMode`、`GroupId`、`JobType`、`Name`、`Namespace`、`TimeType` 为必填，输出属性为 `JobId`。
- 命名空间与应用分组先于任务确定，见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。
- 任务载体（Java 类、脚本、HTTP 服务等）应已由目标应用分组中的 worker 提供；模板结构合法不证明这些业务对象已存在。
- 字段全集、条件必填和当前枚举以[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)为准。

## 任务形态选择

- `JobType` 决定任务运行形态，常见示例为 `java`、`python`、`shell`、`go`、`http`、`dataworks`；schema 中同时存在 `go` 与 `golang`，必须按调用方指定值原样使用，不要自行归并。选择前用[产品文档](https://help.aliyun.com/zh/schedulerx/)核对每个取值的准确语义，不要只按名称猜测。
- `ExecuteMode` 决定实例分发方式，单机执行、广播、子任务分发或分片处理对应不同取值。`parallel`/`grid` 类任务的子任务分发、队列与子任务重试属于运行治理，见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)。
- `TimeType` 是 integer，不是字符串。常见取值：`1` 表示 cron，`3` 表示 fixed_rate，`4` 表示 second_delay，`5` 表示 one_time，`100` 表示 api，`-1` 表示 none。
- `TimeExpression` 为字符串，取值随 `TimeType` 变化。常见配套关系：cron 使用标准 cron 表达式，fixed_rate 使用秒数，second_delay 使用 1–60 秒，one_time 使用 `yyyy-MM-dd HH:mm:ss` 或毫秒 Unix 时间戳，api 无需填写；完整定义以官方资源文档为准。
- `Calendar` 可为 cron 任务指定自定义日历，`DataOffset` 是 cron 任务的时间偏移（秒）；`Timezone` 用于任务时区。只在需要改变时间语义时显式设置。
- `Parameters` 用于传入业务参数，不要用它承载凭据；安全传递敏感值前先核对当前 ROS 与产品支持的安全机制。
- `Description` 仅在需要说明用途时填写。

## 条件配套

- `JobType=java` 时 `ClassName` 必填，值为任务接口的全限定类名。
- `Content`：`python`、`shell`、`k8s` 任务为脚本内容；`go` 任务的内容是包含 `jobName` 的 JSON 字符串，名称应与已注册任务一致。其他任务类型的完整内容格式以官方资源文档为准。
- `XAttrs`：官方描述称 `k8s` 任务必填；常见示例为 job 任务 `{"resource":"job"}`、shell 任务 `{"image":"busybox","resource":"shell"}`，这不是完整枚举，使用前核对官方完整定义。
- `NamespaceSource` 只在特定第三方集成场景需要，未确认场景时不要主动填写。

## 易错边界

- `TimeType` 必须写 integer；cron 是 `1`，不是字符串 `"cron"`。经参数传入时参数 `Type` 用 `Number`，与 integer 属性匹配。
- 官方摘要存在枚举与描述差异：`JobType` 枚举未列 `k8s`，但 `Content`/`XAttrs` 描述提及 k8s 任务；`ExecuteMode` 枚举未列 `grid`，但子任务高级字段描述提及 parallel/grid。涉及这些取值时先查官方资源文档或 `GetResourceType`，不要单凭一侧推断。
- 所有字段均位于 `Resources.<逻辑ID>.Properties` 下；不要把 `XAttrs`、`ContactInfo` 等字段挪到模板顶层或资源同级。
- 用户未要求时不要主动补齐可选字段或默认值；用户明确指定的任务形态、版本或规格必须显式写入，即使等于服务默认值。

## 官方资料

- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
