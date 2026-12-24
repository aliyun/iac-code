# 排查 SchedulerX 任务故障与配置错误

本页按「症状 → 检查项 → 修正动作」组织 `ALIYUN::SchedulerX::Job` 的常见故障。字段语义、默认值与可更新性依据 [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)，条件与资源创建语义依据[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)与[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)，worker 状态与通知渠道依据[应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)。产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)。

## 何时采用

- 任务未触发、重复执行、失败后没有自动重试，或超时与告警行为不符合预期。
- 栈创建成功但任务不存在、输出为空，或创建/更新时报参数类型、属性引用、输出属性错误。
- 需要在已有栈上定位「配置写了但行为没变」的原因，再决定最小差异修改。

## 依赖与准备

- 排查对象是已声明的 `ALIYUN::SchedulerX::Job` 及其归属的命名空间、应用分组；归属依赖与 worker 前提见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。
- 治理字段（重试、并发、超时、告警、子任务高级配置）的语义与默认值见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)；本页只给检查顺序，不重复字段定义。
- 模板里声明字段、绑定参数或校验通过，都不等于云端已生效；结论以 ROS 栈事件、控制台当前配置和任务运行记录/日志核实，不承诺未验证的云端效果。
- 官方来源临时不可达不等于资源或接口不存在；按[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)的查询入口处理，使用已核对结论并附官方链接，如实说明来源不可达，不凭记忆补全未覆盖字段。

## 运行类症状的排查顺序

1. 归属与 worker：核对 `Namespace` 与 `GroupId` 是否属于同一命名空间，应用分组是否有可用 worker。客户端机器有健康/繁忙状态，默认不向繁忙机器下发任务；所有机器繁忙会导致任务下发失败，无 worker 先处理接入与健康问题（[应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)）；分组自身配置、更新许可与改绑核对见[排查应用分组故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)。
2. 形态与时间：核对 `JobType`、`ExecuteMode`、`TimeType`、`TimeExpression` 及条件必填字段；类型或时间表达式不匹配时先修正配置，再考虑重试。
3. 「未触发」检查 `MaxConcurrency`、上一实例状态和时间表达式；「重复执行」检查重试配置与任务幂等性；「失败后没有自动重试」按下方小节逐项排查。
4. 超时结合 `Timeout`、`TimeoutEnable`、`TimeoutKillEnable` 判断是业务慢、任务卡死还是阈值/终止配置问题；失败告警按[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)辨析 `FailEnable`/`FailTimes` 口径后核对通知渠道，不把失败重试开关当作告警已生效的证据。
5. 遇到枚举冲突、截断描述或未覆盖字段，查询[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)或 ROS `GetResourceType`；无法确认时保留调用方取值并如实说明，不要臆造。

### 症状：失败后没有自动重试

任务已执行并失败却未按预期重跑，或只调 `MaxAttempt`/`AttemptInterval` 仍不重试时，按下列顺序逐项排查，前一项不满足先修正再往下查；字段默认值与完整语义见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)。

1. 先查启用开关：`FailEnable` 在官方属性表中是「任务是否启用失败重试」（Boolean）。核对实际生效值为布尔 `true`，不是字符串 `"true"`；官方未给默认值，未传值或只声明字段都不能证明已启用。按属性表口径，未启用失败重试时只调次数或间隔不会触发重试。修正动作：按业务需要显式启用。
2. 再查次数与间隔是否配套：`MaxAttempt` 是最大重试次数，`AttemptInterval` 是重试间隔（秒）。开关启用后仍需显式给出业务可接受的次数，只改间隔不够。修正动作：按业务需要配套设置次数与间隔。
3. 辨析 `FailTimes`：官方属性表为「任务的失败次数」，是失败计数，不是重试上限或重试开关（中英文口径差异见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)）。修正动作：要更多重试改 `MaxAttempt`，调大 `FailTimes` 无效；要失败告警按告警链路核对，不要用重试次数解决通知问题。
4. 查层级：任务级重试用 `MaxAttempt`/`AttemptInterval`，`parallel`/`grid` 子任务重试用 `TaskMaxAttempt`/`TaskAttemptInterval`，不要互相替代。修正动作：按失败实际发生的层级配置对应字段。
5. 查变更是否已下发：本地模板改了不等于云端已改。核对栈事件确认本次创建/更新成功，再对照控制台当前配置与任务运行记录/日志，确认失败确实发生、重试是否执行。
6. 核前提与影响：开启重试前确认任务幂等，避免重复消费或重复调用付费接口。官方属性表标 `FailEnable`、`MaxAttempt`、`AttemptInterval` 允许更新；仅调整这些属性时不触发资源替换，`JobId` 与下游引用不变。子任务级字段按官方「允许更新」列核对。只改被点名属性、保留其余既有配置（见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)），不承诺未验证的云端重试效果。

## 配置类症状

### 症状：栈创建成功，但任务不存在或输出为空

- 检查项：资源与输出绑定的 `Condition` 条件名，在 `Conditions` 中的定义语义是否与业务期望一致。官方 Resources 文档说明只有条件值为 `true` 时才创建对应资源；Conditions 文档说明条件可关联 Resources 与 Outputs。
- 修正动作：按条件定义的语义（而不是条件名的字面印象）选出匹配的既有条件并改绑被点名的资源与输出；条件定义本身和未被点名的绑定不动，规则见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。
- 边界：条件不成立时不要期待资源被创建；依赖该资源的输出需核对是否也按同一业务条件绑定，不能把未创建资源的输出当作已存在。这不是任务配置错误，不要靠加重试或改时间表达式来「修复」。

### 症状：创建或更新报参数类型、属性不匹配

- 检查项：参数 `Type` 是否按属性在资源定义中的类型匹配（integer 用 `Number`、boolean 用 `Boolean`、map/List 用 `Json`、String 保持 `String`），而不是按取值外观判断；必填项与条件必填项是否齐备。
- 修正动作：按[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)已核对的类型与条件配套逐项改正（`TimeType` 为 integer、cron 是 `1`，`XAttrs`/`ContactInfo` 用 `Json`，`Parameters`、`Calendar` 仍是 `String`）。
- 边界：先补齐形态与必填项，再调整运行治理字段。

### 症状：输入参数不符合调用方约束

- 检查项：逐个资源、逐个参数对照调用方的明确指定：绑定目标确属该资源该属性；命名符合调用方给出的规则，未给规则时保留既有参数名；类型与资源定义一致；必填性、默认值、取值约束和参数元数据符合模板规范及明确约定；下游 `Ref`、`Fn::GetAtt` 指向已声明目标，未误用另一资源的输入。参数约束与必填口径见[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)。
- 修正动作：调用方明确限定参数字段时，逐项比对 `AllowedValues`、说明字段或 `Required` 等标记。保留规范要求的参数关联和敏感参数保护，若与字段清单冲突先核实。要求无默认值的必填参数时，可选属性对应的参数同样逐项不写 `Default`，不靠补写未点名字段「显式化」必填。未被点名的既有参数命名与绑定原样保留，既有栈最小差异保护见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。
- 边界：模板通过 JSON 解析或校验不代表输入参数符合调用方约束；参数内说明/元数据字段可能被顶层检查漏掉。

### 症状：属性值下发了，但任务行为与预期不符

- 检查项：逐属性核对引用目标是否确属该属性的业务输入，尤其不要把命名空间、应用分组或业务开关参数误绑到任务的相近属性。日历名称属性绑到开关参数时，开关取值会被当作日历名称下发。
- 修正动作：只把被点名属性改绑到调用方指定的输入，参数命名规则、其余属性的绑定与取值原样保留，见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。

### 症状：`Fn::GetAtt` 报错或输出取不到

- 检查项：目标资源是否已声明、所取属性是否是该资源实际支持的输出。`ALIYUN::SchedulerX::Job` 已文档化的创建输出仅 `JobId`；`NamespaceUid`、`AppGroupId` 分别属于 Namespace、AppGroup，不能从 Job 上取（见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)）。
- 修正动作：调用方要求输出读取资源返回的某个属性时，用 `Fn::GetAtt` 取该资源已文档化的输出（Job 为 `JobId`），不要用 `Ref` 指向资源自身代替返回属性；Job 的 `Ref` 返回语义未被当前依据覆盖，确需使用先核对官方定义或 ROS `GetResourceType`。
- 边界：创建类资源与只读查询类资源支持的返回属性各自独立，不能互相套用。只读查询既有任务时按查询类资源自身的官方定义核对返回属性；本库依据未覆盖 SchedulerX 查询类资源，查询入口为[ROS 官方文档](https://help.aliyun.com/zh/ros/)的资源定义与 ROS `GetResourceType`，不要凭创建资源的输出名推断。

## 官方资料

- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)
- [条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)
- [ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)
- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
- [ROS 官方文档](https://help.aliyun.com/zh/ros/)
