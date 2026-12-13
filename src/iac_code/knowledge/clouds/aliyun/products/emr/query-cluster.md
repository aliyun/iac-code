# 查询已有 E-MapReduce 集群

本专题整理 `DATASOURCE::EMR::Cluster2` 的只读查询决策、过滤条件、刷新行为与输出边界。该资源不创建或修改 EMR 集群，过滤属性位于 `Resources.<资源逻辑ID>.Properties` 下；完整字段定义见 [`DATASOURCE::EMR::Cluster2` 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/paidlc-2)。

## 何时采用

- 需要把已有集群的 ID 或详情交给后续资源、栈输出或外部消费方，且不打算重建集群时，使用本资源。
- 需要新建集群时先使用[创建 E-MapReduce 集群](knowledge://clouds/aliyun/products/emr/create-cluster.md)；数据源不能触发创建，查询结果也不能替代集群资源本身。
- 需要缩小范围时组合过滤条件。所有过滤属性均为可选，只填能表达查询意图的条件；未提供过滤条件时的返回范围以官方定义为准，不要假设等价于返回全部集群。

## 过滤与刷新决策

- 唯一定位：`ClusterIds` 接收集群 ID 列表，`ClusterName` 按集群名称过滤。需要精确定位时优先使用 ID 或组合状态、类型、资源组等条件；名称是否在目标范围内唯一，由目标环境确认。
- 状态与形态：`ClusterStates`、`ClusterType` 均为列表过滤条件，可过滤多值；其中 `ClusterType` 与创建资源的 string 型同名属性类型不同。状态与类型的完整枚举未在官方摘录中给出，不要把常见示例当作白名单。
- 付费方式：`PaymentTypes` 是数据源的付费过滤字段（列表），创建资源使用 `ChargeType`（字符串），字段名和形态都不同。
- 资源治理：`ResourceGroupId` 过滤资源组，`Tags` 过滤标签；数据源标签最多 5 项，与创建资源最多 20 项不同。
- 栈更新行为：`RefreshOptions` 仅接受 `Always` 与 `Never`；摘要确认 `Never` 表示栈更新时不刷新数据源，`Always` 的完整语义与默认值摘录不完整，采用前查官方定义。后续资源依赖最新集群状态时，刷新策略应与一致性要求匹配；`Never` 保持原查询结果，可能滞后。

## 与创建资源配合

- 先创建再查询时，可将 `ALIYUN::EMR::Cluster` 的 `ClusterId` 输出放入数据源 `ClusterIds` 过滤列表，使查询聚焦于刚创建的集群并发生在创建之后。
- 按名称、ID 等条件查询完全已有的集群时，不需要依赖创建资源；此时不要为了“先建后查”而创建多余集群。
- 如果只需要新创建集群的单个 ID，直接引用创建资源的 `ClusterId`，不必为了取 ID 而添加数据源。

## 输出与引用

官方摘要列出的 `Fn::GetAtt` 输出为 `ClusterIds` 与 `Clusters`：

- `ClusterIds` 是查询到的集群 ID 列表，适合作为后续资源输入或栈输出。
- `Clusters` 是集群详情列表；元素字段未在摘录中展开，引用具体子字段前查 schema。

读取数据源结果时用 `Fn::GetAtt` 指向该数据源资源。`ClusterIds` 同时出现在过滤输入与输出中，但语义不同：`Properties.ClusterIds` 是查询条件，`Fn::GetAtt` 取得的 `ClusterIds` 是查询结果。

## 易错边界

- 数据源没有单数 `ClusterId` 输出；取新建集群的单个 ID 时引用创建资源的 `ClusterId`。
- 创建资源没有 `ClusterIds` 与 `Clusters` 输出；不要把两类资源的输出互换。
- `ClusterType` 在本资源中是列表过滤条件，在创建资源中是单值字符串；同名不同型，不能混抄。
- `Clusters` 详情结构和 `ClusterStates` 枚举未在摘录中给出，使用前查资源定义，不要从字段名推断嵌套路径。

## 官方资料

- [`DATASOURCE::EMR::Cluster2` 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/paidlc-2)
- [E-MapReduce 产品指南](https://help.aliyun.com/zh/emr/)
