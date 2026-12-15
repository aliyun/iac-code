# 复用或创建 SchedulerX 命名空间与应用分组

命名空间字段与输出依据 [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)，应用分组字段依据 [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)，控制台操作与 worker 状态依据[应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)。产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)。

## 何时采用

- **复用已有命名空间和应用分组**：分组、worker 接入和权限已经稳定时适用。模板只声明 `ALIYUN::SchedulerX::Job`，`Namespace` 和 `GroupId` 通过 String 参数或调用方直接提供的取值传入；两者必须属于同一命名空间，创建任务前确认外部资源状态。不要为了形成依赖而重复创建等价资源。
- **同栈创建命名空间**：需要把命名空间纳入同一份 ROS 模板管理时适用。先声明 `ALIYUN::SchedulerX::Namespace`，任务 `Properties.Namespace` 用 `Fn::GetAtt` 取该资源的 `NamespaceUid`。
- **应用分组缺失**：仅靠 `ALIYUN::SchedulerX::Job` 无法解决。任务资源只消费 `GroupId`，不创建应用分组；可在 SchedulerX 控制台的应用管理中创建，或使用 `ALIYUN::SchedulerX::AppGroup` 资源。任务运行还依赖该分组下有可用的客户端机器（worker）。

## 依赖与准备

- `ALIYUN::SchedulerX::Namespace` 可独立声明，仅 `Name` 必填；`Description` 可选，`Uid` 可选。`Uid` 全局唯一，官方建议用 UUID 生成；调用方未指定时不要自行生成并填入。
- `ALIYUN::SchedulerX::AppGroup` 的 `AppName`、`GroupId`、`Namespace` 为必填，输出 `AppGroupId`。`GroupId` 即应用（分组）的唯一标识，客户端初始化时使用的也是该值。同栈创建分组时，任务的 `GroupId` 可用 `Fn::GetAtt` 取该输出；若改为与分组资源共用同一个参数，应在任务上显式声明 `DependsOn` 指向分组资源，仅靠同名参数无法建立创建顺序。
- `ALIYUN::SchedulerX::Job` 的 `Namespace` 必填，指向任务所在命名空间的标识；`GroupId` 必填，指向同一命名空间内的应用分组。二者不匹配会导致任务归属错误或创建失败。
- 命名空间不在本栈创建时，`Namespace` 可由已声明的 String 参数或调用方提供的值传入；此时无法通过栈内依赖保证其存在。外部分组 ID 不是栈内资源名，不能作为 `Ref`、`Fn::GetAtt` 或 `DependsOn` 的资源目标使用。
- `ALIYUN::SchedulerX::Job` 已文档化的创建输出仅 `JobId`；`NamespaceUid`、`AppGroupId` 分别是 Namespace、AppGroup 的输出，不能从 Job 资源上 `Fn::GetAtt` 取得。引用输出前确认目标资源和属性均已声明。

## 易错边界

- `Uid` 是 Namespace 的可选输入属性，`NamespaceUid` 是 `Fn::GetAtt` 可取的输出属性；二者名称相近但用途不同，不可互相替代。
- 对 Namespace 资源使用 `Ref` 的返回语义未被当前依据覆盖；传递命名空间标识时优先使用已文档化的 `Fn::GetAtt` 取 `NamespaceUid`，必须使用 `Ref` 前先核对当前 ROS schema。
- 删除应用（分组）后，其关联的任务将不能再执行；调整分组前先确认关联任务的影响范围。任务改挂分组、命名空间或更换类型的迁移决策见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。
- 分组由外部提供时不需要 `DependsOn`；同栈创建且属性引用无法表达先后关系时才显式声明，依赖名必须是已声明资源。
- 约束证据不全时，查询 [Namespace 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)、[AppGroup 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)或 ROS `GetResourceType`，不要把常见示例当成完整校验规则。

## 官方资料

- [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)
- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)
