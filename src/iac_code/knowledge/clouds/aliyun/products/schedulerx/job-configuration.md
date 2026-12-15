# 创建 SchedulerX 任务与调度配置

字段约束、条件必填与输出依据 [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)；被截断的官方描述只作为线索，不当作完整枚举。产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)。

## 何时采用

- 已有命名空间和应用分组，需要创建或调整一个 SchedulerX 任务。
- 需要确定任务类型、执行方式和触发时间，并判断哪些条件必填属性必须同时写入。
- 需要区分「任务实例」与「子任务」的配置层次，避免把运行治理字段写到错误层级。
- 需要在已有 ROS 栈中迁移或改造任务：改挂应用分组或命名空间、更换任务类型，或仅调整执行方式与调度时间；该场景按[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)处理。

## 依赖与准备

- `ALIYUN::SchedulerX::Job` 的 `ExecuteMode`、`GroupId`、`JobType`、`Name`、`Namespace`、`TimeType` 为必填，输出属性为 `JobId`。
- 命名空间与应用分组先于任务确定，见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。
- 任务载体（Java 类、脚本、HTTP 服务等）应已由目标应用分组中的 worker 提供；模板结构合法不证明这些业务对象已存在。
- 字段全集、条件必填和当前枚举以[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)为准。本页已按官方属性表核对的必填项、类型、完整枚举与条件配套可直接用于生成模板，无需先在线检索复核；只对本页未覆盖或存在冲突的字段查询官方文档或 ROS `GetResourceType`。官方在线查询出现临时故障（如域名解析失败）时，短暂等待后重试同一查询一次；仍失败则按本库已核对结论继续并附官方链接，如实说明来源不可达，不凭记忆补全未覆盖字段，也不反复重试。

## 任务形态选择

- `JobType` 决定任务运行形态，官方 `AllowedValues` 完整枚举为 `python`、`xxljob`、`java`、`shell`、`golang`、`go`、`http`、`dataworks`（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。schema 中同时存在 `go` 与 `golang`，必须按调用方指定值原样使用，不要自行归并；引用该枚举时不得凭记忆截断（例如漏掉 `xxljob`）。选择前用[产品文档](https://help.aliyun.com/zh/schedulerx/)核对每个取值的准确语义，不要只按名称猜测。
- `ExecuteMode` 决定实例分发方式，官方 `AllowedValues` 完整枚举为 `standalone`、`broadcast`、`parallel`、`batch`、`sharding`；单机执行、广播、子任务分发或分片处理对应不同取值，各取值的准确语义以官方资源文档为准（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。`parallel`/`grid` 类任务的子任务分发、队列与子任务重试属于运行治理，见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)。
- `TimeType` 是 integer，不是字符串。官方 `AllowedValues` 完整枚举及语义：`1` cron、`3` fixed_rate、`4` second_delay、`5` one_time、`100` api、`-1` none（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。
- `TimeExpression` 为字符串，取值随 `TimeType` 变化。常见配套关系：cron 使用标准 cron 表达式，fixed_rate 使用秒数，second_delay 使用 1–60 秒，one_time 使用 `yyyy-MM-dd HH:mm:ss` 或毫秒 Unix 时间戳，api 无需填写；完整定义以官方资源文档为准。
- `Calendar` 可为 cron 任务指定自定义日历，`DataOffset` 是 cron 任务的时间偏移（秒）；`Timezone` 用于任务时区。只在需要改变时间语义时显式设置。
- `Parameters` 用于传入业务参数，不要用它承载凭据；安全传递敏感值前先核对当前 ROS 与产品支持的安全机制。

## 条件配套

- `JobType=java` 时 `ClassName` 必填，值为任务接口的全限定类名。
- `Content`：`python`、`shell`、`k8s` 任务为脚本内容；`go` 任务的内容是包含 `jobName` 的 JSON 字符串，名称应与已注册任务一致。其他任务类型的完整内容格式以官方资源文档为准。
- `XAttrs`：官方描述称 `k8s` 任务必填；常见示例为 job 任务 `{"resource":"job"}`、shell 任务 `{"image":"busybox","resource":"shell"}`，这不是完整枚举，使用前核对官方完整定义。
- `NamespaceSource` 只在特定第三方集成场景需要，未确认场景时不要主动填写。

## 配置迁移与既有资源保护

本页只覆盖新建任务时的配置判断。已有 ROS 栈中任务的原地更新与迁移决策、允许更新字段与必须保留的既有配置的区分、最小差异保留规则及 `JobId` 下游引用影响，见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)；更新请求不要按本页的创建规则补齐或重写既有配置。

## 易错边界

- `TimeType` 必须写 integer；cron 是 `1`，不是字符串 `"cron"`。经参数传入时参数 `Type` 用 `Number`。
- 官方摘要存在枚举与描述差异：`JobType` 枚举未列 `k8s`，但 `Content`/`XAttrs` 描述提及 k8s 任务；`ExecuteMode` 枚举未列 `grid`，但子任务高级字段描述提及 parallel/grid。涉及这些取值时先查官方资源文档或 `GetResourceType`，不要单凭一侧推断。
- 所有字段均位于 `Resources.<逻辑ID>.Properties` 下；不要把 `XAttrs`、`ContactInfo` 等字段挪到模板顶层或资源同级。
- 调用方明确给出的资源逻辑 ID 与参数命名是绑定约束：不要因资源类型名为 `Job` 或示例使用其他名称而自行改名；调用方给出参数命名规则时，全部参数按该规则生成并逐项核对，属性原名保持不变。`Ref`、`Fn::GetAtt`、`DependsOn` 的资源目标必须是实际已声明的逻辑 ID，输出属性必须是该资源实际返回的属性（Job 创建输出仅 `JobId`）；复用或改造草稿后逐项核对下游引用，防止输出或依赖指向未声明的资源。
- 用户未要求时不要主动补齐可选字段或默认值；用户明确指定的任务形态、版本或规格必须显式写入，即使等于服务默认值。
- 参数类型按属性在资源定义中的类型匹配，不按取值外观判断：integer 属性用 `Number`，boolean 属性用 `Boolean`；`XAttrs` 是 map（对象）、`ContactInfo` 是 List（长度最大 10），经参数绑定时参数 `Type` 用 `Json`，不要因内容形似 JSON 文本而写成 `String`。反向同理：`Parameters` 在资源定义中是 String（任务的业务参数字符串），即使调用方传入的取值是一段 JSON 文本，其参数 `Type` 仍用 `String`，不要升级成 `Json`；「对象及列表用 Json」只适用于定义本身为 map/List 的属性，也不要为了套用 Json 参数的 `NoEcho` 等元数据规则而改动参数类型——类型只由资源定义决定（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。以下类型已按官方属性表核对，文档不可达时据此对照，不凭记忆猜测：`Calendar`、`Timezone`、`SendChannel` 是 String（`Calendar` 不是布尔），`FailEnable`、`MissWorkerEnable`、`SuccessNoticeEnable`、`TimeoutEnable`、`TimeoutKillEnable` 是 Boolean，次数、间隔、容量等数值属性是 integer。
- 参数层取值限制（`AllowedValues`）只落实调用方明确给出的限制：调用方点名某参数允许哪些取值时才写入，取值以对应属性的官方完整枚举为来源，原样照抄、不截断、不自造，`Number` 参数的枚举值用数值。资源定义自带的枚举（`ExecuteMode`、`JobType`、`TimeType`、`Priority`）是资源层约束；调用方只要求「类型遵循资源定义」而未给出参数取值限制、或要求不另加元数据时，不要把这些枚举自行复制到参数层。范围约束（如 `MaxConcurrency` 1–200）不是枚举，不要展开成 `AllowedValues`；描述中出现但枚举未列的取值（如 `k8s`、`grid`）不要加入枚举。
- 参数是否必须传值由 `Default` 决定：未定义默认值且创建栈时未传值会报错，须在建栈时显式传值——这是外部化输入的预期行为，不是缺陷。调用方要求「无默认值的必填参数」时，落地方式是不写 `Default` 并逐项绑定引用，而不是添加 `Required` 键——`Required` 只影响控制台前端显示，不参与参数校验（[ROS Parameters 文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。调用方要求把属性逐项绑定为外部输入时，可选属性对应的参数同样不写 `Default`，不要为「让栈可直接创建」给可选参数编造默认值：自拟取值（如时区）没有依据，空字符串、空列表、空对象会作为实际取值下发并改变任务行为，即使等于服务默认值也只在调用方明确给出时才写 `Default`。参数元数据只写调用方明确点名的键和值（如 Json 参数的 `NoEcho`）。`NoEcho` 按 ROS 参数语法是布尔开关（设为 `true` 时参数值以星号掩码），开启时写 JSON 布尔值 `true`，不要写成字符串 `"true"`——元数据键的取值类型由参数语法定义，不随参数 `Type` 为 `Json` 而变成文本。`Required`、`Description`、`Label`、`AssociationProperty` 等未被点名的键不要批量添加，即使对应属性必填、即使看起来「更完整」。

## 官方资料

- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
- [ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)
