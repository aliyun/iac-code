# 分布式任务调度 SchedulerX 产品入口

SchedulerX 是阿里云基于 Akka 架构的分布式任务调度平台，兼容 XXL-JOB、ElasticJob、K8s Job 与 Spring Schedule，适合定时、一次性、任务编排、分布式数据处理，以及需要高可用、可视化运维和低延时的场景（[产品文档](https://help.aliyun.com/zh/schedulerx/)）。ROS 中，命名空间隔离任务与应用分组，应用分组承载 worker，任务登记触发、执行与治理策略。

## 核心选型与资源边界

- `ALIYUN::SchedulerX::Namespace`：栈内创建，不是只读查询。
  - 复用传参：外部命名空间、应用分组、worker 与授权均已确认，生命周期归外部。
  - 同栈新建：生命周期归本栈，下游绑定其返回的 `NamespaceUid`。
  - 条件切换：多环境仅差「新建/复用」且有显式开关，固定来源不加条件；按 `Conditions` 定义推导，不按条件名猜；AppGroup/Job 的 `Namespace` 与输出随同一条件切换。
  - 拆分模板：资源集合、分组关系、所有权或更新路径不同。
  - 按需查阅：写入绑定与输出前核对[字段与输出](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)；单个启用开关不读多环境专题，仅比较多套环境来源时读[条件切换](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)；仅既有模板或迁移 `Name`/`Uid` 时读[迁移](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)）。
- `ALIYUN::SchedulerX::AppGroup`：创建承载 worker 的分组；Job 仅用 `GroupId` 绑定，不创建分组。复用前确认同属实际 Namespace 且有 worker；删除分组会使关联任务不能再执行。创建前定好归属、容量与繁忙 worker 调度；不可原地更新项、替代方案与改绑核对见[应用分组排查](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)。业务点名繁忙 worker 是否参与调度时，可选布尔属性 `ScheduleBusyWorkers` 须在创建前显式定值（不可原地更新）；含义、更新许可与证据边界见[繁忙 worker 调度决策](knowledge://clouds/aliyun/products/schedulerx/app-group-busy-worker-scheduling.md)。必填字段、类型与输出见[字段与输出](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)）。
- `ALIYUN::SchedulerX::Job`：创建任务并绑定同一 Namespace 内的 `Namespace` 与 `GroupId`；归属或类型不可原地更新时迁移；治理只在点名时声明，不主动补服务默认值。见[调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)、[框架选择](knowledge://clouds/aliyun/products/schedulerx/job-framework-selection.md)、[任务迁移](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)、[运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。
  - 实例并发 `MaxConcurrency`：防同一任务多实例重叠取 `1`；合法整数 `1`–`200`（含端点），`200` 是上限、不等于不限并发，`0`/负数/超上限均越界且不能表达不限；省略按官方默认 `1`，不是无并发保护。它限同时运行的实例数，与 `parallel`/`grid` 子任务并行调优不同层。越界/省略的核实路径、参数约束写法与更新生效见[运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)的「并发上限取值决策」。
  - 子任务拉取批量 `PageSize`：仅 `parallel`/`grid` 类任务的高级配置，不是所有执行方式通用；适用条件、默认值与省略/调值决策见[设置子任务拉取批量](knowledge://clouds/aliyun/products/schedulerx/job-subtask-pull-batch.md)。

## 查阅顺序与症状索引

本页即产品入口；专题只从本页完整 `knowledge://` 链接进入，不猜测 `index.md` 等其他入口。先匹配具体问题；完整创建/调整 Job 才读「调度配置」。

- 只决定 `MaxConcurrency` 的合法边界、越界或省略结论：读「运行治理」的「并发上限取值决策」即可，不展开重试、告警或子任务拉取批量专题；问题转为一次运行内的子任务吞吐时，再读同页「子任务并行调优与实例并发的选择」。
- 只核实 `PageSize` 的适用条件、默认值来源或省略结论：读「设置子任务拉取批量」即可，不为默认值问题展开框架、治理、迁移或排障专题。
- 新建或调整 Job：读「调度配置」；必填项、属性类型、条件配套与输出 `JobId` 已核对。只做属性外部化、参数命名与类型绑定、输出引用，且不改调度语义、不选服务默认值时，该页已够，不必加读治理专题，也不为未被点名的默认值查官方资料。
- 调用方已给 `Namespace`/`GroupId` 且不要求创建、复用或核对归属：不必读命名空间专题。
- 首次创建 AppGroup、补必填项/外部化参数与输出引用，既无报错也不改既有分组：只读[字段与输出](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)，必填三项、输出 `AppGroupId`、类型映射与误绑已按官方属性表核对完整，不必联网复核属性表或加读排查、Job 配置专题；业务未涉及繁忙 worker 调度时不读繁忙 worker 专题。
- 只问 AppGroup 某项能否原地更新、建组前怎么定容量与归属、改绑前核对什么，或分组创建/容量/接入故障、改绑后不生效、无 worker、任务不下发：读[应用分组排查](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)的更新分支与改绑清单。只调 `EnableLog`/`MonitorConfig` 等可更新项时同页已够，不展开治理或迁移专题；确认属迁移再读迁移页。
- 核实 `ScheduleBusyWorkers` 含义、类型、更新许可或创建前取舍（含新建时点名）：只读[繁忙 worker 调度决策](knowledge://clouds/aliyun/products/schedulerx/app-group-busy-worker-scheduling.md)；必填/输出见「字段与输出」，不展开排查或治理；确定要替换或改绑时才读「应用分组排查」不可更新分支。
- 其余按出现的决策加读一页：重试/并发/超时/告警取值→「运行治理」；开源框架名选 `JobType`→「框架选择」；既有栈更新、保留既有配置或直接调用 UpdateJob API→「任务迁移」；报错或行为异常→「任务排查」。
- 参数、类型或输出错误：读对应资源的字段或配置专题（AppGroup 见「字段与输出」的「字段与依赖」「参数与输出」），逐资源核对调用方绑定、参数命名与 `Ref`/`Fn::GetAtt` 目标，检查是否误用另一资源的输入；创建类与只读查询类资源的返回属性分别核对。
- 栈报错，或栈成功但任务归属、运行异常：按失败资源读[命名空间排查](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)、[应用分组排查](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)或[任务排查](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)，修复后回读绑定、条件与输出，不只验证 JSON 或模板校验。
- 专题按业务问题读取，事实已够即停，不扫描整个产品目录或读取全部专题。专题已标注「官方完整枚举」「已核对」的产品事实（枚举、类型、必填项、返回属性名、默认值）直接采用，不再在线复核同一结论；仅未覆盖、截断或冲突且影响本次结论时查官方资源文档或 ROS `GetResourceType`。来源不可达不等于不受支持：改用已核对结论并附官方链接、如实说明，不凭记忆补全。产品事实已核对不免除回答对调用方约束的逐项回读。
