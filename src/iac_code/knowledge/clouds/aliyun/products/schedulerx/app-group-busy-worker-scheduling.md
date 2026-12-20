# 创建 SchedulerX 应用分组时决定是否调度繁忙 worker

本页处理 `ALIYUN::SchedulerX::AppGroup` 的 `ScheduleBusyWorkers`：创建前按官方含义显式决定繁忙 worker 是否参与调度，并核对该开关不可原地更新，不把取舍留到分组运行后再调。入口见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)，字段、参数类型与输出见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)，更新许可分支与改绑核对见[排查应用分组故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)。

## 何时采用

- 新建应用分组（含替换、改绑时新建分组），业务要求繁忙 worker 也参与调度，或要求明确不调度繁忙 worker。
- 打算「先建分组、运行后再开」：先核对更新许可，再决定创建时怎么写。
- 分组已建但任务不下发、机器全部繁忙：先按[任务排查](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)与[应用分组排查](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)修接入与健康，本页只解决开关的创建前取舍与证据边界。

## 官方事实（已核对属性表）

[AppGroup 官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)对 `ScheduleBusyWorkers` 的口径：

- 类型 Boolean；必须＝否，即可选；允许更新＝否，即不可原地更新；描述为「是否调度繁忙的worker」；约束列为「无」。按该含义，`true` 表示调度繁忙 worker、`false` 表示不调度，这是开关语义，不是已实测的运行效果。
- 它是应用分组级配置，不是 Job 的运行治理参数；外部化时参数 `Type` 用 `Boolean`，完整类型与参数映射见[字段与输出](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)，不按取值外观判断类型。
- 属性表未给默认值，也未定义「繁忙」的判定标准或开启后的实际调度效果；约束列「无」不构成这些行为的证据。现有摘录无证据，不能推断，省略不等于已核实默认。

## 创建前决策

1. 先按业务回答「繁忙 worker 是否参与调度」，与归属命名空间、应用类型、`MaxJobs` 容量一起在建组前确认；同时确认 worker 已按目标 `GroupId`/`Namespace` 接入，开关不能替代接入与健康检查。
2. 业务点名该开关时，创建模板就显式写布尔值：要求参与写 `true`，明确不参与写 `false`。两个方向都在创建前定，不靠省略表达任一意图。本页已按[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)核对类型、必须、允许更新与描述四列，直接采用；仅当摘录截断、与本页冲突或怀疑官方口径变化时，再查当前属性表或 ROS `GetResourceType`，不重复抓取同一已核对结论。
3. 核对更新许可后再排期：允许更新＝否，「先建后开」不成立。事后确需调整，按[应用分组排查](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)的「不可更新项」分支先确认新建/替换或迁移等替代方案、下游任务改绑、客户端切换与旧分组处置；「否」不证明 ROS 必然自动替换，实际以官方行为与栈事件为准。
4. 选择省略时承认默认值未经核实，不声称任何默认行为；需要确定行为就显式写值。调用方要求核实默认时，查当前属性表或 ROS `GetResourceType`；仍无证据则如实标注未知，不把可选或约束「无」当作默认。
5. 调用方未点名该开关时不擅自补写，未被点名的既有属性原样保留，最小差异纪律见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。

## 生效条件

- 写入路径只有创建：开关随分组创建写入，`允许更新＝否` 意味着没有原地生效的更新路径；事后改值按「创建前决策」第 3 步的替代方案处理。
- 分组必须实际存在：资源绑定的 `Condition` 为假时分组不创建，开关无从生效；条件语义见[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)与[排查应用分组故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)。
- 开关不改变 worker 接入与健康前提，也不放开 `MaxJobs` 容量；无可用 worker 时任务仍无法下发（见「平台侧行为与证据边界」）。

## 平台侧行为与证据边界

- 客户端机器有健康/繁忙两种状态，平台默认不向繁忙状态的机器下发任务；全部接入机器都繁忙时无可用机器，任务下发失败（[应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)）。这是平台侧行为，用于理解为什么要在创建前取舍，不等于 ROS `ScheduleBusyWorkers` 的默认值，也不能据此反推省略时的行为。
- 控制台侧的繁忙相关配置在应用管理的「编辑 > 实例繁忙配置」。该控制台开关与 ROS `ScheduleBusyWorkers` 的对应关系与取值方向，现有资料未给出一致证据，两者不互相映射，也不据此改写模板。
- 仍无证据、不推断：该属性的服务默认值、「繁忙」判定的阈值与口径、写入某取值后的实际下发效果。
- 核实顺序（仅未覆盖、截断或冲突项）：官方属性表当前定义 → ROS `GetResourceType` → 控制台应用管理的分组配置与机器状态 → 任务运行记录。已核对的类型、必须、允许更新与描述直接采用，不重复抓取同一属性表。模板能解析或校验通过不代表繁忙调度已按预期生效；未查看云端时只列待验证项。

## 易错边界

- 不与 `MaxJobs`（分组任务数量上限）、Job `MaxConcurrency`（实例并发）或 `parallel`/`grid` 子任务并行调优混同，它们分属不同层。
- 不因 `EnableLog` 同为可选 Boolean 且官方「允许更新」为「是」，就类推 `ScheduleBusyWorkers` 也能运行后再开；更新许可逐属性看官方「允许更新」列，不按类型相同或「都是开关」推断。
- 不用该开关「修复」无 worker 或客户端接入组 ID 错误：先处理接入与健康问题，不靠改开关绕过。
- 控制台开关状态不等于 ROS 属性已写入或已生效；模板回读、栈事件与控制台/运行验证分别核对。
- 不因属性可选就省略关键业务决策，也不因不可更新就擅自重建分组或改动未点名资源。
- 把开关外部化为参数只是取值入口，不改变「允许更新＝否」：更新栈时改参数值仍是对该属性的变更请求，按上文创建前决策第 3 步先确认替代方案，不因参数可传新值就当作可原地调整。

## 官方资料

- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)（`ScheduleBusyWorkers` 的类型、必须、允许更新与描述）
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)（机器健康/繁忙状态、默认下发行为与实例繁忙配置入口）
- [资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)、[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)（资源启用与条件语义）
