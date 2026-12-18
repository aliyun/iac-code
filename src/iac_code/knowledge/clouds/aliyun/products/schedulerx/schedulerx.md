# 分布式任务调度 SchedulerX 产品入口

SchedulerX 是阿里云基于 Akka 架构的分布式任务调度平台，兼容 XXL-JOB、ElasticJob、K8s Job 与 Spring Schedule，适合定时、一次性、任务编排、分布式数据处理，以及需要高可用、可视化运维和低延时的场景（[产品文档](https://help.aliyun.com/zh/schedulerx/)）。ROS 中，命名空间隔离任务与应用分组，应用分组承载 worker，任务登记触发、执行与治理策略。

## 核心选型与资源边界

- `ALIYUN::SchedulerX::Namespace`：栈内创建，不是只读查询。
  - 复用传参：外部命名空间、应用分组、worker 与授权均已确认，生命周期归外部。
  - 同栈新建：生命周期归本栈，下游绑定其返回的 `NamespaceUid`。
  - 条件切换：多环境仅差「新建/复用」且有显式开关，固定来源不加条件；按 `Conditions` 定义推导，不按条件名猜；AppGroup/Job 的 `Namespace` 与相关输出随同一条件切换。
  - 拆分模板：资源集合、分组关系、所有权或更新路径不同。
  - 按需查阅：写入绑定与输出前核对[字段与输出](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)；单个启用开关不读多环境专题，仅比较多套环境来源时读[条件切换](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)；仅既有模板或迁移 `Name`/`Uid` 时读[迁移](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)）。
- `ALIYUN::SchedulerX::AppGroup`：创建承载 worker 的分组；Job 仅用 `GroupId` 绑定，不创建分组。复用前确认同属实际 Namespace 且有 worker；删除分组会使关联任务不能再执行。见[字段与输出](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)）。
- `ALIYUN::SchedulerX::Job`：创建任务并绑定同一 Namespace 内的 `Namespace` 与 `GroupId`；归属或类型不可原地更新时迁移；治理只在点名时声明，不主动补服务默认值。见[调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)、[框架选择](knowledge://clouds/aliyun/products/schedulerx/job-framework-selection.md)、[任务迁移](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)、[运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)）。

## 按症状查阅

- 栈报错，或栈成功但任务归属、运行异常：读[命名空间排查](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)或[任务排查](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md)，修复后回读绑定、条件与输出，不只验证 JSON 或模板校验。
- 参数、类型或输出错误：读对应资源的配置专题，逐资源核对调用方绑定、参数命名与 `Ref`/`Fn::GetAtt` 目标。
- 专题按业务问题读取，事实已够即停，不扫描整个产品目录或读取全部专题；未覆盖、截断或冲突才查官方资源文档或 ROS `GetResourceType`，来源不可达不等于不受支持。
