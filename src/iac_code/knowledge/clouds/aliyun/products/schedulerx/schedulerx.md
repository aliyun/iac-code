# 分布式任务调度 SchedulerX 产品入口

分布式任务调度 SchedulerX 是阿里云自研、基于 Akka 架构的分布式任务调度平台，兼容开源 XXL-JOB、ElasticJob、K8s Job 与 Spring Schedule，适合 Cron 定时、一次性任务、任务编排、分布式数据处理，以及需要高可用、可视化运维和低延时的场景（[SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)）。在阿里云 ROS 栈中，`ALIYUN::SchedulerX::Namespace` 建立命名空间隔离，`ALIYUN::SchedulerX::AppGroup` 建立应用分组，`ALIYUN::SchedulerX::Job` 登记任务的触发、执行与治理策略；字段全集与当前枚举以官方资源文档为准。

## 核心选型

- **归属边界**：任务必须同时归属一个命名空间和一个应用分组。两者已存在时，只声明 `ALIYUN::SchedulerX::Job`，由调用方提供同一命名空间内的 `Namespace` 与 `GroupId`。需要把命名空间纳入同一栈管理时，先声明 `ALIYUN::SchedulerX::Namespace`，任务用 `Fn::GetAtt` 取 `NamespaceUid`；应用分组不是 Job 的可推导属性，从零搭建可用 `ALIYUN::SchedulerX::AppGroup` 创建（[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)）。
- **任务形态**：`ALIYUN::SchedulerX::Job` 必填 `ExecuteMode`、`GroupId`、`JobType`、`Name`、`Namespace`、`TimeType`；任务类型、执行方式和时间类型会触发条件必填，例如 Java 任务需要 `ClassName`，cron 任务配套 `TimeExpression`。已有 XXL-JOB、ElasticJob、K8s Job 或 Spring Schedule 任务时，先区分产品兼容能力与 ROS `JobType` 枚举：四类来源中仅 XXL-JOB 有同名取值 `xxljob`，其余三类无同名取值；兼容不等于可直接把框架名填入 `JobType` 或免改造接入，先核实接入方式与实际任务形态，再在枚举内选值并配套执行方式与触发时间。官方完整枚举、按框架分支的核实边界与配套字段见[开源框架任务接入与 JobType 选择](knowledge://clouds/aliyun/products/schedulerx/job-framework-selection.md)和[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)。
- **运行治理**：重试、并发、超时、告警与优先级只在业务需要时显式声明，不主动补齐服务默认值；并发上限与超时语义会影响实例跳过或终止（[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)）。

## 关键约束

- `ALIYUN::SchedulerX::Namespace` 用于由栈创建命名空间，不是外部命名空间的只读查询。`Name` 必填；显式 `Uid` 必须全局唯一，调用方未指定时不要自行生成。任务绑定用 `Fn::GetAtt` 取 `NamespaceUid`，不用名称或逻辑资源 ID。字段可更新性、参数与输出核对见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)，创建失败或归属异常见[排查命名空间创建与任务归属](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)（[Namespace 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)）。
- 更新既有 Namespace 先区分原地更新与迁移：仅 `Description` 可原地修改，`Name`、`Uid` 不可更新；改名或换 UID 需确认分组/任务改绑、旧资源处置和 `NamespaceUid` 下游引用。保留规则见[命名空间配置迁移与既有资源保护](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)。
- `ALIYUN::SchedulerX::AppGroup` 的 `AppName`、`GroupId`、`Namespace` 为必填，输出 `AppGroupId`。删除分组会使关联任务不能再执行；分组下还需有可用 worker。复用与同栈创建选择见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。
- `ALIYUN::SchedulerX::Job` 的 `Namespace` 与 `GroupId` 必须指向同一命名空间内的有效对象，创建输出为 `JobId`（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。原地更新只改调用方明确请求的可更新属性；`GroupId`、`JobType`、`Namespace`、`NamespaceSource` 不允许更新，涉及时按迁移处理并确认旧任务处置与 `JobId` 下游影响（[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)）。
- `ContactInfo` 已被官方标记废弃，新模板不要使用（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。
- 官方摘录存在枚举与描述差异，`FailEnable`/`FailTimes` 口径见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)。字段未覆盖、截断或冲突时，按[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)查官方资源文档或 ROS `GetResourceType`，不推断缺失约束。

## 读取与查证顺序

- 新建或调整 Job 先读[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)。只有出现来源框架、兼容能力与 `JobType` 取值的关系判断，才读[开源框架任务接入与 JobType 选择](knowledge://clouds/aliyun/products/schedulerx/job-framework-selection.md)。参数层 `AllowedValues` 只按调用方点名写入；资源枚举用于选值，不抄成参数白名单。
- 需要选择、创建或核对 Namespace/AppGroup 时读[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)；调用方已给出 `Namespace` 与 `GroupId` 时不为补字段通读该页。
- 运行治理语义、既有资源更新、报错症状分别读[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)、[任务配置迁移与既有资源保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)、[排查任务故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)。没有对应需求或症状时，不用全库搜索或读取无关专题来收集字段。
- 查证顺序：先用本产品已核实专题；仅当字段缺失、官方摘录截断或口径冲突时，再定向查[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)、[Namespace 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)、[AppGroup 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)或 ROS `GetResourceType`；产品能力与接入方式查[SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)。来源不可达不等于资源不支持，沿用已核实结论并说明证据边界；不要用泛化搜索或凭记忆补全。

## 排障入口

先按 ROS 栈事件确定实际失败资源，再按症状进入专题：

- Namespace 或归属类：创建报错、输入/输出错误、外部分组异常，或栈成功但任务不在预期命名空间，见[排查命名空间创建与任务归属](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)。
- Job 运行或配置类：未触发、重复执行、失败未重试、超时/告警异常、创建更新报错、栈成功但任务未创建、属性误绑或输出取不到，见[排查任务故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)；重试/并发/超时/告警语义见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)。

## 官方资料

- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
- [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
