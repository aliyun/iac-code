# 查询 EDAS 集群清单

[返回 EDAS 主入口](knowledge://clouds/aliyun/products/edas/edas.md)

`DATASOURCE::EDAS::Clusters` 是数据源资源，用于查询 EDAS 集群清单，不创建集群（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-edas-clusters#concept-4537355)）。适合复用存量集群、按命名空间或资源组筛选集群，或把集群清单交给后续逻辑判断；需要新建集群时使用 `ALIYUN::EDAS::Cluster`。

## 查询与刷新

- `LogicalRegionId` 为可选命名空间 ID，用于按命名空间过滤；未设置时查询默认命名空间。
- `ResourceGroupId` 为可选资源组 ID，用于按资源组过滤；未设置时查询默认资源组。
- `RefreshOptions` 为可选 string，官方 `AllowedValues` 为 `Always`、`Never`。官方资源文档将 `Never` 标为默认值：堆栈更新时不刷新数据源；`Always` 表示始终刷新。若目标 schema 版本与该口径不同，以目标 schema 为准。
- 查询条件全部可选，`Properties` 可以为空对象；不要为了“最小化”而虚构过滤条件，也不要把未核实的过滤字段写入模板。

## 结果与依赖

- 可用 `Fn::GetAtt` 返回 `ClusterIds`（集群 ID 列表）和 `Clusters`（集群详情列表）。
- `Clusters` 列表项内部字段官方摘要未完整展开；引用列表项内部属性前，先核对官方数据源文档或 ROS schema 的完整路径，不要凭字段名推断层级。数据源详情中的 `ClusterType` 与创建资源同名属性的口径不同，不要把创建端 `1/2/3` 的含义直接套到查询结果上。
- 数据源与新建集群之间没有引用时不会形成隐式依赖；只有查询必须晚于集群创建时，才用 `DependsOn` 显式声明顺序。
- 需要同栈新建集群的确定 ID 时，直接对该集群资源使用 `Fn::GetAtt` 获取 `ClusterId`；数据源返回的是满足条件的清单，不保证只包含某个新建集群。

## 易错边界

- `ClusterIds` 是数据源返回的列表，不能与集群资源的单数输出 `ClusterId` 混用；属性名大小写和所属资源都要核对。
- 数据源侧 `LogicalRegionId` 是命名空间过滤条件，不是集群侧“物理地域:自定义命名空间标识”格式。
- 查询结果不能当作单个新建集群、应用 ID 或部署分组 ID 使用。
- 数据源配置通过模板校验只代表结构与引用正确，不代表库存、权限、集群创建或运行状态已经验证。
