# 向量检索服务 DashVector

DashVector 用于存储向量数据并执行相似检索，适合为 embedding 结果建立索引，支撑语义搜索、推荐与 RAG 知识库等应用。在 ROS 模板中用 `ALIYUN::DashVector::Cluster` 创建集群；它是创建型资源，不是只读查询，可独立声明，官方 schema 未要求强制前置资源；必填属性为 `ClusterName`、`ClusterType`、`ReplicaCount`。Collection、API Key 等运行时对象不属于该 ROS 资源范围，需查 DashVector 产品文档。属性约束与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)为准。

## 核心选型：规格系列与副本数

`ClusterType` 决定规格路径，`ReplicaCount` 决定副本数：

- **Serverless / 免费试用**：ROS 资源文档将 `Serverless` 描述为采用 Serverless 架构的免费试用集群，仅用于测试与快速体验，不得用于生产。产品规格表另列 Serverless 型，二者语义不要混用；形态差异、试用配额与到期限制见专题。
- **存储型 `S.*`**：数据规模大、增长快、QPS 相对较低的场景，官方推荐其覆盖大部分场景且性价比最高。
- **性能型 `P.*`**：高并发、大流量、延迟敏感或写入效率要求高的场景。

选型结论：容量不足时按官方实例规格核对存储型/性能型档位；容量已满足、仅 QPS 不足且延迟与写入不敏感时评估增加副本；查询延迟或写入效率是硬约束时评估性能型；生产高可用副本数不少于 2。副本不扩容量，具体容量与 QPS 以[实例规格文档](https://help.aliyun.com/zh/document_detail/2636861.html)为准，不凭规格名推断数值阈值。联合决策条件、试用限制与避坑见[集群选型与规格](knowledge://clouds/aliyun/products/dashvector/cluster-sizing.md)。

## 新建、复用与迁移

- **新建由当前栈管理**：需要新集群且生命周期由 ROS 栈管理时，在 `Resources` 中声明 `ALIYUN::DashVector::Cluster` 并显式填写必填属性。命名与同账号唯一性、必填属性结构、参数化与取值限制边界、资源身份与输出引用核对、字段不可更新行为见[随栈创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)。
- **存量优先复用**：已有集群满足要求且不需要本栈管理生命周期时优先复用，避免同名冲突与重复创建。栈外实例标识与连接地址来源、`IgnoreExisting` 同名校验语义、条件创建与输出引用边界见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)。
- **存量集群配置不再满足要求**：已随栈创建的生产集群需要变更规格或副本数（均不允许更新）时，不要直接改属性提交栈更新。升配适用性、并行期换名、先迁数据再切输出引用、验证后才下线的决策清单见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)；DashVector 资源、输入与输出引用的变更边界见[DashVector 迁移时的模板变更边界](knowledge://clouds/aliyun/products/dashvector/migration-template-changes.md)。

通用 ROS 模板语法（常用函数、条件部署、嵌套栈）见 [ROS 模板通用指南](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 未确认边界与官方核实入口

`IgnoreExisting` 取 `true` 的行为与默认值、资源级 `Ref` 返回值见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)；本资源是否支持替换更新、`Retain` 在替换更新中是否保护旧集群见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)。这些缺口不臆造取值或更新行为；属性约束、枚举与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)为准，涉及栈更新影响时用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览。
