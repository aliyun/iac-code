# 复用或创建 SchedulerX 命名空间与应用分组

本页在来源确定后核对 Namespace/AppGroup/Job 的字段、绑定、参数与输出，依据 [`ALIYUN::SchedulerX::Namespace`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)、[`ALIYUN::SchedulerX::AppGroup`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)、[`ALIYUN::SchedulerX::Job`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job) 与[应用管理](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)。入口见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)，条件切换见[按环境复用或条件创建命名空间](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)，既有模板改造见[命名空间配置迁移](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)。

## 落地核对

- **复用已有**：只声明 `ALIYUN::SchedulerX::Job`，`Namespace` 与 `GroupId` 用 String 参数或调用方取值传入；二者必须同属一个命名空间，分组有可用 worker，所有者允许引用，不为形成依赖重复创建。
- **同栈创建**：先声明 `ALIYUN::SchedulerX::Namespace`，下游 `Namespace` 绑定用 `Fn::GetAtt` 取 `NamespaceUid`。
- **应用分组缺失**：Job 只消费 `GroupId`，不创建分组；可用控制台应用管理或 `ALIYUN::SchedulerX::AppGroup`。

## 字段与依赖

- `ALIYUN::SchedulerX::Namespace` 用于创建命名空间。`Name` 为 String、必填且不可更新；`Description` 为 String、可选且可更新；`Uid` 为 String、可选且不可更新，取值全局唯一，官方建议 UUID，调用方未指定时不自行生成。`Fn::GetAtt` 输出为 `NamespaceUid`。
- `ALIYUN::SchedulerX::AppGroup` 必填 `AppName`、`GroupId`、`Namespace`，输出 `AppGroupId`；`GroupId` 是应用分组唯一标识，客户端初始化也使用该值。同栈创建时分组 `Namespace` 取 `NamespaceUid`，任务 `GroupId` 可取 `AppGroupId`；若 Job 与分组共用参数而非资源引用，应显式 `DependsOn` 分组。
- `ALIYUN::SchedulerX::Job` 的 `Namespace` 与 `GroupId` 必须指向同一命名空间内的有效对象；不匹配会导致归属错误或创建失败。
- Namespace 不在本栈创建时，`Namespace` 由参数或调用方取值传入，栈内依赖不能证明其存在。外部分组 ID 不是栈内资源名，不能作为 `Ref`、`Fn::GetAtt` 或 `DependsOn` 目标。

## 参数与输出

- 先按所选资源核对属性绑定与输入来源，确认没有误用另一资源的输入或业务开关；再核对 `Ref`、`Fn::GetAtt` 目标。输出分别使用已核实的 `NamespaceUid`、`AppGroupId`、`JobId`，不能跨资源套取，也不能用名称、逻辑资源 ID 或指向资源自身的普通 `Ref` 代替指定返回属性。
- Namespace 资源普通 `Ref` 的返回语义未被当前依据覆盖；传递命名空间标识优先用 `Fn::GetAtt` 取 `NamespaceUid`，必须使用 `Ref` 前先核对 ROS schema。
- 创建资源与只读查询资源支持的返回属性分别核对；当前依据未给出 SchedulerX 查询类型，需查官方资源文档或 ROS `GetResourceType`，不推断其输出。

## 易错边界

- 栈报错，或栈成功但任务未落在预期命名空间，按[命名空间排查](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)的症状分支处理，不靠资源名或栈内依赖猜测云端归属。
- 删除应用分组后，其关联任务不能再执行；调整分组前确认影响范围。任务改挂分组、命名空间或更换类型见[任务配置迁移](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。
- 外部分组不需要 `DependsOn`；同栈创建且属性引用无法表达先后关系时才显式声明，依赖名必须是已声明资源。
- 常见示例不是完整校验规则；未核实项说明边界，不编造约束、错误码或云端结果。

## 官方资料

- [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)
- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)
