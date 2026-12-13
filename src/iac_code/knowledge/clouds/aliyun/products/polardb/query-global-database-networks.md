# 查询全球数据库网络列表（DATASOURCE::POLARDB::GlobalDatabaseNetworks）

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。本页覆盖当前阿里云账号已有全球数据库网络（GDN）、但 GDN ID 未知或只知成员集群 ID 时，先只读列出 GDN 并定位目标与成员；已知 ID 后如何核对单个 GDN，见[查询全球数据库网络详情](knowledge://clouds/aliyun/products/polardb/query-global-database-network.md)。属性完整定义与官方示例见[数据源资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-globaldatabasenetworks)。

## 何时采用

只读数据源：查看当前阿里云账号下的 GDN 列表，把结果经 `Fn::GetAtt` 供输出或同栈下游资源引用；不创建、不修改、不删除 GDN、成员集群或连接。

- **适用**：账号下已有 GDN，编排或连接规划前不知道 GDN ID，或只知道某个成员集群 ID，需要先定位目标 GDN、成员集群与状态，再决定后续引用或转详情查询。
- **已知 `GdnId` 且只需单对象详情**：直接用 `DATASOURCE::POLARDB::GlobalDatabaseNetwork`，见[查询全球数据库网络详情](knowledge://clouds/aliyun/products/polardb/query-global-database-network.md)；本类型不是创建 GDN 或成员集群的替代。
- **已知 `GdnId` 但需要列表或状态**：可用本类型按 `GdnId` 筛选；单 GDN 详情数据源当前核实到的返回属性未包含 `Status`。
- **只知成员集群 ID 且只需复用该集群**：把集群 ID 作为 String 参数传入下游资源的 `DBClusterId`；本查询用于确认 GDN 归属与成员，不是必需前置。
- **要发现集群列表而不是 GDN**：用 `DATASOURCE::POLARDB::DBClusters`，见[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)；对象不同，不能互相替代。
- **需要新建 GDN**：本数据源不支持；确认无合适存量后，用 `ALIYUN::POLARDB::GlobalDatabaseNetwork` 以主集群为锚点创建，见[新建与复用 GDN](knowledge://clouds/aliyun/products/polardb/create-global-database-network.md)。其他管理操作查[产品指南](https://help.aliyun.com/zh/polardb/)，不要把查询资源当管理入口。

## 筛选与刷新策略

官方数据源页列出 `DbClusterId`、`GdnId`、`RefreshOptions`，三者均为 String、可选且允许更新；前两个是筛选条件（[资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-globaldatabasenetworks)）：

- `GdnId`：按 GDN ID 筛选。与单详情数据源不同，它在本类型中不是必填；已知 ID 时用于缩小列表或核对状态。
- `DbClusterId`：按成员集群 ID 筛选，适合从已知集群定位相关 GDN。官方页提示可调用 `DescribeDBClusters` 查看目标地域集群信息；模板中也可先用 `DATASOURCE::POLARDB::DBClusters` 查询。
- 两个筛选都不填时，列出当前账号下全部 GDN；不要为了“全量”补写默认筛选值。
- 官方属性表未列出地域、名称等其他筛选；不要臆造 `RegionId`、`GdnName` 等属性。查询是否命中由部署方在云端核对。
- `RefreshOptions` 是**栈更新时**数据源刷新策略，不是筛选条件：默认 `Never`（更新资源栈时从不刷新数据源资源），`Always` 为每次资源栈更新都刷新。需要每次栈更新取云端最新 GDN 存量时显式写 `Always`；希望栈更新间列表保持稳定时保留默认。
- 栈更新时改筛选值或刷新策略只是改变查询方式，不会改动云端 GDN。模板 `Conditions` 只控制是否声明资源；相关输出应与数据源使用同一条件，避免条件关闭时引用未声明资源。

## 输出与引用检查点

`Fn::GetAtt` 只能指向已声明数据源资源的合法顶层返回属性。本类型返回两类列表：

- `GdnIds`：GDN ID 列表。消费方要整份列表时整体引用；需要单个 ID 时先用 `Fn::Select` 等函数选取元素，并确认列表非空、必要时确认筛选结果唯一。
- `GlobalDatabaseNetworks`：GDN 详情列表，用于核对状态、引擎、版本、成员集群与创建时间。不要与 `GdnIds` 混用。

详情列表中的已核实字段：

- `Status`：`creating`、`active`、`deleting`、`locked`、`removing_member`。`locked` 表示无法对 GDN 下任一集群执行任何操作；其他状态的具体可操作性未在摘录中展开，不要凭状态名扩大结论。
- `DbType` 当前仅支持 MySQL，`DbVersion` 当前仅支持 8.0；这是 GDN 查询结果的当前范围，与新建集群 `DBType`/`DBVersion` 是两层约束。
- `DbClusters` 列出 GDN 包含的各集群，用于定位成员与确认归属；内部字段结构未展开，引用下级字段前查官方定义。
- `GdnId` 为 GDN ID；`CreateTime` 为 `YYYY-MM-DDThh:mm:ssZ` 格式的 UTC 时间，排障或区分相似 GDN 时先换算时区。

列表项字段不是顶层返回属性，不要把 `Fn::GetAtt` 直接写成 `Status`、`DbType` 等；需要单值判断时先列出候选，由调用方确认 `GdnId` 后转详情查询。最短输出片段（逻辑 ID 以用户指定为准）：

```json
{ "Fn::GetAtt": ["<数据源逻辑ID>", "GdnIds"] }
```

```json
{ "Fn::GetAtt": ["<数据源逻辑ID>", "GlobalDatabaseNetworks"] }
```

## 与单 GDN 详情查询的衔接

1. **列表发现**：按需填写 `DbClusterId` 或 `GdnId`，或不填筛选列出全部；从 `GdnIds` 或 `GlobalDatabaseNetworks` 确认目标 ID、成员与状态。
2. **详情核对**：把选出的 `GdnId` 传给 `DATASOURCE::POLARDB::GlobalDatabaseNetwork`，核对连接信息、描述等详情独有字段，见[查询全球数据库网络详情](knowledge://clouds/aliyun/products/polardb/query-global-database-network.md)。
3. **刷新独立**：列表与详情是两个数据源；若两步都要求每次栈更新后取最新结果，两个资源的 `RefreshOptions` 需分别显式设 `Always`。
4. **空结果处理**：没有命中时不要对列表取下标或把空 ID 当成功；先核对筛选值、账号与云端状态，再调整查询或中止编排。

详情数据源的 `GdnId` 若引用本列表输出元素，会形成对列表查询的隐式依赖；若由调用方以 String 参数传入，则两次查询相互独立，需自行保证 ID 属于同一账号。

## 依赖与排序

- 前提：GDN 已存在于当前账号，调用方具备查询权限；账号范围、命中情况与实际状态由部署方在云端核对。
- `DbClusterId`、`GdnId` 经 String 参数传入时不形成隐式依赖；若筛选值引用其他资源或数据源返回属性，则形成属性引用与隐式依赖。
- 下游资源属性引用本数据源输出时，ROS 先执行列表查询再创建下游资源；确需与其他资源排序时用 `DependsOn` 显式表达。
- 本数据源只读，不会创建或修改同栈集群、端点或白名单；是否等待同栈资源取决于筛选值是否为属性引用。

## 易错边界

- **单复数类型别混**：`GlobalDatabaseNetworks` 做列表发现；`GlobalDatabaseNetwork` 按已知 ID 查单个 GDN。前者适合未知 ID、按集群筛选或需要状态列表，后者适合单对象详情核对。
- **输出与筛选同名易混**：输入 `GdnId` 是筛选条件，输出 `GdnIds` 是 ID 列表；`GlobalDatabaseNetworks` 既是详情列表输出，也是资源类型名。
- **拼写区分**：本数据源筛选写作 `DbClusterId`，返回项写作 `DbType`/`DbVersion`（`Db` 的 b 小写）；`ALIYUN::POLARDB::DBCluster` 等资源写作 `DBClusterId`、`DBType`/`DBVersion`（`DB` 全大写）。ROS 属性名区分大小写，混用应修正字段名而不是原样重试。
- **栈更新后列表没变化**：默认 `RefreshOptions: Never` 指**栈更新时**不刷新；需要每次栈更新取最新列表时显式写 `Always`。官方定义未覆盖其他生命周期时点，不扩大结论。
- **空结果不是重试理由**：筛选不命中、账号不对或权限不足都可能返回空列表；先核对条件与云端状态，不要据此断言资源类型不存在。
- **状态不是管理许可**：`active` 仅表示运行中；`locked` 明确禁止对 GDN 下任一集群执行操作。其他状态的等待或重试节奏未核实，不写固定步骤。
- **未知细节不臆造**：`DbClusters` 内部结构与跨账号可见性未在现有依据中展开；新建 GDN 见[新建与复用 GDN](knowledge://clouds/aliyun/products/polardb/create-global-database-network.md)，其他精确字段或管理操作查官方资源页与产品文档。
