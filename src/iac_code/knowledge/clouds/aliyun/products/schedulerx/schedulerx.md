# 分布式任务调度 SchedulerX 产品入口

分布式任务调度 SchedulerX 是阿里云自研、基于 Akka 架构的分布式任务调度平台，兼容开源 XXL-JOB、ElasticJob、K8s Job 与 Spring Schedule，适合 Cron 定时、一次性任务、任务编排、分布式数据处理，以及需要高可用、可视化运维和低延时的场景（[SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)）。在阿里云 ROS 栈中，`ALIYUN::SchedulerX::Namespace` 建立命名空间隔离，`ALIYUN::SchedulerX::AppGroup` 建立应用分组，`ALIYUN::SchedulerX::Job` 登记任务的触发、执行与治理策略；字段全集与当前枚举以官方资源文档为准。

## 核心选型

- **归属边界**：任务必须同时归属一个命名空间和一个应用分组。两者已存在时，只声明 `ALIYUN::SchedulerX::Job`，由调用方提供 `Namespace` 与 `GroupId`，并确认二者属于同一命名空间；需要把命名空间纳入同一栈管理时，先声明 `ALIYUN::SchedulerX::Namespace`，再在任务上用 `Fn::GetAtt` 取 `NamespaceUid`。应用分组不是 Job 的可推导属性，从零搭建可用 `ALIYUN::SchedulerX::AppGroup` 创建（[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)）。
- **任务形态**：`ALIYUN::SchedulerX::Job` 必填 `ExecuteMode`、`GroupId`、`JobType`、`Name`、`Namespace`、`TimeType`。任务类型、执行方式和时间类型会触发不同条件必填项，例如 Java 任务需要 `ClassName`，cron 任务配套 `TimeExpression`（[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)）。
- **运行治理**：重试、并发、超时、告警与优先级均为可选能力，只在业务需要时显式声明，不主动补齐服务默认值；并发上限与超时语义直接影响实例是否被跳过或终止（[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)）。

## 关键约束

- `ALIYUN::SchedulerX::Namespace` 用于由栈创建命名空间，不是外部命名空间的只读查询。`Name` 必填；显式 `Uid` 必须全局唯一，调用方未指定时不要自行生成。任务用 `Fn::GetAtt` 取 `NamespaceUid` 绑定，而不是名称或逻辑资源 ID。调用方限定模板字段时，每个参数条目也只保留明确要求的键，资源属性 `Description` 不等于参数说明。字段可更新性、参数与输出核对及复用边界见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)，创建失败或归属异常见[排查命名空间创建与任务归属](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)（[Namespace 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)）。
- 更新既有 `ALIYUN::SchedulerX::Namespace` 以调用方原模板为基线，只改被点名属性及直接必要配套：仅 `Description` 可原地修改，`Name`、`Uid` 不可更新。仅改描述时只动 `Description`，`Name`、`Uid`、未请求属性、应用分组/任务绑定、参数、输出与条件逐字保留。改名或换 UID 属迁移而非原地更新，先与调用方确认替代方案、分组/任务改绑与旧资源处置，再核对 `NamespaceUid` 下游引用。可修改范围、保留规则与逐项差异回读见[命名空间配置迁移与既有资源保护](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)。
- `ALIYUN::SchedulerX::Job` 的 `Namespace` 与 `GroupId` 必须指向同一命名空间内的有效对象，输出属性为 `JobId`（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。
- 原地更新既有任务执行最小差异编辑：只改调用方明确请求的可更新属性，未请求的既有属性、其他资源、参数与输出一律原样保留。`GroupId`、`JobType`、`Namespace`、`NamespaceSource` 不允许更新，涉及时先与调用方确认迁移方案，并核对任务运行时、依赖的 worker 与告警链路。逐属性结论、保留规则、`JobId` 与下游引用影响见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。
- `ContactInfo` 已被官方标记废弃，新模板不要使用（[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。
- 官方摘录存在枚举与描述差异，`FailEnable`/`FailTimes` 的中英文口径差异见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)。本库已按官方资源文档核实的类型、必填项、可更新性与输出属性直接沿用并附来源链接，不为同一事实重复联网复核；仅在字段未覆盖、摘录截断或口径冲突时，按[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)的查询入口对照官方资源文档与 ROS `GetResourceType`，不推断缺失枚举或约束。文档或元数据服务不可达不等于资源或属性不受支持，此时沿用已核实结论并如实说明来源不可达。

## 按操作读取专题

- 按本次操作只读对应专题：新建或复用命名空间/应用分组、核对参数与输出，读[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)；新建任务读[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)；以调用方给出的模板或草稿为基线改造命名空间（含 `Type` 未解析、资源尚未创建、改描述或改启用条件）读[命名空间配置迁移与既有资源保护](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)；修改既有任务读[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)；已出现报错或归属异常才进排障专题。只有从零新建才不必通读迁移与排障页，也不为同一事实全库检索或重复读取其他专题。

## 排障入口

先按 ROS 栈事件确定实际失败的资源，再按症状进对应专题；字段语义、默认值与逐项检查顺序不在入口展开：

- 命名空间与归属类：新建 Namespace 或 Job 时栈报错、输入参数或输出属性配置错误、复用外部命名空间异常，或栈成功但任务未落在预期命名空间，按[排查命名空间创建与任务归属](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)的症状分支决定修绑定还是请调用方确认。
- 运行类：未触发、重复执行、失败后没有自动重试、超时或告警异常，检查顺序见[排查任务故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)，重试/并发/超时/告警语义见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)。
- 配置类：创建或更新报错、输入参数不符合调用方约束、栈成功但任务未创建、属性误绑其他资源输入、条件或输出异常，检查顺序见[排查任务故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)，类型与条件配套见[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)。

## 官方资料

- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
- [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
