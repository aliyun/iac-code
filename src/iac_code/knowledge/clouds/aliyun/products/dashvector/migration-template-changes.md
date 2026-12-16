# DashVector 迁移时的模板变更边界

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。已随栈创建的 `ALIYUN::DashVector::Cluster` 要换名、换规格或改副本数，或需要把下游输出改指新集群时阅读本页。修改既有 DashVector 模板时，只改部署需求涉及的集群字段与必要引用；未请求的既有资源、参数、条件与输出保持原样。迁移决策与下线顺序见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)；命名与必填属性见[随栈创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)；规格与副本数取舍见[集群选型与规格](knowledge://clouds/aliyun/products/dashvector/cluster-sizing.md)；输出与引用边界见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)。

## 新建目标集群，保留旧声明

- 换名、换规格或改副本数时，用新增独立逻辑 ID 的 `ALIYUN::DashVector::Cluster` 承载新集群；旧声明在数据迁移与验证完成前保留，仍由原声明管理。
- 不要在旧逻辑 ID 上改 `ClusterName`、`ClusterType`、`ReplicaCount`，也不要重命名旧逻辑 ID 或把旧声明改写成新集群；这些字段不允许更新，本资源是否支持替换更新未确认。
- 并行期新集群的 `ClusterName` 必须与旧集群不同（同账户不允许同名集群并存）；不要先删旧集群腾名，释放后数据不可恢复。
- `IgnoreExisting` 可选且不允许更新，不能用它接管旧集群或迁移数据；语义见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)。

## 新集群输入与参数共享风险

- 新集群需要新的名称取值；不得与旧集群共用名称参数或复用旧名称现值。
- 规格、副本数建议用独立新增参数承载：若新旧集群共用 `ClusterType`/`ReplicaCount` 参数，后续改值会同时触发两个集群的不可更新字段变更。
- 不要为给新集群供值而改旧参数的 `Default`、取值或约束；旧资源仍引用旧参数，改值等于对旧集群的不可更新字段提出更新请求。
- 新集群的 `ClusterName`、`ClusterType`、`ReplicaCount` 分别绑定各自输入，不要误用旧集群或另一资源的参数；部署需求明确指定的绑定优先。
- 属性取值仍按产品约束复核：`ClusterName` 命名规则与同账户唯一性、`ClusterType` 官方枚举、`ReplicaCount` 为 1–5 的整数，见[集群选型与规格](knowledge://clouds/aliyun/products/dashvector/cluster-sizing.md)与[随栈创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)。

## 输出切换：只切官方支持的取值引用

- 依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)，官方输出仅 `ClusterName`、`Endpoint`、`InstanceId`。数据验证通过后，把取旧集群连接信息的 `Fn::GetAtt` 目标逻辑 ID 改为新集群，例如 `{"Fn::GetAtt": ["<旧集群逻辑ID>", "Endpoint"]}` 改为 `{"Fn::GetAtt": ["<新集群逻辑ID>", "Endpoint"]}`（`<...>` 为占位符）。
- 下游消费这些输出的引用随输出一起切换；跨栈场景改指新栈输出。属性名仍限官方输出这三项，不得改用 `Status` 等未支持属性，也不要把产品查询接口的返回字段当作 ROS 输出（查询型资源是否存在未确认，见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)）。
- 不要先切实际流量再补数据；生产执行顺序见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)。

## 保留期与下线

- 旧声明保留到验证后按迁移专题第 5 步处理；移除前确认没有残留指向旧逻辑 ID 的 `Fn::GetAtt`，避免悬空引用。
- `DeletionPolicy: Retain` 可作 ROS 通用保留保护，但本资源替换更新中是否保护旧集群未确认；见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)与[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)。
- 执行前用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览是否会删除或替换资源，确认实际变更与迁移方案一致。

## 易错边界

- 在旧声明上直接改不可更新字段，或重命名旧逻辑 ID 期望旧集群仍被保留。
- 新集群复用旧名称参数或旧名称现值造成同名冲突；共用规格/副本参数导致旧集群被连带更新。
- 换名后遗漏仍指向旧集群的输出取值引用，或改用官方不支持的输出属性。
- 数据未验证就切换下游引用，或切换未验证就下线旧集群。
- 把 `IgnoreExisting` 当导入/接管，或把 `Retain` 当替换更新中的确定保护。
- 全局替换名称字符串，误改参数名、逻辑 ID、输出名或其他资源中的同名引用。
