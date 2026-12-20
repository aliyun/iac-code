# 分布式任务调度 SchedulerX 产品入口

SchedulerX 是阿里云基于 Akka 架构的分布式任务调度平台，兼容 XXL-JOB、ElasticJob、K8s Job 与 Spring Schedule，适合定时、一次性、任务编排、分布式数据处理，以及需要高可用、可视化运维和低延时的场景（[产品文档](https://help.aliyun.com/zh/schedulerx/)）。ROS 中先确定命名空间，再创建或引用应用分组，最后创建任务并绑定两者：命名空间隔离任务与应用分组，应用分组承载 worker，任务登记触发、执行与治理策略。

## 核心选型与资源边界

- `ALIYUN::SchedulerX::Namespace`：栈内创建命名空间，不是只读查询。复用传参时外部对象生命周期归外部；同栈新建时下游绑定 `Fn::GetAtt` 的 `NamespaceUid`。多环境仅在「新建/复用」且有显式开关时用条件切换，固定来源不加条件；按 `Conditions` 定义推导，不按条件名猜。字段与输出见[字段与输出](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)；条件切换与拆分模板见[条件切换](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)；既有模板迁移见[迁移](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)）。
- `ALIYUN::SchedulerX::AppGroup`：栈内创建承载 worker 的应用分组；Job 仅用 `GroupId` 绑定，不创建分组。复用前确认与 Job 同属实际 Namespace 且有可用 worker；删除分组会使关联任务不能再执行。[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)「必须」列仅 `AppName`、`GroupId`、`Namespace`（均 String），返回属性用 `Fn::GetAtt` 取 `AppGroupId`。单项配置「创建前定型还是可原地调整」只按「允许更新」列判断，不按必填或控制台可编辑推断；`ScheduleBusyWorkers` 为可选 Boolean 且该列为「否」。常用分支：标识、归属、类型、容量、密钥与调度开关类（如 `GroupId`、`Namespace`、`MaxJobs`、`ScheduleBusyWorkers`）建组前定型；运行配套类（如 `AppVersion`、`Description`、`EnableLog`、监控与通知）可原地调整。「否」不等于自动替换，以官方行为与栈事件为准；属性表未给默认值不猜测。逐属性完整清单与复核边界按需读[应用分组配置约束与生效条件](knowledge://clouds/aliyun/products/schedulerx/app-group-configuration-constraints.md)，`ScheduleBusyWorkers` 语义或默认值读[繁忙 worker 调度决策](knowledge://clouds/aliyun/products/schedulerx/app-group-busy-worker-scheduling.md)。
- `ALIYUN::SchedulerX::Job`：创建任务并绑定同一 Namespace 内的 `Namespace` 与 `GroupId`；归属或类型不可原地更新时迁移。字段、执行方式、条件必填与输出 `JobId` 见[调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)；框架选择见[框架选择](knowledge://clouds/aliyun/products/schedulerx/job-framework-selection.md)；迁移见[任务迁移](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)；运行治理与子任务拉取批量见[运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)、[设置子任务拉取批量](knowledge://clouds/aliyun/products/schedulerx/job-subtask-pull-batch.md)（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。

## 按需查阅与症状索引

本页即产品入口；专题只从本页完整 `knowledge://` 链接进入，不猜测 `index.md` 等其他入口。先匹配具体问题，入口事实已够即停，不扫描整个产品目录或读取全部专题；完整创建/调整 Job 才读「调度配置」。

- AppGroup 单项配置「创建前定型还是可原地调整」：直接用上文 `ALIYUN::SchedulerX::AppGroup` 条目作答并附该条目已给出的专题链接，本问题不读专题；仅该条目标注的按需情形才读对应一页。
- 首次创建 AppGroup、补必填项、外部化参数或输出引用且无报错：上文已给必填三项与 `AppGroupId`，本问题不读专题；仅需要类型映射、参数元数据、误绑检查或 Namespace/AppGroup 复用与同栈引用细节时读[字段与输出](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。
- AppGroup 不可更新项已确定要事后调整、改绑后不生效、无 worker、任务不下发或分组创建/更新报错：读[应用分组排查](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)；确认属迁移再读对应迁移页。
- 只问 `MaxConcurrency` 或 `PageSize` 的边界、默认值或适用条件：分别读[运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)或[设置子任务拉取批量](knowledge://clouds/aliyun/products/schedulerx/job-subtask-pull-batch.md)一页，不展开其他专题。
- 调用方已给 `Namespace`/`GroupId` 且不要求创建、复用或核对归属：不必读命名空间专题。
- 参数、类型或输出错误：按资源读对应专题（AppGroup 见[字段与输出](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)的「字段与依赖」「参数与输出」），逐资源核对调用方绑定、参数命名与 `Ref`/`Fn::GetAtt` 目标，检查是否误用另一资源输入；创建类与只读查询类资源的返回属性分别核对。
- 栈报错，或栈成功但任务归属、运行异常：按失败资源读[命名空间排查](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)、[应用分组排查](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)或[任务排查](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)，修复后回读绑定、条件与输出，不只验证 JSON 或模板校验。
- 已核对的官方结论直接采用，不为同一结论重复抓取；未覆盖、截断或冲突且影响结论时，查对应官方资源文档或 ROS `GetResourceType`。来源不可达时保留已核对结论并附官方链接，不凭记忆补全。
