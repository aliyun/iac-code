# 排查 SchedulerX 命名空间创建与任务归属

本页适用于新建命名空间或任务时 ROS 栈报错，以及栈成功但任务未落在预期命名空间的场景。命名空间字段约束依据 [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)，任务与应用分组的归属依据 [Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)和 [AppGroup 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)。产品能力与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)，复用与同栈创建的选择及字段约束见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。

## 先定位失败层级

先看 ROS 栈事件中实际失败的资源，再核对任务与应用分组的实际归属；栈最终成功不能证明归属正确。`ALIYUN::SchedulerX::Namespace` 自身失败时先查名称与显式 UID，不先改任务；命名空间已存在或已创建而任务失败、归属不符时，再查任务绑定与分组归属。复用栈外命名空间时，无论栈内引用是否完整，都要先确认外部资源存在及其实际 UID。

若栈成功但 Namespace 或 Job 根本未创建，先核对资源 `Condition` 的实际定义，以及依赖该资源的输出是否按同一业务条件启用；复用与新建按条件切换时，还要核对 AppGroup/Job 绑定是否随同一条件切换，见[按环境复用或条件创建命名空间](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)。条件为 `false` 时不创建资源，不能按 UID 冲突或归属错误处理；条件与输出的通用排查见[排查任务故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)，语义依据[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)与[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)。确认资源确实进入创建流程后，再使用下表。

## 症状到检查与处置的分支

| 症状 | 按顺序检查 | 处置决策 |
| --- | --- | --- |
| **命名空间自身创建问题**：`ALIYUN::SchedulerX::Namespace` 创建失败，或出现必填属性、标识、参数类型或引用错误 | ① 必填 `Name` 是否已提供；② 显式 `Uid` 是否经调用方确认全局唯一，是否误填命名空间名称或 ROS 逻辑资源 ID；③ `Name`、`Description`、`Uid` 是否均使用 String 值或 String 参数，`Ref` 是否指向各自输入而非业务开关或其他资源的参数 | 缺少或误绑 `Name` 时，补入调用方确定的名称并只修对应绑定。`Uid` 有误或唯一性未确认时，请调用方确认可用的全局唯一 UID；若设计无需显式指定，可省略该可选属性，不自行生成。已有资源的 `Name`、`Uid` 不可更新，不要当作普通原地更新，先与调用方确认变更方案 |
| **任务绑定或归属问题**：命名空间已创建或存在，但 `ALIYUN::SchedulerX::Job` 创建失败；或栈成功但任务落在非预期命名空间 | ① 同栈创建时，Job 的 `Namespace` 是否用 `Fn::GetAtt` 取预期 Namespace 资源的 `NamespaceUid`，而非名称、输入 `Uid` 或逻辑资源 ID；② `GroupId` 指向的应用分组是否属于同一命名空间；③ 同栈创建 `ALIYUN::SchedulerX::AppGroup` 时，其 `Namespace` 是否也取同一个 `NamespaceUid`，Job 的 `GroupId` 是否取该分组的 `AppGroupId`；④ 是否误用了另一环境的命名空间或分组输入 | 同栈引用错误就修正 Job 或 AppGroup 的绑定，不通过修改 Namespace 的 `Name`、`Uid` 绕过。外部 `GroupId` 不匹配时，改用调用方确认属于该命名空间的分组。既有 Job 的 `Namespace`、`GroupId` 不可更新，涉及迁移时先确认方案，见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md) |
| **外部命名空间问题**：复用已有命名空间时报不存在，或任务进入非预期环境 | ① 先由调用方或资源负责人在栈外确认命名空间存在、实际 UID 及外部分组归属；② Job 的 `Namespace` 是否传入该 UID，而非名称、逻辑资源 ID 或其他环境值；③ 外部 `GroupId` 是否同属该命名空间；④ 是否误把 `DependsOn` 当作外部资源存在或归属正确的证明 | 存在性、UID 或分组未确认时，请调用方或资源负责人提供有效 UID 与匹配的分组，确认后再修输入或引用。需要改由栈创建时，由调用方选择并确认创建方案；不要擅自新建替代资源，也不要靠栈内依赖猜测外部状态 |

## 参数与输出错误

参数缺失、类型错误、误绑、额外参数键或输出属性错误，按[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)的“参数与输出核对”依次检查属性绑定、参数允许键、资源属性与外部输入的必填性、输出目标，再回到上表判断应修 Namespace 自身、Job/AppGroup 绑定还是外部资源输入。只检查 JSON 能否解析或有无 `Default`，不能发现多写的参数键或所有串绑定。

Namespace 的 `Description` 可更新，但修改描述不会改变任务归属；以命名空间为变更对象的最小差异保留与名称/UID 迁移决策见[命名空间配置迁移与既有资源保护](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)。既有 Job 的迁移保护与 `JobId` 下游影响见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)；只修模板绑定不等于既有云端任务已经改挂。

## 修正后的核实

逐项回读 Job 的 `Namespace`、`GroupId` 和同栈 AppGroup 的 `Namespace`，确认引用目标与参数来源没有串用；按上述配置专题复核参数键、输入值和输出目标。模板校验通过不代表参数定义符合调用方约束，也不代表外部资源存在、UID 唯一或云端归属正确。结合 ROS 栈事件和 SchedulerX 控制台中的实际命名空间、应用分组归属核实；未执行或未查看云端时，只列出待验证项，不编造错误码或云端结果。

## 官方资料

- [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
- [资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)与[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)
