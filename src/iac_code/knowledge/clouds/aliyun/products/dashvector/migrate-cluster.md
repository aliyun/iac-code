# DashVector 集群配置迁移与既有资源保护

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。已随栈用 `ALIYUN::DashVector::Cluster` 创建的生产集群需要变更 `ClusterType`（如 `S.*` 换 `P.*`）、调整 `ReplicaCount`（如 1 扩到 2），或免费试用集群到期前需保留数据时阅读本页。新建见[随栈创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)；复用满足要求的既有集群见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)。

## 为什么不能直接改属性提交栈更新

[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)将 `ClusterName`、`ClusterType`、`ReplicaCount`、`IgnoreExisting` 均标记为「允许更新：否」，变更规格或副本数不能按原地变配预期。

## ROS 更新行为：产品影响与未确认缺口

- ROS 通用替换更新是删除资源后重新创建，物理 ID 变化，须显式启用；它不提供数据搬迁。见[如何替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)与 [CreateChangeSet API](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)。
- 未启用替换更新时，修改不支持更新的资源可能导致资源栈更新失败；失败时 ROS 尝试把资源回滚到原始状态，但回滚是尝试而非保证，不能当数据保护手段。更改集只显示变化，不显示更新是否会成功。见 [CreateChangeSet API](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)、[管理更改集](https://help.aliyun.com/zh/ros/overview-9)。
- Cluster 释放后全部数据（含 Collection 数据）被删除且不可恢复（见[通过控制台删除并释放 Cluster](https://help.aliyun.com/zh/document_detail/2636034.html)），因此替换更新不能当作无损变配手段；有数据的生产集群优先走下文并行迁移清单。
- 更新前可用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)（`ChangeSetType=UPDATE`）预览是否会删除或替换资源，再决定是否执行。

未确认的缺口（不据此断言行为，操作前先核实）：本资源是否支持替换更新；替换更新中 `DeletionPolicy: Retain` 是否保护旧集群。核实入口：更改集预览、[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)、ROS `GetResourceType`（`ResourceType=ALIYUN::DashVector::Cluster`）。

## 第一步：判断产品侧升配能否覆盖需求

控制台「升配」在既有 Cluster 上调整实例类型、实例规格与副本数，不新建集群。官方限制（见[升配 Cluster](https://help.aliyun.com/zh/document_detail/2636033.html)）：

- 只能升配到更高规格，不支持降配。
- 性能型与存储型之间支持相互升配。
- 免费试用 Cluster 支持升配为付费 Cluster；付费 Cluster 不能变配回免费试用。
- Serverless 型 Cluster 暂不支持变配（依据[产品计费](https://help.aliyun.com/zh/document_detail/2510232.html)）。

按量付费实例按小时计费，变更配置后按新售价每小时计费（见[产品计费](https://help.aliyun.com/zh/document_detail/2510232.html)）。

注意：升配后模板中 `ClusterType`/`ReplicaCount` 声明与实际配置不再一致，而这些字段不允许更新；ROS 如何同步声明与实际配置、后续栈更新是否受影响，以及升配对数据与连接地址的影响，官方文档均未确认，按上文缺口先核实再选此路径。

## 并行迁移决策清单（升配覆盖不了时逐项核对）

降配、Serverless 集群调整、需要换名或重新组织栈管理生命周期等场景，新建目标集群并迁移数据：

栈内声明方式：新增一个独立逻辑 ID 的 `ALIYUN::DashVector::Cluster` 资源承载新集群，旧资源声明保留到切换与验证完成后再按第 5 步移除。不要在旧资源的逻辑 ID 上改 `ClusterName`、`ClusterType` 或 `ReplicaCount`：这些字段不允许更新，栈更新可能受阻，也可能在启用替换更新时删除重建旧资源（本资源是否支持替换更新未确认，见上文缺口），两种结果都达不到「旧集群先保留、验证后再下线」的目标。新旧集群也可以分栈管理，跨栈取用既有实例标识与连接地址的方式见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)。DashVector 资源、输入与输出引用的变更边界见[DashVector 迁移时的模板变更边界](knowledge://clouds/aliyun/products/dashvector/migration-template-changes.md)。

1. **确认目标配置**：按[集群选型与规格](knowledge://clouds/aliyun/products/dashvector/cluster-sizing.md)确定新集群的规格与副本数：先区分容量、QPS、延迟/写入瓶颈，再决定升档、加副本或换系列（联合决策见该专题），不只看规格名称。
2. **并行期必须换名**：同账户不允许两个同名 Cluster 并存（官方资源约束），新集群必须用不同的 `ClusterName`（命名规则见[随栈创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)）；只要旧集群仍在（栈内、栈外或被保留策略留下），用原名新建就会同名冲突。不要先删旧集群腾名：释放后数据不可恢复。
3. **先迁数据并验证**：Collection、向量数据与 API Key 是产品运行时对象，不在 ROS 资源管理范围，新集群是空集群，不会自动带上旧数据。先经产品侧方式迁移：在新集群创建同结构 Collection（见[创建 Collection](https://www.alibabacloud.com/help/zh/vrs/latest/create-a-collection)），经 SDK/API 从旧集群读出并写入 Doc（见[插入或更新 Doc](https://help.aliyun.com/zh/document_detail/2573593.html)）；期间安排停写窗口或双写追平增量，避免新旧数据不一致。再比对新旧集群的 Collection 结构与数量、Doc 数量及抽样检索结果。
4. **再切输出引用**：数据验证通过后，把下游对旧集群输出的引用切换到新集群的官方输出（`Endpoint`、`InstanceId`、`ClusterName`），引用边界见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)。不要先切引用再补数据。
5. **验证通过后才下线旧集群**：下游切换稳定、业务验证通过并确认无残留对旧集群输出的引用后，再删除或从栈中移除旧集群。`DeletionPolicy` 是 ROS 通用资源属性：`Delete` 在从栈移除资源时同时删除资源本身，`Retain` 保留资源本身；删除整个资源栈时，`Retain` 的资源无论是否列入 `DeleteStack` 的 `RetainResources` 都会保留，`Delete` 的资源是否保留由 `RetainResources` 决定（见[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）。为防误删，官方建议将待保留资源的删除策略设为 `Retain`（见[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）；可在此保护下先从栈移除旧集群、保留实例观察一段时间，确认无回退需要后再手动释放。通用语法见 [ROS 模板通用指南](knowledge://clouds/aliyun/products/ros/ros-template.md)，不要假设 `Retain` 在替换更新场景保护旧集群（见上文缺口）。

## 并行期的成本与窗口

依据[产品计费](https://help.aliyun.com/zh/document_detail/2510232.html)：

- 性能型与存储型按量付费公式为「实例规格单价 × 计费时长 × 副本数」，计费时长自实例创建完成起算到释放。规格不变时副本数 1 扩到 2，实例规格部分费用约翻倍；扩副本前先确认预算与 QPS、可用性收益是否匹配。
- 新旧集群并行期两份集群同时计费，窗口越长成本越高。结束旧集群计费只能靠释放，但须先完成数据迁移、引用切换与验证，再按上文顺序下线，不能为压缩计费窗口提前释放旧集群。
- 降配与 Serverless 变配限制以该文档原文「降配，暂不支持」「Serverless型Cluster，暂不支持变配」为据，只能走并行迁移。

## 易错边界

- 直接修改 `ClusterType`/`ReplicaCount` 提交栈更新，期望原地变配。
- 旧集群仍在时用原名新建集群，触发同名冲突；或先删旧集群腾名，导致数据不可恢复地丢失。
- 在旧资源的逻辑 ID 上直接改名或改规格，期望旧集群仍被保留。
- 把 `IgnoreExisting` 当导入/接管或绕过同名冲突的手段（它也不会迁移数据，语义见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)），或把替换更新当无损扩缩容。
- 把产品侧升配当作降配或 Serverless 变配手段。
- 以为 ROS 会把 Collection 与向量数据自动带到新集群。
- 数据未迁移、未验证就切换下游引用，或切换未验证就下线旧集群。
- 只核算新集群成本，忽略并行期两份集群同时计费；或为缩短计费窗口在验证前释放旧集群。
