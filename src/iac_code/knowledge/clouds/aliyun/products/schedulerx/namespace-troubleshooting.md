# 排查 SchedulerX 命名空间创建与任务归属

本页适用于新建 Namespace 或 Job 时栈报错，以及栈成功但任务未落在预期 Namespace。字段约束依据 [`Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)，归属依据 [Job](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)与[AppGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)。入口见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)，字段与输出见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。

## 先定位层级

先看 ROS 栈事件中实际失败的资源，再核对任务与分组实际归属；栈最终成功不能证明归属正确。Namespace 自身失败时先查名称与显式 UID，不先改任务；Namespace 已存在或已创建而 Job 失败、归属不符时，再查任务绑定与分组归属。复用栈外 Namespace 时，先确认外部资源存在及实际 UID。失败资源是 AppGroup 自身，或要改分组 `GroupId`/`Namespace`/`MaxJobs` 时，按[排查应用分组故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)的更新许可分支处理，不在本页按命名空间归属推断。

若栈成功但 Namespace 或 Job 未创建，按[按环境复用或条件创建命名空间](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)核对条件定义，以及 AppGroup/Job 绑定与输出是否随同一业务条件切换；条件为 false 时不创建资源，不能按 UID 冲突或归属错误处理。确认进入创建流程后使用下表。

| 症状 | 检查 | 处置 |
| --- | --- | --- |
| Namespace 自身失败，或必填属性、标识、类型/引用错误 | `Name` 是否缺失或误绑；显式 `Uid` 是否经调用方确认全局唯一，是否误填名称或逻辑资源 ID；属性是否均为 String 值/参数，`Ref` 是否指向各自输入而非业务开关或其他资源参数 | 缺 `Name` 时补调用方名称并只修对应绑定；`Uid` 有误或唯一性未确认时请调用方确认，无需显式指定可省略，不自行生成；既有 `Name`/`Uid` 不可更新，按[迁移](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)处理 |
| Namespace 已创建或存在，但 Job 创建失败或落在非预期 Namespace | 同栈创建时 Job 的 `Namespace` 是否 `Fn::GetAtt` 取预期 Namespace 的 `NamespaceUid`；`GroupId` 是否属于同一 Namespace；同栈 AppGroup 的 `Namespace` 是否取同一 `NamespaceUid`，Job 的 `GroupId` 是否取 `AppGroupId`；是否误用另一环境输入 | 修正 Job/AppGroup 绑定，不通过修改 Namespace 的 `Name`/`Uid` 绕过；外部 `GroupId` 不匹配时改用属于该 Namespace 的分组；既有 Job 的 `Namespace`/`GroupId` 不可更新，迁移先确认方案 |
| 复用外部 Namespace 报不存在或任务进入非预期环境 | 栈外确认 Namespace 存在、实际 UID 与分组归属；Job 的 `Namespace` 是否传入该 UID；外部 `GroupId` 是否同属该 Namespace；是否误把 `DependsOn` 当存在性或归属证明 | 未确认时由调用方或资源负责人提供有效 UID 与匹配分组，再修输入或引用；改由栈创建须调用方确认，不擅自新建替代资源 |

## 参数、输出与核实

- 参数缺失、类型错误、误绑、额外参数键或输出错误，按[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)的“参数与输出”检查属性绑定、参数允许键、资源属性与外部输入必填性、输出目标，再回到上表定位应修 Namespace、Job/AppGroup 还是外部输入。只检查 JSON 能否解析或有无 `Default`，发现不了多写键或串绑定。
- Namespace 的 `Description` 可更新，但修改描述不会改变任务归属；描述更新与 `Name`/`Uid` 迁移见[命名空间配置迁移](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)。既有 Job 迁移与 `JobId` 下游影响见[任务配置迁移](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)；只修模板绑定不等于云端任务已改挂。
- 修正后逐项回读 Job 的 `Namespace`、`GroupId` 与同栈 AppGroup 的 `Namespace`，确认引用目标与参数来源没有串用。模板校验通过不代表参数定义符合调用方约束、外部资源存在、UID 唯一或云端归属正确；结合 ROS 栈事件与 SchedulerX 控制台核实，未查看云端时只列待验证项，不编造错误码或云端结果。

## 官方资料

- [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
- [资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)与[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)
