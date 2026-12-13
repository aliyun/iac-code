# 查询全球数据库网络详情（DATASOURCE::POLARDB::GlobalDatabaseNetwork）

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。本页覆盖账号下已有全球数据库网络（GDN）时，按已知 ID 只读查询单个 GDN 详情；GDN ID 未知或按集群 ID 筛选时先用[查询 GDN 列表](knowledge://clouds/aliyun/products/polardb/query-global-database-networks.md)，再转本页。集群、可售规格与参数模板的查询见主入口对应专题。

## 何时采用

只读数据源：按已知的 `GdnId` 查看当前阿里云账号下**单个** GDN 的详情，把结果经 `Fn::GetAtt` 供输出或同栈下游资源引用；不创建、不修改、不删除 GDN、成员集群或连接地址（[数据源资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-globaldatabasenetwork)）。

- **适用**：账号下已有 GDN，编排或连接规划前需要按 ID 核对数据库引擎类型与版本、成员集群列表与连接信息、描述与创建时间，再决定后续如何引用这些既有集群；复用既有集群的方式见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。
- **已知单个成员集群 ID 且只需复用集群**：直接把集群 ID 作为 String 参数传入下游资源的 `DBClusterId`，无需先查 GDN；本查询不是创建集群的替代。
- **需要按引擎、版本等条件发现账号下集群列表**：用 `DATASOURCE::POLARDB::DBClusters`，见[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)。本类型只按已知 GDN ID 查单个 GDN，不是通用集群发现，也不查询可售规格或参数模板。
- **GDN ID 未知或按集群 ID 筛选**：先用[查询 GDN 列表](knowledge://clouds/aliyun/products/polardb/query-global-database-networks.md)发现候选，不要臆造 ID；控制台与[产品指南](https://help.aliyun.com/zh/polardb/)仍可核对。
- **需要新建 GDN**：本数据源不支持；确认无合适存量后，用 `ALIYUN::POLARDB::GlobalDatabaseNetwork` 以主集群为锚点创建，见[新建与复用 GDN](knowledge://clouds/aliyun/products/polardb/create-global-database-network.md)。其他管理操作查[产品指南](https://help.aliyun.com/zh/polardb/)，不要把查询资源当管理入口。

## 查询条件与刷新策略

官方数据源页列出的属性均为 String、均允许更新（[资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-globaldatabasenetwork)）：

- `GdnId` **必填**：GDN ID，是唯一查询条件。漏写属于确定性错误，应补齐属性而不是原样重试；ID 是否对应预期 GDN、调用方是否有权限查询，由部署方在云端核对。栈更新时改 `GdnId` 只是切换查询对象，**不改动 GDN 本身**。
- `RefreshOptions` 可选：**栈更新时**数据源的刷新策略，不是筛选条件。允许值 `Never`（默认值，更新栈时从不刷新）、`Always`（每次栈更新都刷新）。需要每次栈更新获取最新 GDN 详情时显式写 `Always`；官方定义只描述栈更新时的刷新策略，其他生命周期时点不在本页推断。

最短属性片段（占位符与逻辑 ID 以用户指定为准）：

```json
"GdnId": { "Ref": "<GDN ID 参数>" }
```

## 输出与引用检查点

`Fn::GetAtt` 只能指向已声明数据源资源的合法返回属性。官方数据源页列出的返回属性仅为：`Connections`（集群链接信息）、`DbClusters`（GDN 中包含的集群）、`DbVersion`（数据库引擎版本）、`CreateTime`（GDN 创建时间）、`GdnId`（GDN ID 回显）、`DbType`（数据库引擎类型）、`GdnDescription`（GDN 的描述信息）。官方页未列出其他返回值，不要臆造 `DbClusterIds` 等名字；需要 `Status` 时用列表数据源的 `GlobalDatabaseNetworks` 详情列表，见[查询 GDN 列表](knowledge://clouds/aliyun/products/polardb/query-global-database-networks.md)，其他未覆盖字段查官方数据源页与产品文档。

引用前检查点（离线判断；实际连接可用性与集群状态由部署方在云端核对）：

1. **引擎与版本**：`DbType`、`DbVersion` 表明该 GDN 的引擎类型与版本，据此判断后续引用的既有集群是否符合预期；与 `ALIYUN::POLARDB::DBCluster` 创建层的 `DBType`/`DBVersion` 是两层约束，不可混用（见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)）。
2. **成员集群**：`DbClusters` 列出 GDN 包含的集群，用于核对引用对象与连接规划；引用其中既有集群时，集群 ID 经 String 参数传入下游资源的 `DBClusterId`。列表内部字段结构官方摘录未展开，以官方数据源页为准，不要臆造标量子字段。
3. **连接信息**：`Connections` 提供集群链接信息，用于连接规划与核对；内部字段结构同样未展开，地址可用性与网络连通性由部署方在云端核对，实际访问仍受端点、白名单与网络配置约束，见[连接端点与访问地址](knowledge://clouds/aliyun/products/polardb/endpoints-and-access.md)。
4. **对象确认**：`GdnId` 回显与 `GdnDescription`、`CreateTime` 用于确认查到的是预期 GDN，避免把相似 ID 或描述误当作目标。

单对象数据源：这些顶层返回属性用 `Fn::GetAtt` 按属性名引用；`DbClusters`、`Connections` 的内部结构未展开，需取成员或下级字段时先核对官方定义，不要臆造引用路径。最短片段（逻辑 ID 以用户指定为准）：

```json
{ "Fn::GetAtt": ["<数据源逻辑ID>", "GdnId"] }
```

## 依赖与排序

- 前提：GDN 已存在于当前账号，调用方具备查询权限；查询是否命中由部署方在云端核对。
- `GdnId` 经 String 参数传入不形成对同栈资源的隐式依赖；本数据源只读，不引用集群资源，不会等待或触发同栈集群创建、端点配置或白名单变更。
- 若下游资源属性引用本数据源输出，则形成隐式依赖，ROS 先执行查询再创建下游资源；确需与其他同栈资源排序时用 `DependsOn` 显式表达，不要凭字符串 ID 期待自动排序。

## 易错边界

- 查询不是管理：声明本类型不会创建或修改 GDN、成员集群、连接地址；新建 GDN 见[新建与复用 GDN](knowledge://clouds/aliyun/products/polardb/create-global-database-network.md)，其他管理写法本页不覆盖，需要时查[产品指南](https://help.aliyun.com/zh/polardb/)。
- 栈更新后详情没变化：默认 `RefreshOptions: Never` 仅指**栈更新时**不刷新；需要每次栈更新取最新详情时显式改为 `Always`。官方定义未覆盖其他生命周期时点，不要把该默认值扩大成其他结论。
- 输入 `GdnId` 是查询条件，同名返回属性 `GdnId` 是回显，不要当作创建 GDN 的入口。拼写：本数据源属性与输出写作 `GdnId`、`DbType`、`DbVersion`（`Db` 的 b 小写），与 `ALIYUN::POLARDB::DBCluster` 等资源的 `DBType`/`DBVersion`（`DB` 全大写）不同；ROS 属性名区分大小写，混用属于“属性不存在”类确定性错误，应修正字段名而不是原样重试。
- `RefreshOptions` 只有两个已核实取值 `Never`、`Always`；不要写入其他值或把它当筛选条件。成员集群与连接信息的内部字段未在官方摘录中展开，需要精确字段时查官方数据源页，不把常见示例当完整枚举。
- 查询范围是当前阿里云账号；跨账号可见性未在现有依据中覆盖，不推断。
