# 创建 SchedulerX 应用分组时决定是否调度繁忙 worker

本页处理 `ALIYUN::SchedulerX::AppGroup` 的 `ScheduleBusyWorkers`：创建前按官方含义显式决定繁忙 worker 是否参与调度，不把取舍留到分组运行后再调。入口见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)，字段与参数类型映射见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)，「允许更新＝否」的通用写入与生效边界见[应用分组配置约束与生效条件](knowledge://clouds/aliyun/products/schedulerx/app-group-configuration-constraints.md)，事后调整的替代方案与改绑见[排查应用分组故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)。

## 何时采用

- 新建应用分组（含替换、改绑时新建分组），业务要求繁忙 worker 参与调度，或要求明确不调度繁忙 worker。
- 打算「先建分组、运行后再开」：先核对更新许可，再决定创建时怎么写。
- 分组已建但任务不下发、机器全部繁忙：先按[任务排查](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)与[应用分组排查](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)修接入与健康，本页只解决开关的创建前取舍与证据边界。

## 官方事实与开关语义

[AppGroup 官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)对 `ScheduleBusyWorkers` 的口径：类型 Boolean；必须＝否，即可选；允许更新＝否；描述为「是否调度繁忙的worker」；约束列为「无」。按该含义，`true` 表示调度繁忙 worker、`false` 表示不调度，这是开关语义，不是已实测的运行效果。

- 它是应用分组级配置，不是 Job 的运行治理参数；参数类型映射见[字段与输出](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。
- 属性表未给默认值，也未定义「繁忙」的判定标准或开启后的实际调度效果；约束列「无」、属性可选都不是这些行为的证据，省略不等于已核实默认。
- 控制台应用管理的「编辑 > 实例繁忙配置」是另一入口；它与 ROS `ScheduleBusyWorkers` 的对应关系与取值方向现有资料未给出一致证据，两者不互相映射，也不据此改写模板。

## 创建前决策

1. 先按业务回答「繁忙 worker 是否参与调度」，与归属命名空间、应用类型、`MaxJobs` 容量一起在建组前确认；同时确认 worker 已按目标 `GroupId`/`Namespace` 接入，开关不能替代接入与健康检查。
2. 业务点名该开关时，创建模板就显式写布尔值：要求参与写 `true`，明确不参与写 `false`；两个方向都在创建前定，不靠省略表达任一意图。
3. 允许更新＝否，「先建后开」不成立；事后确需调整，按[应用分组排查](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)的「不可更新项」分支先确认新建/替换或迁移等替代方案、下游任务改绑、客户端切换与旧分组处置。
4. 调用方要求核实省略行为时，查当前属性表或 ROS `GetResourceType`；仍无证据则如实标注未知，不把可选或约束「无」当作默认。
5. 调用方未点名该开关时不擅自补写，未被点名的既有属性原样保留，最小差异纪律见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。

## 生效与验证边界

- 开关的写入路径、`Condition` 为假与外部化参数的通用生效边界见[应用分组配置约束与生效条件](knowledge://clouds/aliyun/products/schedulerx/app-group-configuration-constraints.md)，本页不重复。
- 开关不改变 worker 接入与健康前提，也不放开 `MaxJobs` 容量；无可用 worker 时任务仍无法下发。
- 客户端机器有健康/繁忙两种状态，平台默认不向繁忙状态的机器下发任务；全部接入机器都繁忙时无可用机器，任务下发失败（[应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)）。这是平台侧行为，用于理解为什么要在创建前取舍，不等于 ROS `ScheduleBusyWorkers` 的默认值，也不能据此反推省略时的行为。
- 核实顺序（仅未覆盖、截断或冲突项）：官方属性表当前定义 → ROS `GetResourceType` → 控制台应用管理的分组配置与机器状态 → 任务运行记录。已核对的类型、必须、允许更新与描述四列直接采用，不重复抓取同一属性表；未查看云端时只列待验证项。

## 易错边界

- 不与 `MaxJobs`（分组任务数量上限）、Job `MaxConcurrency`（实例并发）或 `parallel`/`grid` 子任务并行调优混同，它们分属不同层。
- 不因 `EnableLog` 同为可选 Boolean 且官方「允许更新」为「是」，就类推 `ScheduleBusyWorkers` 也能运行后再开；更新许可逐属性看官方「允许更新」列，不按类型相同或「都是开关」推断。
- 不用该开关「修复」无 worker 或客户端接入组 ID 错误：先处理接入与健康问题，不靠改开关绕过。
- 控制台开关状态不等于 ROS 属性已写入或已生效；模板回读、栈事件与控制台/运行验证分别核对。
- 不因属性可选就省略关键业务决策，也不因不可更新就擅自重建分组或改动未点名资源。

## 官方资料

- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)（`ScheduleBusyWorkers` 的类型、必须、允许更新与描述）
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)（机器健康/繁忙状态、默认下发行为与实例繁忙配置入口）
- [资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)、[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)（资源启用与条件语义）
